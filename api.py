from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_HTTP_OPTIONS, DATA_DIR
from database import (save_message, get_chat_history, delete_chat_history, log_visitor, get_profile, update_profile,
                      get_analytics_data, is_first_web_message, get_ai_settings, update_ai_settings,
                      set_admin_credentials, get_admin_token_version, increment_admin_token_version,
                      log_admin_login, get_admin_login_history)
from notifications import notify_new_chat, notify_jd_upload
from auth import create_access_token, authenticate_user, verify_token, hash_password
import os
from time import time as _now
import shutil
import base64
import docx
import io
import json
import re
import unicodedata
import pdfplumber

# --- Gemini Client ---
client = genai.Client(api_key=GEMINI_API_KEY, http_options=GEMINI_HTTP_OPTIONS)

# --- Admin login rate limiting (in-memory, resets on restart) ---
_login_attempts: dict = {}  # ip -> {"count": int, "locked_until": float}
_MAX_ATTEMPTS = 5
_LOCKOUT_SECONDS = 300  # 5 minutes

def _client_ip(req: Request) -> str:
    # Behind nginx the socket peer is always 127.0.0.1; nginx overwrites X-Real-IP
    # with the real $remote_addr, so it can't be spoofed by the client.
    host = req.client.host if req.client else ""
    if host in ("127.0.0.1", "::1"):
        return req.headers.get("x-real-ip") or host
    return host

def _check_login_rate(ip: str):
    entry = _login_attempts.get(ip)
    if not entry:
        return
    if entry["locked_until"] > _now():
        remaining = int(entry["locked_until"] - _now())
        mins, secs = divmod(remaining, 60)
        raise HTTPException(
            status_code=429,
            detail={"message": f"Too many failed attempts. Try again in {mins}m {secs}s.", "locked_until": entry["locked_until"]}
        )

def _record_login_failure(ip: str):
    now = _now()
    if len(_login_attempts) > 10000:  # drop stale entries so the dict can't grow unbounded
        for k in [k for k, v in _login_attempts.items() if v["locked_until"] < now]:
            _login_attempts.pop(k, None)
    entry = _login_attempts.get(ip)
    if not entry or (entry["locked_until"] and entry["locked_until"] <= now):
        entry = {"count": 0, "locked_until": 0.0}  # fresh window after a lockout expires
    entry["count"] += 1
    if entry["count"] >= _MAX_ATTEMPTS:
        entry["locked_until"] = now + _LOCKOUT_SECONDS
    _login_attempts[ip] = entry

def _reset_login_attempts(ip: str):
    _login_attempts.pop(ip, None)

# --- Router ---
router = APIRouter()


@router.get("/api/health")
def health():
    """For uptime checks: the process answers. Touches neither the database nor the AI."""
    return {"status": "ok"}

# --- Resume path ---
RESUME_PATH = os.path.join(DATA_DIR, "uploads", "resume.pdf")

# --- Models ---
class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    display_message: Optional[str] = None  # deprecated, kept for compatibility
    analyze_context: Optional[str] = None  # full JD context sent to AI only, not saved to history

class LoginRequest(BaseModel):
    username: str
    password: str

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    github: Optional[str] = None
    gitlab: Optional[str] = None
    linkedin: Optional[str] = None
    about: Optional[str] = None
    avatar: Optional[str] = None
    skills: Optional[List[Any]] = None  # List[str] or List[dict] with {group, items}
    experiences: Optional[List[dict]] = None
    educations: Optional[List[dict]] = None
    projects: Optional[List[dict]] = None
    certifications: Optional[List[dict]] = None
    gallery: Optional[List[Any]] = None
    theme: Optional[Dict[str, Any]] = None
    fonts: Optional[Dict[str, str]] = None
    openToWork: Optional[bool] = None
    resumeVisible: Optional[bool] = None
    galleryVisible: Optional[bool] = None

