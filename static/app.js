const form = document.getElementById("grievance-form");
const statusLookupForm = document.getElementById("status-lookup-form");
const publicBoardRoot = document.getElementById("public-board-root");

if (form) {
    const submitButton = document.getElementById("submit-btn");
    const saveButton = document.getElementById("save-btn");
    const statusText = document.getElementById("status-text");
    const chatOutput = document.getElementById("chat-output");
    const problemInput = document.getElementById("problem");
    const locationInput = document.getElementById("location");
    const preferredLanguageInput = document.getElementById("preferred-language");
    const imageInput = document.getElementById("issue-image");
    const publicCheckbox = document.getElementById("is-public");
    const downloadPdfButton = document.getElementById("download-pdf-btn");
    const downloadPdfNote = document.getElementById("download-pdf-note");
    const pdfAttachmentsInput = document.getElementById("pdf-attachments");
    const pdfAttachmentsList = document.getElementById("pdf-attachments-list");
    const pdfAttachmentsLabel = document.getElementById("pdf-attachments-label");
    let lastGeneratedPayload = null;
    let lastGeneratedResult = null;

    const fields = {
        userProblem: document.getElementById("user-problem"),
        category: document.getElementById("category"),
        complaintType: document.getElementById("complaint-type"),
        urgency: document.getElementById("urgency"),
        department: document.getElementById("department"),
        subCategory: document.getElementById("sub-category"),
        languageDetected: document.getElementById("language-detected"),
        outputLanguage: document.getElementById("output-language"),
        qualityScore: document.getElementById("quality-score"),
        eta: document.getElementById("eta-days"),
        duplicateStatus: document.getElementById("duplicate-status"),
        officeName: document.getElementById("office-name"),
        officeLocation: document.getElementById("office-location"),
        officePhone: document.getElementById("office-phone"),
        officeEmail: document.getElementById("office-email"),
        officeNote: document.getElementById("office-note"),
        complaintSubject: document.getElementById("complaint-subject"),
        summary: document.getElementById("summary"),
        complaint: document.getElementById("complaint"),
        documents: document.getElementById("documents"),
        steps: document.getElementById("steps"),
        tips: document.getElementById("tips"),
        websiteButton: document.getElementById("website-button"),
        tutorialButton: document.getElementById("tutorial-button"),
        tutorialNote: document.getElementById("tutorial-note"),
        qualityFeedback: document.getElementById("quality-feedback"),
    };

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        const payload = buildPayload();
        if (!payload.get("problem") || !payload.get("location")) {
            statusText.textContent = "Please fill in both the problem and the location.";
            return;
        }

        fields.userProblem.textContent = payload.get("problem");
        chatOutput.classList.remove("hidden");
        submitButton.disabled = true;
        submitButton.textContent = "Analysing…";
        statusText.textContent = "Running AI grievance analysis — this may take a few seconds.";
        statusText.className = "form-note";

        try {
            const response = await fetch("/generate", {
                method: "POST",
                body: payload,
            });
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || "Something went wrong.");
            }
            lastGeneratedPayload = payload;
            lastGeneratedResult = data;
            renderResponse(data);
            statusText.textContent = "Draft generated. Review the output below, then click Submit Grievance.";
            statusText.className = "form-note is-success";
            saveButton.disabled = false;
        } catch (error) {
            statusText.textContent = error.message;
            statusText.className = "form-note is-warning";
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = "Generate Draft";
        }
    });

    if (saveButton) {
        saveButton.addEventListener("click", async () => {
            const payload = lastGeneratedPayload || buildPayload();
            if (!payload.get("problem") || !payload.get("location")) {
                statusText.textContent = "Please generate a draft or enter required fields first.";
                return;
            }
            saveButton.disabled = true;
            saveButton.textContent = "Submitting...";
            statusText.textContent = "Saving complaint and creating complaint ID...";

            try {
                payload.set("is_public", publicCheckbox.checked ? "true" : "false");
                const response = await fetch("/api/complaints", {
                    method: "POST",
                    body: payload,
                });
                const data = await response.json();
                if (!response.ok) {
                    throw new Error(data.error || "Failed to submit complaint.");
                }
                statusText.textContent = `Complaint submitted successfully. Complaint ID: ${data.complaint_id}`;
                lastGeneratedResult = data;
                renderResponse(data);
            } catch (error) {
                statusText.textContent = error.message;
            } finally {
                saveButton.disabled = false;
                saveButton.textContent = "Submit Grievance";
            }
        });
    }

    document.querySelectorAll(".quick-service").forEach((button) => {
        button.addEventListener("click", () => {
            problemInput.value = button.dataset.problem || "";
            locationInput.value = button.dataset.location || "";
            problemInput.focus();
        });
    });

    async function hydrateLocationHints(value) {
        const datalist = document.getElementById("location-suggestions");
        if (!datalist || value.length < 2) return;
        const response = await fetch(`/api/locations/search?q=${encodeURIComponent(value)}`);
        if (!response.ok) return;
        const data = await response.json();
        datalist.innerHTML = "";
        data.forEach((item) => {
            const option = document.createElement("option");
            option.value = item.name_en;
            datalist.appendChild(option);
        });
    }

    locationInput.addEventListener("input", (event) => {
        hydrateLocationHints(event.target.value).catch(() => null);
    });

    if (imageInput) {
        imageInput.addEventListener("change", () => {
            const label = document.getElementById("file-label-text");
            if (label) {
                label.textContent = imageInput.files[0] ? imageInput.files[0].name : "Upload photo (PNG, JPG, WebP)";
            }
        });
    }

    if (pdfAttachmentsInput) {
        pdfAttachmentsInput.addEventListener("change", () => {
            updateAttachmentList();
        });
    }

    if (downloadPdfButton) {
        downloadPdfButton.addEventListener("click", () => {
            downloadComplaintPdf().catch((error) => {
                if (downloadPdfNote) {
                    downloadPdfNote.textContent = error.message;
                    downloadPdfNote.className = "form-note is-warning";
                }
            });
        });
    }

    function updateAttachmentList() {
        if (!pdfAttachmentsList || !pdfAttachmentsInput) return;
        pdfAttachmentsList.innerHTML = "";
        const files = Array.from(pdfAttachmentsInput.files || []);
        if (pdfAttachmentsLabel) {
            pdfAttachmentsLabel.textContent = files.length
                ? `${files.length} file(s) selected`
                : "Add PDF or images (max 8 files, 8 MB each)";
        }
        files.forEach((file) => {
            const item = document.createElement("li");
            const sizeKb = Math.max(1, Math.round(file.size / 1024));
            item.textContent = `${file.name} (${sizeKb} KB)`;
            pdfAttachmentsList.appendChild(item);
        });
    }

    async function downloadComplaintPdf() {
        if (!lastGeneratedResult) {
            throw new Error("Generate a complaint draft before downloading the PDF.");
        }

        const payload = buildPdfDownloadPayload(lastGeneratedResult);
        downloadPdfButton.disabled = true;
        downloadPdfButton.textContent = "Preparing PDF…";
        if (downloadPdfNote) {
            downloadPdfNote.textContent = "Building your submission PDF…";
            downloadPdfNote.className = "form-note";
        }

        try {
            const response = await fetch("/api/complaints/download-pdf", {
                method: "POST",
                body: payload,
            });

            if (!response.ok) {
                let message = "Could not download PDF.";
                try {
                    const data = await response.json();
                    message = data.error || message;
                } catch (_) {
                    /* response may not be JSON */
                }
                throw new Error(message);
            }

            const blob = await response.blob();
            const disposition = response.headers.get("Content-Disposition") || "";
            const match = disposition.match(/filename="?([^";]+)"?/i);
            const filename = match ? match[1] : "grievance-complaint.pdf";
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            link.remove();
            URL.revokeObjectURL(url);

            if (downloadPdfNote) {
                downloadPdfNote.textContent = "PDF downloaded. Attach any extra originals if the portal asks for separate files.";
                downloadPdfNote.className = "form-note is-success";
            }
        } finally {
            downloadPdfButton.disabled = !lastGeneratedResult;
            downloadPdfButton.textContent = "Download Complaint PDF";
        }
    }

    function buildPdfDownloadPayload(data) {
        const payload = new FormData();
        payload.set("complaint_subject", data.complaint_subject || "");
        payload.set("complaint", data.complaint || "");
        payload.set("complaint_body", data.complaint_body || "");
        if (data.complaint_letter) {
            payload.set("complaint_letter_json", JSON.stringify(data.complaint_letter));
        }
        payload.set("summary", data.summary || "");
        payload.set("department", data.department || "");
        payload.set("category", data.category || "");
        payload.set("sub_category", data.sub_category || "");
        payload.set("location", data.location || "");
        payload.set("office_name", data.office_name || "");
        payload.set("office_location", data.office_location || "");
        payload.set("office_phone", data.office_phone || "");
        payload.set("office_email", data.office_email || "");
        payload.set("office_helpline", data.office_helpline || "");
        payload.set("urgency", data.urgency || "");
        payload.set("steps_json", JSON.stringify(normalizeSteps(data)));
        payload.set("tips_json", JSON.stringify(normalizeTips(data)));

        if (pdfAttachmentsInput && pdfAttachmentsInput.files) {
            Array.from(pdfAttachmentsInput.files).forEach((file) => {
                payload.append("attachments", file);
            });
        }

        if (imageInput && imageInput.files && imageInput.files[0]) {
            payload.append("attachments", imageInput.files[0], imageInput.files[0].name || "issue-photo.jpg");
        }

        return payload;
    }

    function buildPayload() {
        const payload = new FormData();
        payload.set("problem", problemInput.value.trim());
        payload.set("location", locationInput.value.trim());
        payload.set("preferred_language", preferredLanguageInput.value || "en");
        payload.set("is_public", publicCheckbox.checked ? "true" : "false");
        if (imageInput.files && imageInput.files[0]) {
            payload.set("image", imageInput.files[0]);
        }
        return payload;
    }

    const OUTPUT_LANGUAGE_NAMES = {
        en: "English",
        hi: "Hindi",
        kn: "Kannada",
    };

    function renderResponse(data) {
        fields.category.textContent = data.category || "-";
        fields.complaintType.textContent = data.complaint_type || "-";
        fields.urgency.textContent = data.urgency || "-";
        fields.department.textContent = data.department || "-";
        fields.subCategory.textContent = data.sub_category || "-";
        fields.languageDetected.textContent = formatLanguageCode(data.language_detected);
        if (fields.outputLanguage) {
            fields.outputLanguage.textContent = formatLanguageCode(
                data.preferred_language || preferredLanguageInput?.value || "en"
            );
        }
        fields.qualityScore.textContent = data.quality_score != null ? `${data.quality_score}/100` : "-";
        fields.eta.textContent = data.predicted_resolution_days ? `${data.predicted_resolution_days} days` : "-";
        fields.duplicateStatus.textContent = data.duplicate_status || "-";
        fields.officeName.textContent = data.office_name || "-";
        fields.officeLocation.textContent = data.office_location || "-";
        fields.officePhone.textContent = formatOfficePhone(data);
        fields.officeEmail.textContent = formatOfficeEmail(data);
        fields.officeNote.textContent = formatOfficeNote(data);
        fields.complaintSubject.textContent = data.complaint_subject || "Complaint summary";
        fields.summary.textContent = data.summary || "-";
        renderComplaintLetter(data);
        fields.qualityFeedback.textContent = (data.quality_feedback || []).join(" | ") || "No quality gaps detected.";

        fields.websiteButton.href = data.website || "#";
        fields.tutorialButton.href = `/tutorial/${data.tutorial_slug || ""}?sub_category=${encodeURIComponent(data.sub_category || "")}&q=${encodeURIComponent(data.problem_en || data.problem_original || "")}`;
        fields.tutorialNote.textContent = data.tutorial_available
            ? "Grounded tutorial steps are available."
            : "Tutorial data is not available yet for this case.";

        renderDocuments(fields.documents, data.documents);
        renderList(fields.steps, normalizeSteps(data), true);
        renderList(fields.tips, normalizeTips(data), false);

        if (downloadPdfButton) {
            downloadPdfButton.disabled = !(data.complaint && data.complaint.trim());
        }
        if (downloadPdfNote && data.complaint && data.complaint.trim()) {
            downloadPdfNote.textContent = "Add optional documents above, then download your submission-ready PDF.";
            downloadPdfNote.className = "form-note";
        }
    }

    function formatLanguageCode(code) {
        return OUTPUT_LANGUAGE_NAMES[code] || code || "-";
    }

    function renderComplaintLetter(data) {
        const letter = data.complaint_letter;
        const bodyEl = fields.complaint;
        if (!bodyEl) return;

        if (!letter) {
            bodyEl.textContent = data.complaint || "No complaint returned.";
            return;
        }

        const setText = (id, value) => {
            const el = document.getElementById(id);
            if (el) el.textContent = value || "—";
        };

        const labels = letter.labels || {};
        setText("letter-label-to", `${labels.to || "To"}:`);
        setText("letter-label-from", `${labels.from || "From"}:`);
        setText("letter-label-date", `${labels.date || "Date"}:`);
        setText("letter-label-subject", `${labels.subject || "Subject"}:`);

        setText("letter-to", letter.to);
        setText("letter-from", letter.from);
        setText("letter-date", letter.date);
        setText("letter-subject-inline", letter.subject);
        setText("letter-salutation", letter.salutation);
        setText("letter-closing", letter.closing);
        setText("letter-signature", letter.signature);

        bodyEl.textContent = letter.body || data.complaint_body || "No complaint body returned.";
    }

    function formatOfficePhone(data) {
        const helpline = data.office_helpline;
        const phone = data.office_phone;
        if (helpline && phone && helpline !== phone) {
            return `Helpline: ${helpline} | Office: ${phone}`;
        }
        return helpline || phone || "Contact number not listed — use official portal.";
    }

    function formatOfficeEmail(data) {
        const email = data.office_email;
        if (!email) return "Email not listed — use official portal.";
        return `Email: ${email}`;
    }

    function formatOfficeNote(data) {
        const parts = [];
        if (data.office_note) parts.push(data.office_note);
        if (data.contact_source) parts.push(`Source: ${data.contact_source}`);
        return parts.join(" ") || "-";
    }

    function normalizeSteps(data) {
        if (Array.isArray(data.steps) && data.steps.length > 0) {
            return data.steps;
        }
        if (Array.isArray(data.tutorial_steps)) {
            return data.tutorial_steps
                .map((item) => (typeof item === "string" ? item : item.text))
                .filter(Boolean);
        }
        return [];
    }

    function normalizeTips(data) {
        if (Array.isArray(data.tips) && data.tips.length > 0) {
            return data.tips;
        }
        return [];
    }

    function renderDocuments(container, items) {
        container.innerHTML = "";
        if (!items || items.length === 0) {
            container.innerHTML = "<div class='doc-tile'><strong>No documents listed.</strong></div>";
            return;
        }
        items.forEach((item) => {
            const card = document.createElement("article");
            card.className = "doc-tile";
            card.innerHTML = `<h4>${item.name || "Document"}</h4><p>${item.purpose || ""}</p><span class="doc-tag">${item.mandatory || ""}</span>`;
            container.appendChild(card);
        });
    }

    function renderList(container, items, ordered) {
        container.innerHTML = "";
        if (!items || items.length === 0) {
            const item = document.createElement("li");
            item.textContent = "No items returned.";
            container.appendChild(item);
            return;
        }
        items.forEach((value) => {
            const item = document.createElement("li");
            item.textContent = value;
            container.appendChild(item);
        });
        if (ordered) container.start = 1;
    }
}

