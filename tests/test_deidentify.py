import unittest
from governance.deidentify import Deidentifier
from governance.sample import sample_system
from governance.purpose_access import PurposeAccess


class DeidentifyTests(unittest.TestCase):
    def setUp(self):
        self.system, _ = sample_system()
        self.rows = PurposeAccess().filter_records(self.system._users.values(), 'model_training')
        self.key = b'k' * 32
        self.deidentifier = Deidentifier(self.key)

    def test_training_fields_are_allowlisted(self):
        for row in self.deidentifier.prepare(self.rows):
            self.assertEqual(set(row), {'subject', 'age_band', 'postcode_band', 'likes_sports'})
            self.assertNotIn('example.invalid', str(row))
            self.assertNotIn('Private note', str(row))
            self.assertNotIn('user-', str(row))

    def test_pseudonym_is_keyed_and_stable(self):
        a = self.deidentifier.pseudonym('user-00')
        self.assertEqual(a, self.deidentifier.pseudonym('user-00'))
        self.assertNotEqual(a, Deidentifier(b'z' * 32).pseudonym('user-00'))
        self.assertNotEqual(a, self.deidentifier.pseudonym('user-01'))
        self.assertNotEqual(a, 'user-00')

    def test_generalisation(self):
        row = self.deidentifier.prepare(self.rows)[0]
        self.assertEqual(row['age_band'], '25-29')
        self.assertEqual(row['postcode_band'], '10xx')

    def test_small_group_blocks_training(self):
        with self.assertRaisesRegex(ValueError, 'Training blocked'):
            self.deidentifier.prepare(self.rows[:9])

    def test_duplicates_cannot_satisfy_k(self):
        with self.assertRaises(ValueError):
            self.deidentifier.prepare([self.rows[0]] * 20)

    def test_minimum_k_cannot_be_lowered(self):
        with self.assertRaises(ValueError):
            Deidentifier(self.key, k=1)

    def test_invalid_key_rejected(self):
        with self.assertRaises(ValueError):
            Deidentifier(b'short')
