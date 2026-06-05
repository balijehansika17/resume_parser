import os
import re
import json
import uuid
import shutil
import logging
from pathlib import Path

import requests
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from pymongo import MongoClient
from docx import Document
import pdfplumber

# ==========================================
# Load Environment Variables
# ==========================================
load_dotenv()

import httpx
from openai import OpenAI

MONGO_URI        = os.getenv("MONGO_URI")
MONGO_DB         = os.getenv("MONGO_DB", "resume_parser")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "resumes")
MLABS_API_KEY    = os.getenv("MLABS_API_KEY", "sk-98f97395b5622d0f7b9842ddda76a7929567dcd84fafa44e263b8507d3a95390")
MLABS_BASE_URL   = os.getenv("MLABS_BASE_URL", "https://mlabs.machint.com/8100/v1")
MLABS_MODEL      = os.getenv("MLABS_MODEL", "gemma4-awq")
EXCEL_FILE       = os.getenv("EXCEL_FILE", "resume_data.xlsx")
UPLOAD_DIR       = Path(os.getenv("UPLOAD_DIR", "uploads"))

# Initialize OpenAI Client (with SSL verification disabled to handle self-signed certificates or SSL mismatches)
openai_client = OpenAI(
    api_key=MLABS_API_KEY,
    base_url=MLABS_BASE_URL,
    http_client=httpx.Client(verify=False),
)

UPLOAD_DIR.mkdir(exist_ok=True)

# ==========================================
# Logging
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ==========================================
# FastAPI App
# ==========================================
app = FastAPI(
    title="AI Resume Parser API",
    description="Upload resumes and extract structured candidate data using LLM.",
    version="2.0.0"
)

# ==========================================
# MongoDB Connection
# ==========================================
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.server_info()
    db = client[MONGO_DB]
    collection = db[MONGO_COLLECTION]
    logger.info("MongoDB connected successfully.")
except Exception as e:
    logger.error(f"MongoDB connection failed: {e}")
    collection = None

# ==========================================
# Extract Text From File
# ==========================================
def extract_text(file_path: Path) -> str:
    path_str = str(file_path).lower()

    if path_str.endswith(".pdf"):
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()

    elif path_str.endswith(".docx"):
        doc = Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs).strip()

    else:
        raise ValueError(f"Unsupported file type: {file_path.suffix}")

# ==========================================
# Parse Resume Using MLabs API Gateway (with retry)
# ==========================================
def parse_with_llm(text: str, retries: int = 2) -> dict:
    prompt = f"""
Extract resume information and return ONLY valid JSON. No explanation, no markdown.

Resume Text:
{text}

JSON Format:
{{
    "name": "",
    "email": "",
    "phone": "",
    "location": "",
    "linkedin": "",
    "github": "",
    "skills": [],
    "education": "",
    "experience": "",
    "projects": [],
    "certifications": []
}}
"""
    for attempt in range(1, retries + 2):
        try:
            response = openai_client.chat.completions.create(
                model=MLABS_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2048,
                temperature=0.1,
            )
            raw = response.choices[0].message.content

            # Try direct JSON parse first
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                pass

            # Strip markdown code fences if present
            clean = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
            try:
                return json.loads(clean)
            except json.JSONDecodeError:
                pass

            # Extract first JSON object via regex
            match = re.search(r'\{.*\}', clean, re.DOTALL)
            if match:
                return json.loads(match.group(0))

        except Exception as e:
            logger.warning(f"MLabs API Gateway error on attempt {attempt}: {e}")
            if hasattr(e, 'response') and hasattr(e.response, 'text'):
                logger.warning(f"Raw response: {e.response.text}")

    logger.error("All LLM parse attempts failed — returning empty result.")
    return {}

