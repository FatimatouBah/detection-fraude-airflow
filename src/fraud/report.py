"""Rapport quotidien : paiements et fraudes de la veille."""
from datetime import date, timedelta

from .db import get_conn
from .notify import send_email


def build_report(day: date) -> dict:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*), coalesce(sum(amt),0), "
                    "count(*) FILTER (WHERE is_fraud_pred), "
                    "coalesce(sum(amt) FILTER (WHERE is_fraud_pred),0), "
                    "count(*) FILTER (WHERE is_fraud_pred AND is_fraud_true), "
                    "count(*) FILTER (WHERE is_fraud_true) "
                    "FROM transactions WHERE trans_time::date = %s", (day,))
        n, total, nf, amt_f, tp, real = cur.fetchone()
        cur.execute("SELECT trans_time, merchant, category, amt, city, state, fraud_proba "
                    "FROM transactions WHERE trans_time::date = %s AND is_fraud_pred "
                    "ORDER BY amt DESC LIMIT 50", (day,))
        frauds = cur.fetchall()
    return {"day": day, "n": n, "total": float(total), "n_fraud": nf,
            "amt_fraud": float(amt_f), "tp": tp, "real": real, "frauds": frauds}


def render_html(r: dict) -> str:
    rows = "".join(
        f"<tr><td>{t:%H:%M}</td><td>{m}</td><td>{c}</td><td>{a:.2f}</td>"
        f"<td>{city}, {st}</td><td>{p:.0%}</td></tr>"
        for t, m, c, a, city, st, p in r["frauds"])
    rate = (r["n_fraud"] / r["n"]) if r["n"] else 0
    prec = f"{r['tp'] / r['n_fraud']:.0%}" if r["n_fraud"] else "n/a"
    rec = f"{r['tp'] / r['real']:.0%}" if r["real"] else "n/a"
    return (f"<h2>Rapport du {r['day']:%d/%m/%Y}</h2><ul>"
            f"<li>Paiements : {r['n']} pour {r['total']:.2f} $</li>"
            f"<li>Fraudes détectées : {r['n_fraud']} ({rate:.2%}) pour {r['amt_fraud']:.2f} $</li>"
            f"<li>Précision : {prec} ; rappel : {rec}</li></ul>"
            "<table border='1' cellpadding='4' cellspacing='0'>"
            "<tr><th>Heure</th><th>Commerçant</th><th>Catégorie</th><th>Montant ($)</th>"
            f"<th>Lieu</th><th>Probabilité</th></tr>{rows}</table>")


def send_daily_report(day: date | None = None) -> dict:
    day = day or date.today() - timedelta(days=1)
    r = build_report(day)
    send_email(f"Rapport fraude du {day:%d/%m/%Y}", render_html(r))
    return r
