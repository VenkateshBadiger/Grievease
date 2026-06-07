import json
from pathlib import Path

from models import db
from models.location import LocationRegistry
from models.office_contact import OfficeContact
from models import complaint as complaint_model  # noqa: F401
from models import tutorial as tutorial_model  # noqa: F401
from models import office_contact as office_contact_model  # noqa: F401


def init_database(app):
    app.config["SQLALCHEMY_DATABASE_URI"] = app.config.get("DATABASE_URL", "sqlite:///grievease.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    with app.app_context():
        db.create_all()
        ensure_schema_columns()
        seed_location_registry_if_empty()
        sync_missing_locations()
        seed_office_contacts_if_empty()


def ensure_schema_columns():
    """Add new SQLite columns on existing databases without a migration tool."""
    from sqlalchemy import inspect, text

    engine = db.engine
    inspector = inspect(engine)

    def add_column(table, column, ddl):
        existing = {col["name"] for col in inspector.get_columns(table)}
        if column not in existing:
            with engine.begin() as connection:
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))

    add_column("location_registry", "phone", "phone VARCHAR(80)")
    add_column("location_registry", "email", "email VARCHAR(120)")
    add_column("complaints", "office_phone", "office_phone VARCHAR(80)")
    add_column("complaints", "office_email", "office_email VARCHAR(120)")
    add_column("complaints", "office_helpline", "office_helpline VARCHAR(80)")
    add_column("complaints", "contact_source", "contact_source VARCHAR(255)")


def seed_office_contacts_if_empty():
    if OfficeContact.query.first():
        return

    seed_path = Path("data/offices/department_contacts.json")
    if not seed_path.exists():
        return

    rows = json.loads(seed_path.read_text(encoding="utf-8"))
    for row in rows:
        db.session.add(
            OfficeContact(
                department=row.get("department", ""),
                office_name=row.get("office_name", ""),
                office_address=row.get("office_address"),
                phone=row.get("phone"),
                email=row.get("email"),
                helpline=row.get("helpline"),
                portal_url=row.get("portal_url"),
                locality_keywords=row.get("locality_keywords", []),
                priority=row.get("priority", 0),
                source_note=row.get("source_note"),
            )
        )
    db.session.commit()


def seed_location_registry_if_empty():
    if LocationRegistry.query.first():
        return

    seed_path = Path("data/locations/bengaluru_locations.json")
    if not seed_path.exists():
        return

    rows = json.loads(seed_path.read_text(encoding="utf-8"))
    for row in rows:
        db.session.add(
            LocationRegistry(
                name_en=row.get("name_en", ""),
                name_hi=row.get("name_hi"),
                name_kn=row.get("name_kn"),
                aliases=row.get("aliases", []),
                type=row.get("type", "locality"),
                parent_id=row.get("parent_id"),
                department_scope=row.get("department_scope", "BBMP"),
                office_name=row.get("office_name", ""),
                office_address=row.get("office_address", ""),
                helpline=row.get("helpline"),
                phone=row.get("phone") or row.get("helpline"),
                email=row.get("email"),
                portal_url=row.get("portal_url"),
            )
        )

    db.session.commit()


def sync_missing_locations():
    """Insert new localities from JSON without wiping existing registry rows."""
    seed_path = Path("data/locations/bengaluru_locations.json")
    if not seed_path.exists():
        return

    rows = json.loads(seed_path.read_text(encoding="utf-8"))
    added = False
    for row in rows:
        name = row.get("name_en", "")
        if not name:
            continue
        existing = LocationRegistry.query.filter_by(name_en=name).first()
        if existing:
            if row.get("email") and not existing.email:
                existing.email = row.get("email")
                added = True
            if row.get("phone") and not existing.phone:
                existing.phone = row.get("phone") or row.get("helpline")
                added = True
            continue

        db.session.add(
            LocationRegistry(
                name_en=name,
                name_hi=row.get("name_hi"),
                name_kn=row.get("name_kn"),
                aliases=row.get("aliases", []),
                type=row.get("type", "locality"),
                parent_id=row.get("parent_id"),
                department_scope=row.get("department_scope", "BBMP"),
                office_name=row.get("office_name", ""),
                office_address=row.get("office_address", ""),
                helpline=row.get("helpline"),
                phone=row.get("phone") or row.get("helpline"),
                email=row.get("email"),
                portal_url=row.get("portal_url"),
            )
        )
        added = True

    if added:
        db.session.commit()

