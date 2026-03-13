from __future__ import annotations

from datetime import datetime

from flask_login import UserMixin

from . import db


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False, default="customer")  # customer|officer
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    applications = db.relationship("AccountApplication", back_populates="user")

    def is_officer(self) -> bool:
        return self.role == "officer"


class AccountApplication(db.Model):
    __tablename__ = "account_applications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    account_type = db.Column(db.String(64), nullable=False, default="Savings")
    phone = db.Column(db.String(32), nullable=False)
    address = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(32),
        nullable=False,
        default="draft",
    )  # draft|submitted|ai_reviewed|pending_officer|approved|rejected
    ai_result = db.Column(db.String(32), nullable=True)  # pass|fail|null
    ai_reason = db.Column(db.Text, nullable=True)

    officer_decision = db.Column(db.String(32), nullable=True)  # approved|rejected|null
    officer_notes = db.Column(db.Text, nullable=True)
    decided_at = db.Column(db.DateTime, nullable=True)

    submitted_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    user = db.relationship("User", back_populates="applications")
    documents = db.relationship(
        "KycDocument",
        back_populates="application",
        cascade="all, delete-orphan",
    )
    iris_capture = db.relationship(
        "IrisCapture",
        back_populates="application",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def has_required_kyc(self) -> bool:
        kinds = {d.doc_type for d in self.documents}
        return {"aadhaar", "pan", "photo"}.issubset(kinds)

    def has_iris(self) -> bool:
        return self.iris_capture is not None


class KycDocument(db.Model):
    __tablename__ = "kyc_documents"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey("account_applications.id"),
        nullable=False,
        index=True,
    )
    doc_type = db.Column(db.String(64), nullable=False)  # aadhaar|pan|photo
    original_filename = db.Column(db.String(255), nullable=False)
    stored_path = db.Column(db.String(512), nullable=False)
    mimetype = db.Column(db.String(128), nullable=True)
    size_bytes = db.Column(db.Integer, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    application = db.relationship("AccountApplication", back_populates="documents")


class IrisCapture(db.Model):
    __tablename__ = "iris_captures"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey("account_applications.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    stored_path = db.Column(db.String(512), nullable=False)
    captured_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    application = db.relationship("AccountApplication", back_populates="iris_capture")
