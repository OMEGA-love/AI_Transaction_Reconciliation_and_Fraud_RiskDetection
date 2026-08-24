from sqlalchemy import text

from app.database.connection import Base, engine


POSTGRESQL_MIGRATIONS = (
    "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS invoice_date TIMESTAMP NULL",
    "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS party_name VARCHAR(255) NULL",
    "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS supplier VARCHAR(255) NULL",
    "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS description TEXT NULL",
    "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS is_reconciled BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS bank_account_id VARCHAR(100) NULL",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS reference VARCHAR(255) NULL",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS balance_after DOUBLE PRECISION NULL",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS transaction_type VARCHAR(50) NULL",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS source_module VARCHAR(100) NULL",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS source_id VARCHAR(100) NULL",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS is_reconciled BOOLEAN NOT NULL DEFAULT FALSE",
    "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS invoice_id VARCHAR(36) NULL",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS explanation TEXT NULL",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS amount_score DOUBLE PRECISION NOT NULL DEFAULT 0",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS date_score DOUBLE PRECISION NOT NULL DEFAULT 0",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS content_score DOUBLE PRECISION NOT NULL DEFAULT 0",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS review_status VARCHAR(20) NOT NULL DEFAULT 'PENDING'",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS review_note TEXT NULL",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS reviewed_date TIMESTAMP NULL",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS created_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
    "ALTER TABLE reconciliation_results ADD COLUMN IF NOT EXISTS updated_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
    """
    DO $$
    BEGIN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'invoices' AND column_name = 'amount'
              AND (data_type <> 'numeric' OR numeric_precision <> 20 OR numeric_scale <> 2)
        ) THEN
            ALTER TABLE invoices ALTER COLUMN amount TYPE NUMERIC(20,2)
            USING round(amount::numeric, 2);
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'transactions' AND column_name = 'amount'
              AND (data_type <> 'numeric' OR numeric_precision <> 20 OR numeric_scale <> 2)
        ) THEN
            ALTER TABLE transactions ALTER COLUMN amount TYPE NUMERIC(20,2)
            USING round(amount::numeric, 2);
        END IF;
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'transactions' AND column_name = 'balance_after'
              AND (data_type <> 'numeric' OR numeric_precision <> 20 OR numeric_scale <> 2)
        ) THEN
            ALTER TABLE transactions ALTER COLUMN balance_after TYPE NUMERIC(20,2)
            USING round(balance_after::numeric, 2);
        END IF;
    END $$
    """,
    """
    DO $$
    BEGIN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'reconciliation_results' AND column_name = 'invoice_number'
        ) THEN
            UPDATE reconciliation_results AS result
            SET invoice_id = invoice.id
            FROM invoices AS invoice
            WHERE result.invoice_id IS NULL
              AND result.invoice_number = invoice.invoice_number;
        END IF;
    END $$
    """,
    """
    UPDATE reconciliation_results
    SET review_status = CASE
        WHEN status = 'CONFIRMED' THEN 'CONFIRMED'
        WHEN status = 'REJECTED' THEN 'REJECTED'
        WHEN review_status IN ('PENDING', 'CONFIRMED', 'REJECTED') THEN review_status
        ELSE 'PENDING'
    END,
    status = CASE
        WHEN status IN ('MATCHED', 'CONFIRMED') THEN 'MATCHED'
        WHEN status IN ('SUGGESTED', 'SUGGESTED_MATCH', 'PARTIAL_MATCH') THEN 'SUGGESTED'
        ELSE 'UNMATCHED'
    END
    """,
    "CREATE INDEX IF NOT EXISTS ix_invoice_number ON invoices (invoice_number)",
    "CREATE INDEX IF NOT EXISTS ix_transaction_reference ON transactions (reference)",
    "CREATE INDEX IF NOT EXISTS ix_reconciliation_transaction ON reconciliation_results (transaction_id)",
    "CREATE INDEX IF NOT EXISTS ix_reconciliation_invoice ON reconciliation_results (invoice_id)",
    "CREATE INDEX IF NOT EXISTS ix_reconciliation_status ON reconciliation_results (status)",
    """
    DO $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_reconciliation_transaction') THEN
            ALTER TABLE reconciliation_results
            ADD CONSTRAINT fk_reconciliation_transaction
            FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_reconciliation_invoice') THEN
            ALTER TABLE reconciliation_results
            ADD CONSTRAINT fk_reconciliation_invoice
            FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE SET NULL NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_reconciliation_status') THEN
            ALTER TABLE reconciliation_results
            ADD CONSTRAINT ck_reconciliation_status
            CHECK (status IN ('MATCHED', 'SUGGESTED', 'UNMATCHED')) NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_reconciliation_review_status') THEN
            ALTER TABLE reconciliation_results
            ADD CONSTRAINT ck_reconciliation_review_status
            CHECK (review_status IN ('PENDING', 'CONFIRMED', 'REJECTED')) NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_reconciliation_score_range') THEN
            ALTER TABLE reconciliation_results
            ADD CONSTRAINT ck_reconciliation_score_range
            CHECK (score >= 0 AND score <= 100) NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_reconciliation_transaction_required') THEN
            ALTER TABLE reconciliation_results
            ADD CONSTRAINT ck_reconciliation_transaction_required
            CHECK (transaction_id IS NOT NULL) NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_invoice_required_fields') THEN
            ALTER TABLE invoices
            ADD CONSTRAINT ck_invoice_required_fields
            CHECK (invoice_number IS NOT NULL AND btrim(invoice_number) <> '' AND amount > 0) NOT VALID;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_transaction_required_fields') THEN
            ALTER TABLE transactions
            ADD CONSTRAINT ck_transaction_required_fields
            CHECK (transaction_date IS NOT NULL AND description IS NOT NULL AND btrim(description) <> '' AND amount > 0) NOT VALID;
        END IF;
    END $$
    """,
)


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name != "postgresql":
        return

    with engine.begin() as connection:
        for statement in POSTGRESQL_MIGRATIONS:
            connection.execute(text(statement))
