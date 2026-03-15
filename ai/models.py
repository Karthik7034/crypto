"""
Shared model classes used by both train.py and predict.py.
Must be importable from both scripts to ensure joblib pickle/unpickle works.
"""
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier


class WeightedGBClassifier(GradientBoostingClassifier):
    """GradientBoosting with automatic class-weight via sample_weight."""
    _needs_sample_weight = True

    def fit(self, X, y, sample_weight=None, **kwargs):
        if sample_weight is None:
            pos_rate = y.mean()
            sample_weight = np.where(y == 1, (1 - pos_rate) / max(pos_rate, 0.01), 1.0)
        return super().fit(X, y, sample_weight=sample_weight, **kwargs)