# ==========================================
# Flatten Parsed Fields
# ==========================================
def flatten_list_field(items: list, name_keys: list = None) -> str:
    """Convert a mixed list of strings/dicts to a comma-separated string."""
    name_keys = name_keys or ["name", "names", "Project Name"]
    result = []
    for item in items:
        if isinstance(item, dict):
            for key in name_keys:
                val = item.get(key)
                if val:
                    if isinstance(val, list):
                        result.extend(val)
                    else:
                        result.append(str(val))
                    break
        elif isinstance(item, str) and item.strip():
            result.append(item.strip())
    return ", ".join(result)

# ==========================================
# Save / Append to Excel (with dedup)
# ==========================================
def save_to_excel(parsed: dict, filename: str) -> None:
    skills_text = flatten_list_field(
        parsed.get("skills", []),
        name_keys=["names", "name"]
    )
    projects_text = flatten_list_field(
        parsed.get("projects", []),
        name_keys=["Project Name", "name"]
    )
    certs_text = flatten_list_field(
        parsed.get("certifications", []),
        name_keys=["name"]
    )

    row = {
        "Resume File Name": filename,
        "Name":             parsed.get("name", ""),
        "Email":            parsed.get("email", ""),
        "Phone":            parsed.get("phone", ""),
        "Location":         parsed.get("location", ""),
        "LinkedIn":         parsed.get("linkedin", ""),
        "GitHub":           parsed.get("github", ""),
        "Skills":           skills_text,
        "Education":        json.dumps(parsed.get("education", ""), ensure_ascii=False),
        "Experience":       json.dumps(parsed.get("experience", ""), ensure_ascii=False),
        "Projects":         projects_text,
        "Certifications":   certs_text,
    }

    try:
        existing_df = pd.read_excel(EXCEL_FILE)
    except FileNotFoundError:
        existing_df = pd.DataFrame()

    # Deduplication — skip if same filename already exists
    if not existing_df.empty and filename in existing_df["Resume File Name"].values:
        logger.info(f"Duplicate detected — skipping Excel write for: {filename}")
        return

    updated_df = pd.concat([existing_df, pd.DataFrame([row])], ignore_index=True)
    updated_df.to_excel(EXCEL_FILE, index=False)
    logger.info(f"Excel updated — total rows: {len(updated_df)}")

# ==========================================
# Upload Resume Endpoint
# ==========================================
@app.post("/upload-resume/", summary="Upload and parse a resume")
async def upload_resume(file: UploadFile = File(...)):
    allowed_extensions = {".pdf", ".docx"}
    suffix = Path(file.filename).suffix.lower()

    if suffix not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Use PDF or DOCX."
        )

    file_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{file.filename}"

    try:
        # Save file to disk
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"File saved: {file_path.name}")

        # Extract text
        text = extract_text(file_path)
        if not text:
            raise HTTPException(status_code=422, detail="Could not extract text from the file.")

        # Parse with LLM
        parsed = parse_with_llm(text)
        parsed_json_str = json.dumps(parsed)

        # Store in MongoDB
        if collection is not None:
            collection.insert_one({
                "filename": file.filename,
                "parsed_resume": parsed_json_str
            })

        # Save to Excel
        save_to_excel(parsed, file.filename)

        return {
            "message": "Resume parsed successfully",
            "filename": file.filename,
            "parsed_resume": parsed_json_str
        }

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Upload error for '{file.filename}': {e}")
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        # Clean up uploaded file after processing
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Temp file deleted: {file_path.name}")

# ==========================================
# Get All Resumes
# ==========================================
@app.get("/all-resumes/", summary="Fetch all parsed resumes from MongoDB")
def get_resumes():
    if collection is None:
        raise HTTPException(status_code=503, detail="Database not available.")
    resumes = list(collection.find({}, {"_id": 0}))
    return {"count": len(resumes), "data": resumes}

# ==========================================
# Health Check
# ==========================================
@app.get("/", summary="Health check")
def root():
    return {"message": "AI Resume Parser API is running", "version": "2.0.0"}