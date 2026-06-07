import io
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file

from models import db
from models.complaint import Complaint
from services.db import init_database
from services.mappings import get_quick_service_category, get_tutorial_by_slug
from services.pdf_export import (
    build_complaint_pdf,
    complaint_data_from_form,
    parse_attachment_uploads,
    slugify_filename,
)
from services.pipeline import run_grievance_pipeline
from services.rag.retrieve import retrieve_tutorial_steps
from services.routing.location_router import search_locations

load_dotenv()

app = Flask(__name__)
app.config["DATABASE_URL"] = os.getenv("DATABASE_URL", "sqlite:///grievease.db")
init_database(app)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/complaint")
def complaint():
    requested_service = request.args.get("service", "")
    preselected_category = get_quick_service_category(requested_service)
    return render_template("complaint.html", preselected_category=preselected_category)


@app.get("/departments")
def departments():
    return render_template("departments.html")


@app.get("/status")
def status():
    return render_template("status.html")


@app.get("/public")
def public_board():
    return render_template("public.html")


@app.get("/tutorial/<slug>")
def tutorial(slug):
    tutorial_info = get_tutorial_by_slug(slug)
    if not tutorial_info:
        return render_template("tutorial.html", tutorial=None), 404
    tutorial_steps = retrieve_tutorial_steps(slug, request.args.get("sub_category"), request.args.get("q", ""))
    tutorial_info["steps"] = tutorial_steps
    tutorial_info["available"] = bool(tutorial_steps)
    return render_template("tutorial.html", tutorial=tutorial_info)


