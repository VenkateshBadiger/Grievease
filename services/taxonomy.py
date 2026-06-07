DEPARTMENT_BY_CATEGORY = {
    "Electricity": "BESCOM",
    "Water": "BWSSB",
    "Roads/Garbage": "BBMP",
}


SUBCATEGORY_BY_DEPARTMENT = {
    "BESCOM": ["outage", "billing", "meter", "voltage", "streetlight", "new_connection"],
    "BWSSB": ["no_supply", "low_pressure", "leak", "sewage_overflow", "billing", "quality"],
    "BBMP": ["pothole", "road_damage", "garbage", "drain_block", "street_vending", "tree_fall"],
}


SUBCATEGORY_KEYWORDS = {
    "outage": ["power cut", "no electricity", "no power", "outage"],
    "billing": ["bill", "billing", "charged", "amount", "overcharged"],
    "meter": ["meter", "rr number", "reading"],
    "voltage": ["low voltage", "high voltage", "fluctuation", "voltage"],
    "streetlight": ["streetlight", "street light", "pole light"],
    "new_connection": ["new connection", "new meter", "transfer connection"],
    "no_supply": ["no water", "water not coming", "dry taps"],
    "low_pressure": ["low pressure", "slow water"],
    "leak": ["leak", "leakage", "burst pipe", "pipeline break"],
    "sewage_overflow": ["sewage", "overflow", "drainage water"],
    "quality": ["dirty water", "contaminated", "smell", "muddy water"],
    "pothole": ["pothole", "road hole", "crater"],
    "road_damage": ["road damaged", "road broken", "bad road"],
    "garbage": ["garbage", "waste", "trash", "not collected"],
    "drain_block": ["drain blocked", "clogged drain", "drain choke"],
    "street_vending": ["encroachment", "street vendor blockage"],
    "tree_fall": ["tree fallen", "tree branch", "fallen tree"],
}


SUBCATEGORY_TO_COMPLAINT_TYPE = {
    "outage": "Electricity supply interruption grievance",
    "billing": "Billing and payment grievance",
    "meter": "Meter and account verification grievance",
    "voltage": "Voltage fluctuation grievance",
    "streetlight": "Streetlight repair grievance",
    "new_connection": "New electricity connection grievance",
    "no_supply": "No water supply grievance",
    "low_pressure": "Low water pressure grievance",
    "leak": "Water leakage grievance",
    "sewage_overflow": "Sewage overflow grievance",
    "quality": "Water quality grievance",
    "pothole": "Pothole grievance",
    "road_damage": "Road damage grievance",
    "garbage": "Garbage clearance grievance",
    "drain_block": "Drain blockage grievance",
    "street_vending": "Street obstruction grievance",
    "tree_fall": "Tree fall hazard grievance",
}


def infer_subcategory(problem_text, department):
    lower = (problem_text or "").lower()
    allowed = SUBCATEGORY_BY_DEPARTMENT.get(department, [])

    for subcategory in allowed:
        keywords = SUBCATEGORY_KEYWORDS.get(subcategory, [])
        if any(keyword in lower for keyword in keywords):
            return subcategory

    return allowed[0] if allowed else "general"

