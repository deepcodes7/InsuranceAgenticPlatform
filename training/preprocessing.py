"""
Shared preprocessing functions for the training pipeline.

Handles data loading, feature engineering, encoding, and train/test splitting.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from typing import Tuple, List, Dict, Any


def load_data(csv_path: str) -> pd.DataFrame:
    """Load the fraud oracle dataset from CSV."""
    print("=" * 50)
    print("LOADING DATA")
    print("=" * 50)
    df = pd.read_csv(csv_path)
    print(f"Dataset shape: {df.shape}")
    print(f"\nClass distribution:")
    print(df["FraudFound_P"].value_counts())
    print(f"\nPercentages:")
    print(df["FraudFound_P"].value_counts(normalize=True) * 100)
    return df


def separate_features_target(
    df: pd.DataFrame,
    target_col: str = "FraudFound_P",
    leaky_columns: List[str] = None,
) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Separate features (X) and target (y), dropping leaky/ID columns.

    Args:
        df: Full dataset.
        target_col: Name of the target column.
        leaky_columns: Columns to drop (IDs, target). Defaults to standard set.

    Returns:
        (X, y) tuple.
    """
    if leaky_columns is None:
        leaky_columns = [target_col, "PolicyNumber", "RepNumber"]

    print("\n" + "=" * 50)
    print("REMOVING LEAKY FEATURES")
    print("=" * 50)
    print(f"Dropping columns: {leaky_columns}")

    X = df.drop(leaky_columns, axis=1)
    y = df[target_col]

    print(f"Features shape: {X.shape}")
    print(f"Target shape: {y.shape}")
    return X, y


def encode_features(X: pd.DataFrame) -> pd.DataFrame:
    """One-hot encode categorical columns (drop_first to avoid multicollinearity)."""
    print("\n" + "=" * 50)
    print("ENCODING CATEGORICAL VARIABLES")
    print("=" * 50)

    categorical_cols = X.select_dtypes(include=["object"]).columns.tolist()
    print(f"Categorical columns found: {len(categorical_cols)}")
    print(f"Columns before encoding: {X.shape[1]}")

    X_encoded = pd.get_dummies(X, drop_first=True)
    print(f"Columns after encoding: {X_encoded.shape[1]}")
    return X_encoded


def split_data(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Stratified train/test split."""
    print("\n" + "=" * 50)
    print("TRAIN/TEST SPLIT")
    print("=" * 50)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=random_state
    )

    print(f"Training set size: {X_train.shape[0]} rows")
    print(f"Testing set size: {X_test.shape[0]} rows")
    print(f"\nTraining set fraud distribution:")
    print(y_train.value_counts())
    print(f"\nTesting set fraud distribution:")
    print(y_test.value_counts())

    return X_train, X_test, y_train, y_test


def calculate_scale_pos_weight(y_train: pd.Series) -> float:
    """Calculate class imbalance ratio for XGBoost scale_pos_weight."""
    print("\n" + "=" * 50)
    print("CALCULATING CLASS WEIGHTS")
    print("=" * 50)

    n_not_fraud = len(y_train[y_train == 0])
    n_fraud = len(y_train[y_train == 1])
    scale_pos_weight = n_not_fraud / n_fraud

    print(f"Non-fraud cases: {n_not_fraud}")
    print(f"Fraud cases: {n_fraud}")
    print(f"Scale_pos_weight: {scale_pos_weight:.2f}")
    return scale_pos_weight


def run_preprocessing(
    csv_path: str,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Full preprocessing pipeline: load -> separate -> encode -> split -> weights.

    Returns a dict with all artifacts needed for training:
        df, X_train, X_test, y_train, y_test, scale_pos_weight, feature_columns
    """
    df = load_data(csv_path)
    X, y = separate_features_target(df)
    X_encoded = encode_features(X)
    X_train, X_test, y_train, y_test = split_data(
        X_encoded, y, test_size=test_size, random_state=random_state
    )
    scale_pos_weight = calculate_scale_pos_weight(y_train)

    print("\n" + "=" * 50)
    print("PREPROCESSING COMPLETE!")
    print("=" * 50)

    return {
        "df": df,
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "scale_pos_weight": scale_pos_weight,
        "feature_columns": X_train.columns.tolist(),
    }
