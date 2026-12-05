# Divine Planet: calculation rules and table conventions

Every result in the app comes from one of the rules below. Where schools disagree, this file names the convention the app uses.

## 1. Astronomy
- **Engine:** Swiss Ephemeris (`pyswisseph`). It uses `.se1` files in `ephe/` when present and otherwise the built-in Moshier ephemeris. The API reports which one it used.
- **Ayanamsa:** Lahiri/Chitrapaksha by default, with Raman or Krishnamurti as options. The sidereal mode is set under a lock so threaded requests cannot mix ayanamsas.
- **Nodes:** mean by default, true as an option. Ketu is always 180° from Rahu.
- **Time:** local wall time is converted through IANA `zoneinfo`, which includes historical offsets and DST, then to UTC and Julian Day. Nonexistent or ambiguous DST times are rejected.
- **Houses:** the Rashi chart uses whole-sign houses from the sidereal Ascendant. Placidus, Sripati and Equal cusps are reported as "bhava" when one of them is selected.
- **Sunrise:** upper limb of the Sun with standard refraction (1013.25 hPa, 15 °C).

## 2. Nakshatra, pada, vargas
- Nakshatra = ⌊λ / 13°20′⌋ and pada = ⌊(λ mod 13°20′) / 3°20′⌋ + 1.
- Divisional charts follow BPHS chapter 6:

| Chart | Rule |
|---|---|
| D2 | Odd signs: Leo then Cancer. Even signs: Cancer then Leo |
| D3 | Same sign, then 5th, then 9th |
| D4 | Same sign, then 4th, 7th, 10th |
| D7 | Odd signs start from the same sign; even signs from the 7th |
| D9 | Movable signs start from the same sign; fixed from the 9th; dual from the 5th |
| D10 | Odd signs start from the same sign; even signs from the 9th |
| D12 | Starts from the same sign |
| D16 | Starts from Aries (movable), Leo (fixed) or Sagittarius (dual) |
| D20 | Starts from Aries (movable), Sagittarius (fixed) or Leo (dual) |
| D24 | Odd signs start from Leo; even signs from Cancer |
| D27 | Starts from Aries, Cancer, Libra or Capricorn for fire, earth, air or water signs |
| D30 | Unequal parts. Odd signs: Mars 5°, Saturn 5°, Jupiter 8°, Mercury 7°, Venus 5°. Even signs: the reverse order |
| D40 | Odd signs start from Aries; even signs from Libra |
| D45 | Starts from Aries (movable), Leo (fixed) or Sagittarius (dual) |
| D60 | Counted from the sign itself |

## 3. Strength indicators
- **Exaltation, debilitation, moolatrikona and own sign:** BPHS values.
- **Friend's, neutral and enemy's sign:** natural (naisargika) relationships.
- **Combustion orbs:** Moon 12°, Mars 17°, Mercury 14° (12° when retrograde), Jupiter 11°, Venus 10° (8° when retrograde), Saturn 15°.
- **Functional nature by lordship from the Lagna:**
  - Yogakaraka: owns both a kendra and a trikona.
  - Benefic: Lagna lord, or a trikona lord.
  - Malefic: lord of the 3rd, 6th, 11th or 8th.
  - Neutral: a kendra lord without a trikona, or lord of the 2nd or 12th.

## 4. Readings (`divine/interpret.py`)
- **Planet in a house:**
  - Benefics gain strength in kendras and trikonas.
  - Malefics do well in upachaya houses (3, 6, 10, 11).
  - Every planet gives gains in the 11th.
  - Benefics weaken in dusthanas (6, 8, 12), and malefics trouble the 8th and 12th.
  - Dignity and combustion adjust the result.
- **House lords:**
  - A lord in a kendra or trikona supports its house.
  - A lord in a dusthana obstructs its house, unless the house it rules is itself a dusthana (the Viparita principle).
  - A lord in its own house protects that house.
- **Dasha results:** a period follows its lord's functional nature, placement and dignity (BPHS dasha-phala).
- **Gochar:** favourable houses counted from the natal Moon, with Vedha obstruction, per Phaladeepika ch. 26. Sun–Saturn and Moon–Mercury do not obstruct each other.
- **Daily forecast:**
  - Chandra Bala: the Moon is favourable in houses 1, 3, 6, 7, 10 and 11 from the natal Moon.
  - Tara Bala: the 3rd, 5th and 7th taras are adverse.
  - Chandrashtama (the Moon in the 8th from the natal Moon) is flagged.
- **Labels:** results are graded on five levels from "strongly supportive" to "strongly challenging". The app never shows invented percentages.

## 5. Ashtakoota (`divine/matching.py`)
Directional tables read the groom as the column and the bride as the row.

| Koota | Max | Convention |
|---|---:|---|
| Varna | 1 | Water = Brahmin, fire = Kshatriya, earth = Vaishya, air = Shudra. Groom ≥ bride scores 1 |
| Vashya | 2 | Five classes: Chatushpada, Manava, Jalachara, Vanachara (Leo), Keeta (Scorpio). Sagittarius and Capricorn split at 15°. Standard symmetric table |
| Tara | 3 | Counted both ways. Both counts good = 3, one good = 1.5 |
| Yoni | 4 | Symmetric 14×14 table. Sworn enemies score 0 |
| Graha Maitri | 5 | Natural relationships of the two Moon-sign lords |
| Gana | 6 | Deva/Manushya/Rakshasa, directional |
| Bhakoot | 7 | 2/12, 5/9 and 6/8 sign relationships score 0 |
| Nadi | 8 | Same Nadi scores 0. Nine nakshatras in each Nadi |

**Corrected from the earlier version:**
- Purva Phalguni is Madhya Nadi.
- Vashya now uses five classes.
- The Yoni table is symmetric.

Parihara (exception) conditions are listed but not added to the score.

## 6. Panchang
- Tithi = ⌊(Moon − Sun) / 12°⌋.
- Yoga = ⌊(Moon + Sun) / 13°20′⌋.
- Karana = half of a tithi.
- Vara runs from sunrise to sunrise.
- Rahu Kalam, Yamaganda and Gulika are eighth-parts of daylight, chosen by weekday.
- Abhijit is the 8th of 15 day muhurtas. Brahma Muhurta is the 14th of 15 night muhurtas.

## 7. Dasha
Vimshottari, 120 years, using a 365.25-day year. The balance at birth is (1 − elapsed fraction of the Moon's nakshatra) × the lord's years. Antardashas and Pratyantardashas are proportional subdivisions.

## 8. Verification fixture
New Delhi, 2000-01-01 12:00 Asia/Kolkata, Lahiri:
- Moon 196.7117°, Swati pada 4.
- Rahu dasha, balance 4.4392 years.
- Ascendant Pisces 13°11′.
- Self-match 28/36.

## References
- *Brihat Parashara Hora Shastra*
- *Phaladeepika*
- *Saravali*
- *Muhurta Chintamani*
- B. V. Raman, *Muhurtha*
- Swiss Ephemeris documentation

Editions and regional schools differ. The conventions above are the ones this app uses.
