"""Tests voor scripts/bijwerken.py en voor de samenhang van de gegevens in data/."""
import csv
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("bijwerken", ROOT / "scripts" / "bijwerken.py")
bw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bw)

PAGINA = """<html><head><script>var s = "Hacksaw Gaming";</script></head><body>
<img src="/p/pragmatic-play-logo.svg" alt="Pragmatic Play"><img alt="Play'n GO"><img src="/x/Light_and_Wonder.svg" alt="Light and Wonder">
<p>Spellen van Evolution Gaming en Stakelogic Live.</p><p>De evolutie van gokken.</p><p>%s</p></body></html>""" % ("woord " * 200)


class Lezen(unittest.TestCase):
    def test_logo_en_tekst(self):
        g, woorden = bw.zoek_aanbieders(PAGINA)
        self.assertEqual(g["Pragmatic Play"]["bewijs"], "logo")
        self.assertEqual(g["Play'n GO"]["bewijs"], "logo")
        self.assertEqual(g["Light & Wonder"]["bewijs"], "logo")
        self.assertEqual(g["Evolution"]["bewijs"], "tekst")
        self.assertEqual(g["Stakelogic"]["bewijs"], "tekst")
        self.assertGreater(woorden, 150)

    def test_script_telt_niet(self):
        g, _ = bw.zoek_aanbieders(PAGINA)
        self.assertNotIn("Hacksaw Gaming", g)

    def test_evolutie_is_geen_evolution(self):
        g, _ = bw.zoek_aanbieders("<p>De evolutie van gokken</p>")
        self.assertNotIn("Evolution", g)

    def test_logo_gaat_voor_tekst(self):
        g, _ = bw.zoek_aanbieders("<p>Spelletjes van Yggdrasil</p><img alt=\"Yggdrasil\">")
        self.assertEqual(g["Yggdrasil"]["bewijs"], "logo")

    def test_fragment_hoogstens_twaalf_woorden_voor_tekst(self):
        g, _ = bw.zoek_aanbieders("<p>" + "a " * 30 + "Playtech " + "b " * 30 + "</p>")
        self.assertLessEqual(len(g["Playtech"]["fragment"].split()), 12)


class Bouwen(unittest.TestCase):
    def test_statussen_en_tweede_pagina(self):
        casinos = [
            {"casino": "A", "domein": "a.nl", "paginas": ["https://a.nl/", "https://a.nl/providers"]},
            {"casino": "B", "domein": "b.nl", "paginas": ["https://b.nl/"]},
            {"casino": "D", "domein": "d.nl", "paginas": [], "uitgesloten": True, "reden": "robots"},
        ]
        pagina = {"https://a.nl/": (200, PAGINA), "https://a.nl/providers": (404, ""), "https://b.nl/": (200, "<p>kort</p>")}
        rijen, uit = bw.bouw(casinos, lambda u: pagina[u], "2026-12-15")
        self.assertEqual({c["domein"]: c["status"] for c in uit}, {"a.nl": "gelezen", "b.nl": "niet gelezen", "d.nl": "niet gelezen"})
        self.assertEqual([c for c in uit if c["domein"] == "a.nl"][0]["gelezen_paginas"], ["https://a.nl/"])
        self.assertEqual({r["domein"] for r in rijen}, {"a.nl"})

    def test_mislukte_lezing_houdt_regels_en_stand(self):
        oud = [{"casino": "A", "domein": "a.nl", "aanbieder": "Evolution", "gelezen_op": "2026-12-16"},
               {"casino": "B", "domein": "b.nl", "aanbieder": "NetEnt", "gelezen_op": "2026-12-16"}]
        casinos = [{"casino": "A", "domein": "a.nl", "paginas": ["https://a.nl/"], "status": "gelezen", "gelezen_op": "2026-12-16"},
                   {"casino": "B", "domein": "b.nl", "paginas": ["https://b.nl/"], "status": "gelezen", "gelezen_op": "2026-12-16"}]
        pagina = {"https://a.nl/": (200, "<p>kort</p>"), "https://b.nl/": (503, "")}
        rijen, uit = bw.bouw(casinos, lambda u: pagina[u], "2026-12-18", oud)
        self.assertEqual(rijen, oud)
        self.assertEqual({c["domein"]: (c["status"], c["gelezen_op"], c["niet_nagelezen_op"]) for c in uit},
                         {"a.nl": ("gelezen", "2026-12-16", "2026-12-18"), "b.nl": ("gelezen", "2026-12-16", "2026-12-18")})
        self.assertEqual(bw.verschil(oud, rijen), {"erbij": [], "weg": []})

    def test_verschil(self):
        oud = [{"domein": "a.nl", "aanbieder": "Evolution"}, {"domein": "a.nl", "aanbieder": "NetEnt"}]
        nieuw = [{"domein": "a.nl", "aanbieder": "Evolution"}, {"domein": "a.nl", "aanbieder": "Playtech"}]
        self.assertEqual(bw.verschil(oud, nieuw), {"erbij": ["a.nl: Playtech"], "weg": ["a.nl: NetEnt"]})


