# Spelontwikkelaars die Nederlandse online casino's zelf noemen

Uitgegeven door [onlinecasinozondercruks.io](https://onlinecasinozondercruks.io/spelproviders-casinos/), waar dezelfde gegevens als overzicht per casino staan.

De slots en live-tafels in een online casino komen van studio's als Pragmatic Play, Hacksaw of Evolution. Veel casino's
laten die namen als logo zien, soms op een aparte pagina met providers. Deze repository bewaart per casino welke
studio's het zelf noemt, met de pagina en het fragment waar we het lazen.

Een naam op de pagina is geen volledige lobby. Een casino kan meer studio's hebben dan het noemt, of een studio laten
staan die er niet meer is. Neem de lijst dus als “dit zegt het casino op deze pagina”, niet als inventaris.

## Wat erin zit

| Bestand | Inhoud |
|---|---|
| `data/spelproviders.json` | Eén regel per casino en studio. |
| `data/spelproviders.csv` | Dezelfde regels als CSV (UTF-8, komma). |
| `data/casinos.json` | Welke casino's en pagina's we lazen, met de uitkomst; ook waarom een casino ontbreekt. |
| `data/wijzigingen.json` | Het verschil met de vorige lezing. |
| `scripts/bijwerken.py` | Leest de pagina's en schrijft bovenstaande bestanden. |

Velden per regel:

| Veld | Betekenis |
|---|---|
| `casino`, `domein` | Naam van het casino en zijn Nederlandse domein. |
| `aanbieder` | De studio, in één vaste schrijfwijze (bijvoorbeeld `Pragmatic Play`, `Play'n GO`). |
| `bewijs` | `logo` (naam in alt-tekst, titel of bestandsnaam van een plaatje) of `tekst` (naam in zichtbare tekst). |
| `fragment` | De alt-tekst of bestandsnaam, of hoogstens twaalf woorden uit de tekst rond de naam. |
| `bron_url` | De pagina van het casino waar het fragment staat. |
| `gelezen_op` | De dag waarop we die pagina lazen. |

Een studio die alleen in een toernooinaam of een lopende zin voorkomt, staat met `bewijs: tekst`. Wil je alleen de sterkste
bewijzen, filter dan op `logo`.

## Welke casino's, en welke niet

We lezen dezelfde casino's als voor de betaalmethoden. Voor drie casino's lazen we naast de openingspagina ook hun aparte
providerspagina. Een casino krijgt in `data/casinos.json` de status `gelezen`, `gelezen, geen aanbieder genoemd` of
`niet gelezen`. Niet gelezen betekent: de pagina heeft zonder JavaScript geen tekst, de site antwoordt met HTTP 403, of
`robots.txt` noemt een AI-agent bij naam of verbiedt de pagina. Dan lezen we de site niet.

## Zo houden we het actueel

```
python -I scripts/bijwerken.py --dry-run     # toon wat er verandert, schrijf niets
python -I scripts/bijwerken.py --schrijf     # lees alle casino's en schrijf de bestanden
python -I scripts/bijwerken.py --csv         # CSV opnieuw maken uit de JSON
```

Het programma kijkt alleen in zichtbare tekst en plaatjes, nooit in scripts of JSON, en zoekt een lijst met bekende
studionamen. Een studio die niet in die lijst staat, wordt dus niet gevonden; voeg de naam toe aan `AANBIEDERS` in het
script. Elke lezing schrijft `data/wijzigingen.json` met wat erbij kwam of wegviel. We lezen eens per maand.

Alleen de standaardbibliotheek van Python 3. Hoogstens één verzoek per seconde, een eigen User-Agent, `robots.txt` gevolgd. Staat
`ALL_PROXY` op een `socks5h://`-adres, dan loopt het verkeer via `curl`. Tests: `python -m unittest discover -s tests`.

## Bron en licentie

- De regels komen van de openbare pagina's van de casino's zelf; de link staat bij elke regel. We nemen geen pagina's over,
  alleen een naam en een kort fragment.
- Gegevens en tekst: [Creative Commons Naamsvermelding 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
  Code: [MIT](LICENSE).
- Noem bij hergebruik “onlinecasinozondercruks.io”.

Een fout, of een studio die ontbreekt: meld het via een issue. Geen aanbevelingen, aanbiedingen of affiliatelinks in deze
repository.
