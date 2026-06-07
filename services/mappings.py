DEPARTMENT_BY_CATEGORY = {
    "Electricity": {
        "department": "BESCOM",
        "website": "https://bescom.karnataka.gov.in/",
        "office_name": "BESCOM Corporate Office / Nearest O&M Sub-Division",
        "office_location": "K.R. Circle, Bengaluru - 560001",
        "office_note": "Start with the nearest BESCOM subdivision for the locality. If you are unsure, use the BESCOM main portal or helpline and quote your exact address.",
        "office_phone": "1912",
        "office_helpline": "1912",
        "office_email": "customercare@bescom.in",
        "complaint_type": "Electricity supply or billing grievance",
        "urgency": "Medium",
        "tutorial_slug": "bescom",
        "tutorial_available": False,
        "tutorial_title": "BESCOM Complaint Portal Walkthrough",
        "documents": [
            {
                "name": "Aadhaar card or any government ID",
                "purpose": "Helps establish the identity of the complainant.",
                "mandatory": "Usually useful",
            },
            {
                "name": "Latest electricity bill",
                "purpose": "Needed for consumer number, account details, and billing reference.",
                "mandatory": "Recommended",
            },
            {
                "name": "Previous electricity bill",
                "purpose": "Useful when you are reporting sudden bill increase or repeated billing errors.",
                "mandatory": "Recommended for billing cases",
            },
            {
                "name": "Consumer ID / RR number / account number",
                "purpose": "Allows BESCOM to identify the exact service connection quickly.",
                "mandatory": "Important",
            },
            {
                "name": "Photo of the meter or affected electrical point",
                "purpose": "Useful for meter issues, streetlight complaints, or visible equipment damage.",
                "mandatory": "If available",
            },
            {
                "name": "Address proof or tenancy proof",
                "purpose": "Useful when the complaint depends on the service address or local jurisdiction.",
                "mandatory": "If asked",
            },
        ],
    },
    "Water": {
        "department": "BWSSB",
        "website": "https://bwssb.karnataka.gov.in/",
        "office_name": "BWSSB Cauvery Bhavan / Relevant Maintenance Division",
        "office_location": "Cauvery Bhavan, Kempegowda Road, Bengaluru - 560009",
        "office_note": "Water and sewage complaints are often handled by the relevant maintenance division for the area. Use the locality and nearest landmark while filing.",
        "office_phone": "1916",
        "office_helpline": "1916",
        "office_email": "cm@bwssb.kar.nic.in",
        "complaint_type": "Water supply, pipeline, leakage, or sewage grievance",
        "urgency": "Medium",
        "tutorial_slug": "bwssb",
        "tutorial_available": False,
        "tutorial_title": "BWSSB Complaint Portal Walkthrough",
        "documents": [
            {
                "name": "Aadhaar card or any government ID",
                "purpose": "Useful to identify the complainant.",
                "mandatory": "Usually useful",
            },
            {
                "name": "Recent water bill",
                "purpose": "Helps show connection details, bill number, and consumer reference.",
                "mandatory": "Recommended",
            },
            {
                "name": "Photo or short video of leakage / overflow / broken pipeline",
                "purpose": "Shows the exact problem and helps the department assess urgency.",
                "mandatory": "Strongly recommended",
            },
            {
                "name": "Exact address with landmark",
                "purpose": "Very important for field staff to locate the issue quickly.",
                "mandatory": "Important",
            },
            {
                "name": "Proof of residence such as Aadhaar, rental agreement, or utility bill",
                "purpose": "Useful if the issue is connected to your residence or service area.",
                "mandatory": "If asked",
            },
            {
                "name": "Previous complaint number, if any",
                "purpose": "Helps in follow-up or escalation if the issue is recurring.",
                "mandatory": "If available",
            },
        ],
    },
    "Roads/Garbage": {
        "department": "BBMP",
        "website": "https://bbmp.gov.in/",
        "office_name": "BBMP Head Office / Concerned Zonal Office",
        "office_location": "N.R. Square, Bengaluru - 560002",
        "office_note": "Roads and solid waste complaints are often handled through the relevant BBMP zone. Mention ward, locality, and a nearby landmark wherever possible.",
        "office_phone": "1533",
        "office_helpline": "1533",
        "office_email": "contact.central@bbmp.gov.in",
        "complaint_type": "Road, pothole, street sanitation, or garbage grievance",
        "urgency": "Medium",
        "tutorial_slug": "bbmp",
        "tutorial_available": False,
        "tutorial_title": "BBMP Grievance Tutorial",
        "documents": [
            {
                "name": "Aadhaar card or any government ID",
                "purpose": "Useful for complainant identification.",
                "mandatory": "Usually useful",
            },
            {
                "name": "Photographs of the road, pothole, garbage pile, or civic issue",
                "purpose": "Shows the issue clearly and helps field officers verify the complaint.",
                "mandatory": "Strongly recommended",
            },
            {
                "name": "Exact location with ward, street name, and nearby landmark",
                "purpose": "Critical for assigning the complaint to the correct BBMP zone or ward team.",
                "mandatory": "Important",
            },
            {
                "name": "Short written timeline of the issue",
                "purpose": "Useful when the issue is recurring or has been ignored for many days.",
                "mandatory": "Recommended",
            },
            {
                "name": "Previous complaint number, if any",
                "purpose": "Helps in escalation or repeated follow-up.",
                "mandatory": "If available",
            },
        ],
    },
}


CATEGORY_KEYWORDS = {
    "Electricity": [
        "electricity",
        "power",
        "current",
        "bill",
        "meter",
        "voltage",
        "transformer",
        "streetlight",
        "street light",
    ],
    "Water": [
        "water",
        "pipeline",
        "tap",
        "drainage",
        "sewage",
        "leakage",
        "leak",
        "supply",
    ],
    "Roads/Garbage": [
        "road",
        "garbage",
        "waste",
        "pothole",
        "street",
        "drain",
        "sanitation",
        "cleaning",
        "bbmp",
    ],
}


QUICK_SERVICE_MAP = {
    "electricity": "Electricity",
    "water": "Water",
    "municipality": "Roads/Garbage",
}


def match_category(problem_text):
    # Simple keyword matching is enough for this demo version.
    text = problem_text.lower()

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return category

    return "Roads/Garbage"


def get_department_details(category):
    return DEPARTMENT_BY_CATEGORY.get(category, DEPARTMENT_BY_CATEGORY["Roads/Garbage"])


def get_tutorial_by_slug(slug):
    for info in DEPARTMENT_BY_CATEGORY.values():
        if info["tutorial_slug"] == slug:
            return {
                "department": info["department"],
                "title": info["tutorial_title"],
                "available": info["tutorial_available"],
                "website": info["website"],
            }
    return None


def get_quick_service_category(service_name):
    if not service_name:
        return None
    return QUICK_SERVICE_MAP.get(service_name.lower())
