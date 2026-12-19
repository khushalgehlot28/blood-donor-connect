import sys, unittest
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from blood import (GROUPS, can_donate, compatible_donor_groups, eligibility,
                   validate_donor, match_donors, transition_request)

TODAY = date(2026, 12, 19)
def donor(**kw):
    base = {"name": "Demo", "blood_group": "A+", "city": "Jaipur", "age": 30,
            "weight_kg": 65, "last_donation": None, "available": True}
    return {**base, **kw}

class Compatibility(unittest.TestCase):
    def test_universal_donor_and_recipient(self):
        for g in GROUPS:
            self.assertTrue(can_donate("O-", g), g)       # O- gives to all
            self.assertTrue(can_donate(g, "AB+"), g)      # AB+ receives from all
    def test_full_matrix_spot_checks(self):
        self.assertEqual(set(compatible_donor_groups("O-")), {"O-"})
        self.assertEqual(set(compatible_donor_groups("A+")), {"O-", "O+", "A-", "A+"})
        self.assertEqual(set(compatible_donor_groups("AB-")), {"O-", "A-", "B-", "AB-"})
        self.assertEqual(set(compatible_donor_groups("AB+")), set(GROUPS))
        self.assertFalse(can_donate("A+", "B+"))
        self.assertFalse(can_donate("AB+", "O-"))
        self.assertFalse(can_donate("O+", "O-"))  # Rh+ cannot give to Rh-
    def test_invalid_group(self):
        with self.assertRaises(ValueError): can_donate("X+", "A+")

class Eligibility(unittest.TestCase):
    def test_rules(self):
        self.assertTrue(eligibility(donor(), TODAY)[0])
        self.assertFalse(eligibility(donor(age=17), TODAY)[0])
        self.assertFalse(eligibility(donor(age=66), TODAY)[0])
        self.assertFalse(eligibility(donor(weight_kg=49), TODAY)[0])
        recent = (TODAY - timedelta(days=30)).isoformat()
        self.assertFalse(eligibility(donor(last_donation=recent), TODAY)[0])
        ok_gap = (TODAY - timedelta(days=90)).isoformat()
        self.assertTrue(eligibility(donor(last_donation=ok_gap), TODAY)[0])
        self.assertFalse(eligibility(donor(available=False), TODAY)[0])

class Validation(unittest.TestCase):
    def test_validate(self):
        self.assertEqual(validate_donor(donor()), [])
        self.assertTrue(validate_donor(donor(blood_group="Z", age=10, city="")))
        self.assertTrue(validate_donor(donor(last_donation="2999-01-01")))

class Matching(unittest.TestCase):
    def test_ranking_exact_then_city_then_gap(self):
        donors = [
            donor(name="UniversalFar", blood_group="O-", city="Delhi"),
            donor(name="ExactFar", blood_group="A+", city="Delhi",
                  last_donation=(TODAY - timedelta(days=200)).isoformat()),
            donor(name="ExactNearRecent", blood_group="A+", city="Jaipur",
                  last_donation=(TODAY - timedelta(days=100)).isoformat()),
            donor(name="ExactNearNever", blood_group="A+", city="Jaipur"),
            donor(name="Incompatible", blood_group="B+", city="Jaipur"),
            donor(name="TooRecent", blood_group="A+", city="Jaipur",
                  last_donation=(TODAY - timedelta(days=10)).isoformat()),
        ]
        names = [d["name"] for d in match_donors(donors, "A+", "Jaipur", today=TODAY)]
        self.assertEqual(names, ["ExactNearNever", "ExactNearRecent", "ExactFar", "UniversalFar"])
    def test_request_lifecycle(self):
        r = {"status": "open"}
        self.assertEqual(transition_request(r, "fulfilled")["status"], "fulfilled")
        with self.assertRaises(ValueError): transition_request({"status": "fulfilled"}, "open")
        with self.assertRaises(ValueError): transition_request(r, "open")

if __name__ == "__main__":
    unittest.main()
