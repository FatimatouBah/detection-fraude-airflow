"""Test de bout en bout (hors Airflow) : API simulée -> prédiction -> PostgreSQL -> e-mail."""
import io, json, os, sys, time
from unittest import mock
sys.path.insert(0, "src")
import pandas as pd
from fraud import api, scoring, notify, report

# 1) Réponse réelle de l'API (exemple fourni), encodée comme elle peut l'être (texte JSON)
sample = {"columns": ["cc_num","merchant","category","amt","first","last","gender","street","city","state","zip","lat","long","city_pop","job","dob","trans_num","merch_lat","merch_long","is_fraud","current_time"],
          "index": [169998],
          "data": [[342319985983023,"fraud_Gerhold LLC","home",71.3,"Bryan","Pugh","M","6366 French Field","Margaretville","NY",12455,42.1852,-74.6178,1988,"Environmental health practitioner","1978-05-23","b21ff35e16698ee13e8a6c77a0c6b12d",41.920743,-75.21365,0,1797453929741]]}
for body in (json.dumps(sample), json.dumps(json.dumps(sample))):
    with mock.patch("requests.get") as g:
        g.return_value.json.return_value = json.loads(body); g.return_value.raise_for_status = lambda: None
        df = api.fetch_transactions()
    assert df.shape == (1, 21), df.shape

# 2) aller-retour JSON utilisé entre les tâches Airflow
payload = df.to_json(orient="split")
df2 = pd.read_json(io.StringIO(payload), orient="split", convert_dates=False, dtype=False)
assert df2["trans_num"].iloc[0] == sample["data"][0][16] and int(df2["cc_num"].iloc[0]) == 342319985983023

# 3) scoring + insertion, idempotent
s1 = scoring.score_and_store(df2); s2 = scoring.score_and_store(df2)
print(s1, s2); assert s1["inserted"] == 1 and s2["inserted"] == 0

# 4) transaction suspecte (nuit, gros montant, shopping_net) -> alerte
fr = df2.copy()
fr["trans_num"] = "fraudtest0001"; fr["amt"] = 1500.0; fr["category"] = "shopping_net"
fr["current_time"] = int(pd.Timestamp("2026-12-15 23:30").timestamp() * 1000); fr["is_fraud"] = 1
s3 = scoring.score_and_store(fr); print(s3); assert s3["frauds"] == 1

# 5) e-mails (SMTP simulé)
os.environ.update(SMTP_USER="x@gmail.com", SMTP_PASSWORD="abcdabcdabcdabcd", ALERT_TO="x@gmail.com")
with mock.patch("smtplib.SMTP_SSL") as smtp:
    n = notify.notify_pending_frauds(); n2 = notify.notify_pending_frauds()
    print("alertes envoyées :", n, n2); assert n == 1 and n2 == 0
    msg = smtp.return_value.__enter__.return_value.send_message.call_args[0][0]
    print(msg["Subject"])
    r = report.send_daily_report(pd.Timestamp("2026-12-15").date())
    print({k: r[k] for k in ("n","n_fraud","tp","real")})
print("TOUT EST OK")
