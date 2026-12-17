"""Small group-probability recommendation model."""
from collections import defaultdict


class RecommendationModel:
    def __init__(self):
        self._probabilities = {}
        self._fitted = False

    def fit(self, rows):
        # Learn the sports preference rate for each group.
        groups = defaultdict(list)
        for row in rows:
            group = (row['age_band'], row['postcode_band'])
            groups[group].append(row['likes_sports'])
        self._probabilities = {
            group: sum(values) / len(values) for group, values in groups.items()
        }
        self._fitted = True

    def predict(self, age_band, postcode_band):
        if not self._fitted:
            raise RuntimeError('Model has not been trained')
        # Use general content for an unseen group.
        probability = self._probabilities.get((age_band, postcode_band), 0.0)
        return 'sports content' if probability >= 0.5 else 'general content'