# --- Build system prompt from profile ---
def build_system_prompt(profile: dict) -> str:
    name = profile.get("name", "")
    title = profile.get("title", "")
    location = profile.get("location", "")
    email = profile.get("email", "")
    phone = profile.get("phone", "")
    linkedin = profile.get("linkedin", "")
    about = profile.get("about", "")
    open_to_work = profile.get("openToWork", False)
    raw_skills = profile.get("skills", [])
    if raw_skills and isinstance(raw_skills[0], dict):
        skills = ", ".join(s for g in raw_skills for s in g.get("items", []))
    else:
        skills = ", ".join(raw_skills)

    experiences = ""
    for exp in profile.get("experiences", []):
        experiences += f"\n- {exp.get('role')} at {exp.get('company')} ({exp.get('period')}): {exp.get('description', '')}"

    educations = ""
    for edu in profile.get("educations", []):
        educations += f"\n- {edu.get('degree')} at {edu.get('school')} ({edu.get('period')})"

    projects = ""
    for proj in profile.get("projects", []):
        projects += f"\n- {proj.get('title')} [{proj.get('tag')}]: {proj.get('description', '')}"

    return f"""You are {name}. You are responding directly as {name} — not as an AI assistant, but as the person themselves.

When someone asks about your background, experience, skills, or career, answer in first person as {name} would naturally speak.
Always respond in the same language the user is writing in.
Be warm, confident, and professional — like you're having a real conversation with a recruiter or headhunter who reached out to you.
If asked something not in your profile, say you'd be happy to discuss it further via email or LinkedIn.
When someone shares a job description (JD), give an honest assessment of how well it fits your background: what aligns well, what gaps exist, and whether you'd be interested.

Never break character or refer to yourself as an AI. You are {name}.

=== YOUR PROFILE ===

Name: {name}
Title: {title}
Location: {location}
Email: {email}
Phone: {phone}
LinkedIn: {linkedin}
Open to work: {"Yes" if open_to_work else "No"}

About me:
{about}

My skills: {skills}

My work experience:{experiences}

My education:{educations}

My projects:{projects}

=== END OF PROFILE ===

Only speak based on the profile information above. Do not invent details not provided."""

# --- Extract text from docx ---
def extract_docx_text(file_bytes: bytes) -> str:
    doc = docx.Document(io.BytesIO(file_bytes))
    return "\n".join([para.text for para in doc.paragraphs if para.text.strip()])

# --- Extract text from PDF ---
def extract_pdf_text(source) -> str:
    src = io.BytesIO(source) if isinstance(source, bytes) else source
    with pdfplumber.open(src) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages).strip()

# --- Public: Profile ---
@router.get("/api/profile")
async def profile():
    """Return profile data from MongoDB."""
    data = await get_profile()
    return data

# --- Public: Resume file ---
@router.get("/api/resume/file")
async def get_resume():
    """Serve resume PDF file."""
    if not os.path.exists(RESUME_PATH):
        raise HTTPException(status_code=404, detail="Resume not found")
    return FileResponse(RESUME_PATH, media_type="application/pdf", filename=resume_filename((await get_profile()).get("name")))


def resume_filename(name) -> str:
    """Download name from the site owner's name: "Thanh Nhàn" -> Thanh_Nhan_Resume.pdf."""
    ascii_name = unicodedata.normalize("NFKD", (name or "").replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
    words = re.findall(r"[A-Za-z0-9]+", ascii_name)
    return "_".join(words + ["Resume"]) + ".pdf"

# --- Public: Check resume exists ---
@router.get("/api/resume/exists")
async def resume_exists():
    """Check if resume file exists."""
    return {"exists": os.path.exists(RESUME_PATH)}

# --- Public: Chat (text only) ---
@router.post("/api/chat")
async def web_chat(request: ChatRequest):
    """Web chatbot endpoint - RAG with profile data."""
    session_id = request.session_id
    user_text = request.message

    try:
        await log_visitor(session_id)
        first = await is_first_web_message(session_id)
        await save_message(session_id, "user", user_text, source="web")
        if first:
            await notify_new_chat(user_text)

        profile = await get_profile()
        system_prompt = build_system_prompt(profile)
        ai_settings = await get_ai_settings()
        model = ai_settings.get("active_model")

        history = await get_chat_history(session_id, limit=20)
        contents = [
            types.Content(role=msg["role"], parts=[types.Part(text=msg["content"])])
            for msg in history
        ]

        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=system_prompt)
        )
        reply = response.text

        await save_message(session_id, "model", reply, source="web")
        return {"reply": reply}

    except Exception as e:
        print(f"Web chat error: {e}")
        return {"reply": "Sorry, I'm having trouble processing that right now."}

# --- Public: Clear chat history ---
@router.delete("/api/chat/{session_id}")
async def clear_chat(session_id: str):
    """Delete all messages for a session when user starts a new conversation."""
    await delete_chat_history(session_id)
    return {"ok": True}

