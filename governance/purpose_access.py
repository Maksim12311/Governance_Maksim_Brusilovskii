"""Pattern 2: purpose-based access."""


class PurposeAccess:
    PURPOSES = frozenset({'model_training', 'personalisation'})

    def validate(self, purpose):
        # Reject unknown purposes.
        if purpose not in self.PURPOSES:
            raise ValueError('Unknown processing purpose')

    def allowed(self, record, purpose):
        self.validate(purpose)
        # An objection overrides consent.
        return (record.get('permissions', {}).get(purpose) is True
                and purpose not in record.get('objections', set()))

    def filter_records(self, records, purpose):
        self.validate(purpose)
        return [record for record in records if self.allowed(record, purpose)]
