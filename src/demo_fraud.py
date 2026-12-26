"""Démonstration : rejoue une vraie fraude du jeu de données dans le pipeline.

Les fraudes sont rares dans le flux temps réel (environ 1 transaction sur 250).
Pour montrer l'alerte sans attendre, ce script prend une transaction frauduleuse
réelle de fraudTest.csv et la fait passer par le même circuit que les autres :
notation par le modèle, stockage dans PostgreSQL, puis alerte e-mail envoyée
par le DAG fraud_realtime à sa prochaine exécution (moins d'une minute).
"""
import os

import pandas as pd

from fraud.features import build_features
from fraud.scoring import load_model, score_and_store

CSV = os.getenv("DEMO_CSV", "/opt/airflow/data/fraudTest.csv")

model, threshold = load_model()
df = pd.read_csv(CSV)
fraudes = df[df["is_fraud"] == 1].copy()
fraudes["proba"] = model.predict_proba(build_features(fraudes))[:, 1]
detectees = fraudes[fraudes["proba"] >= threshold]
print(f"{len(fraudes)} fraudes réelles dans le fichier, "
      f"{len(detectees)} dépassent le seuil de {threshold:.0%}.")

for _, ligne in detectees.sample(frac=1).iterrows():  # ordre aléatoire
    resume = score_and_store(pd.DataFrame([ligne.drop("proba")]), model, threshold)
    if resume["inserted"]:
        print(f"Transaction rejouée : {ligne['amt']:.2f} $ chez {ligne['merchant']} "
              f"({ligne['category']}), probabilité {ligne['proba']:.0%}")
        print("Elle est stockée. L'e-mail d'alerte part à la prochaine exécution.")
        break
else:
    print("Toutes les fraudes détectables ont déjà été rejouées.")