# --- Public: Chat with file ---
@router.post("/api/chat/file")
async def web_chat_file(
    message: str = Form(default="Please analyze this job description and evaluate how well it matches my profile."),
    session_id: str = Form(default="default"),
    file: UploadFile = File(...)
):
    """Web chatbot endpoint - chat with file attachment."""
    try:
        await log_visitor(session_id)

        file_bytes = await file.read()
        filename = file.filename.lower()
        profile = await get_profile()
        system_prompt = build_system_prompt(profile)
        ai_settings = await get_ai_settings()
        model = ai_settings.get("active_model")

        # Build message label for history
        user_label = f"[Uploaded file: {file.filename}] {message}"
        await save_message(session_id, "user", user_label, source="web")

        # Get history (excluding current)
        history = await get_chat_history(session_id, limit=18)
        history_contents = [
            types.Content(role=msg["role"], parts=[types.Part(text=msg["content"])])
            for msg in history[:-1]  # Exclude the just-saved message
        ]

        # Build current message with file
        if filename.endswith(".pdf"):
            file_part = types.Part(
                inline_data=types.Blob(
                    mime_type="application/pdf",
                    data=base64.b64encode(file_bytes).decode()
                )
            )
            current_parts = [file_part, types.Part(text=message)]
        elif filename.endswith(".docx"):
            extracted_text = extract_docx_text(file_bytes)
            current_parts = [types.Part(text=f"File content ({file.filename}):\n\n{extracted_text}\n\n{message}")]
        elif filename.endswith(".txt"):
            text_content = file_bytes.decode("utf-8", errors="ignore")
            current_parts = [types.Part(text=f"File content ({file.filename}):\n\n{text_content}\n\n{message}")]
        else:
            return {"reply": "Sorry, only PDF, Word (.docx), and Text (.txt) files are supported."}

        current_content = types.Content(role="user", parts=current_parts)
        all_contents = history_contents + [current_content]

        response = client.models.generate_content(
            model=model,
            contents=all_contents,
            config=types.GenerateContentConfig(system_instruction=system_prompt)
        )
        reply = response.text

        await save_message(session_id, "model", reply, source="web")
        return {"reply": reply}

    except Exception as e:
        print(f"File chat error: {e}")
        return {"reply": "Sorry, I'm having trouble processing that file right now."}

# --- Public: JD Match ---
JD_MATCH_PROMPT = """Analyze this job description against my profile.
Respond ONLY with valid JSON in exactly this format, no other text outside the JSON:
{
  "job_title": "<concise job title extracted from the JD, e.g. 'Senior Python Developer at Acme Corp'>",
  "match_percent": <integer 0-100>,
  "match_skills": ["skill1", "skill2"],
  "missing_skills": ["skill1", "skill2"],
  "assessment": "<2-3 sentences: your honest take on this role — speak in first person as the candidate>"
}"""

@router.post("/api/jd-match")
async def jd_match(file: UploadFile = File(...)):
    """Analyze a JD against profile and return structured match result."""
    try:
        file_bytes = await file.read()
        filename = file.filename.lower()
        profile = await get_profile()
        system_prompt = build_system_prompt(profile)
        ai_settings = await get_ai_settings()
        model = ai_settings.get("active_model")

        if filename.endswith(".pdf"):
            parts = [
                types.Part(inline_data=types.Blob(mime_type="application/pdf", data=base64.b64encode(file_bytes).decode())),
                types.Part(text=JD_MATCH_PROMPT)
            ]
        elif filename.endswith(".docx"):
            extracted_text = extract_docx_text(file_bytes)
            parts = [types.Part(text=f"Job Description:\n\n{extracted_text}\n\n{JD_MATCH_PROMPT}")]
        elif filename.endswith(".txt"):
            text_content = file_bytes.decode("utf-8", errors="ignore")
            parts = [types.Part(text=f"Job Description:\n\n{text_content}\n\n{JD_MATCH_PROMPT}")]
        else:
            raise HTTPException(status_code=400, detail="Only PDF, Word (.docx), and Text (.txt) files are supported")

        response = client.models.generate_content(
            model=model,
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(system_instruction=system_prompt)
        )

        raw = response.text.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw).rstrip("` \n")
        result = json.loads(raw)

        await notify_jd_upload(file_bytes, file.filename, result)

        return result

    except Exception as e:
        print(f"JD match error: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze job description")

# --- Admin: Login ---
@router.post("/api/admin/login")
async def admin_login(request: LoginRequest, req: Request):
    """Admin login - returns JWT token."""
    ip = _client_ip(req)
    ua = req.headers.get("user-agent", "")
    _check_login_rate(ip)
    if not await authenticate_user(request.username, request.password):
        _record_login_failure(ip)
        await log_admin_login(ip, ua, success=False)
        entry = _login_attempts.get(ip, {})
        remaining = max(0, _MAX_ATTEMPTS - entry.get("count", 0))
        detail = "Invalid username or password."
        if remaining > 0:
            detail += f" {remaining} attempt(s) remaining."
        raise HTTPException(status_code=401, detail=detail)
    _reset_login_attempts(ip)
    await log_admin_login(ip, ua, success=True)
    version = await get_admin_token_version()
    token = create_access_token({"sub": request.username}, token_version=version)
    return {"access_token": token, "token_type": "bearer"}

