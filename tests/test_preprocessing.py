"""
Tests for the training preprocessing pipeline.
"""

import pandas as pd
import numpy as np
import pytest

from training.preprocessing import (
    separate_features_target,
    encode_features,
    calculate_scale_pos_weight,
)


@pytest.fixture
def sample_df():
    """Minimal dataframe mimicking the fraud_oracle schema."""
    return pd.DataFrame(
        {
            "PolicyNumber": [1, 2, 3, 4, 5],
            "RepNumber": [10, 20, 30, 40, 50],
            "Age": [25, 35, 45, 55, 65],
            "Make": ["Honda", "Toyota", "Honda", "Ford", "Toyota"],
            "Fault": ["Third Party", "Policy Holder", "Third Party", "Policy Holder", "Third Party"],
            "FraudFound_P": [0, 0, 0, 0, 1],
        }
    )


def test_separate_features_target(sample_df):
    """Leaky columns should be dropped, target should be separated."""
    X, y = separate_features_target(sample_df)

    assert "FraudFound_P" not in X.columns
    assert "PolicyNumber" not in X.columns
    assert "RepNumber" not in X.columns
    assert len(y) == 5
    assert y.sum() == 1  # one fraud case


def test_encode_features(sample_df):
    """One-hot encoding should expand categorical columns."""
    X, _ = separate_features_target(sample_df)
    X_encoded = encode_features(X)

    # Original had 3 columns (Age, Make, Fault); after encoding should be more
    assert X_encoded.shape[1] > X.shape[1]
    # All values should be numeric
    assert X_encoded.dtypes.apply(lambda dt: np.issubdtype(dt, np.number)).all()


def test_calculate_scale_pos_weight():
    """Weight should be n_negative / n_positive."""
    y = pd.Series([0, 0, 0, 0, 1])
    weight = calculate_scale_pos_weight(y)
    assert weight == 4.0
