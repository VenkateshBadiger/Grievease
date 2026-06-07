from sqlalchemy import JSON

from models import db


class OfficeContact(db.Model):
    """Curated department / zonal office contact directory."""

    __tablename__ = "office_contacts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    department = db.Column(db.String(40), nullable=False, index=True)
    office_name = db.Column(db.String(255), nullable=False)
    office_address = db.Column(db.String(255))
    phone = db.Column(db.String(80))
    email = db.Column(db.String(120))
    helpline = db.Column(db.String(80))
    portal_url = db.Column(db.String(255))
    locality_keywords = db.Column(JSON, default=list, nullable=False)
    priority = db.Column(db.Integer, default=0, nullable=False)
    source_note = db.Column(db.String(255))