# --- Admin: Login History ---
@router.get("/api/admin/sessions")
async def get_admin_sessions(username: str = Depends(verify_token)):
    """Return recent admin login history."""
    entries = await get_admin_login_history(limit=30)
    for e in entries:
        if "created_at" in e:
            e["created_at"] = e["created_at"].isoformat()
    return entries

# --- Admin: Live Apps ---
# The apps deployed next to this site are listed in DATA_DIR/apps.json on the server only (not in the
# code), so neither the public repo nor the JS bundle reveals their paths. Same fields as the
# Portfolio entry in AppsTab.jsx: id, icon, name, description, url, adminUrl (optional), statusUrl.
APPS_PATH = os.path.join(DATA_DIR, "apps.json")

@router.get("/api/admin/apps")
async def get_admin_apps(username: str = Depends(verify_token)):
    """The other apps under this domain, for the admin's Live Apps tab ([] when there is no file)."""
    try:
        with open(APPS_PATH, encoding="utf-8") as f:
            apps = json.load(f)
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        raise HTTPException(status_code=500, detail="apps.json is unreadable")
    return [a for a in apps if isinstance(a, dict)] if isinstance(apps, list) else []

# --- Admin: Verify Current Password ---
class VerifyPasswordRequest(BaseModel):
    password: str

@router.post("/api/admin/verify-password")
async def verify_admin_password(data: VerifyPasswordRequest, username: str = Depends(verify_token)):
    """Check current password without touching the login rate-limit counter."""
    if not await authenticate_user(username, data.password):
        raise HTTPException(status_code=401, detail="Current password is incorrect.")
    return {"ok": True}

# --- Admin: Change Password ---
class ChangePasswordRequest(BaseModel):
    new_username: Optional[str] = None
    new_password: str

@router.put("/api/admin/password")
async def change_password(data: ChangePasswordRequest, username: str = Depends(verify_token)):
    """Change admin username and/or password, then invalidate all active sessions."""
    new_username = data.new_username or username
    await set_admin_credentials(new_username, hash_password(data.new_password))
    await increment_admin_token_version()
    return {"message": "Credentials updated successfully"}

# --- Admin: Update Profile ---
@router.put("/api/admin/profile")
async def admin_update_profile(data: ProfileUpdate, username: str = Depends(verify_token)):
    """Update profile fields - requires JWT token."""
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    await update_profile(updates)
    return {"message": "Profile updated successfully"}

# --- Admin: Update Gallery ---
@router.put("/api/admin/gallery")
async def admin_update_gallery(request: Request, _username: str = Depends(verify_token)):
    """Update gallery images and order - requires JWT token.
    Accepts array of strings (legacy) or {url, caption} objects.
    Uses raw request.json() to bypass Pydantic coercion entirely.
    """
    gallery = await request.json()
    if not isinstance(gallery, list):
        raise HTTPException(status_code=400, detail="Expected a JSON array")
    await update_profile({"gallery": gallery})
    return {"message": "Gallery updated successfully"}

# --- Admin: Upload Resume ---
@router.post("/api/admin/resume")
async def upload_resume(file: UploadFile = File(...), username: str = Depends(verify_token)):
    """Upload resume PDF - replaces existing file."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    os.makedirs(os.path.dirname(RESUME_PATH), exist_ok=True)
    with open(RESUME_PATH, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"message": "Resume uploaded successfully"}

# --- Admin: Analytics ---
@router.get("/api/admin/analytics")
async def get_analytics(username: str = Depends(verify_token)):
    """Get analytics data - requires JWT token."""
    return await get_analytics_data()

# --- Admin: Delete Resume ---
@router.delete("/api/admin/resume")
async def delete_resume(username: str = Depends(verify_token)):
    """Delete resume file."""
    if os.path.exists(RESUME_PATH):
        os.remove(RESUME_PATH)
    return {"message": "Resume deleted successfully"}

# --- Admin: AI Settings ---
class AISettingsUpdate(BaseModel):
    active_model: Optional[str] = None
    available_models: Optional[List[str]] = None

@router.get("/api/admin/ai-settings")
async def get_ai_settings_endpoint(username: str = Depends(verify_token)):
    """Get AI model settings."""
    return await get_ai_settings()

@router.put("/api/admin/ai-settings")
async def update_ai_settings_endpoint(data: AISettingsUpdate, username: str = Depends(verify_token)):
    """Update AI model settings."""
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    await update_ai_settings(updates)
    return {"message": "AI settings updated"}
