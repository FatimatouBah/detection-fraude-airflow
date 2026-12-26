"""Jeu de données synthétique au même format que fraudTest.csv (tests uniquement)."""
import sys
import numpy as np
import pandas as pd

n = int(sys.argv[1]) if len(sys.argv) > 1 else 40000
rng = np.random.default_rng(0)
cats = ["grocery_pos", "gas_transport", "home", "shopping_net", "shopping_pos",
        "kids_pets", "entertainment", "food_dining", "misc_net", "misc_pos",
        "health_fitness", "personal_care", "travel", "grocery_net"]
fraud = rng.random(n) < 0.01
t = pd.Timestamp("2020-06-21") + pd.to_timedelta(rng.integers(0, 190*86400, n), unit="s")
hour = np.where(fraud & (rng.random(n) < .8), rng.integers(22, 24, n), t.hour)
t = t.normalize() + pd.to_timedelta(hour, unit="h") + pd.to_timedelta(rng.integers(0, 3600, n), unit="s")
lat = rng.uniform(30, 47, n); lon = rng.uniform(-120, -75, n)
df = pd.DataFrame({
    "trans_date_trans_time": t.strftime("%Y-%m-%d %H:%M:%S"),
    "cc_num": rng.integers(10**15, 9*10**15, n),
    "merchant": ["fraud_M%d" % i for i in rng.integers(0, 600, n)],
    "category": np.where(fraud & (rng.random(n) < .7),
                         rng.choice(["shopping_net", "grocery_pos", "misc_net"], n),
                         rng.choice(cats, n)),
    "amt": np.where(fraud, rng.lognormal(6, .5, n), rng.lognormal(3.5, 1, n)).round(2),
    "first": "A", "last": "B", "gender": rng.choice(["M", "F"], n),
    "street": "1 Main St", "city": "Town", "state": rng.choice(["NY", "TX", "CA"], n),
    "zip": 12345, "lat": lat, "long": lon,
    "city_pop": rng.integers(100, 2_000_000, n), "job": "Engineer",
    "dob": pd.to_datetime("1940-01-01") + pd.to_timedelta(rng.integers(0, 22000, n), unit="D"),
    "trans_num": [f"{i:032x}" for i in range(n)],
    "unix_time": 0,
    "merch_lat": lat + rng.normal(0, .3, n), "merch_long": lon + rng.normal(0, .3, n),
    "is_fraud": fraud.astype(int),
})
df["dob"] = df["dob"].dt.strftime("%Y-%m-%d")
df.to_csv(sys.argv[2] if len(sys.argv) > 2 else "/tmp/fraud_synth.csv", index=False)
print("ok", n, fraud.mean())
