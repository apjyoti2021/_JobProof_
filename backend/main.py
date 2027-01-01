import os
import re
from pathlib import Path

import pymupdf
from dotenv import load_dotenv
from google import genai
from google.genai import types
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool


# Load Gemini API key
load_dotenv(Path(__file__).with_name(".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

app = FastAPI(title="JobProof API")

client = (
    genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=60000)
    )
    if GEMINI_API_KEY else None
)


# Allow the React frontend to communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Rule-based scam detection
def detect_suspicious_patterns(text):

    text_lower = text.lower()

    rules = {
        "Payment Requests": {
            "points": 35,
            "description": "The offer contains language requesting payment from the applicant.",
            "keywords": [
                "registration fee",
                "processing fee",
                "security deposit",
                "training fee",
                "application fee",
                "refundable fee",
                "pay to secure your job",
                "payment to confirm your job"
            ]
        },

        "Sensitive Information Requests": {
            "points": 40,
            "description": "The offer may request sensitive personal or financial information.",
            "keywords": [
                "share your otp",
                "provide your otp",
                "upi pin",
                "atm pin",
                "cvv",
                "card password",
                "banking password",
                "internet banking password",
                "share your password"
            ]
        },

        "Unrealistic Promises": {
            "points": 20,
            "description": "The offer contains potentially unrealistic salary or employment promises.",
            "keywords": [
                "guaranteed income",
                "earn money without working",
                "guaranteed high salary",
                "no experience required high salary",
                "earn thousands daily",
                "100% job guarantee"
            ]
        },

        "Urgency and Pressure": {
            "points": 15,
            "description": "The applicant may be pressured to act or make a payment quickly.",
            "keywords": [
                "act immediately",
                "limited time offer",
                "respond immediately",
                "offer expires today",
                "pay immediately",
                "urgent payment",
                "within 24 hours"
            ]
        },

        "Suspicious Recruitment Practices": {
            "points": 20,
            "description": "The recruitment process may contain unusual or suspicious practices.",
            "keywords": [
                "no interview required",
                "guaranteed selection",
                "direct joining without interview",
                "job without interview",
                "instant job confirmation"
            ]
        }
    }

    detected_issues = []
    risk_score = 0

    for category, details in rules.items():

        matched_keywords = [
            keyword for keyword in details["keywords"]
            if keyword in text_lower
        ]

        if matched_keywords:
            risk_score += details["points"]

            detected_issues.append({
                "category": category,
                "points": details["points"],
                "description": details["description"],
                "evidence": matched_keywords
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
        "disclaimer": (
            "This assessment identifies potential warning signs. "
            "It does not conclusively prove whether a job offer is genuine or fraudulent."
        )
    }


# Gemini AI analysis
def generate_gemini_analysis(text):

    if not client:
        return {
            "status": "not_configured",
            "report": "Gemini API key is not configured."
        }

    prompt = f"""
You are JobProof, an AI assistant that analyses job offers
and identifies possible recruitment scams.

Analyse the following job offer document carefully.

JOB OFFER TEXT:
{text[:25000]}

Prepare a structured report using these sections:

1. COMPANY INFORMATION
- Company name
- Website
- Company email
- Company address
- Registration or identification details
- Industry
- If information is missing, clearly mention that it was not found.

2. RECRUITER INFORMATION
- Recruiter name
- Designation
- Email address
- Phone number
- LinkedIn or other professional profile
- Clearly mention missing information.

3. COMPANY AND RECRUITER WARNING SIGNS
- Suspicious email domains or personal email addresses.
- Missing company or recruiter contact information.
- Inconsistencies in the information provided.
- Any other identity-related warning signs.

4. GENERAL SCAM DETECTION
Check for:
- Registration fees or other payments.
- Requests for OTP, passwords, PINs or banking details.
- Unrealistic salaries or promises.
- Urgency and pressure tactics.
- Suspicious interview or selection procedures.
- Other unusual recruitment practices.

For each warning sign, explain why it matters and quote
the relevant evidence from the document where possible.

5. FINAL RISK ASSESSMENT
Give an overall risk level: LOW, MEDIUM or HIGH.
Explain the main reasons.
Give practical precautions the applicant should take.

IMPORTANT RULES:
- Never invent company or recruiter information.
- Clearly distinguish information found in the document
  from information that has been independently verified.
- Do not claim that a company or recruiter is genuine
  merely because their details appear in the document.
- The document alone cannot independently verify company
  registration, website ownership or recruiter identity.
- Do not declare an offer fraudulent or genuine with
  absolute certainty.
- Use clear, simple language.
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return {
            "status": "success",
            "report": response.text
        }

    except Exception as error:
        return {
            "status": "error",
            "report": "Gemini analysis could not be completed.",
            "details": str(error)
        }


# Basic API route
@app.get("/")
def home():
    return {
        "message": "Welcome to JobProof API",
        "status": "running"
    }


# PDF scanning route
@app.post("/scan-pdf")
async def scan_pdf(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="The uploaded PDF is empty."
        )

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="File size must not exceed 10 MB."
        )

    try:
        pdf_document = pymupdf.open(
            stream=contents,
            filetype="pdf"
        )

        extracted_text = ""

        for page in pdf_document:
            extracted_text += page.get_text() + "\n"

        pdf_document.close()

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read this PDF file."
        )

    if not extracted_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text was found in this PDF."
        )

    analysis = detect_suspicious_patterns(extracted_text)

    gemini_analysis = await run_in_threadpool(
        generate_gemini_analysis,
        extracted_text
    )

    return {
        "filename": file.filename,
        "status": "success",
        "message": "PDF scanned and analysed successfully.",
        "total_characters": len(extracted_text),
        "extracted_text": extracted_text,
        "analysis": analysis,
        "gemini_analysis": gemini_analysis
    }