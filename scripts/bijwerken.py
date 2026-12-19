"""Leest de openingspagina (en waar die er is de providerspagina) van elk casino met een Nederlandse vergunning en noteert
welke spelontwikkelaars het casino zelf noemt.

Het programma schrijft data/spelproviders.json en .csv, data/casinos.json en data/wijzigingen.json. Een ontwikkelaar komt
alleen in de lijst als de naam op de gelezen pagina staat: als logo (alt-tekst, titel of bestandsnaam van een plaatje) of
als tekst. Elke regel bewaart de pagina en een kort fragment. Wat het casino niet noemt, noteren we niet; de lijst zegt dus
niets over wat er verder in de lobby staat.

Gebruik:
  python -I scripts/bijwerken.py --dry-run                 toon wat er verandert, schrijf niets
  python -I scripts/bijwerken.py --schrijf                 lees alle casino's en schrijf de bestanden
  python -I scripts/bijwerken.py --map <map>               lees opgeslagen pagina's in plaats van het web (map met _log.tsv)
  python -I scripts/bijwerken.py --csv                     maak de CSV opnieuw uit de JSON

Alleen de standaardbibliotheek. Hoogstens 1 verzoek per seconde, een User-Agent die dit project noemt, robots.txt wordt
gevolgd. Noemt de robots.txt van een site een AI-agent bij naam met een Disallow, dan lezen we die site niet.
Staat ALL_PROXY op een socks-adres, dan loopt het verkeer via curl.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
USER_AGENT = "ocz-spelproviders-casinos/1.0 (open data on game studios named by Dutch-licensed casinos; https://onlinecasinozondercruks.io/)"
MIN_INTERVAL = 1.05
MIN_WOORDEN = 150  # minder leesbare woorden op de pagina: een lege JavaScript-pagina, we lezen er niets uit
AI_AGENTEN = re.compile(r"claude|anthropic|gpt|ccbot|perplexity|google-extended|bytespider|amazonbot|cohere|meta-external|ai2bot|omgili|diffbot", re.I)

VELDEN = ["casino", "domein", "aanbieder", "bewijs", "fragment", "bron_url", "gelezen_op"]

AANBIEDERS = {
    "Evolution": r"\bevolution\b", "Pragmatic Play": r"pragmatic\s?play", "NetEnt": r"\bnet\s?ent\b",
    "Play'n GO": r"\bplay.?n.?go\b", "Red Tiger": r"red\s?tiger", "Relax Gaming": r"relax\s?gaming",
    "Hacksaw Gaming": r"hacksaw", "Nolimit City": r"no\s?limit\s?city", "Push Gaming": r"push\s?gaming",
    "Big Time Gaming": r"big\s?time\s?gaming", "Yggdrasil": r"yggdrasil", "Microgaming": r"microgaming",
    "Thunderkick": r"thunderkick", "Quickspin": r"quickspin", "Blueprint Gaming": r"blueprint\s?gaming",
    "Games Global": r"games\s?global", "Spinomenal": r"spinomenal", "Betsoft": r"betsoft", "ELK Studios": r"\belk\s?studios",
    "Wazdan": r"wazdan", "Playtech": r"playtech", "Light & Wonder": r"light\s?(&|and)\s?wonder|scientific\s?games",
    "IGT": r"\bigt\b", "Kalamba": r"kalamba", "Gamomat": r"gamomat", "Fazi": r"\bfazi\b", "Booming Games": r"booming\s?games",
    "Habanero": r"habanero", "Endorphina": r"endorphina", "BGaming": r"bgaming", "Peter & Sons": r"peter\s?(&|and)\s?sons",
    "Stakelogic": r"stakelogic", "Foxium": r"foxium", "Skywind": r"skywind", "Gameburger Studios": r"gameburger",
    "Reel Kingdom": r"reel\s?kingdom", "Print Studios": r"print\s?studios", "Titan Gaming": r"titan\s?gaming",
    "Avatar UX": r"avatar\s?ux", "Slotmill": r"slotmill", "Iron Dog Studio": r"iron\s?dog", "ReelPlay": r"reelplay",
    "Triple Edge Studios": r"triple\s?edge", "Fantasma Games": r"fantasma", "Authentic Gaming": r"authentic\s?gaming",
    "Ezugi": r"ezugi", "Sapphire Gaming": r"sapphire\s?gaming", "Greentube": r"greentube", "Merkur": r"\bmerkur\b",
    "Novomatic": r"novomatic", "Amusnet": r"amusnet|egt\s?interactive", "Realistic Games": r"realistic\s?games",
    "Just For The Win": r"just\s?for\s?the\s?win", "Lightning Box": r"lightning\s?box", "Eyecon": r"eyecon",
    "Aristocrat": r"aristocrat", "Evoplay": r"evoplay", "Spearhead Studios": r"spearhead", "Mobilots": r"mobilots",
    "1x2 Network": r"\b1x2\b", "Leander Games": r"leander\s?games", "Golden Hero": r"golden\s?hero", "Bally Wulff": r"bally\s?wulff",
    "Gamevy": r"gamevy", "Oryx Gaming": r"oryx", "iSoftBet": r"isoftbet", "OneTouch": r"\bonetouch\b", "Tom Horn": r"tom\s?horn",
}


# ---------- lezen van een pagina (zonder netwerk, getest) ----------

def bewijsregels(raw):
    """Geeft (soort, tekst)-paren uit zichtbare tekst en plaatjes. Nooit uit <script>, <style> of JSON."""
    raw = re.sub(r"(?is)<(script|style|noscript|template)\b.*?</\1>", " ", raw)
    uit = []
    for m in re.finditer(r"(?is)<img\b[^>]*>", raw):
        tag = m.group(0)
        for a in ("alt", "title", "aria-label"):
            v = re.search(a + r'\s*=\s*"([^"]*)"', tag, re.I)
            if v:
                uit.append(("logo", html.unescape(v.group(1))))
        for a in ("src", "data-src"):
            v = re.search(a + r'\s*=\s*"([^"]*)"', tag, re.I)
            if v:
                uit.append(("logo", v.group(1).rsplit("/", 1)[-1].split("?")[0]))
    tekst = re.sub(r"(?is)<[^>]+>", "\n", raw)
    woorden = 0
    for regel in html.unescape(tekst).splitlines():
        regel = " ".join(regel.split())
        if regel:
            woorden += len(regel.split())
            uit.append(("tekst", regel))
    return uit, woorden


def venster(tekst, m, breedte=6):
    """Hoogstens 12 woorden rond de treffer."""
    woorden = list(re.finditer(r"\S+", tekst))
    idx = next((i for i, w in enumerate(woorden) if w.end() > m.start()), 0)
    a, b = max(0, idx - breedte), min(len(woorden), idx + breedte)
    return " ".join(w.group(0) for w in woorden[a:b])


def zoek_aanbieders(raw):
    """Geeft (treffers per aanbieder, aantal leesbare woorden). Per aanbieder het beste bewijs: eerst logo, dan korte tekst."""
    regels, woorden = bewijsregels(raw)
    gevonden = {}
    for naam, patroon in AANBIEDERS.items():
        rx = re.compile(patroon, re.I)
        beste = None
        for soort, s in regels:
            if soort == "tekst" and len(s) > 400:
                continue
            m = rx.search(s)
            if not m:
                continue
            frag = s if soort == "logo" else venster(s, m)
            kandidaat = (0 if soort == "logo" else 1, len(frag), soort, frag)
            if beste is None or kandidaat < beste:
                beste = kandidaat
        if beste:
            gevonden[naam] = {"bewijs": beste[2], "fragment": beste[3]}
    return gevonden, woorden


# ---------- gegevens ----------

def lees_json(pad, standaard):
    p = pathlib.Path(pad)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else standaard


def schrijf_json(pad, waarde):
    pathlib.Path(pad).write_text(json.dumps(waarde, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def schrijf_csv(rijen, pad):
    with open(pad, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n", quoting=csv.QUOTE_ALL)
        w.writerow(VELDEN)
        for r in rijen:
            w.writerow([r[v] for v in VELDEN])


def verschil(oud, nieuw):
    """Wat is er bij of weg ten opzichte van de vorige lezing, per casino en aanbieder."""
    sleutel = lambda r: (r["domein"], r["aanbieder"])
    o, n = {sleutel(r): r for r in oud}, {sleutel(r): r for r in nieuw}
    return {
        "erbij": sorted("%s: %s" % k for k in n if k not in o),
        "weg": sorted("%s: %s" % k for k in o if k not in n),
    }


def bouw(casinos, lees, vandaag, oud=()):
    """casinos: lijst uit data/casinos.json. lees(url) -> (status, tekst of reden). Geeft (rijen, nieuwe casinolijst)."""
    rijen, uit = [], []
    for c in casinos:
        c = dict(c)
        if c.get("uitgesloten"):
            c["status"] = "niet gelezen"
            uit.append(c)
            continue
        namen, woorden_totaal, gelezen, reden = {}, 0, [], ""
        for url in c["paginas"]:
            status, tekst = lees(url)
            if status != 200:
                reden = reden or ("HTTP %s" % status if isinstance(status, int) else str(status))
                continue
            gelezen.append(url)
            gevonden, woorden = zoek_aanbieders(tekst)
            woorden_totaal += woorden
            for naam, bew in gevonden.items():
                if naam not in namen or (bew["bewijs"] == "logo" and namen[naam][0]["bewijs"] != "logo"):
                    namen[naam] = (bew, url)
        fout = None if gelezen and woorden_totaal >= MIN_WOORDEN else (
            (reden or "niet bereikbaar") if not gelezen else "de pagina heeft geen leesbare tekst in de HTML (JavaScript)")
        if fout and c.get("status", "").startswith("gelezen"):
            # een mislukte lezing is geen verwijdering: stand, gelezen_op en regels blijven zoals ze waren
            c["niet_nagelezen_op"], c["niet_nagelezen_reden"] = vandaag, fout
            uit.append(c)
            if c["status"] == "gelezen":
                rijen.extend(r for r in oud if r["domein"] == c["domein"])
            continue
        c.pop("niet_nagelezen_op", None)
        c.pop("niet_nagelezen_reden", None)
        if fout:
            c["status"], c["reden"] = "niet gelezen", fout
        else:
            c["status"] = "gelezen" if namen else "gelezen, geen aanbieder genoemd"
            c.pop("reden", None)
        c["gelezen_op"] = vandaag if gelezen else c.get("gelezen_op", "")
        c["gelezen_paginas"] = gelezen
        uit.append(c)
        if c["status"] == "gelezen":
            for naam in sorted(namen):
                bew, url = namen[naam]
                rijen.append({"casino": c["casino"], "domein": c["domein"], "aanbieder": naam, "bewijs": bew["bewijs"],
                              "fragment": bew["fragment"], "bron_url": url, "gelezen_op": vandaag})
    return rijen, uit


# ---------- netwerk ----------

class Lezer:
    """Haalt pagina's op: 1 verzoek per seconde, robots.txt gevolgd, desnoods via curl en een socks-proxy."""

    def __init__(self, map_=None):
        self.laatste = 0.0
        proxy = os.environ.get("ALL_PROXY") or os.environ.get("all_proxy") or ""
        self.via_curl = proxy.lower().startswith("socks")
        self.robots = {}
        self.map = None
        if map_:
            self.map = {}
            for regel in (pathlib.Path(map_) / "_log.tsv").read_text(encoding="utf-8").splitlines():
                url, status, _grootte, naam, _dag = regel.split("\t")
                self.map[url] = (int(status), (pathlib.Path(map_) / naam).read_text(encoding="utf-8", errors="replace"))

    def _wacht(self):
        rest = MIN_INTERVAL - (time.monotonic() - self.laatste)
        if rest > 0:
            time.sleep(rest)
        self.laatste = time.monotonic()

    def _ophalen(self, url):
        self._wacht()
        if self.via_curl:
            r = subprocess.run(["curl", "-s", "-L", "--compressed", "-m", "40", "-A", USER_AGENT, "-w", "\n%{http_code}", url],
                               capture_output=True)
            tekst = r.stdout.decode("utf-8", "replace")
            kop, _, status = tekst.rpartition("\n")
            return int(status or 0), kop
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, ""
        except OSError as e:
            return 0, str(e)

    def _mag(self, url):
        p = urllib.parse.urlparse(url)
        host = p.scheme + "://" + p.netloc
        if host not in self.robots:
            status, tekst = self._ophalen(host + "/robots.txt")
            rp = urllib.robotparser.RobotFileParser()
            ok, reden = True, ""
            if status >= 500 or status == 0:
                ok, reden = False, "robots.txt geeft een serverfout"
            else:
                rp.parse(tekst.splitlines() if status == 200 else [])
                for blok in re.split(r"\n\s*\n", tekst if status == 200 else ""):
                    agenten = re.findall(r"(?im)^user-agent:\s*(\S+)", blok)
                    if re.search(r"(?im)^disallow:\s*\S", blok) and any(AI_AGENTEN.search(a) for a in agenten if a != "*"):
                        ok, reden = False, "robots.txt noemt een AI-agent bij naam: " + ", ".join(agenten)
            self.robots[host] = (rp, ok, reden)
        rp, ok, reden = self.robots[host]
        if not ok:
            return False, reden
        return rp.can_fetch(USER_AGENT, url), "robots.txt verbiedt deze pagina"

    def get(self, url):
        if self.map is not None:
            return self.map.get(url, (0, "niet opgeslagen"))
        mag, reden = self._mag(url)
        if not mag:
            return reden, ""
        return self._ophalen(url)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--schrijf", action="store_true")
    ap.add_argument("--map")
    ap.add_argument("--csv", action="store_true")
    a = ap.parse_args(argv)
    if a.csv:
        schrijf_csv(lees_json(DATA / "spelproviders.json", []), DATA / "spelproviders.csv")
        return 0
    if not (a.dry_run or a.schrijf):
        ap.error("kies --dry-run of --schrijf")
    vandaag = dt.date.today().isoformat()
    casinos = lees_json(DATA / "casinos.json", [])
    lezer = Lezer(a.map)
    oud = lees_json(DATA / "spelproviders.json", [])
    rijen, nieuw = bouw(casinos, lezer.get, vandaag, oud)
    v = verschil(oud, rijen)
    print("casino's gelezen: %d van %d; regels: %d (was %d); erbij %d, weg %d" % (
        sum(c["status"].startswith("gelezen") for c in nieuw), len(nieuw), len(rijen), len(oud), len(v["erbij"]), len(v["weg"])))
    for r in v["erbij"][:20]:
        print("  erbij:", r)
    for r in v["weg"][:20]:
        print("  weg:  ", r)
    if a.schrijf:
        schrijf_json(DATA / "spelproviders.json", rijen)
        schrijf_csv(rijen, DATA / "spelproviders.csv")
        schrijf_json(DATA / "casinos.json", nieuw)
        schrijf_json(DATA / "wijzigingen.json", {"gelezen_op": vandaag, **v})
    return 0


if __name__ == "__main__":
    sys.exit(main())
