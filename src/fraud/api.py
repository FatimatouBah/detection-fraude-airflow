import json
import os

import pandas as pd
import requests

API_URL = os.getenv(
    "FRAUD_API_URL",
    "https://sdacelo-real-time-fraud-detection.hf.space/current-transactions",
)


def fetch_transactions(url: str = API_URL, timeout: int = 30) -> pd.DataFrame:
    """Appelle l'API temps réel et renvoie un DataFrame (une ligne par transaction)."""
    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    payload = r.json()
    if isinstance(payload, str):  # l'API renvoie parfois du JSON encodé en texte
        payload = json.loads(payload)
    return pd.DataFrame(**payload)
