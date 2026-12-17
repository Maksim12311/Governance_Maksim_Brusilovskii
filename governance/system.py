"""Integrated, local educational recommender; no external dependencies."""
import copy
import secrets
from .purpose_access import PurposeAccess
from .deidentify import Deidentifier
from .identity import IdentityVerifier
from .model import RecommendationModel
from .rights import RightsWorkflow


class RecommendationSystem:
    def __init__(self, key=None):
        self._key = key if key is not None else secrets.token_bytes(32)
        self._access = PurposeAccess()
        self._deidentifier = Deidentifier(self._key)
        self._identity = IdentityVerifier()
        self._users = {}
        self._credentials = {}
        self._training = []
        self._backups = []
        self._model = None
        self._trained_subjects = set()
        self.backup_purge_queue = set()
        self.retraining_required = False
        self.rights = RightsWorkflow(self)
        self.access_events = []

    def register(self, record):
        uid = record['user_id']
        if uid in self._users or uid in self.backup_purge_queue:
            raise ValueError('User already exists or erasure is pending')
        token, digest = self._identity.issue()
        user = copy.deepcopy(record)
        user['objections'] = set()
        self._users[uid] = user
        self._credentials[uid] = digest
        return token

    def create_backup(self):
        # Create an in-memory backup.
        self._backups.append(copy.deepcopy(self._users))

    def train(self):
        # Clear stale model and training data.
        self._model = None
        self._training = []
        self._trained_subjects = set()
        eligible = self._access.filter_records(self._users.values(), 'model_training')
        for _ in range(len(self._users) - len(eligible)):
            self.access_events.append({'purpose': 'model_training', 'outcome': 'denied'})
        # De-identify data before fitting the model.
        rows = self._deidentifier.prepare(eligible)
        model = RecommendationModel()
        model.fit(rows)
        self._model = model
        self._training = rows
        self._trained_subjects = {row['subject'] for row in rows}
        self.retraining_required = False
        self.rights.reconcile()
        return len(rows)

    def recommend(self, user_id):
        user = self._users[user_id]
        if not self._access.allowed(user, 'personalisation'):
            self.access_events.append({'purpose': 'personalisation', 'outcome': 'denied'})
            raise PermissionError('Personalisation is not authorised')
        if self._model is None or self.retraining_required:
            raise RuntimeError('No valid model; retrain first')
        return self._model.predict(
            self._deidentifier.age_band(user['age']),
            self._deidentifier.postcode_band(user['postcode']),
        )

    def locate(self, user_id):
        subject = self._deidentifier.pseudonym(user_id)
        return {'live': user_id in self._users,
                'training': any(row['subject'] == subject for row in self._training),
                'backup_count': sum(user_id in backup for backup in self._backups),
                'trained_model': subject in self._trained_subjects}

    def _export_user(self, user_id):
        user = copy.deepcopy(self._users[user_id])
        user['objections'] = sorted(user['objections'])
        subject = self._deidentifier.pseudonym(user_id)
        backup_records = []
        for backup in self._backups:
            if user_id in backup:
                row = copy.deepcopy(backup[user_id])
                row['objections'] = sorted(row['objections'])
                backup_records.append(row)
        return {'profile': user, 'training_records': [copy.deepcopy(r) for r in self._training if r['subject'] == subject],
                'backup_records': backup_records, 'used_in_model': subject in self._trained_subjects}

    def _remove_training(self, user_id):
        subject = self._deidentifier.pseudonym(user_id)
        self._training = [r for r in self._training if r['subject'] != subject]
        if subject in self._trained_subjects:
            # Disable the affected model until retraining.
            self._model = None
            self._trained_subjects.clear()
            self.retraining_required = True

    def _erase_user(self, user_id):
        self._users.pop(user_id)
        self._credentials.pop(user_id, None)
        self._remove_training(user_id)
        if any(user_id in backup for backup in self._backups):
            self.backup_purge_queue.add(user_id)
        pending = []
        if user_id in self.backup_purge_queue:
            pending.append('backup_purge')
        if self.retraining_required:
            pending.append('model_retraining')
        return {'erased_from_live': True, 'pending_actions': pending}

    def _object(self, user_id, purpose):
        self._access.validate(purpose)
        self._users[user_id]['objections'].add(purpose)
        if purpose == 'model_training':
            self._remove_training(user_id)
        return {'blocked_purpose': purpose, 'pending_actions': ['model_retraining'] if self.retraining_required else []}

    def run_maintenance(self):
        # Purge all scheduled backup copies.
        for backup in self._backups:
            for uid in self.backup_purge_queue:
                backup.pop(uid, None)
        self.backup_purge_queue.clear()
        if self.retraining_required:
            # Keep the model disabled if retraining fails.
            self.train()
        self.rights.reconcile()
