import json
import os
from pathlib import Path
from urllib.parse import urlparse

import pymupdf
from dotenv import load_dotenv
from google import genai
from google.genai import types
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool


# Load the Gemini API key from backend/.env
load_dotenv(Path(__file__).with_name(".env"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

app = FastAPI(title="JobProof API", version="1.0.0")

client = (
    genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=60000),
    )
    if GEMINI_API_KEY
    else None
)


# Allow the local React development server to communicate with this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://jobprooffrontend.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


DISCLAIMER = (
    "This assessment identifies potential warning signs. It does not conclusively "
    "prove whether a job offer, company, or recruiter is genuine or fraudulent."
)


# Rule-based checks. These identify phrases in the document; they do not prove fraud.
def detect_suspicious_patterns(text):
    text_lower = text.lower()

    rules = {
        "Payment Requests": {
            "points": 35,
            "description": "The offer contains language requesting payment from the applicant.",
            "keywords": [
                "registration fee", "processing fee", "security deposit",
                "training fee", "application fee", "refundable fee",
                "pay to secure your job", "payment to confirm your job",
                "pay for your interview", "interview fee", "placement fee",
            ],
        },
        "Sensitive Information Requests": {
            "points": 40,
            "description": "The offer may request sensitive personal or financial information.",
            "keywords": [
                "share your otp", "provide your otp", "upi pin", "atm pin",
                "cvv", "card password", "banking password",
                "internet banking password", "share your password",
                "one time password", "debit card pin",
            ],
        },
        "Unrealistic Promises": {
            "points": 20,
            "description": "The offer contains potentially unrealistic salary or employment promises.",
            "keywords": [
                "guaranteed income", "earn money without working",
                "guaranteed high salary", "no experience required high salary",
                "earn thousands daily", "100% job guarantee",
                "assured income", "earn lakhs per month",
            ],
        },
        "Urgency and Pressure": {
            "points": 15,
            "description": "The applicant may be pressured to act or make a payment quickly.",
            "keywords": [
                "act immediately", "limited time offer", "respond immediately",
                "offer expires today", "pay immediately", "urgent payment",
                "within 24 hours", "limited seats", "last chance to apply",
            ],
        },
        "Suspicious Recruitment Practices": {
            "points": 20,
            "description": "The recruitment process may contain unusual or suspicious practices.",
            "keywords": [
                "no interview required", "guaranteed selection",
                "direct joining without interview", "job without interview",
                "instant job confirmation", "selected without interview",
            ],
        },
    }

    detected_issues = []
    risk_score = 0

    for category, details in rules.items():
        matched_keywords = [word for word in details["keywords"] if word in text_lower]
        if matched_keywords:
            risk_score += details["points"]
            detected_issues.append({
                "category": category,
                "points": details["points"],
                "description": details["description"],
                "evidence": matched_keywords,
            })

    risk_score = min(risk_score, 100)
    if risk_score >= 60:
        risk_level = "High"
    elif risk_score >= 25:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "detected_issues": detected_issues,
        "total_indicators": len(detected_issues),
        "disclaimer": DISCLAIMER,
    }


def empty_details():
    return {
        "company": {
            "name": None, "website": None, "email": None, "address": None,
            "registration_id": None, "industry": None,
        },
        "recruiter": {
            "name": None, "designation": None, "email": None,
            "phone": None, "professional_profile": None,
        },
        "document_warning_signs": [],
        "verification_checks": [],
        "verification_note": (
            "These are document-based checks only. No government registry, website, "
            "or professional network has been queried to independently verify identity."
        ),
    }


def get_domain(value):
    if not value:
        return None
    value = value.strip()
    if "@" in value and "://" not in value:
        return value.rsplit("@", 1)[-1].lower().strip(" .>")
    if not value.startswith(("http://", "https://")):
        value = "https://" + value
    try:
        return (urlparse(value).hostname or "").lower().removeprefix("www.") or None
    except Exception:
        return None