@app.post("/generate")
def generate():
    payload = read_input_payload()
    problem = payload["problem"]
    location = payload["location"]
    preferred_language = payload["preferred_language"]
    image_bytes = payload["image_bytes"]
    image_mime_type = payload["image_mime_type"]

    if not problem or not location:
        return jsonify({"error": "Please enter both problem description and location."}), 400

    try:
        result = run_grievance_pipeline(
            problem=problem,
            location=location,
            preferred_language=preferred_language,
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 500
    except Exception as exc:  # pragma: no cover
        return jsonify({"error": f"Pipeline failed: {exc}"}), 502
    return jsonify(result)


@app.post("/api/complaints")
def submit_complaint():
    payload = read_input_payload()
    problem = payload["problem"]
    location = payload["location"]
    preferred_language = payload["preferred_language"]
    image_bytes = payload["image_bytes"]
    image_mime_type = payload["image_mime_type"]
    is_public = payload["is_public"]

    if not problem or not location:
        return jsonify({"error": "Please enter both problem description and location."}), 400

    try:
        result = run_grievance_pipeline(
            problem=problem,
            location=location,
            preferred_language=preferred_language,
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
        )
    except Exception as exc:  # pragma: no cover
        return jsonify({"error": f"Pipeline failed: {exc}"}), 502

    complaint = Complaint(
        is_public=is_public,
        problem_original=result["problem_original"],
        problem_en=result["problem_en"],
        location_raw=result["location"],
        locality=result.get("locality"),
        ward=result.get("ward"),
        zone=result.get("zone"),
        department=result["department"],
        category=result["category"],
        sub_category=result["sub_category"],
        urgency=result["urgency"],
        language_detected=result["language_detected"],
        quality_score=result["quality_score"],
        quality_feedback=result["quality_feedback"],
        duplicate_of_id=result.get("duplicate_of_id"),
        similarity_score=result.get("similarity_score"),
        image_labels=result["image_labels"],
        predicted_resolution_days=result["predicted_resolution_days"],
        eta_range=result["eta_range"],
        complaint_subject=result["complaint_subject"],
        complaint=result["complaint"],
        summary=result["summary"],
        steps=result["steps"],
        tips=result["tips"],
        tutorial_steps=result["tutorial_steps"],
        office_name=result["office_name"],
        office_location=result["office_location"],
        office_note=result["office_note"],
        office_phone=result.get("office_phone"),
        office_email=result.get("office_email"),
        office_helpline=result.get("office_helpline"),
        contact_source=result.get("contact_source"),
        subdivision_code=result.get("subdivision_code"),
        embedding=result.get("embedding", []),
    )
    db.session.add(complaint)
    db.session.commit()

    response = dict(result)
    response["complaint_id"] = complaint.id
    return jsonify(response), 201


@app.get("/api/complaints/<complaint_id>")
def get_complaint(complaint_id):
    complaint = Complaint.query.get_or_404(complaint_id)
    return jsonify(serialize_complaint(complaint))


@app.get("/api/complaints/public")
def get_public_complaints():
    department = request.args.get("department")
    sub_category = request.args.get("sub_category")
    ward = request.args.get("ward")

    query = Complaint.query.filter_by(is_public=True).order_by(Complaint.created_at.desc())
    if department:
        query = query.filter_by(department=department)
    if sub_category:
        query = query.filter_by(sub_category=sub_category)
    if ward:
        query = query.filter_by(ward=ward)

    complaints = query.limit(50).all()
    return jsonify([serialize_public_complaint(complaint) for complaint in complaints])


@app.post("/api/complaints/<complaint_id>/visibility")
def update_visibility(complaint_id):
    complaint = Complaint.query.get_or_404(complaint_id)
    data = request.get_json(silent=True) or {}
    complaint.is_public = bool(data.get("is_public"))
    db.session.commit()
    return jsonify({"complaint_id": complaint.id, "is_public": complaint.is_public})


@app.post("/api/complaints/download-pdf")
def download_complaint_pdf():
    complaint_data = complaint_data_from_form(request.form)
    if not complaint_data.get("complaint"):
        return jsonify({"error": "Generate a complaint draft before downloading the PDF."}), 400

    uploads = request.files.getlist("attachments") or request.files.getlist("attachments[]")
    attachments, error = parse_attachment_uploads(uploads)
    if error:
        return jsonify({"error": error}), 400

    try:
        pdf_bytes = build_complaint_pdf(complaint_data, attachments=attachments)
    except Exception as exc:  # pragma: no cover
        return jsonify({"error": f"Could not create PDF: {exc}"}), 500

    filename = f"grievance-{slugify_filename(complaint_data.get('complaint_subject'))}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@app.get("/api/locations/search")
def location_search():
    query = (request.args.get("q") or "").strip()
    return jsonify(search_locations(query))


def read_input_payload():
    if request.content_type and request.content_type.startswith("multipart/form-data"):
        form = request.form
        file = request.files.get("image")
        image_bytes = file.read() if file else None
        return {
            "problem": (form.get("problem") or "").strip(),
            "location": (form.get("location") or "").strip(),
            "preferred_language": (form.get("preferred_language") or "en").strip(),
            "is_public": str(form.get("is_public", "false")).lower() in {"true", "1", "yes", "on"},
            "image_bytes": image_bytes,
            "image_mime_type": file.mimetype if file else None,
        }

    data = request.get_json(silent=True) or {}
    return {
        "problem": (data.get("problem") or "").strip(),
        "location": (data.get("location") or "").strip(),
        "preferred_language": (data.get("preferred_language") or "en").strip(),
        "is_public": bool(data.get("is_public", False)),
        "image_bytes": None,
        "image_mime_type": None,
    }


def serialize_public_complaint(complaint):
    return {
        "id": complaint.id,
        "created_at": complaint.created_at.isoformat(),
        "department": complaint.department,
        "category": complaint.category,
        "sub_category": complaint.sub_category,
        "urgency": complaint.urgency,
        "summary": complaint.summary,
        "ward": complaint.ward,
        "zone": complaint.zone,
        "predicted_resolution_days": complaint.predicted_resolution_days,
        "status": complaint.status,
    }


def serialize_complaint(complaint):
    data = serialize_public_complaint(complaint)
    data.update(
        {
            "problem_original": complaint.problem_original,
            "problem_en": complaint.problem_en,
            "location_raw": complaint.location_raw,
            "language_detected": complaint.language_detected,
            "quality_score": complaint.quality_score,
            "quality_feedback": complaint.quality_feedback,
            "duplicate_of_id": complaint.duplicate_of_id,
            "similarity_score": complaint.similarity_score,
            "image_labels": complaint.image_labels,
            "eta_range": complaint.eta_range,
            "complaint_subject": complaint.complaint_subject,
            "complaint": complaint.complaint,
            "steps": complaint.steps,
            "tips": complaint.tips,
            "tutorial_steps": complaint.tutorial_steps,
            "office_name": complaint.office_name,
            "office_location": complaint.office_location,
            "office_note": complaint.office_note,
            "office_phone": complaint.office_phone,
            "office_email": complaint.office_email,
            "office_helpline": complaint.office_helpline,
            "contact_source": complaint.contact_source,
        }
    )
    return data


if __name__ == "__main__":
    port = int(os.getenv("PORT", "3000"))
    app.run(debug=True, host="0.0.0.0", port=port)
