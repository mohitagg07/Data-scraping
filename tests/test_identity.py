import unittest

from prospect_engine.identity import resolve_identity
from prospect_engine.normalization import (
    contact_fingerprint, email_looks_institutional,
    normalize_email, normalize_indian_mobile,
)


class NormalizationTests(unittest.TestCase):
    def test_email_and_indian_mobile_normalisation(self):
        self.assertEqual(normalize_email("  Mohit.Test@Example.org "), "mohit.test@example.org")
        self.assertEqual(normalize_indian_mobile("+91 98765-43210"), "9876543210")
        self.assertEqual(normalize_indian_mobile("012345"), "")

    def test_generic_institutional_mailboxes_are_flagged(self):
        self.assertTrue(email_looks_institutional("admissions@college.edu"))
        self.assertTrue(email_looks_institutional("placement.office@college.edu"))
        self.assertFalse(email_looks_institutional("mohit.agg07@gmail.com"))

    def test_suppression_fingerprint_is_stable_and_channel_specific(self):
        self.assertEqual(
            contact_fingerprint("email", "A@Example.org"),
            contact_fingerprint("email", "a@example.org"),
        )
        self.assertNotEqual(
            contact_fingerprint("email", "a@example.org"),
            contact_fingerprint("phone", "9876543210"),
        )


class IdentityResolutionTests(unittest.TestCase):
    def setUp(self):
        self.existing = [
            {
                "record_id": "one", "full_name": "A Student",
                "email": "a@example.org", "mobile_number": "9876543210",
                "degree": "BCA", "college_name": "City College",
                "university": "City University", "graduation_year": "2027",
                "source_id": "source_a", "source_record_id": "101",
            }
        ]

    def test_exact_email_match_is_duplicate(self):
        incoming = dict(self.existing[0], source_id="source_b", source_record_id="201")
        decision = resolve_identity(incoming, self.existing)
        self.assertEqual(decision.status, "duplicate")
        self.assertEqual(decision.matched_record_id, "one")

    def test_email_and_phone_pointing_to_different_people_is_conflict(self):
        second = dict(
            self.existing[0],
            record_id="two",
            full_name="B Student",
            email="b@example.org",
            mobile_number="9876543211",
        )
        incoming = dict(
            self.existing[0],
            record_id="incoming",
            full_name="C Student",
            email="a@example.org",
            mobile_number="9876543211",
            source_id="source_c",
            source_record_id="301",
        )
        decision = resolve_identity(incoming, self.existing + [second])
        self.assertEqual(decision.status, "conflict")
        self.assertIn("different_records", decision.reason)

    def test_same_academic_profile_without_shared_contacts_goes_to_review(self):
        incoming = dict(
            self.existing[0],
            record_id="incoming",
            email="new@example.org",
            mobile_number="9876543212",
            source_id="source_b",
            source_record_id="202",
        )
        decision = resolve_identity(incoming, self.existing)
        self.assertEqual(decision.status, "review")
        self.assertIn("academic_profile", decision.reason)

    def test_matching_email_with_different_phone_is_conflict(self):
        incoming = dict(
            self.existing[0],
            email="a@example.org",
            mobile_number="9876543212",
            source_id="source_b",
            source_record_id="404",
        )
        decision = resolve_identity(incoming, self.existing)
        self.assertEqual(decision.status, "conflict")
        self.assertEqual(decision.reason, "same_contact_identifier_but_conflicting_other_contact")

    def test_same_name_only_does_not_merge(self):
        incoming = {
            "record_id": "new", "full_name": "A Student",
            "email": "new@example.org", "mobile_number": "9876543212",
            "degree": "BBA", "college_name": "Other College",
            "university": "Other University", "graduation_year": "2028",
            "source_id": "source_b", "source_record_id": "303",
        }
        self.assertEqual(resolve_identity(incoming, self.existing).status, "new")


if __name__ == "__main__":
    unittest.main()
