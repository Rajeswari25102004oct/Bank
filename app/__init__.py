import os

from dotenv import load_dotenv
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"


def create_app():
    load_dotenv()

    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", "sqlite:///digital_bank.sqlite3"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # Camera captures are submitted as base64 data URLs (bigger than the raw image),
    # so keep this comfortably above typical upload sizes.
    app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25MB

    db.init_app(app)
    login_manager.init_app(app)

    from .models import User  # noqa: WPS433 (import inside factory)

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    from .routes import auth_bp, customer_bp, officer_bp  # noqa: WPS433

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(officer_bp)

    with app.app_context():
        db.create_all()
        _ensure_default_officer()

    return app


def _ensure_default_officer():
    from werkzeug.security import generate_password_hash  # noqa: WPS433

    from .models import User  # noqa: WPS433

    email = os.getenv("DEFAULT_OFFICER_EMAIL")
    password = os.getenv("DEFAULT_OFFICER_PASSWORD")
    if not email or not password:
        return

    existing = User.query.filter_by(email=email).first()
    if existing:
        return

    officer = User(
        email=email,
        full_name="Default Officer",
        role="officer",
        password_hash=generate_password_hash(password),
    )
    db.session.add(officer)
    db.session.commit()
