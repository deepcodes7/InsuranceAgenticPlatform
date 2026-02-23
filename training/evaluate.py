"""
Model evaluation utilities.

Provides classification reports, confusion matrices, ROC-AUC scoring,
and side-by-side model comparison.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from typing import Dict, Any


def evaluate_model(
    model_name: str,
    y_test: pd.Series,
    y_pred: np.ndarray,
    y_pred_proba: np.ndarray,
) -> Dict[str, Any]:
    """
    Print and return evaluation metrics for a single model.

    Returns:
        Dict with roc_auc, confusion_matrix, and per-class metrics.
    """
    print("\n" + "=" * 50)
    print(f"{model_name} EVALUATION")
    print("=" * 50)

    # Classification report
    print("\nCLASSIFICATION REPORT:")
    print(classification_report(y_test, y_pred, target_names=["Not Fraud", "Fraud"]))

    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    print("CONFUSION MATRIX:")
    print(cm)
    print(f"\nBreakdown:")
    print(f"  True Negatives  (correctly predicted NOT fraud): {cm[0][0]}")
    print(f"  False Positives (incorrectly predicted fraud):   {cm[0][1]}")
    print(f"  False Negatives (missed fraud cases):            {cm[1][0]}")
    print(f"  True Positives  (correctly caught fraud):        {cm[1][1]}")

    # ROC-AUC
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    print(f"\nROC-AUC Score: {roc_auc:.4f}")
    print("(1.0 = perfect, 0.5 = random guessing)")

    # Derived metrics
    tp = int(cm[1][1])
    fn = int(cm[1][0])
    fp = int(cm[0][1])
    tn = int(cm[0][0])
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    return {
        "roc_auc": float(roc_auc),
        "recall": float(recall),
        "precision": float(precision),
        "f1_score": float(f1),
        "true_positives": tp,
        "false_negatives": fn,
        "false_positives": fp,
        "true_negatives": tn,
    }


def compare_models(results: Dict[str, Dict[str, Any]]) -> str:
    """
    Print side-by-side comparison of multiple models.

    Args:
        results: {model_name: metrics_dict} from evaluate_model.

    Returns:
        Name of the best model by ROC-AUC.
    """
    print("\n" + "=" * 50)
    print("MODEL COMPARISON")
    print("=" * 50)

    header = f"\n{'Metric':<20}"
    for name in results:
        header += f" {name:<25}"
    print(header)
    print("-" * (20 + 25 * len(results)))

    for metric in ["roc_auc", "recall", "precision", "f1_score"]:
        row = f"{metric:<20}"
        for name, metrics in results.items():
            row += f" {metrics[metric]:<25.4f}"
        print(row)

    best_name = max(results, key=lambda k: results[k]["roc_auc"])
    best_auc = results[best_name]["roc_auc"]
    print(f"\nBest model: {best_name} (ROC-AUC = {best_auc:.4f})")
    return best_name
