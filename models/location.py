from sqlalchemy import JSON

from models import db


class LocationRegistry(db.Model):
    __tablename__ = "location_registry"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name_en = db.Column(db.String(120), nullable=False, index=True)
    name_hi = db.Column(db.String(120))
    name_kn = db.Column(db.String(120))
    aliases = db.Column(JSON, default=list, nullable=False)
    type = db.Column(db.String(40), nullable=False)  # ward | zone | locality | subdivision
    parent_id = db.Column(db.Integer)
    department_scope = db.Column(db.String(40), nullable=False)
    office_name = db.Column(db.String(255), nullable=False)
    office_address = db.Column(db.String(255), nullable=False)
    helpline = db.Column(db.String(80))
    phone = db.Column(db.String(80))
    email = db.Column(db.String(120))
    portal_url = db.Column(db.String(255))

