from sqlalchemy import JSON

from models import db


class TutorialDocument(db.Model):
    __tablename__ = "tutorial_documents"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    department_slug = db.Column(db.String(40), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    source_url = db.Column(db.String(255), nullable=False)
    source_path = db.Column(db.String(255), nullable=False)


class TutorialChunk(db.Model):
    __tablename__ = "tutorial_chunks"

    id = db.Column(db.String(64), primary_key=True)
    document_id = db.Column(db.Integer, nullable=False)
    department_slug = db.Column(db.String(40), nullable=False, index=True)
    sub_category = db.Column(db.String(80))
    chunk_text = db.Column(db.Text, nullable=False)
    chunk_metadata = db.Column(JSON, default=dict, nullable=False)