if (statusLookupForm) {
    const resultRoot = document.getElementById("status-result");
    const statusMessage = document.getElementById("status-lookup-message");
    const submissionView = document.getElementById("status-submission-view");
    const submissionContent = document.getElementById("status-submission-content");
    const statusPill = document.querySelector(".status-pill");
    let lastStatusData = null;

    function formatStatusLabel(value) {
        if (!value) return "Submitted";
        return value.charAt(0).toUpperCase() + value.slice(1).replace(/_/g, " ");
    }

    function renderSubmissionView(data) {
        if (!submissionContent || !submissionView) return;

        const view = submissionView.value;
        let text = "";
        let isLetter = false;

        if (view === "query") {
            const location = data.location_raw ? `\n\nLocation: ${data.location_raw}` : "";
            const problem = data.problem_original || data.problem_en || "";
            text = problem ? `${problem.trim()}${location}` : "No original description stored.";
        } else if (view === "summary") {
            text = data.summary || "No summary stored.";
        } else if (view === "letter") {
            text = data.complaint || "No complaint letter stored.";
            isLetter = true;
        }

        submissionContent.textContent = text;
        submissionContent.classList.toggle("is-letter", isLetter);
    }

    if (submissionView) {
        submissionView.addEventListener("change", () => {
            if (lastStatusData) renderSubmissionView(lastStatusData);
        });
    }

    statusLookupForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const complaintId = document.getElementById("status-complaint-id").value.trim();
        if (!complaintId) {
            statusMessage.textContent = "Enter a complaint ID.";
            return;
        }
        statusMessage.textContent = "Fetching complaint status...";
        resultRoot.classList.add("hidden");
        try {
            const response = await fetch(`/api/complaints/${encodeURIComponent(complaintId)}`);
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Complaint not found.");

            lastStatusData = data;
            resultRoot.classList.remove("hidden");

            document.getElementById("status-subject").textContent = data.complaint_subject || "-";
            const metaParts = [data.department, data.sub_category, data.urgency];
            if (data.created_at) {
                const submitted = new Date(data.created_at).toLocaleString();
                metaParts.push(`Submitted ${submitted}`);
            }
            document.getElementById("status-meta").textContent = metaParts.filter(Boolean).join(" · ");
            document.getElementById("status-id").textContent = data.id;
            document.getElementById("status-department").textContent = data.department;
            document.getElementById("status-prediction").textContent = `${data.predicted_resolution_days} days`;
            document.getElementById("status-quality").textContent = `${data.quality_score}/100`;

            if (statusPill) {
                const statusText = formatStatusLabel(data.status);
                statusPill.textContent = `● ${statusText}`;
                statusPill.setAttribute("aria-label", `Current status: ${statusText}`);
            }

            const contactParts = [data.office_name, data.office_location];
            if (data.office_phone || data.office_helpline) {
                contactParts.push(`Phone: ${data.office_helpline || data.office_phone}`);
            }
            if (data.office_email) contactParts.push(`Email: ${data.office_email}`);
            document.getElementById("status-office").textContent = contactParts.filter(Boolean).join(" | ");

            if (submissionView) submissionView.value = "query";
            renderSubmissionView(data);

            statusMessage.textContent = "Status loaded successfully.";
            statusMessage.className = "form-note is-success";
        } catch (error) {
            lastStatusData = null;
            statusMessage.textContent = error.message;
            statusMessage.className = "form-note is-warning";
        }
    });
}

