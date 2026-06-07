import uuid
from datetime import datetime

from sqlalchemy import JSON

from models import db


class Complaint(db.Model):
    __tablename__ = "complaints"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(32), default="submitted", nullable=False)
    is_public = db.Column(db.Boolean, default=False, nullable=False)

    problem_original = db.Column(db.Text, nullable=False)
    problem_en = db.Column(db.Text, nullable=False)
    location_raw = db.Column(db.Text, nullable=False)
    locality = db.Column(db.String(120))
    ward = db.Column(db.String(120))
    zone = db.Column(db.String(120))
    pincode = db.Column(db.String(20))
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)

    department = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    sub_category = db.Column(db.String(80), nullable=False)
    urgency = db.Column(db.String(20), nullable=False)
    language_detected = db.Column(db.String(20), nullable=False)

    quality_score = db.Column(db.Integer, default=0, nullable=False)
    quality_feedback = db.Column(JSON, default=list, nullable=False)
    duplicate_of_id = db.Column(db.String(36))
    similarity_score = db.Column(db.Float)

    image_path = db.Column(db.String(255))
    image_labels = db.Column(JSON, default=list, nullable=False)

    predicted_resolution_days = db.Column(db.Integer, default=0, nullable=False)
    eta_range = db.Column(JSON, default=dict, nullable=False)

    complaint_subject = db.Column(db.String(255), nullable=False)
    complaint = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text, nullable=False)
    steps = db.Column(JSON, default=list, nullable=False)
    tips = db.Column(JSON, default=list, nullable=False)
    tutorial_steps = db.Column(JSON, default=list, nullable=False)

    office_name = db.Column(db.String(255), nullable=False)
    office_location = db.Column(db.String(255), nullable=False)
    office_note = db.Column(db.Text, nullable=False)
    office_phone = db.Column(db.String(80))
    office_email = db.Column(db.String(120))
    office_helpline = db.Column(db.String(80))
    contact_source = db.Column(db.String(255))
    subdivision_code = db.Column(db.String(80))

    embedding = db.Column(JSON, default=list, nullable=False)

