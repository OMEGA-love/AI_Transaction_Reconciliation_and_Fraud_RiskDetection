from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.connection import Base


def utcnow() -> datetime:
    return datetime.utcnow()


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(String(36), primary_key=True)
    invoice_number = Column(String(100), nullable=False, index=True)
    invoice_date = Column(DateTime, nullable=True)
    amount = Column(Numeric(20, 2), nullable=False)
    party_name = Column(String(255), nullable=True)
    supplier = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    is_reconciled = Column(Boolean, nullable=False, default=False, server_default="false")
    created_date = Column(DateTime, nullable=False, default=utcnow)

    reconciliation_results = relationship(
        "ReconciliationResult",
        back_populates="invoice",
        foreign_keys="ReconciliationResult.invoice_id",
    )

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_invoice_amount_positive"),
    )


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String(36), primary_key=True)
    bank_account_id = Column(String(100), nullable=True)
    transaction_date = Column(DateTime, nullable=False, default=utcnow)
    amount = Column(Numeric(20, 2), nullable=False)
    description = Column(Text, nullable=False)
    reference = Column(String(255), nullable=True, index=True)
    balance_after = Column(Numeric(20, 2), nullable=True)
    transaction_type = Column(String(50), nullable=True)
    source_module = Column(String(100), nullable=True)
    source_id = Column(String(100), nullable=True)
    is_reconciled = Column(Boolean, nullable=False, default=False, server_default="false")
    created_date = Column(DateTime, nullable=False, default=utcnow)

    reconciliation_results = relationship(
        "ReconciliationResult",
        back_populates="transaction",
        foreign_keys="ReconciliationResult.transaction_id",
    )

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_transaction_amount_positive"),
    )


class ReconciliationResult(Base):
    __tablename__ = "reconciliation_results"

    id = Column(String(36), primary_key=True)
    transaction_id = Column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
    )
    invoice_id = Column(
        String(36),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
    )
    score = Column(Float, nullable=False, default=0)
    status = Column(String(20), nullable=False, default="UNMATCHED")
    explanation = Column(Text, nullable=True)
    amount_score = Column(Float, nullable=False, default=0)
    date_score = Column(Float, nullable=False, default=0)
    content_score = Column(Float, nullable=False, default=0)
    review_status = Column(String(20), nullable=False, default="PENDING")
    review_note = Column(Text, nullable=True)
    reviewed_date = Column(DateTime, nullable=True)
    created_date = Column(DateTime, nullable=False, default=utcnow)
    updated_date = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    transaction = relationship(
        "Transaction",
        back_populates="reconciliation_results",
        foreign_keys=[transaction_id],
    )
    invoice = relationship(
        "Invoice",
        back_populates="reconciliation_results",
        foreign_keys=[invoice_id],
    )
    prediction = relationship(
        "ModelPrediction",
        back_populates="reconciliation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    feedback = relationship(
        "MatchingFeedback",
        back_populates="reconciliation",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "score >= 0 AND score <= 100", name="ck_reconciliation_score_range"
        ),
        CheckConstraint(
            "status IN ('MATCHED', 'SUGGESTED', 'UNMATCHED')",
            name="ck_reconciliation_status",
        ),
        CheckConstraint(
            "review_status IN ('PENDING', 'CONFIRMED', 'REJECTED')",
            name="ck_reconciliation_review_status",
        ),
        Index("ix_reconciliation_transaction", "transaction_id"),
        Index("ix_reconciliation_invoice", "invoice_id"),
        Index("ix_reconciliation_status", "status"),
    )


class RiskResult(Base):
    __tablename__ = "risk_results"

    id = Column(String(36), primary_key=True)
    transaction_id = Column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    risk_score = Column(Float, nullable=False, default=0)
    risk_level = Column(String(20), nullable=False)
    signals = Column(Text, nullable=True)
    created_date = Column(DateTime, nullable=False, default=utcnow)

    transaction = relationship("Transaction")

    __table_args__ = (
        CheckConstraint(
            "risk_level IN ('LOW', 'MEDIUM', 'HIGH')", name="ck_risk_level"
        ),
    )


class ModelPrediction(Base):
    __tablename__ = "model_predictions"

    id = Column(String(36), primary_key=True)
    reconciliation_id = Column(
        String(36),
        ForeignKey("reconciliation_results.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    probability = Column(Float, nullable=True)
    predicted_status = Column(String(20), nullable=False)
    prediction_source = Column(String(20), nullable=False)
    model_version = Column(String(100), nullable=True)
    feature_schema_version = Column(String(100), nullable=True)
    feature_snapshot = Column(Text, nullable=True)
    fallback_reason = Column(String(100), nullable=True)
    created_date = Column(DateTime, nullable=False, default=utcnow)
    updated_date = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    reconciliation = relationship("ReconciliationResult", back_populates="prediction")

    __table_args__ = (
        CheckConstraint(
            "probability IS NULL OR (probability >= 0 AND probability <= 1)",
            name="ck_model_prediction_probability",
        ),
        CheckConstraint(
            "predicted_status IN ('MATCHED', 'SUGGESTED', 'UNMATCHED')",
            name="ck_model_prediction_status",
        ),
        CheckConstraint(
            "prediction_source IN ('ML_MODEL', 'RULE_FALLBACK')",
            name="ck_model_prediction_source",
        ),
    )


class MatchingFeedback(Base):
    __tablename__ = "matching_feedback"

    id = Column(String(36), primary_key=True)
    reconciliation_id = Column(
        String(36),
        ForeignKey("reconciliation_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    transaction_id = Column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    invoice_id = Column(
        String(36),
        ForeignKey("invoices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    predicted_status = Column(String(20), nullable=False)
    probability = Column(Float, nullable=True)
    final_label = Column(Boolean, nullable=False)
    prediction_source = Column(String(20), nullable=False)
    model_version = Column(String(100), nullable=True)
    reviewed_date = Column(DateTime, nullable=False, default=utcnow)

    reconciliation = relationship("ReconciliationResult", back_populates="feedback")
    transaction = relationship("Transaction")
    invoice = relationship("Invoice")

    __table_args__ = (
        CheckConstraint(
            "probability IS NULL OR (probability >= 0 AND probability <= 1)",
            name="ck_matching_feedback_probability",
        ),
        CheckConstraint(
            "predicted_status IN ('MATCHED', 'SUGGESTED', 'UNMATCHED')",
            name="ck_matching_feedback_status",
        ),
        CheckConstraint(
            "prediction_source IN ('ML_MODEL', 'RULE_FALLBACK')",
            name="ck_matching_feedback_source",
        ),
    )