def build_verification_checks(details):
    """Create cautious checks from details extracted from the uploaded document."""
    company = details.get("company") or {}
    recruiter = details.get("recruiter") or {}
    checks = []

    company_name = company.get("name")
    company_website = company.get("website")
    company_email = company.get("email")
    recruiter_name = recruiter.get("name")
    recruiter_email = recruiter.get("email")

    if not company_name:
        checks.append({"status": "warning", "title": "Company name not found", "details": "The document did not clearly identify the company name."})
    else:
        checks.append({"status": "info", "title": "Company name extracted", "details": f"The document mentions: {company_name}. This has not been independently verified."})

    if not company_website:
        checks.append({"status": "warning", "title": "Company website not found", "details": "No company website was clearly identified in the document."})
    else:
        checks.append({"status": "info", "title": "Website listed in document", "details": f"Website provided: {company_website}. Its ownership and safety have not been checked."})

    if not company_email:
        checks.append({"status": "warning", "title": "Company email not found", "details": "No company email address was clearly identified."})

    if company_email:
        domain = get_domain(company_email)
        personal_domains = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com", "icloud.com"}
        if domain in personal_domains:
            checks.append({"status": "warning", "title": "Personal email domain", "details": f"The company contact uses {domain}, which is a personal email service rather than a company-specific domain. This is a caution sign, not proof of fraud."})
        elif domain:
            checks.append({"status": "info", "title": "Company email domain identified", "details": f"Email domain found: {domain}. Domain ownership has not been independently verified."})

    website_domain = get_domain(company_website)
    email_domain = get_domain(company_email)
    if website_domain and email_domain and website_domain != email_domain:
        if not (website_domain.endswith("." + email_domain) or email_domain.endswith("." + website_domain)):
            checks.append({"status": "warning", "title": "Website and email domains differ", "details": f"The listed website domain ({website_domain}) and company email domain ({email_domain}) do not match. Some legitimate organisations use different domains, so verify through an official channel."})

    if not recruiter_name:
        checks.append({"status": "warning", "title": "Recruiter name not found", "details": "The document did not clearly identify the recruiter."})
    else:
        checks.append({"status": "info", "title": "Recruiter details extracted", "details": f"Recruiter mentioned: {recruiter_name}. Identity has not been independently verified."})

    if not recruiter_email and not recruiter.get("phone") and not recruiter.get("professional_profile"):
        checks.append({"status": "warning", "title": "Recruiter contact details missing", "details": "No recruiter email, phone number, or professional profile was clearly identified."})

    recruiter_domain = get_domain(recruiter_email)
    if recruiter_domain and website_domain and recruiter_domain != website_domain:
        if recruiter_domain in {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "rediffmail.com", "icloud.com"}:
            checks.append({"status": "warning", "title": "Recruiter uses a personal email", "details": f"The recruiter email uses {recruiter_domain}. Confirm the recruiter's identity independently."})
        elif not (recruiter_domain.endswith("." + website_domain) or website_domain.endswith("." + recruiter_domain)):
            checks.append({"status": "warning", "title": "Recruiter and company domains differ", "details": "The recruiter email domain differs from the listed company website domain. This may be legitimate in some cases, but should be checked."})

    if not checks:
        checks.append({"status": "info", "title": "Basic document checks completed", "details": "No obvious missing-detail warning was identified by these basic checks."})

    details["verification_checks"] = checks
    return details


def make_text_report(details):
    company = details.get("company", {})
    recruiter = details.get("recruiter", {})
    lines = [
        "COMPANY INFORMATION",
        f"Name: {company.get('name') or 'Not found in document'}",
        f"Website: {company.get('website') or 'Not found in document'}",
        f"Email: {company.get('email') or 'Not found in document'}",
        f"Address: {company.get('address') or 'Not found in document'}",
        f"Registration/ID: {company.get('registration_id') or 'Not found in document'}",
        f"Industry: {company.get('industry') or 'Not found in document'}",
        "",
        "RECRUITER INFORMATION",
        f"Name: {recruiter.get('name') or 'Not found in document'}",
        f"Designation: {recruiter.get('designation') or 'Not found in document'}",
        f"Email: {recruiter.get('email') or 'Not found in document'}",
        f"Phone: {recruiter.get('phone') or 'Not found in document'}",
        f"Profile: {recruiter.get('professional_profile') or 'Not found in document'}",
        "",
        "DOCUMENT WARNING SIGNS",
    ]
    warnings = details.get("document_warning_signs") or []
    lines.extend([f"- {item}" for item in warnings] if warnings else ["No additional warning signs were returned by the AI analysis."])
    lines.extend(["", "IMPORTANT: These details were extracted from the uploaded document and have not been independently verified."])
    return "\n".join(lines)


