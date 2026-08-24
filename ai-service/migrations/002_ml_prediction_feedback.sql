-- Additive migration: keeps all existing reconciliation data intact.
CREATE TABLE IF NOT EXISTS model_predictions (
    id VARCHAR(36) PRIMARY KEY,
    reconciliation_id VARCHAR(36) NOT NULL UNIQUE
        REFERENCES reconciliation_results(id) ON DELETE CASCADE,
    probability DOUBLE PRECISION NULL CHECK (probability BETWEEN 0 AND 1),
    predicted_status VARCHAR(20) NOT NULL
        CHECK (predicted_status IN ('MATCHED', 'SUGGESTED', 'UNMATCHED')),
    prediction_source VARCHAR(20) NOT NULL
        CHECK (prediction_source IN ('ML_MODEL', 'RULE_FALLBACK')),
    model_version VARCHAR(100) NULL,
    feature_schema_version VARCHAR(100) NULL,
    feature_snapshot TEXT NULL,
    fallback_reason VARCHAR(100) NULL,
    created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_model_predictions_reconciliation
    ON model_predictions(reconciliation_id);

CREATE TABLE IF NOT EXISTS matching_feedback (
    id VARCHAR(36) PRIMARY KEY,
    reconciliation_id VARCHAR(36) NOT NULL
        REFERENCES reconciliation_results(id) ON DELETE CASCADE,
    transaction_id VARCHAR(36) NOT NULL
        REFERENCES transactions(id) ON DELETE CASCADE,
    invoice_id VARCHAR(36) NULL
        REFERENCES invoices(id) ON DELETE SET NULL,
    predicted_status VARCHAR(20) NOT NULL
        CHECK (predicted_status IN ('MATCHED', 'SUGGESTED', 'UNMATCHED')),
    probability DOUBLE PRECISION NULL CHECK (probability BETWEEN 0 AND 1),
    final_label BOOLEAN NOT NULL,
    prediction_source VARCHAR(20) NOT NULL
        CHECK (prediction_source IN ('ML_MODEL', 'RULE_FALLBACK')),
    model_version VARCHAR(100) NULL,
    reviewed_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_matching_feedback_reconciliation
    ON matching_feedback(reconciliation_id);
CREATE INDEX IF NOT EXISTS ix_matching_feedback_transaction
    ON matching_feedback(transaction_id);
CREATE INDEX IF NOT EXISTS ix_matching_feedback_invoice
    ON matching_feedback(invoice_id);
