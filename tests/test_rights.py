import json
import unittest
from datetime import datetime, timezone
from governance.sample import sample_system
from governance.deidentify import Deidentifier
from governance.rights import RightsWorkflow


class RightsTests(unittest.TestCase):
    def setUp(self):
        self.system, self.tokens = sample_system()
        self.system.create_backup()
        self.system.train()

    def test_identity_verification_blocks_cross_user_requests(self):
        for action in ['access', 'erasure', 'objection']:
            with self.assertRaises(PermissionError):
                self.system.rights.submit('user-01', self.tokens['user-00'], action)
        self.assertTrue(self.system.locate('user-01')['live'])
        self.assertEqual(self.system.recommend('user-01'), 'sports content')
        self.assertTrue(all(r['status'] == 'identity_failed' for r in self.system.rights.requests.values()))

    def test_access_returns_only_own_data_and_is_machine_readable(self):
        response = self.system.rights.submit('user-00', self.tokens['user-00'], 'access')
        result = response['result']
        self.assertEqual(response['request']['status'], 'completed')
        self.assertEqual(result['profile']['user_id'], 'user-00')
        self.assertEqual(result['training_records'][0]['subject'], Deidentifier(self.system._key).pseudonym('user-00'))
        self.assertEqual(result['backup_records'][0]['user_id'], 'user-00')
        self.assertNotIn('user-01', json.dumps(result))
        self.assertNotIn(self.tokens['user-00'], json.dumps(result))

    def test_erasure_removes_live_and_derived_data_and_retires_model(self):
        r = self.system.rights.submit('user-00', self.tokens['user-00'], 'erasure')
        self.assertEqual(r['request']['status'], 'follow_up_pending')
        self.assertFalse(self.system.locate('user-00')['live'])
        self.assertFalse(self.system.locate('user-00')['training'])
        self.assertNotIn('user-00', self.system._credentials)
        self.assertTrue(self.system.retraining_required)
        with self.assertRaises(RuntimeError):
            self.system.recommend('user-01')
        self.assertEqual(set(r['result']['pending_actions']), {'backup_purge', 'model_retraining'})

    def test_maintenance_purges_backups_and_retrains(self):
        r = self.system.rights.submit('user-00', self.tokens['user-00'], 'erasure')
        self.system.run_maintenance()
        self.assertEqual(self.system.locate('user-00'), {'live': False, 'training': False,
                         'backup_count': 0, 'trained_model': False})
        self.assertFalse(self.system.retraining_required)
        self.assertEqual(len(self.system._training), 21)
        self.assertEqual(self.system.rights.requests[r['request']['request_id']]['status'], 'completed')
        self.assertEqual(self.system.recommend('user-01'), 'sports content')

    def test_objection_blocks_future_training_but_preserves_profile(self):
        self.system.rights.submit('user-00', self.tokens['user-00'], 'objection')
        self.system.run_maintenance()
        self.assertTrue(self.system.locate('user-00')['live'])
        self.assertFalse(self.system.locate('user-00')['training'])
        self.assertFalse(self.system.locate('user-00')['trained_model'])
        self.assertEqual(self.system.train(), 21)

    def test_retraining_failure_leaves_model_disabled_and_request_pending(self):
        self.system.rights.submit('user-00', self.tokens['user-00'], 'erasure')
        r = self.system.rights.submit('user-01', self.tokens['user-01'], 'erasure')
        with self.assertRaisesRegex(ValueError, 'Training blocked'):
            self.system.run_maintenance()
        self.assertTrue(self.system.retraining_required)
        self.assertEqual(self.system.rights.requests[r['request']['request_id']]['status'], 'follow_up_pending')
        with self.assertRaises(RuntimeError):
            self.system.recommend('user-02')

    def test_workflow_logs_steps_without_raw_identifiers(self):
        r = self.system.rights.submit('user-00', self.tokens['user-00'], 'erasure')
        self.system.run_maintenance()
        events = [e for e in self.system.rights.events if e['request_id'] == r['request']['request_id']]
        self.assertEqual([e['step'] for e in events], ['received', 'identity_verified', 'data_located',
                         'erasure_applied', 'response_prepared', 'follow_up_completed'])
        self.assertNotIn('user-00', json.dumps(events))
        self.assertNotIn(self.tokens['user-00'], json.dumps(events))

    def test_calendar_month_deadline(self):
        t = datetime(2026, 1, 31, 12, tzinfo=timezone.utc)
        self.assertEqual(RightsWorkflow.one_month_later(t), datetime(2026, 2, 28, 12, tzinfo=timezone.utc))
        r = self.system.rights.submit('user-00', self.tokens['user-00'], 'access')['request']
        self.assertEqual(datetime.fromisoformat(r['due_at']), RightsWorkflow.one_month_later(datetime.fromisoformat(r['received_at'])))
