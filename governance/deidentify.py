"""Pattern 3: de-identification before training."""
import hashlib
import hmac
from collections import defaultdict


class Deidentifier:
    MIN_GROUP_SIZE = 10

    def __init__(self, key, k=10):
        if not isinstance(key, bytes) or len(key) < 32:
            raise ValueError('Use a secret key of at least 32 bytes')
        if type(k) is not int or k < self.MIN_GROUP_SIZE:
            raise ValueError('Minimum k is 10')
        self._key = key
        self._k = k

    def pseudonym(self, user_id):
        # Replace the raw ID with a keyed hash.
        return hmac.new(self._key, user_id.encode(), hashlib.sha256).hexdigest()

    @staticmethod
    def age_band(age):
        if type(age) is not int or not 18 <= age <= 100:
            raise ValueError('Expected an adult age between 18 and 100')
        start = age // 5 * 5
        return f'{start}-{start + 4}'

    @staticmethod
    def postcode_band(postcode):
        if (not isinstance(postcode, str) or len(postcode) != 4
                or not postcode.isascii() or not postcode.isdigit()):
            raise ValueError('Expected four-digit Austrian postcode')
        return postcode[:2] + 'xx'

    def transform(self, record):
        if type(record['likes_sports']) is not bool:
            raise ValueError('Expected boolean training label')
        # Keep only approved training fields.
        return {
            'subject': self.pseudonym(record['user_id']),
            'age_band': self.age_band(record['age']),
            'postcode_band': self.postcode_band(record['postcode']),
            'likes_sports': record['likes_sports'],
        }

    def validate_groups(self, rows):
        groups = defaultdict(set)
        for row in rows:
            group = (row['age_band'], row['postcode_band'])
            groups[group].add(row['subject'])
        # Count distinct people, not duplicate rows.
        if not groups or any(len(members) < self._k for members in groups.values()):
            raise ValueError('Training blocked: a group has fewer than k distinct people')

    def prepare(self, records):
        rows = [self.transform(record) for record in records]
        self.validate_groups(rows)
        return rows
