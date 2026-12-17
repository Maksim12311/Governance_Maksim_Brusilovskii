"""Pattern 10: tracked requests, identity checks and calendar deadlines."""
import calendar
import copy
from datetime import datetime, timezone
from uuid import uuid4
from .identity import IdentityVerifier


class RightsWorkflow:
    def __init__(self, system):
        self.system = system
        self._identity = IdentityVerifier()
        self.requests = {}
        self.events = []

    @staticmethod
    def one_month_later(timestamp):
        # Keep the deadline within the next calendar month.
        year = timestamp.year + (timestamp.month == 12)
        month = timestamp.month % 12 + 1
        day = min(timestamp.day, calendar.monthrange(year, month)[1])
        return timestamp.replace(year=year, month=month, day=day)

    def _event(self, request_id, step):
        self.events.append({'request_id': request_id, 'step': step,
                            'at': datetime.now(timezone.utc).isoformat()})

    def submit(self, user_id, token, action, purpose='model_training'):
        if action not in {'access', 'erasure', 'objection'}:
            raise ValueError('Unsupported rights request')
        now = datetime.now(timezone.utc)
        request_id = str(uuid4())
        request = {'request_id': request_id, 'action': action, 'status': 'received',
                   'received_at': now.isoformat(), 'due_at': self.one_month_later(now).isoformat()}
        self.requests[request_id] = request
        self._event(request_id, 'received')
        # Verify identity before accessing data.
        if not self._identity.verify(self.system._credentials.get(user_id), token):
            request['status'] = 'identity_failed'
            self._event(request_id, 'identity_failed')
            raise PermissionError('Identity verification failed')
        self._event(request_id, 'identity_verified')
        try:
            # Locate and process the requested data.
            locations = self.system.locate(user_id)
            self._event(request_id, 'data_located')
            if action == 'access':
                result = self.system._export_user(user_id)
            elif action == 'erasure':
                result = self.system._erase_user(user_id)
            else:
                result = self.system._object(user_id, purpose)
            self._event(request_id, action + '_applied')
            pending = result.get('pending_actions', [])
            request['status'] = 'follow_up_pending' if pending else 'completed'
            request['pending_actions'] = list(pending)
            request['responded_at'] = datetime.now(timezone.utc).isoformat()
            self._event(request_id, 'response_prepared')
            return {'request': copy.deepcopy(request), 'result': result, 'locations': locations}
        except Exception:
            request['status'] = 'failed'
            self._event(request_id, 'failed')
            raise

    def reconcile(self):
        # Complete requests after maintenance.
        if self.system.backup_purge_queue or self.system.retraining_required:
            return
        for rid, request in self.requests.items():
            if request['status'] == 'follow_up_pending':
                request['pending_actions'] = []
                request['status'] = 'completed'
                self._event(rid, 'follow_up_completed')
