import base64
import uuid
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from . import db
from .models import AccountApplication, IrisCapture, KycDocument, User
from ai_verification import verify_kyc
from iris_verification import basic_iris_quality_check


auth_bp = Blueprint("auth", __name__)
customer_bp = Blueprint("customer", __name__, url_prefix="/customer")
officer_bp = Blueprint("officer", __name__, url_prefix="/officer")


ALLOWED_DOC_EXTS = {".pdf", ".png", ".jpg", ".jpeg"}
UPLOADS_DIR = Path("uploads/kyc_documents")
IRIS_DIR = Path("uploads/iris")


def role_required(role: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role != role:
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def _get_or_create_draft_application(user: User) -> AccountApplication:
    app_obj = (
        AccountApplication.query.filter_by(user_id=user.id)
        .order_by(AccountApplication.created_at.desc())
        .first()
    )
    if app_obj and app_obj.status in {"draft", "submitted", "ai_reviewed", "pending_officer"}:
        return app_obj

    app_obj = AccountApplication(user_id=user.id, status="draft", phone="", address="")
    db.session.add(app_obj)
    db.session.commit()
    return app_obj


def _save_upload(file_storage, subdir: Path) -> tuple[str, int | None]:
    filename = secure_filename(file_storage.filename or "")
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_DOC_EXTS:
        raise ValueError("Only PDF/JPG/PNG files are allowed.")

    subdir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = subdir / stored_name
    file_storage.save(stored_path)
    size = stored_path.stat().st_size if stored_path.exists() else None
    return str(stored_path).replace("\\", "/"), size


def _safe_delete_file(path_str: str | None) -> None:
    if not path_str:
        return
    try:
        p = Path(path_str)
        if p.exists() and p.is_file():
            p.unlink()
    except Exception:
        # Best-effort cleanup; ignore filesystem errors.
        return


def _ai_verify(application: AccountApplication) -> tuple[str, str]:
    aadhaar = next((d for d in application.documents if d.doc_type == "aadhaar"), None)
    pan = next((d for d in application.documents if d.doc_type == "pan"), None)
    photo = next((d for d in application.documents if d.doc_type == "photo"), None)

    result = verify_kyc(
        aadhaar_path=aadhaar.stored_path if aadhaar else None,
        pan_path=pan.stored_path if pan else None,
        photo_path=photo.stored_path if photo else None,
        iris_present=application.has_iris(),
    )
    return result.status, result.reason


@auth_bp.get("/")
def home():
    return render_template("home.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("auth.register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered. Please log in.", "warning")
            return redirect(url_for("auth.login"))

        user = User(
            full_name=full_name,
            email=email,
            role="customer",
            password_hash=generate_password_hash(password),
        )
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect(url_for("customer.dashboard"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid email or password.", "danger")
            return redirect(url_for("auth.login"))

        login_user(user)
        if user.is_officer():
            return redirect(url_for("officer.dashboard"))
        return redirect(url_for("customer.dashboard"))

    return render_template("login.html")


@auth_bp.get("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.home"))


@customer_bp.get("/dashboard")
@login_required
@role_required("customer")
def dashboard():
    application = (
        AccountApplication.query.filter_by(user_id=current_user.id)
        .filter(AccountApplication.status != "draft")
        .order_by(AccountApplication.created_at.desc())
        .first()
    )
    if application:
        return render_template("customer/dashboard.html", application=application)
    else:
        return redirect(url_for("customer.apply"))


@customer_bp.get("/status")
def get_status():
    user_id = request.args.get("user_id")
    if not user_id:
        if current_user.is_authenticated:
            user_id = str(current_user.id)
        else:
            return "user_id is required", 400
    
    # Try to cast user_id to int, otherwise abort
    try:
        uid = int(user_id)
    except ValueError:
        return "Invalid user_id", 400

    app_obj = (
        AccountApplication.query.filter_by(user_id=uid)
        .order_by(AccountApplication.created_at.desc())
        .first()
    )
    
    if app_obj:
        return app_obj.status, 200
    
    return "Application not found", 404


@customer_bp.route("/apply", methods=["GET", "POST"])
@login_required
@role_required("customer")
def apply():
    application = _get_or_create_draft_application(current_user)

    if request.method == "POST":
        application.account_type = request.form.get("account_type", "Savings")
        application.phone = request.form.get("phone", "").strip()
        application.address = request.form.get("address", "").strip()

        if not application.phone or not application.address:
            flash("Phone and address are required.", "danger")
            return redirect(url_for("customer.apply"))

        db.session.commit()
        flash("Application details saved.", "success")
        return redirect(url_for("customer.dashboard"))

    return render_template("customer/apply.html", application=application)


@customer_bp.route("/kyc", methods=["GET", "POST"])
@login_required
@role_required("customer")
def kyc():
    application = _get_or_create_draft_application(current_user)

    if request.method == "POST":
        doc_type = request.form.get("doc_type", "")
        file = request.files.get("document")

        if doc_type not in {"aadhaar", "pan", "photo"}:
            flash("Invalid document type.", "danger")
            return redirect(url_for("customer.kyc"))
        if not file or not file.filename:
            flash("Please choose a file to upload.", "danger")
            return redirect(url_for("customer.kyc"))

        try:
            stored_path, size = _save_upload(file, UPLOADS_DIR / str(application.id))
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("customer.kyc"))

        # Replace existing document of same type (so wrong uploads can be corrected).
        existing = KycDocument.query.filter_by(application_id=application.id, doc_type=doc_type).first()
        if existing:
            _safe_delete_file(existing.stored_path)
            db.session.delete(existing)
            db.session.flush()

        doc = KycDocument(
            application_id=application.id,
            doc_type=doc_type,
            original_filename=file.filename,
            stored_path=stored_path,
            mimetype=file.mimetype,
            size_bytes=size,
        )
        db.session.add(doc)
        db.session.commit()
        flash("Document uploaded.", "success")
        return redirect(url_for("customer.kyc"))

    return render_template("customer/kyc.html", application=application)


@customer_bp.get("/download/<int:doc_id>")
@login_required
@role_required("customer")
def download_doc(doc_id: int):
    doc = db.session.get(KycDocument, doc_id)
    if not doc:
        abort(404)
    application = db.session.get(AccountApplication, doc.application_id)
    if not application or application.user_id != current_user.id:
        abort(403)

    path = Path(doc.stored_path)
    return send_from_directory(path.parent, path.name, as_attachment=True)


@customer_bp.post("/delete-doc/<int:doc_id>")
@login_required
@role_required("customer")
def delete_doc(doc_id: int):
    doc = db.session.get(KycDocument, doc_id)
    if not doc:
        abort(404)
    application = db.session.get(AccountApplication, doc.application_id)
    if not application or application.user_id != current_user.id:
        abort(403)

    _safe_delete_file(doc.stored_path)
    db.session.delete(doc)
    db.session.commit()
    flash("Document deleted. You can upload the correct one now.", "success")
    return redirect(url_for("customer.kyc"))


@customer_bp.route("/iris", methods=["GET", "POST"])
@login_required
@role_required("customer")
def iris():
    application = _get_or_create_draft_application(current_user)
    if request.method == "POST":
        payload = request.form.get("image_data", "")
        if not payload.startswith("data:image/"):
            flash("Invalid capture payload.", "danger")
            return redirect(url_for("customer.iris"))

        header, b64data = payload.split(",", 1)
        # Restore + that might have been URL-decoded into spaces, and ensure padding
        b64data = b64data.replace(" ", "+")
        b64data += "=" * ((4 - len(b64data) % 4) % 4)
        ext = ".png"
        if "image/jpeg" in header:
            ext = ".jpg"

        IRIS_DIR.mkdir(parents=True, exist_ok=True)
        out_path = IRIS_DIR / f"app_{application.id}_{uuid.uuid4().hex}{ext}"
        out_path.write_bytes(base64.b64decode(b64data))

        quality = basic_iris_quality_check(str(out_path))
        if not quality.ok:
            try:
                out_path.unlink(missing_ok=True)
            except Exception:
                pass
            flash(quality.reason, "danger")
            return redirect(url_for("customer.iris"))

        if application.iris_capture:
            db.session.delete(application.iris_capture)
            db.session.flush()

        capture = IrisCapture(application_id=application.id, stored_path=str(out_path).replace("\\", "/"))
        db.session.add(capture)
        db.session.commit()
        flash("Iris capture saved (simulation).", "success")
        return redirect(url_for("customer.dashboard"))

    return render_template("customer/iris.html", application=application)


@customer_bp.get("/iris/view/<int:app_id>")
@login_required
@role_required("customer")
def view_iris_customer(app_id: int):
    application = db.session.get(AccountApplication, app_id)
    if not application or application.user_id != current_user.id or not application.iris_capture:
        abort(404)
    path = Path(application.iris_capture.stored_path)
    return send_from_directory(path.parent, path.name, as_attachment=False)


@customer_bp.post("/submit")
@login_required
@role_required("customer")
def submit():
    application = _get_or_create_draft_application(current_user)

    if not application.phone or not application.address:
        flash("Complete the application form first.", "danger")
        return redirect(url_for("customer.apply"))

    application.status = "submitted"
    application.submitted_at = datetime.utcnow()

    ai_result, ai_reason = _ai_verify(application)
    application.ai_result = ai_result
    application.ai_reason = ai_reason
    application.status = "pending_officer"

    db.session.commit()
    flash("Application submitted. Bank officer review is pending.", "success")
    return redirect(url_for("customer.dashboard"))


@officer_bp.get("/dashboard")
@login_required
@role_required("officer")
def dashboard():
    q = AccountApplication.query.order_by(AccountApplication.created_at.desc())
    status = request.args.get("status", "pending_officer")
    if status:
        q = q.filter_by(status=status)
    applications = q.limit(200).all()
    return render_template(
        "officer/dashboard.html",
        applications=applications,
        selected_status=status,
    )


@officer_bp.get("/review/<int:app_id>")
@login_required
@role_required("officer")
def review(app_id: int):
    application = db.session.get(AccountApplication, app_id)
    if not application:
        abort(404)
    return render_template("officer/review.html", application=application)


@officer_bp.get("/iris/view/<int:app_id>")
@login_required
@role_required("officer")
def view_iris_officer(app_id: int):
    application = db.session.get(AccountApplication, app_id)
    if not application or not application.iris_capture:
        abort(404)
    path = Path(application.iris_capture.stored_path)
    return send_from_directory(path.parent, path.name, as_attachment=False)


@officer_bp.post("/decision/<int:app_id>")
@login_required
@role_required("officer")
def decision(app_id: int):
    application = db.session.get(AccountApplication, app_id)
    if not application:
        abort(404)

    decision_value = request.form.get("decision", "")
    notes = request.form.get("notes", "").strip()
    if decision_value not in {"approved", "rejected"}:
        flash("Invalid decision.", "danger")
        return redirect(url_for("officer.review", app_id=app_id))

    application.officer_decision = decision_value
    application.officer_notes = notes
    application.decided_at = datetime.utcnow()
    application.status = "approved" if decision_value == "approved" else "rejected"
    db.session.commit()
    flash("Decision saved.", "success")
    return redirect(url_for("officer.dashboard"))


@officer_bp.get("/download/<int:doc_id>")
@login_required
@role_required("officer")
def officer_download_doc(doc_id: int):
    doc = db.session.get(KycDocument, doc_id)
    if not doc:
        abort(404)
    path = Path(doc.stored_path)
    return send_from_directory(path.parent, path.name, as_attachment=True)


