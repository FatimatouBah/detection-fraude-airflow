"""Entraînement du modèle de détection de fraude (suivi dans MLflow)."""
import argparse
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             precision_recall_curve, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from fraud.features import CATEGORICAL, build_features  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="data/fraudTest.csv")
    ap.add_argument("--out", default="model/model.joblib")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    df = pd.read_csv(a.csv)
    y = df["is_fraud"].astype(int)
    X = build_features(df)
    print(f"{len(df)} transactions, {y.mean():.3%} de fraudes")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=a.seed)
    X_fit, X_val, y_fit, y_val = train_test_split(
        X_tr, y_tr, test_size=0.2, stratify=y_tr, random_state=a.seed)

    pre = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)],
        remainder="passthrough")
    model = Pipeline([
        ("pre", pre),
        ("clf", HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.1, class_weight="balanced",
            random_state=a.seed)),
    ])
    model.fit(X_fit, y_fit)

    # Seuil choisi sur la validation : meilleur F1
    p_val = model.predict_proba(X_val)[:, 1]
    prec, rec, thr = precision_recall_curve(y_val, p_val)
    f1 = 2 * prec * rec / np.clip(prec + rec, 1e-9, None)
    threshold = float(thr[np.argmax(f1[:-1])])

    # Évaluation finale sur le jeu de test (jamais vu)
    p_te = model.predict_proba(X_te)[:, 1]
    pred = (p_te >= threshold).astype(int)
    metrics = {
        "threshold": threshold,
        "roc_auc": roc_auc_score(y_te, p_te),
        "pr_auc": average_precision_score(y_te, p_te),
        "precision": precision_score(y_te, pred, zero_division=0),
        "recall": recall_score(y_te, pred),
    }
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    print({k: round(v, 4) for k, v in metrics.items()})
    print(f"Matrice de confusion (test) : VP={tp} FP={fp} FN={fn} VN={tn}")

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    joblib.dump({"model": model, "threshold": threshold}, a.out)
    print("Modèle enregistré :", a.out)

    uri = os.getenv("MLFLOW_TRACKING_URI")
    if uri:
        try:
            import mlflow
            mlflow.set_tracking_uri(uri)
            mlflow.set_experiment("fraud-detection")
            with mlflow.start_run():
                mlflow.log_params({"model": "HistGradientBoosting",
                                   "class_weight": "balanced", "seed": a.seed,
                                   "rows": len(df)})
                mlflow.log_metrics(metrics)
                mlflow.log_artifact(a.out)
            print("Run enregistré dans MLflow :", uri)
        except Exception as e:  # MLflow ne doit jamais bloquer l'entraînement
            print("MLflow indisponible, run non enregistré :", e)


if __name__ == "__main__":
    main()
