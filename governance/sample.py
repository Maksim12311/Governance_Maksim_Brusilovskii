"""Synthetic records only; no real customer data."""
from .system import RecommendationSystem


def sample_system():
    system = RecommendationSystem()
    tokens = {}
    # Generate two synthetic age groups.
    for i in range(24):
        uid = f'user-{i:02}'
        tokens[uid] = system.register({
            'user_id': uid, 'name': f'Synthetic User {i}', 'email': f'user{i}@example.invalid',
            'age': 26 if i < 12 else 36, 'postcode': '1020',
            'notes': f'Private note for synthetic user {i}', 'likes_sports': i < 12,
            'permissions': {'model_training': i not in (11, 23), 'personalisation': True}})
    return system, tokens