# uitsnede uit de opgeslagen pagina van betnation.nl (21 dec): de aanbiederslijst staat in een <template slot=dropdown-menu>
UITSNEDE_LIJST = """<div class=games-filter-wrapper><template v-if="provider == '41'"> PRAGMATIC PLAY </template>
<span class=dropdown-trigger><template slot=dropdown-menu><button class=dropdown-menu__title type=button>Filter op spelleverancier</button>
""" + "".join(
    """<div :class="{'is-active' : provider == '%s'}" class="dropdown-item games-filter-providers-dropdown__item" role=menuitem><span class=dropdown-item__title>%s</span> <span class=dropdown-item__icon></span></div>
""" % (i, n) for i, n in enumerate(["HACKSAW", "PRAGMATIC PLAY", "PLAY&#039;N GO", "WAZDAN", "RED TIGER", "STAKELOGIC"])
) + "</template></span></div>"
TEGELS = '<div class="game__provider" data-bg-url="/media/x.png"></div><p>Nieuw: Wazdan Big Bass en Red Tiger Daily Drops</p>'
VULLING = "<p>%s</p>" % ("woord " * 200)


def pagina_met(html):
    return "<html><body>" + html + VULLING + "</body></html>"


def casino():
    return [{"casino": "A", "domein": "a.nl", "paginas": ["https://a.nl/"], "status": "gelezen", "gelezen_op": "2026-12-18"}]


def rij(naam, **extra):
    return {"casino": "A", "domein": "a.nl", "aanbieder": naam, "bewijs": "tekst", "fragment": naam, "bron_url": "https://a.nl/",
            "gelezen_op": "2026-12-18", **extra}


def lees_pagina(html):
    return lambda u: (200, pagina_met(html))