def generate_gemini_analysis(text):
    if not client:
        return {
            "status": "not_configured",
            "report": "Gemini API key is not configured.",
            "details": empty_details(),
        }

    prompt = f"""
You are JobProof, an assistant that analyses job offers for possible recruitment risks.
Read the document and return ONLY valid JSON. Do not use Markdown fences.

DOCUMENT TEXT:
{text[:25000]}

Use exactly this JSON structure:
{{
  "company": {{
    "name": null,
    "website": null,
    "email": null,
    "address": null,
    "registration_id": null,
    "industry": null
  }},
  "recruiter": {{
    "name": null,
    "designation": null,
    "email": null,
    "phone": null,
    "professional_profile": null
  }},
  "document_warning_signs": []
}}

Rules:
- Use null when a detail is not explicitly present or cannot be confidently extracted.
- Do not invent or guess names, addresses, websites, emails, registration IDs or phone numbers.
- Put concise warning-sign strings in document_warning_signs, supported by the document.
- Check for payment requests, OTP/PIN/password/banking requests, unrealistic salary promises,
  pressure tactics, unusual interview/selection processes and inconsistent contact details.
- A detail appearing in the document is NOT proof that it is genuine.
- Do not claim that you checked government records, website ownership, domain registration,
  LinkedIn, or any external source. No external verification is being performed.
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        raw = response.text or "{}"
        parsed = json.loads(raw)
        details = empty_details()
        for section in ("company", "recruiter"):
            if isinstance(parsed.get(section), dict):
                details[section].update(parsed[section])
        warnings = parsed.get("document_warning_signs", [])
        details["document_warning_signs"] = warnings if isinstance(warnings, list) else []
        details = build_verification_checks(details)
        return {
            "status": "success",
            "report": make_text_report(details),
            "details": details,
        }
    except Exception as error:
        return {
            "status": "error",
            "report": "Gemini analysis could not be completed. The rule-based assessment is still available.",
            "details": build_verification_checks(empty_details()),
            "details_message": str(error),
        }


@app.get("/")
def home():
    return {"message": "Welcome to JobProof API", "status": "running"}


@app.get("/health")
def health():
    return {"status": "ok", "gemini_configured": bool(client)}


@app.post("/scan-pdf")
async def scan_pdf(file: UploadFile = File(...)):
    filename = file.filename or "uploaded_file"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size must not exceed 10 MB.")

    try:
        pdf_document = pymupdf.open(stream=contents, filetype="pdf")
        extracted_text = "\n".join(page.get_text() for page in pdf_document)
        page_count = pdf_document.page_count
        pdf_document.close()
    except Exception:
        raise HTTPException(status_code=400, detail="Unable to read this PDF file.")

    if not extracted_text.strip():
        raise HTTPException(status_code=400, detail="No readable text was found in this PDF. Scanned-image PDFs require OCR, which is not enabled yet.")

    analysis = detect_suspicious_patterns(extracted_text)
    ai_result = await run_in_threadpool(generate_gemini_analysis, extracted_text)

    return {
        "filename": filename,
        "status": "success",
        "message": "PDF scanned and analysed successfully.",
        "page_count": page_count,
        "total_characters": len(extracted_text),
        "extracted_text": extracted_text,
        "analysis": analysis,
        "gemini_analysis": {
            "status": ai_result.get("status"),
            "report": ai_result.get("report"),
            "details_message": ai_result.get("details_message"),
        },
        "company_recruiter_analysis": ai_result.get("details", build_verification_checks(empty_details())),
    }