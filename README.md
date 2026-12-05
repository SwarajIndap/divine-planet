# Divine Planet: Vedic astrology suite

A local website and JSON API for Kundli, predictions, forecasts, Panchang, matching and consultations.
It uses the Swiss Ephemeris and adds no dependencies beyond `pyswisseph`.

## Run

- **Windows:** double-click `start_windows.bat`, then open http://127.0.0.1:5000
- **macOS / Linux:** `./start_mac_linux.sh`

Python 3.10+ is required.

## Features

| Area | What it does |
|---|---|
| Kundli | Sidereal positions (Lahiri, Raman or KP ayanamsa), mean or true node, whole-sign houses plus Placidus/Sripati/Equal bhava cusps, dignity, combustion, retrogression |
| Charts | North and South Indian drawings, plus 16 divisional charts: D1 D2 D3 D4 D7 D9 D10 D12 D16 D20 D24 D27 D30 D40 D45 D60 |
| Predictions | Readings for Lagna, Moon, Lagna lord, the 9 planets in houses and the 12 house lords, plus 8 life areas. Each line shows the rule it comes from |
| Yogas / doshas | Gajakesari, Budha-Aditya, Chandra-Mangala, Pancha Mahapurusha, Sunapha/Anapha/Durudhara, Kemadruma (with cancellation), Raja, Viparita Raja, Neecha Bhanga, Mangal Dosha (Lagna/Moon/Venus), Kaal Sarp |
| Dasha | Vimshottari Mahadasha → Antardasha → Pratyantardasha, with dasha-phala readings |
| Transits | Gochar from the natal Moon with Vedha, Sade Sati periods across the lifespan, Saturn Dhaiya |
| Forecasts | Daily (Chandra Bala + Tara Bala + Chandrashtama); weekly, monthly and yearly (dasha + transits + better/caution days + ingress and retrograde dates) |
| Panchang | Sunrise-based limbs with end times, Rahu Kalam, Yamaganda, Gulika, Abhijit, Brahma Muhurta |
| Matching | 36-point Ashtakoota with corrected tables, parihara notes and Manglik comparison |
| Profiles | Saved in `data/profiles.db` on this computer; delete is permanent |
| Report | Printable report that you can save as a PDF from the browser |
| Places | Built-in list of about 150 cities with time zones. You can also type coordinates by hand |
| Ask | Optional AI answers that are limited to the calculated chart (set `ANTHROPIC_API_KEY`) |
| Consult | Razorpay payments with server-side signature check, Jitsi video rooms, WhatsApp and phone links |

## Configuration (environment variables)

| Variable | Purpose |
|---|---|
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Turns on **Pay now**. Get them from the Razorpay dashboard; use `rzp_test_` keys first |
| `ASTROLOGER_NAME`, `ASTROLOGER_PHONE`, `ASTROLOGER_EMAIL` | Contact card details (defaults: Santosh Indap, 919702618727, no email) |
| `ANTHROPIC_API_KEY`, `DIVINE_AI_MODEL` | Turns on the Ask tab |
| `SE_EPHE_PATH` | Folder holding Swiss Ephemeris `.se1` files (default `ephe/`) |

Package prices are in `divine/consult.py` (`PACKAGES`). The browser never sends an amount.
A payment counts as paid only after Razorpay's HMAC signature has been verified on the server.

## Tests

```
python -m unittest discover -s tests -v
```

## Layout

```
app.py            routes
devserver.py      standard-library web server (replaces the old flask.py)
divine/           engine, vargas, dasha, panchang, analysis, interpret, transits,
                  matching, svgcharts, places, store, report, ai, consult
templates/index.html
FORMULAS.md       every rule and table convention used
```

## Before a public launch

- **Swiss Ephemeris licence:** you must either follow the GPL or buy the professional licence.
- **Hosting:** this server is built for local use. A public site needs a production server, HTTPS, accounts, backups and a privacy policy, because birth data is personal.
- **Notifications** and **subscriptions** are not built yet.

Astrology readings are traditional interpretations, not scientifically established predictions.
