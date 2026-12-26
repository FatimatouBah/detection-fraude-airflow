"""Construction des variables du modèle (identique à l'entraînement et en production)."""
import numpy as np
import pandas as pd

CATEGORICAL = ["category", "gender"]
NUMERIC = ["amt", "log_amt", "city_pop", "age", "hour", "dayofweek", "distance_km"]
FEATURES = CATEGORICAL + NUMERIC


def _haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def transaction_time(df: pd.DataFrame) -> pd.Series:
    """Date de la transaction : colonne du CSV ou horodatage (ms) de l'API."""
    if "trans_date_trans_time" in df.columns:
        return pd.to_datetime(df["trans_date_trans_time"])
    return pd.to_datetime(df["current_time"], unit="ms")


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    t = transaction_time(df)
    out = pd.DataFrame(index=df.index)
    out["category"] = df["category"]
    out["gender"] = df["gender"]
    out["amt"] = df["amt"].astype(float)
    out["log_amt"] = np.log1p(out["amt"])
    out["city_pop"] = df["city_pop"].astype(float)
    out["age"] = (t - pd.to_datetime(df["dob"])).dt.days / 365.25
    out["hour"] = t.dt.hour
    out["dayofweek"] = t.dt.dayofweek
    out["distance_km"] = _haversine_km(df["lat"], df["long"],
                                       df["merch_lat"], df["merch_long"])
    return out[FEATURES]