class Stabiel(unittest.TestCase):
    def test_lijst_in_template_is_stabiel(self):
        g, _ = bw.zoek_aanbieders(pagina_met(UITSNEDE_LIJST))
        for naam in ("Hacksaw Gaming", "Pragmatic Play", "Play'n GO", "Wazdan", "Red Tiger", "Stakelogic"):
            self.assertEqual(g[naam]["bron"], "stabiel", naam)

    def test_tegel_en_promo_zijn_passing(self):
        g, _, aanwezig, _ = bw.zoek_pagina(pagina_met(TEGELS))
        self.assertFalse(aanwezig)
        self.assertEqual({n: b["bron"] for n, b in g.items()}, {"Wazdan": "passing", "Red Tiger": "passing"})

    def test_gemiste_tegel_verwijdert_niets(self):
        oud = [rij("Wazdan"), rij("Hacksaw Gaming", bron="stabiel")]
        rijen, _ = bw.bouw(casino(), lees_pagina("<p>Alleen tekst over Evolution</p>"), "2026-12-21", oud)
        self.assertEqual({r["aanbieder"]: r.get("gemist") for r in rijen}, {"Evolution": None, "Hacksaw Gaming": 1, "Wazdan": 1})
        self.assertEqual(bw.verschil(oud, rijen)["weg"], [])

    def test_drie_missers_achter_elkaar_verwijderen(self):
        oud = [rij("Wazdan")]
        for dag in ("2026-12-21", "2026-12-28", "2027-01-04"):
            rijen, _ = bw.bouw(casino(), lees_pagina("<p>Evolution</p>"), dag, oud)
            oud = [r for r in rijen if r["aanbieder"] == "Wazdan"]
        self.assertEqual(oud, [])

    def test_treffer_zet_teller_terug(self):
        oud = [rij("Wazdan", gemist=2)]
        rijen, _ = bw.bouw(casino(), lees_pagina("<p>Wazdan Big Bass</p>"), "2026-12-21", oud)
        self.assertEqual(rijen[0]["aanbieder"], "Wazdan")
        self.assertNotIn("gemist", rijen[0])

    def test_afwezig_uit_stabiele_lijst_verwijdert(self):
        oud = [rij("Kalamba", bron="stabiel"), rij("Wazdan", bron="stabiel")]
        rijen, _ = bw.bouw(casino(), lees_pagina(UITSNEDE_LIJST), "2026-12-21", oud)
        namen = {r["aanbieder"] for r in rijen}
        self.assertNotIn("Kalamba", namen)
        self.assertIn("Wazdan", namen)
        self.assertEqual(bw.verschil(oud, rijen)["weg"], ["a.nl: Kalamba"])

    def test_passing_regel_gaat_niet_weg_om_stabiele_lijst(self):
        oud = [rij("Kalamba", bron="passing")]
        rijen, _ = bw.bouw(casino(), lees_pagina(UITSNEDE_LIJST), "2026-12-21", oud)
        self.assertEqual([r["gemist"] for r in rijen if r["aanbieder"] == "Kalamba"], [1])

    def test_toevoeging_uit_passing_wordt_gemarkeerd(self):
        rijen, _ = bw.bouw(casino(), lees_pagina(TEGELS), "2026-12-21", [])
        self.assertEqual({r["aanbieder"]: r["bron"] for r in rijen}, {"Wazdan": "passing", "Red Tiger": "passing"})

    def test_vroeger_stabiele_regel_blijft_stabiel_bij_passing_treffer(self):
        oud = [rij("Wazdan", bron="stabiel")]
        rijen, _ = bw.bouw(casino(), lees_pagina(TEGELS), "2026-12-21", oud)
        self.assertEqual({r["aanbieder"]: r["bron"] for r in rijen}["Wazdan"], "stabiel")


class Gegevens(unittest.TestCase):
    def setUp(self):
        self.rijen = json.loads((ROOT / "data" / "spelproviders.json").read_text(encoding="utf-8"))
        self.casinos = json.loads((ROOT / "data" / "casinos.json").read_text(encoding="utf-8"))

    def test_elke_regel_heeft_bron_en_datum(self):
        domeinen = {c["domein"] for c in self.casinos}
        for r in self.rijen:
            self.assertIn(r["domein"], domeinen)
            self.assertIn(r["aanbieder"], bw.AANBIEDERS)
            self.assertIn(r["bewijs"], ("logo", "tekst"))
            self.assertTrue(r["bron_url"].startswith("https://" + r["domein"]), r)
            self.assertRegex(r["gelezen_op"], r"^\d{4}-\d{2}-\d{2}$")

    def test_geen_dubbele_regels(self):
        sleutels = [(r["domein"], r["aanbieder"]) for r in self.rijen]
        self.assertEqual(len(sleutels), len(set(sleutels)))

    def test_regels_alleen_van_gelezen_casinos(self):
        gelezen = {c["domein"] for c in self.casinos if c["status"] == "gelezen"}
        self.assertEqual({r["domein"] for r in self.rijen}, gelezen)

    def test_uitgesloten_casinos_hebben_geen_regels(self):
        uit = {c["domein"] for c in self.casinos if c.get("uitgesloten")}
        self.assertTrue(uit)
        self.assertFalse({r["domein"] for r in self.rijen} & uit)

    def test_csv_hoort_bij_json(self):
        with open(ROOT / "data" / "spelproviders.csv", encoding="utf-8", newline="") as f:
            rijen = list(csv.DictReader(f))
        self.assertEqual(len(rijen), len(self.rijen))
        self.assertEqual(list(rijen[0]), bw.VELDEN)


if __name__ == "__main__":
    unittest.main()
