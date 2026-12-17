import unittest
from governance.purpose_access import PurposeAccess
from governance.sample import sample_system
from governance.deidentify import Deidentifier


class PurposeAccessTests(unittest.TestCase):
    def setUp(self):
        self.access = PurposeAccess()

    def test_allowed_only_for_requested_purpose(self):
        user = {'permissions': {'model_training': True, 'personalisation': False}}
        self.assertTrue(self.access.allowed(user, 'model_training'))
        self.assertFalse(self.access.allowed(user, 'personalisation'))

    def test_missing_and_non_boolean_consent_denied(self):
        self.assertEqual(self.access.filter_records([{}, {'permissions': {'model_training': 'yes'}},
                                        {'permissions': {'model_training': False}}], 'model_training'), [])

    def test_unknown_purpose_fails_closed(self):
        with self.assertRaises(ValueError):
            self.access.filter_records([], 'advertising')

    def test_objection_overrides_consent(self):
        self.assertFalse(self.access.allowed({'permissions': {'model_training': True},
                                  'objections': {'model_training'}}, 'model_training'))

    def test_training_excludes_nonconsenting_users(self):
        system, _ = sample_system()
        self.assertEqual(system.train(), 22)
        subjects = {r['subject'] for r in system._training}
        self.assertNotIn(Deidentifier(system._key).pseudonym('user-11'), subjects)
        self.assertNotIn(Deidentifier(system._key).pseudonym('user-23'), subjects)
        self.assertEqual(len(system.access_events), 2)

    def test_personalisation_denied_after_objection(self):
        system, tokens = sample_system()
        system.train()
        system.rights.submit('user-00', tokens['user-00'], 'objection', 'personalisation')
        with self.assertRaises(PermissionError):
            system.recommend('user-00')
        self.assertEqual(system.recommend('user-01'), 'sports content')
