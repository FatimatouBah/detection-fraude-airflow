CREATE DATABASE fraud;
\connect fraud
CREATE TABLE IF NOT EXISTS transactions (
    trans_num      TEXT PRIMARY KEY,
    trans_time     TIMESTAMP NOT NULL,
    cc_num         TEXT,
    merchant       TEXT,
    category       TEXT,
    amt            NUMERIC(12,2),
    city           TEXT,
    state          TEXT,
    lat            DOUBLE PRECISION,
    long           DOUBLE PRECISION,
    merch_lat      DOUBLE PRECISION,
    merch_long     DOUBLE PRECISION,
    fraud_proba    DOUBLE PRECISION,
    is_fraud_pred  BOOLEAN NOT NULL,
    is_fraud_true  BOOLEAN,
    notified       BOOLEAN NOT NULL DEFAULT FALSE,
    ingested_at    TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tx_time ON transactions (trans_time);
CREATE INDEX IF NOT EXISTS idx_tx_fraud ON transactions (is_fraud_pred) WHERE is_fraud_pred;
