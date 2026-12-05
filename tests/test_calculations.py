"""Run from the project folder:  python -m unittest discover -s tests -v

Table/rule tests are pure. Ephemeris fixture tests need the real pyswisseph and are skipped otherwise.
"""
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import swisseph as swe  # noqa: E402

from divine import constants as C  # noqa: E402
from divine import vargas  # noqa: E402
from divine.analysis import dignity, functional_nature  # noqa: E402

REAL_SWE = not str(getattr(swe, "version", "")).startswith("STUB")
FIXTURE = {"local_datetime": "2000-01-01T12:00:00", "timezone": "Asia/Kolkata",
           "latitude": 28.6139, "longitude": 77.2090, "place": "New Delhi"}


class Tables(unittest.TestCase):
    def test_nadi_has_nine_each(self):
        self.assertEqual(Counter(C.NADI), {"Adi": 9, "Madhya": 9, "Antya": 9})
        self.assertEqual(C.NADI[10], "Madhya")  # Purva Phalguni

    def test_gana_has_nine_each(self):
        self.assertEqual(Counter(C.GANA), {"Deva": 9, "Manushya": 9, "Rakshasa": 9})

    def test_yoni_symmetric_and_enemies(self):
        m = C.YONI_MATRIX
        for i in range(14):
            self.assertEqual(m[i][i], 4)
            for j in range(14):
                self.assertEqual(m[i][j], m[j][i], (C.YONI_ORDER[i], C.YONI_ORDER[j]))
        for a, b in [("Horse", "Buffalo"), ("Elephant", "Lion"), ("Sheep", "Monkey"), ("Serpent", "Mongoose"),
                     ("Dog", "Deer"), ("Cat", "Rat"), ("Cow", "Tiger")]:
            self.assertEqual(m[C.YONI_INDEX[a]][C.YONI_INDEX[b]], 0)

    def test_each_yoni_has_two_nakshatras(self):
        # 27 nakshatras: 13 yonis have two; Mongoose has only Uttara Ashadha (Abhijit is the 28th).
        counts = Counter(C.YONI)
        self.assertEqual(counts.pop("Mongoose"), 1)
        self.assertTrue(all(v == 2 for v in counts.values()))

    def test_vashya_and_maitri_symmetric(self):
        for mat in (C.VASHYA_MATRIX, C.FRIENDSHIP):
            for i in range(len(mat)):
                for j in range(len(mat)):
                    self.assertEqual(mat[i][j], mat[j][i])

    def test_vashya_leo_and_scorpio(self):
        self.assertEqual(C.VASHYA_NAMES[C.VASHYA_CLASS[4]], "Vanachara")
        self.assertEqual(C.VASHYA_NAMES[C.VASHYA_CLASS[7]], "Keeta")
        self.assertEqual(C.VASHYA_NAMES[C.VASHYA_CLASS[10]], "Manava")

    def test_dasha_total_120(self):
        self.assertEqual(sum(C.DASHA_YEARS.values()), 120)


class Vargas(unittest.TestCase):
    def test_navamsa(self):
        self.assertEqual(vargas.d9(0.5), 0)       # Aries 0°30' -> Aries
        self.assertEqual(vargas.d9(30.5), 9)      # Taurus 0°30' -> Capricorn
        self.assertEqual(vargas.d9(60.5), 6)      # Gemini 0°30' -> Libra
        self.assertEqual(vargas.d9(359.9), 11)    # Pisces end -> Pisces (vargottama)

    def test_hora_drekkana(self):
        self.assertEqual(vargas.d2(5), 4)         # Aries first half -> Leo
        self.assertEqual(vargas.d2(35), 3)        # Taurus first half -> Cancer
        self.assertEqual(vargas.d3(25), 8)        # Aries 3rd decanate -> Sagittarius

    def test_dasamsa_trimsamsa(self):
        self.assertEqual(vargas.d10(31), 9)       # Taurus (even) starts from 9th = Capricorn
        self.assertEqual(vargas.d30(2), 0)        # odd sign 0-5 -> Aries (Mars)
        self.assertEqual(vargas.d30(31), 1)       # even sign 0-5 -> Taurus (Venus)

    def test_all_vargas_return_signs(self):
        for code in vargas.VARGAS:
            for lon in (0, 13.7, 89.99, 181.2, 359.99):
                self.assertIn(vargas.varga_sign(code, lon), range(12))


class Rules(unittest.TestCase):
    def test_dignity(self):
        self.assertEqual(dignity("Sun", 10), "Exalted")
        self.assertEqual(dignity("Sun", 190), "Debilitated")
        self.assertEqual(dignity("Sun", 125), "Moolatrikona")
        self.assertEqual(dignity("Sun", 145), "Own sign")
        self.assertEqual(dignity("Moon", 33), "Exalted")

    def test_yogakaraka(self):
        self.assertEqual(functional_nature("Saturn", 6)[0], "Yogakaraka")   # Libra lagna
        self.assertEqual(functional_nature("Mars", 3)[0], "Yogakaraka")     # Cancer lagna
        self.assertEqual(functional_nature("Venus", 9)[0], "Yogakaraka")    # Capricorn lagna


@unittest.skipUnless(REAL_SWE, "needs the real pyswisseph")
class Ephemeris(unittest.TestCase):
    def test_lahiri_chart_fixture(self):
        from divine.engine import calculate_chart
        ch = calculate_chart(FIXTURE)
        self.assertAlmostEqual(ch["moon"]["longitude"], 196.71168769, delta=0.02)
        self.assertEqual(ch["moon"]["nakshatra"], "Swati")
        self.assertEqual(ch["moon"]["pada"], 4)
        self.assertEqual(ch["dasha"]["birth_nakshatra_lord"], "Rahu")
        self.assertAlmostEqual(ch["dasha"]["balance_years_at_birth"], 4.43922162, delta=0.02)
        self.assertEqual(ch["ascendant"]["sign"], "Pisces (Meena)")
        self.assertEqual(len(ch["planets"]), 9)

    def test_self_match_is_28(self):
        from divine.engine import calculate_chart
        from divine.matching import ashtakoota
        ch = calculate_chart(FIXTURE)
        r = ashtakoota(ch, ch)
        self.assertEqual(r["total"], 28)
        self.assertEqual(r["kootas"][-1]["points"], 0)

    def test_daily_panchang(self):
        from divine.panchang import daily_panchang
        r = daily_panchang({"date": "2026-11-07", "timezone": "Asia/Kolkata", "latitude": 19.076, "longitude": 72.8777})
        self.assertEqual(r["sunrise"], "06:41 AM")
        self.assertEqual(r["panchang_at_sunrise"]["nakshatra"], "Chitra")

    def test_full_pipeline(self):
        from divine.service import forecast, full_chart
        f = full_chart(FIXTURE)
        self.assertTrue(f["sade_sati"])
        for k in ("daily", "weekly", "monthly", "yearly"):
            self.assertIn("overall", forecast(dict(FIXTURE, kind=k)))

    def test_bad_inputs(self):
        from divine.engine import calculate_chart
        with self.assertRaises(ValueError):
            calculate_chart(dict(FIXTURE, latitude=120))
        with self.assertRaises(ValueError):
            calculate_chart(dict(FIXTURE, timezone="Not/A_Zone"))
        with self.assertRaises(ValueError):
            calculate_chart(dict(FIXTURE, ayanamsa="xyz"))


if __name__ == "__main__":
    unittest.main()
