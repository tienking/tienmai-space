# tienmai.space

Personal portfolio website with an AI-powered chatbot, self-hosted on a VPS.

🌐 **Live:** [tienmai.space](https://tienmai.space) · [thanhnhan.space](https://thanhnhan.space) (same code, separate site)

---

## Overview

A full-stack personal profile website featuring:

- **Portfolio page** — Dark hero, orange/coral accent, service-card skills, timeline experience, dark footer. Self-contained design (no CSS var theme system)
- **JD Match Banner** — Recruiters upload a job description and get instant AI analysis: match %, skills breakdown, first-person assessment
- **AI Chatbot** — Gemini-powered assistant that speaks as the site owner (profile name) in first person; supports file upload
- **Telegram Bot** — Same AI assistant on Telegram; pushes owner notifications on new chats and JD uploads
- **Admin Dashboard** — Full CMS for profile content, analytics, and account settings (Theme + Fonts tabs removed — portfolio uses a fixed design)

> **Note:** The Job Tracker was split out into its own standalone project (repo `job-tracker`, served at `/jobtracker` via a separate backend on port 8001).

---

## Tech Stack

### Backend
| Tool | Purpose |
|---|---|
| Python 3.12 | Runtime |
| FastAPI | REST API framework |
| Uvicorn | ASGI server |
| Motor | Async MongoDB driver |
| python-telegram-bot | Telegram bot integration |
| google-genai | Gemini AI API client |
| python-jose | JWT authentication |
| bcrypt | Password hashing |
| pdfplumber | PDF text extraction |
| python-docx | Word document parsing |
| python-multipart | File upload handling |
| python-dotenv | Environment variable management |

### Frontend
| Tool | Purpose |
|---|---|
| React 19 | UI framework |
| Vite | Build tool + multi-page config |
| Google Fonts | Typography (Syne, DM Mono, and more) |

### Infrastructure
| Tool | Purpose |
|---|---|
| Hostinger VPS (Ubuntu 22.04) | Server hosting |
| Nginx | Reverse proxy + static file serving |
| Certbot (Let's Encrypt) | SSL certificate |
| MongoDB Atlas | NoSQL database |
| Cloudinary | Image hosting (avatar, gallery) |
| GitLab | Version control + CI/CD |
| GitLab Runner | Auto-deploy on push to main |

### AI
| Tool | Purpose |
|---|---|
| Gemini API | LLM for chatbot, JD analysis, resume extraction |
| RAG (system prompt injection) | Profile-aware first-person chatbot context |
| File parsing (PDF, DOCX, TXT) | JD match + chatbot file upload |

---

## Project Structure

```
tienmai-space/
├── .env                          # Secrets (not committed)
├── .gitlab-ci.yml                # CI/CD pipeline
├── .gitignore
├── requirements.txt              # Python dependencies
├── main.py                       # FastAPI app entry + Telegram bot
├── api.py                        # All API routes
├── auth.py                       # JWT auth (admin)
├── config.py                     # Config (secrets from .env, site identity, app constants)
├── database.py                   # MongoDB operations
├── notifications.py              # Telegram push notifications
├── deploy/
│   ├── nginx.conf                # Nginx config reference
│   ├── security-headers.conf     # Nginx snippet: HSTS, nosniff, frame/referrer policy (both sites)
│   ├── tienmai-api.service       # Systemd service unit file
│   ├── thanhnhan-nginx.conf      # Second site: nginx (HTTP; certbot adds HTTPS)
│   ├── thanhnhan-api.service     # Second site: backend on port 8005
│   └── thanhnhan.env.example     # Second site: .env template
├── uploads/
│   └── resume.pdf                # Portfolio resume (not committed)
└── frontend/
    ├── index.html                # Portfolio page entry (loads Syne + DM Mono fonts)
    ├── admin.html                # Admin page entry
    ├── vite.config.js            # Vite multi-page config (2 entries) + per-site head, robots.txt, sitemap.xml
    ├── sites.js                  # Per-site domain, title, SEO tags (build picks one with SITE=<key>)
    └── src/
        ├── main.jsx              # Portfolio app entry (no index.css — App.jsx has GLOBAL_CSS)
        ├── admin.jsx             # Admin app entry (imports index.css for dark theme)
        ├── App.jsx               # Portfolio root — template-inspired design (self-contained)
        ├── AdminApp.jsx          # Admin root — 12 tabs (Theme + Fonts removed)
        ├── index.css             # Global styles
        ├── assets/icons/         # Skill group icon set (PNG, Icons8)
        ├── assets/icons8-student-male-96.png  # Certifications icon (kept out of the skill icon set)
        ├── assets/icons8-check-96.png         # Open-to-work mark on the avatar (only while Open to Work is on)
        ├── lib/
        │   ├── gallery.js        # Gallery helpers (galleryUrl, galleryCaption, computeGallery)
        │   ├── owner.js          # Owner-named texts (chat greeting, resume file name)
        │   └── skillIcons.js     # Skill icon set from assets/icons (keys, labels, default)
        ├── hooks/
        │   ├── useProfile.js     # Fetch + apply theme/fonts
        │   └── useAuth.js        # Admin JWT auth
        └── components/
            ├── portfolio/        # Lightbox, ChatPopup, JDMatchBanner, ResumePopup,
            │                     # CertificationsSection, shared (Avatar, Section, Card)
            └── admin/            # LoginPage, shared UI, 12 tab components
                └── tabs/         # BasicTab, AboutTab, SkillsTab, ExperienceTab,
                                  # EducationTab, ListTab, CertificationTab, GalleryTab,
                                  # ResumeTab, AnalyticsTab, AITab, AppsTab, SettingsTab
```

---

## Features

### Portfolio Page (`tienmai.space`)
- Fixed design: dark hero, orange/coral accent (#ec563d), light content sections
- Avatar, name, title, location, social links, Open to Work badge
- Resume button → PDF popup viewer + download (saved as `<Profile_Name>_Resume.pdf`)
- Sections: About, Skills (grouped), Experience, Education, Projects, Certifications, Gallery — line breaks typed in About, Experience and Project descriptions are kept
- Certifications: sorted by date, expandable list
- Gallery: images with captions, grouped by year (newest first), 4-column grid, lightbox with caption display
- AI chatbot popup (bottom right) — suggested questions, session persistence, new conversation clears UI and MongoDB history

### JD Match Banner
- Upload a JD (PDF, DOCX, TXT) via click or drag-and-drop
- AI returns: match %, matching skills, missing skills, first-person assessment
- Color-coded result (green ≥50%, red <50%); result persists across page refreshes via localStorage
- All colors fixed in code (App.jsx) — no runtime theming

### AI Chatbot
- Speaks in first person as the site owner (the profile's name) — not as a third-party AI assistant
- Greets with the profile name ("Hey! I'm <name> — …"); chats saved with the old fixed greeting get the new one
- RAG via system prompt injection with full profile context (including open-to-work status)
- Responds in the user's language automatically
- Supports file upload: PDF, Word (.docx), Text (.txt)
- New conversation button clears UI and deletes that session's history from MongoDB

### Telegram Bot
- Same Gemini backend as the web chatbot, chat history stored in MongoDB per user
- Webhook-based (not polling)
- Owner notifications: new web visitor starts chatting; JD uploaded (file + full analysis forwarded to owner via Telegram)

### Admin Dashboard (`tienmai.space/admin`)
- JWT login with brute force protection: 5 failed attempts per client IP → 5-minute lockout (countdown shown); real IP taken from nginx's `X-Real-IP`
- **Tabs:** Basic Info, About, Skills, Experience, Education, Projects, Certifications, Gallery, Resume, Analytics, AI Models, Live Apps (tienmai.space only), Settings
- **Skill group icons:** chosen from the icon set in `frontend/src/assets/icons/` (searchable picker, PNG 96×96, transparent); add an icon by dropping a PNG there and pushing. A group stores the file name without `.png`, so renaming a file means choosing that icon again. Groups saved with an old emoji keep showing it, marked **Choose new** in the admin; a group without an icon uses `development-skill`
- **Gallery tab:** visibility toggle, drag-and-drop reordering, per-image year (dropdown from first job year to current) and caption
- **Analytics:** total visitors, total messages, 7-day visitor chart, recent questions list
- **Live Apps tab:** cards for every app deployed on tienmai.space (Portfolio, Job Tracker, AI Dashboard, Crypto News, Music Together) with Online/Offline status and links to open each app / its admin page in a new tab
- **Settings tab:** change username and password (verifies current password first, invalidates all active sessions on change), login history (IP, device, success/fail per attempt)

---

## Environment Variables

```env
TELEGRAM_TOKEN=
TELEGRAM_CHAT_ID=        # Your personal Telegram user ID (for owner notifications)
GEMINI_API_KEY=
GEMINI_BASE_URL=          # optional relay, e.g. https://gemini-relay.tienmai.workers.dev (see below)
GEMINI_RELAY_TOKEN=       # shared secret the relay checks (x-relay-token)
MONGODB_URL=
JWT_SECRET=              # Random 64-char string — used for admin tokens

# Only for a second site on the same code (defaults are tienmai.space's):
SITE_DOMAIN=             # thanhnhan.space
DB_NAME=                 # thanhnhan
DATA_DIR=                # where the resume upload lives, e.g. /root/thanhnhan-bot
ADMIN_USERNAME=          # first admin, created on startup while the database has none
ADMIN_PASSWORD=
ENV_FILE=                # set by systemd: which .env to read (keeps the sites' secrets apart)
```

**Gemini relay.** Google refuses Gemini calls from the Racknerd VPS IP ("User location is not supported"), so on the VPS all Gemini calls go through the Cloudflare Worker `gemini-relay` (`https://gemini-relay.tienmai.workers.dev`). It forwards `/v1beta/...` to `generativelanguage.googleapis.com` only when the `x-relay-token` header matches its `RELAY_TOKEN` secret; the Gemini key still travels as usual. Leave `GEMINI_BASE_URL` empty to call Google directly (local development).


`TELEGRAM_TOKEN` is optional: without it the bot and owner notifications are off.

> Admin credentials are stored in MongoDB, not in `.env`. On a fresh database the first admin is created on startup from `ADMIN_USERNAME` / `ADMIN_PASSWORD`; change them later through Admin → Settings tab.

---

## Local Development

**Windows (quickest):** double-click `start-dev.bat` — opens backend and frontend in separate terminals automatically.

**Manual:**

```bash
# Backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # fill in your values

# Set SKIP_WEBHOOK=1 to skip Telegram webhook setup (not needed locally)
SKIP_WEBHOOK=1 uvicorn main:app --port 8000   # Linux/Mac
# Windows PowerShell:
$env:SKIP_WEBHOOK="1"; python -m uvicorn main:app --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev                    # proxies /api/ to http://127.0.0.1:8000
```

> **MongoDB Atlas:** add your local machine's IP to the Atlas Network Access whitelist, otherwise the backend can't connect to the database.

---

## Deployment

> **Which version is live?** The UI shows `v<x.y.z>` at the bottom of the portfolio footer — the `version` from `frontend/package.json`, bumped on every code change. After the CI pipeline finishes it should match `package.json` on `main` — if not, the deploy didn't run or the build failed.

Hosted on **Hostinger VPS** with auto-deploy via GitLab CI/CD.

### Multiple sites

One codebase serves two domains, each a separate site with its own database, admin and secrets:

- **tienmai.space** — `npm run build`, service `tienmai-api` (port 8000), database `tienmai`
- **thanhnhan.space** — `npm run build:thanhnhan`, service `thanhnhan-api` (port 8005), database `thanhnhan`; no Job Tracker or Live Apps tab

Per-site texts known before the profile loads (domain, page title, SEO and link-preview tags, whether Live Apps shows) live in `frontend/sites.js`; the build picks one with `SITE=<key>` and generates `robots.txt` / `sitemap.xml` for its domain. Setup: SETUP.md §17. Files: `deploy/thanhnhan-api.service`, `deploy/thanhnhan-nginx.conf`, `deploy/thanhnhan.env.example`.

Every push to `main` triggers:
1. `git pull origin main`
2. `pip install -r requirements.txt`
3. `cd frontend && npm install && npm run build`
4. `systemctl restart tienmai-api`

See [SETUP.md](SETUP.md) for full server setup instructions from scratch.
