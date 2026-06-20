"""
PDF extraction service using pdfplumber (open source).
Extracts structured patient data fields from clinical PDF documents.
"""

import re
from pathlib import Path
from typing import Optional

import pdfplumber


def extract_text_from_pdf(pdf_path: str) -> str:
    """Return all text from a PDF file, page by page."""
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def _find(pattern: str, text: str, group: int = 1, flags: int = re.IGNORECASE) -> Optional[str]:
    m = re.search(pattern, text, flags)
    if m:
        return m.group(group).strip()
    return None


def _find_list(header_pattern: str, stop_pattern: str, text: str) -> list[str]:
    """Extract a bullet/numbered list between a header and the next section."""
    m = re.search(header_pattern, text, re.IGNORECASE)
    if not m:
        return []
    section = text[m.end():]
    stop = re.search(stop_pattern, section, re.IGNORECASE)
    if stop:
        section = section[: stop.start()]
    items = []
    for line in section.splitlines():
        line = line.strip()
        # Strip leading list markers like "1." "2." "-" "*"
        line = re.sub(r"^\d+\.\s*", "", line)
        line = re.sub(r"^[-*•]\s*", "", line)
        if line and len(line) > 3:
            items.append(line)
    return items


def parse_patient_data(text: str, filename: str = "") -> dict:
    """
    Parse raw PDF text into a structured dict that maps to our DB models.
    Handles both Cynthia-style synthetic records and real EHR exports.
    """
    data: dict = {
        "source_pdf_filename": filename,
        "raw_pdf_text": text,
    }

    # ---- Demographics -------------------------------------------------------
    # Name: "Patient Name: Braun, Rupert Daniel" or "PORTER, STEPHEN D"
    name_raw = _find(r"Patient Name:\s*([^\n]+)", text)
    if not name_raw:
        name_raw = _find(r"^([A-Z]+,\s*[A-Z ]+)\s+DOB", text, flags=re.MULTILINE)
    if name_raw:
        parts = [p.strip() for p in name_raw.replace(",", " ").split() if p.strip()]
        data["last_name"] = parts[0] if parts else ""
        data["first_name"] = " ".join(parts[1:]) if len(parts) > 1 else ""

    data["mrn"] = (
        _find(r"MRN[:\s]+([A-Z0-9]+)", text)
        or _find(r"Medical Record Number[:\s]+([A-Z0-9]+)", text)
        or f"UNKNOWN_{abs(hash(text[:100])) % 100000}"
    )

    data["date_of_birth"] = (
        _find(r"DOB[:/]\s*([\d\-/]+)", text)
        or _find(r"Date of Birth[:\s]+([\d\-/]+)", text)
    )

    age_str = _find(r"Age[:\s]+(\d+)", text)
    data["age"] = int(age_str) if age_str and age_str.isdigit() else None

    data["gender"] = _find(r"Gender[:\s]+(male|female|M|F|non-binary)", text, flags=re.IGNORECASE)
    if data.get("gender"):
        g = data["gender"].lower()
        data["gender"] = "male" if g in ("m", "male") else "female" if g in ("f", "female") else g

    data["blood_type"] = _find(r"[Bb]lood [Tt]ype[:\s]+([ABO]{1,2}[+-]?)", text)

    data["address"] = _find(r"Address[:\s]+([^\n]+)", text)
    data["city"] = _find(r"City[:\s]+([^\n]+)", text)
    data["state"] = _find(r"State[:\s]+([A-Z]{2})", text)
    data["zip_code"] = _find(r"ZIP[:\s]+(\d{5}(?:-\d{4})?)", text)
    data["phone"] = _find(r"Phone[:\s]+([\d\-\(\) ]+)", text)

    # Emergency contact
    data["emergency_contact_name"] = _find(r"(?:Emergency Contact\s*)?Name[:\s]+([^\n]+)", text)
    data["emergency_contact_relation"] = _find(r"Relation(?:ship)?[:\s]+([^\n]+)", text)
    data["emergency_contact_phone"] = _find(r"(?:Emergency Contact\s*)?Phone[:\s]+([\d\-\(\) ]+)", text)

    # ---- Vitals -------------------------------------------------------------
    vitals: dict = {}
    bp = _find(r"Blood Pressure[:\s]+([\d/]+)\s*mmHg", text)
    if bp and "/" in bp:
        sys_v, dia_v = bp.split("/", 1)
        vitals["blood_pressure_systolic"] = int(sys_v) if sys_v.isdigit() else None
        vitals["blood_pressure_diastolic"] = int(dia_v) if dia_v.isdigit() else None
    hr = _find(r"Heart Rate[:\s]+(\d+)", text)
    vitals["heart_rate"] = int(hr) if hr and hr.isdigit() else None
    rr = _find(r"Respiratory Rate[:\s]+(\d+)", text)
    vitals["respiratory_rate"] = int(rr) if rr and rr.isdigit() else None
    temp = _find(r"Temperature[:\s]+([\d.]+)\s*°?C", text)
    vitals["temperature_celsius"] = float(temp) if temp else None
    spo2 = _find(r"Oxygen Saturation[:\s]+([\d.]+)\s*%", text)
    vitals["oxygen_saturation"] = float(spo2) if spo2 else None
    data["vitals"] = vitals

    # ---- Diagnoses ----------------------------------------------------------
    diagnoses = []
    primary = _find(r"Primary Diagnosis\s*\n+([^\n]+)", text)
    if primary:
        diagnoses.append({"diagnosis_type": "primary", "description": primary, "is_active": True})

    secondary_block = _find(r"Secondary Diagnoses\s*\n((?:\d+\.[^\n]+\n?)+)", text)
    if secondary_block:
        for item in re.findall(r"\d+\.\s*([^\n]+)", secondary_block):
            diagnoses.append({"diagnosis_type": "secondary", "description": item.strip(), "is_active": True})

    data["diagnoses"] = diagnoses

    # ---- Medications --------------------------------------------------------
    medications = []
    med_section = re.search(r"Medications?\s*\n(.*?)(?:\n[A-Z][a-z]+ History|\Z)", text, re.DOTALL | re.IGNORECASE)
    if med_section:
        for line in med_section.group(1).splitlines():
            line = line.strip()
            if not line or len(line) < 5:
                continue
            # Skip obvious non-medication lines
            if re.match(r"^(Family|Social|Past|Preventive|Vaccinations|Last|Annual)", line, re.IGNORECASE):
                continue
            med_match = re.match(r"([A-Za-z][\w\s\-]+?)\s+([\d.]+\s*mg.*)", line)
            if med_match:
                medications.append({
                    "name": med_match.group(1).strip(),
                    "dosage": med_match.group(2).strip(),
                    "is_current": True,
                })
            elif re.search(r"\d+\s*mg|\bIV\b|\bPO\b|\bdaily\b|\bweekly\b", line, re.IGNORECASE):
                medications.append({"name": line, "dosage": "", "is_current": True})
    data["medications"] = medications

    # ---- Allergies ----------------------------------------------------------
    allergies = []
    allergy_section = re.search(r"Allergies?\s*\n(.*?)(?:\n[A-Z][a-z]+ (?:History|Medications|Care)|\Z)", text, re.DOTALL | re.IGNORECASE)
    if allergy_section:
        for line in allergy_section.group(1).splitlines():
            line = line.strip()
            if not line or len(line) < 3:
                continue
            if re.match(r"^(No known|NKDA)", line, re.IGNORECASE):
                allergies.append({"allergen": "NKDA", "reaction": None, "severity": "none"})
                break
            # "Penicillin (mild rash)"
            am = re.match(r"([^(]+)\s*\(([^)]+)\)", line)
            if am:
                allergies.append({"allergen": am.group(1).strip(), "reaction": am.group(2).strip()})
            else:
                allergies.append({"allergen": line})
    data["allergies"] = allergies

    # ---- Medical history ----------------------------------------------------
    history: dict = {}
    history["chronic_conditions"] = _find_list(r"Chronic Conditions?\s*\n", r"\n(?:Past Illnesses|Surgeries|Hospitaliz)", text)
    history["past_illnesses"] = _find_list(r"Past Illnesses?\s*\n", r"\n(?:Surgeries|Hospitaliz|Allergies)", text)
    history["surgeries"] = _find_list(r"Surgeries?\s*\n", r"\n(?:Hospitaliz|Allergies|Medications)", text)
    history["hospitalizations"] = _find_list(r"Hospitalizations?\s*\n", r"\n(?:Allergies|Medications|Family)", text)
    history["chief_complaint"] = _find(r"Chief Complaint\s*\n([^\n]+)", text)
    history["history_of_present_illness"] = _find(r"History Of Present Illness\s*\n(.*?)(?=\nAssessment|\nPhysical|\nPlan)", text, flags=re.DOTALL | re.IGNORECASE)

    # Family history — capture relation: conditions pairs
    family: dict = {}
    fam_section = re.search(r"Family History\s*\n(.*?)(?=\nSocial History|\nPhysical|\Z)", text, re.DOTALL | re.IGNORECASE)
    if fam_section:
        for m in re.finditer(r"(Father|Mother|Brother|Sister|Sibling[s]?|Son|Daughter|Child[ren]*)\s*\n?([^\n]+)", fam_section.group(1), re.IGNORECASE):
            family[m.group(1).lower()] = m.group(2).strip()
    history["family_history"] = family

    data["medical_history"] = history

    # ---- Social history -----------------------------------------------------
    social: dict = {}
    social["occupation"] = _find(r"Occupation\s+([^\n]+)", text)
    social["marital_status"] = _find(r"Marital Status\s+([^\n]+)", text)
    social["smoking_status"] = _find(r"Smoking\s+([^\n]+)", text)
    social["alcohol_use"] = _find(r"Alcohol\s+([^\n]+)", text)
    social["drug_use"] = _find(r"(?:Drug|Substance)\s+([^\n]+)", text)
    social["exercise_habits"] = _find(r"Exercise\s+([^\n]+)", text)
    data["social_history"] = social

    return data
