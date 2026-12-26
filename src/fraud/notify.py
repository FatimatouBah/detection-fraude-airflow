"""Envoi des e-mails (alertes fraude et rapport quotidien) via SMTP Gmail."""
import logging
import os
import smtplib
from email.message import EmailMessage

from .db import get_conn

log = logging.getLogger(__name__)


def send_email(subject: str, html: str) -> bool:
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    to = os.getenv("ALERT_TO", user)
    if not user or not password or "mot_de_passe" in password:
        log.warning("SMTP non configuré : e-mail non envoyé (%s)", subject)
        return False
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.set_content("Ce message nécessite un client e-mail compatible HTML.")
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
        s.login(user, password)
        s.send_message(msg)
    return True


def notify_pending_frauds() -> int:
    """Envoie une alerte par fraude détectée et pas encore notifiée."""
    sent = 0
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT trans_num, trans_time, merchant, category, amt, city, "
                    "state, fraud_proba FROM transactions "
                    "WHERE is_fraud_pred AND NOT notified ORDER BY trans_time")
        for num, t, merchant, cat, amt, city, state, p in cur.fetchall():
            html = (f"<h3>Fraude détectée</h3><ul>"
                    f"<li>Transaction : {num}</li><li>Date : {t:%d/%m/%Y %H:%M:%S}</li>"
                    f"<li>Commerçant : {merchant} ({cat})</li>"
                    f"<li>Montant : {amt:.2f} $</li><li>Lieu : {city}, {state}</li>"
                    f"<li>Probabilité de fraude : {p:.0%}</li></ul>")
            if send_email(f"Alerte fraude : {amt:.2f} $ chez {merchant}", html):
                cur.execute("UPDATE transactions SET notified = TRUE "
                            "WHERE trans_num = %s", (num,))
                sent += 1
    return sent