if (publicBoardRoot) {
    const listRoot = document.getElementById("public-list");
    const filterForm = document.getElementById("public-filter-form");

    const loadPublic = async () => {
        const params = new URLSearchParams(new FormData(filterForm));
        const response = await fetch(`/api/complaints/public?${params.toString()}`);
        const data = await response.json();
        listRoot.innerHTML = "";
        if (!Array.isArray(data) || data.length === 0) {
            listRoot.innerHTML = "<p class='muted-copy'>No public grievances found for this filter.</p>";
            return;
        }
        data.forEach((item) => {
            const card = document.createElement("article");
            card.className = "structured-card";
            card.setAttribute("role", "listitem");
            card.innerHTML = `
                <div class="section-eyebrow">${item.department} · ${item.sub_category}</div>
                <h3>${item.summary}</h3>
                <p class="muted-copy">Urgency: ${item.urgency} &nbsp;|&nbsp; Ward: ${item.ward || "N/A"} &nbsp;|&nbsp; ETA: ${item.predicted_resolution_days} days</p>
                <p class="muted-copy" style="margin-top:4px">Status: ${item.status} &nbsp;|&nbsp; ID: <code style="font-size:.82em">${item.id}</code></p>
            `;
            listRoot.appendChild(card);
        });
    };

    filterForm.addEventListener("submit", (event) => {
        event.preventDefault();
        loadPublic().catch(() => null);
    });
    loadPublic().catch(() => null);
}
