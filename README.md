# Spelontwikkelaars die Nederlandse online casino's zelf noemen

Uitgegeven door [onlinecasinozondercruks.io](https://onlinecasinozondercruks.io/spelproviders-casinos/), waar dezelfde gegevens als overzicht per casino staan.

De slots en live-tafels in een online casino komen van studio's als Pragmatic Play, Hacksaw of Evolution. Veel casino's
laten die namen als logo zien, soms op een aparte pagina met providers. Hier staat per casino welke studio's het zelf noemt,
met de pagina en het fragment waar we het lazen.

Een naam op de pagina is geen volledige lobby. Een casino kan meer studio's hebben dan het noemt, of een studio laten
staan die er niet meer is. Lees de lijst dus als “dit zegt het casino op deze pagina”, niet als inventaris.

## Bestanden

| Bestand | Beschrijving |
|---|---|
| `data/spelproviders.json` | Eén regel per casino en studio. |
| `data/spelproviders.csv` | Dezelfde regels als CSV (UTF-8, komma). |
| `data/casinos.json` | De casino's en pagina's die we probeerden te lezen, met de uitkomst en bij een mislukte lezing de reden. |
| `data/wijzigingen.json` | Het verschil met de vorige lezing. |
| `scripts/bijwerken.py` | Leest de casinopagina's en schrijft de bestanden hierboven. |

Opbouw van een regel:

| Veld | Wat erin staat |
|---|---|
| `casino`, `domein` | De naam van het casino met het Nederlandse domein. |
| `aanbieder` | De studio, in één vaste schrijfwijze (bijvoorbeeld `Pragmatic Play`, `Play'n GO`). |
| `bewijs` | `logo` (naam in alt-tekst, titel of bestandsnaam van een plaatje) of `tekst` (naam in zichtbare tekst). |
| `fragment` | Wat er als bewijs staat: alt-tekst, bestandsnaam of een stuk lopende tekst van maximaal twaalf woorden. |
| `bron_url` | Het adres van de casinopagina met dat fragment. |
| `gelezen_op` | Datum van de lezing van die pagina. |

Staat een studio alleen in een toernooinaam of een lopende zin, dan is `bewijs` gelijk aan `tekst`. Wie alleen de
sterkste aanwijzingen wil, filtert op `logo`.

## Dekking

Hetzelfde setje casino's als bij de betaalmethoden. Bij Fair Play, Starcasino en TOTO Casino lazen we ook de aparte
providerpagina. `data/casinos.json` geeft per casino de status `gelezen`, `gelezen, geen aanbieder genoemd` of
`niet gelezen`. Een mislukte lezing heeft een van drie oorzaken: de pagina toont zonder JavaScript geen tekst, de site
weigert met HTTP 403, of `robots.txt` noemt een AI-agent bij naam of sluit de pagina uit.

## Programma

```
python -I scripts/bijwerken.py --dry-run     # alleen tonen wat er zou veranderen
python -I scripts/bijwerken.py --schrijf     # alles lezen en de bestanden schrijven
python -I scripts/bijwerken.py --csv         # alleen de CSV vernieuwen
```

Gezocht wordt in zichtbare tekst en plaatjes, nooit in scripts of JSON, naar de 68 studionamen die in `AANBIEDERS`
bovenin het script staan. Een studio die daar niet bij staat, vindt het programma niet; voeg de naam toe en draai het opnieuw.
Elke lezing levert een nieuw `data/wijzigingen.json` met de verschillen, zodat je kunt zien wat er verandert voordat je
het overneemt.

Python 3 zonder extra pakketten. Maximaal één verzoek per seconde, eigen User-Agent, `robots.txt` eerst. Met `ALL_PROXY` op
een `socks5h://`-adres gaat het verkeer via `curl`. Tests draai je met `python -m unittest discover -s tests`.

## Herkomst en rechten

- Elke regel verwijst naar de openbare pagina van het casino zelf. Van die pagina nemen we alleen een naam en een kort fragment over.
- Gegevens en tekst vallen onder [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), de code onder [MIT](LICENSE).
- Vermeld bij hergebruik “onlinecasinozondercruks.io”.

Mist er een studio of klopt een regel niet, open dan een issue. Aanbevelingen, aanbiedingen en affiliatelinks horen hier niet.
