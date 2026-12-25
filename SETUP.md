# Setup Guide — Build tienmai.space from Scratch

This guide walks through setting up the entire stack from zero: VPS, domain, database, Telegram bot, Gemini API, and CI/CD.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Hostinger VPS](#2-hostinger-vps)
3. [Domain & DNS](#3-domain--dns)
4. [Server: Base Setup](#4-server-base-setup)
5. [MongoDB Atlas](#5-mongodb-atlas)
6. [Telegram Bot](#6-telegram-bot)
7. [Gemini API Key](#7-gemini-api-key)
8. [Cloudinary](#8-cloudinary)
9. [GitLab Repository](#9-gitlab-repository)
10. [Deploy the App](#10-deploy-the-app)
11. [Nginx Configuration](#11-nginx-configuration)
12. [SSL Certificate](#12-ssl-certificate)
13. [Systemd Service](#13-systemd-service)
14. [GitLab CI/CD](#14-gitlab-cicd)
15. [Seed Initial Data](#15-seed-initial-data)
16. [Verify Everything Works](#16-verify-everything-works)
17. [Second Site on the Same VPS](#17-second-site-on-the-same-vps)

---

## 1. Prerequisites

Accounts to create before starting:

| Service | URL | Purpose |
|---------|-----|---------|
| Hostinger | hostinger.com | VPS + domain |
| MongoDB Atlas | mongodb.com/atlas | Database |
| Telegram | telegram.org | Bot for notifications |
| Google AI Studio | aistudio.google.com | Gemini API key |
| Cloudinary | cloudinary.com | Image hosting |
| GitLab | gitlab.com | Version control + CI/CD |

---

## 2. Hostinger VPS

### 2.1 Purchase a VPS

1. Go to **hostinger.com → VPS Hosting**
2. Choose a plan (KVM 2 — 2 vCPU, 8GB RAM is comfortable for this stack)
3. Select **Ubuntu 22.04** as the OS
4. Complete purchase

### 2.2 First SSH Login

After purchase, Hostinger will email your root password and server IP.

```bash
ssh root@<YOUR_SERVER_IP>
```

Change root password on first login when prompted.

---

## 3. Domain & DNS

### 3.1 Purchase Domain on Hostinger

1. **Hostinger → Domains** → search and buy your domain (e.g. `yourname.space`)

### 3.2 Point Domain to VPS

1. Go to **Hostinger → Domains → DNS / Nameservers**
2. Add an **A record**:
   - Host: `@`
   - Points to: `<YOUR_SERVER_IP>`
3. Add another **A record**:
   - Host: `www`
   - Points to: `<YOUR_SERVER_IP>`

DNS propagation takes up to 24 hours, usually under 30 minutes.

---

## 4. Server: Base Setup

### 4.1 Update System

```bash
apt update && apt upgrade -y
```

### 4.2 Install Required Packages

```bash
apt install -y python3.12 python3.12-venv python3-pip nginx certbot python3-certbot-nginx git curl
```

### 4.3 Install Node.js 20

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs
```

Verify:

```bash
node -v    # v20.x.x
npm -v     # 10.x.x
python3 --version  # Python 3.12.x
```

---

## 5. MongoDB Atlas

### 5.1 Create a Free Cluster

1. Sign in to **mongodb.com/atlas**
2. **Create a New Project** → name it (e.g. `tienmai`)
3. **Build a Database** → choose **M0 Free tier** → select a region → Create

### 5.2 Create a Database User

1. Go to **Security → Database Access → Add New Database User**
2. Authentication: **Password**
3. Username: `tienmai_user` (or any name)
4. Password: generate a strong one and save it
5. Role: **Atlas admin** (or ReadWriteAnyDatabase)
6. Click **Add User**

### 5.3 Allow Network Access

1. Go to **Security → Network Access → Add IP Address**
2. Click **Allow Access from Anywhere** (0.0.0.0/0) for simplicity
   - For stricter security, add only your VPS IP instead
3. Confirm

### 5.4 Get Connection String

1. Go to **Database → Connect → Drivers**
2. Select **Python / Motor (async)**
3. Copy the connection string:
   ```
   mongodb+srv://tienmai_user:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```
4. Replace `<password>` with your actual password

---

## 6. Telegram Bot

### 6.1 Create a Bot

1. Open Telegram → search for **@BotFather**
2. Send `/newbot`
3. Choose a display name and a username ending in `bot`
4. BotFather replies with your **bot token** — save it

### 6.2 Get Your Personal Chat ID

1. Search for **@userinfobot** on Telegram
2. Send `/start`
3. It replies with your **Id** — save it (this is `TELEGRAM_CHAT_ID`)

---

## 7. Gemini API Key

1. Go to **aistudio.google.com**
2. Click **Get API key → Create API key**
3. Copy and save the key

---

## 8. Cloudinary

### 8.1 Create Account

1. Sign up at **cloudinary.com** (free tier is sufficient)
2. After login go to **Dashboard** and note your **Cloud Name**

### 8.2 Upload Images

For avatar and gallery images:
1. Go to **Media Library → Upload**
2. Upload your images
3. Click an image → copy the **URL** (starts with `https://res.cloudinary.com/...`)

These URLs are pasted into the Admin dashboard when editing profile data.

---

## 9. GitLab Repository

### 9.1 Create Repository

1. Go to **gitlab.com → New project → Create blank project**
2. Name it (e.g. `tienmai-space`), set visibility to **Private**

### 9.2 Set Up SSH Key on VPS

```bash
ssh-keygen -t ed25519 -C "deploy@yourserver" -f ~/.ssh/id_ed25519 -N ""
cat ~/.ssh/id_ed25519.pub
```

Copy the output, then:

1. Go to **GitLab → Preferences → SSH Keys**
2. Paste the public key → Add key

### 9.3 Clone the Repository

```bash
cd /root
git clone git@gitlab.com:yourusername/tienmai-space.git tienmai-bot
cd tienmai-bot
```

---

## 10. Deploy the App

### 10.1 Create Virtual Environment

```bash
cd /root/tienmai-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 10.2 Create .env File

```bash
nano /root/tienmai-bot/.env
```

Fill in:

```env
TELEGRAM_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_personal_telegram_id
EVENT_URL=               # optional: also post owner notifications as JSON to another service
EVENT_TOKEN=             # sent to it in the X-Event-Token header
GEMINI_API_KEY=your_gemini_api_key
GEMINI_BASE_URL=          # optional relay, e.g. https://<your-relay>.workers.dev (see below)
GEMINI_RELAY_TOKEN=       # shared secret the relay checks (x-relay-token)
MONGODB_URL=mongodb+srv://tienmai_user:password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
JWT_SECRET=generate_a_random_64char_string
```

To generate a JWT secret:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 10.3 Build Frontend

```bash
cd /root/tienmai-bot/frontend
npm install
npm run build
```

This creates `frontend/dist/` with all compiled static files.

### 10.4 Create Required Directories

```bash
mkdir -p /root/tienmai-bot/uploads
```

- `uploads/` — stores the portfolio resume PDF

---

## 11. Nginx Configuration

### 11.1 Create Config File

```bash
nano /etc/nginx/sites-available/tienmai
```

Paste:

```nginx
server {
    listen 80;
    server_name yourdomain.space www.yourdomain.space;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name yourdomain.space www.yourdomain.space;

    ssl_certificate /etc/letsencrypt/live/yourdomain.space/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.space/privkey.pem;

    root /root/tienmai-bot/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /admin {
        alias /root/tienmai-bot/frontend/dist;
        try_files /admin.html /admin.html;
    }

    location /api/ {
        client_max_body_size 20m;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /webhook {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

> Leave out the `ssl_*` lines for now — Certbot will add them automatically in the next step. Start with only the HTTP block, then re-add the HTTPS block after SSL is issued.

### 11.2 Enable Site

The HTTPS server includes the shared security headers (HSTS, nosniff, X-Frame-Options, Referrer-Policy, Permissions-Policy). Copy the snippet first, add `include /etc/nginx/snippets/security-headers.conf;` under `server_name` in the 443 block (as in `deploy/nginx.conf`), and hide the nginx version:

```bash
cp /root/tienmai-bot/deploy/security-headers.conf /etc/nginx/snippets/
sed -i 's/# server_tokens off;/server_tokens off;/' /etc/nginx/nginx.conf
ln -s /etc/nginx/sites-available/tienmai /etc/nginx/sites-enabled/tienmai
nginx -t
systemctl reload nginx
```

---

## 12. SSL Certificate

The domain must already be pointing to this server's IP before running Certbot.

```bash
certbot --nginx -d yourdomain.space -d www.yourdomain.space
```

Follow the prompts:
- Enter email
- Agree to terms
- Choose **Redirect HTTP to HTTPS**

Certbot edits your Nginx config and adds HTTPS automatically.

Verify auto-renewal:
```bash
certbot renew --dry-run
```

---

## 13. Systemd Service

### 13.1 Copy Service File

The service runs as its own system user `tienmai` (not root): the code and venv stay root-owned, so the app cannot change them; it can read only its own `.env` and write only `/root/tienmai-bot/uploads`. One-time setup:

```bash
useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin tienmai
chown root:tienmai /root/tienmai-bot/.env && chmod 640 /root/tienmai-bot/.env
mkdir -p /root/tienmai-bot/uploads && chown -R tienmai:tienmai /root/tienmai-bot/uploads && chmod 750 /root/tienmai-bot/uploads
chmod 711 /root    # nginx and the app users may pass through /root, not list it
```

The service file is already in the repo:

```bash
cp /root/tienmai-bot/deploy/tienmai-api.service /etc/systemd/system/tienmai-api.service
```

Or create it manually:

```bash
nano /etc/systemd/system/tienmai-api.service
```

```ini
[Unit]
Description=Tienmai FastAPI App
After=network.target mongod.service
Wants=mongod.service

[Service]
Type=simple
WorkingDirectory=/root/tienmai-bot
EnvironmentFile=/root/tienmai-bot/.env
ExecStart=/root/tienmai-bot/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 13.2 Enable and Start

```bash
systemctl daemon-reload
systemctl enable tienmai-api
systemctl start tienmai-api
systemctl status tienmai-api
```

You should see `active (running)`.

### 13.3 Check Logs

```bash
journalctl -u tienmai-api -f
```

---

## 14. GitLab CI/CD

### 14.1 Install GitLab Runner on VPS

```bash
curl -L "https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh" | bash
apt install -y gitlab-runner
```

### 14.2 Register Runner

```bash
gitlab-runner register
```

You'll be asked:
- **GitLab instance URL**: `https://gitlab.com`
- **Registration token**: Go to **GitLab → Project → Settings → CI/CD → Runners → New project runner** → copy token
- **Runner name**: anything (e.g. `vps-runner`)
- **Executor**: `shell`

### 14.3 Give Runner Sudo Permissions

```bash
usermod -aG sudo gitlab-runner
echo "gitlab-runner ALL=(ALL) NOPASSWD: ALL" >> /etc/sudoers
```

### 14.4 Create Deploy Script

```bash
nano /usr/local/bin/deploy-tienmai.sh
```

```bash
#!/bin/bash
set -e

cd /root/tienmai-bot

git pull origin main

source venv/bin/activate
pip install -r requirements.txt --quiet

cd frontend
npm install --silent
npm run build
cd ..

systemctl restart tienmai-api
```

```bash
chmod +x /usr/local/bin/deploy-tienmai.sh
```

### 14.5 .gitlab-ci.yml

Already in the repo:

```yaml
stages:
  - deploy

deploy:
  stage: deploy
  tags:
    - tienmai-space-vps
  only:
    - main
  script:
    - sudo /usr/local/bin/deploy-tienmai.sh
```

Push to `main` and the pipeline should trigger automatically.

---

## 15. Seed Initial Data

### 15.1 Seed Admin Credentials

Admin credentials are stored in MongoDB (not in `.env`). Run once on the VPS:

```bash
cd /root/tienmai-bot
source venv/bin/activate
python3 - <<'EOF'
import asyncio, os, bcrypt
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()
client = AsyncIOMotorClient(os.getenv("MONGODB_URL"))
db = client["tienmai"]

USERNAME = "admin"        # change as needed
PASSWORD = "changeme123"  # change as needed

async def seed():
    hashed = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt()).decode()
    await db["admin"].update_one({}, {"$set": {"username": USERNAME, "password": hashed}}, upsert=True)
    print(f"Admin seeded: {USERNAME}")

asyncio.run(seed())
EOF
```

After this, log in at `yourdomain.space/admin` and change credentials via **Settings tab** whenever needed.

### 15.2 Seed Profile Data

Use the Admin dashboard to fill in all profile fields via the UI after first login. Alternatively, run the inline seed script to insert a skeleton profile:

```bash
python3 - <<'EOF'
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

load_dotenv()
client = AsyncIOMotorClient(os.getenv("MONGODB_URL"))
db = client["tienmai"]

profile = {
    "name": "Your Name",
    "title": "Your Title",
    "location": "City, Country",
    "email": "you@email.com",
    "linkedin": "https://linkedin.com/in/yourusername",
    "github": "https://github.com/yourusername",
    "about": "Write a short bio here.",
    "avatar": "https://res.cloudinary.com/your-cloud/image/upload/your-avatar.jpg",
    "openToWork": False,
    "skills": [
        {"group": "Languages", "items": ["Python", "JavaScript"]},
    ],
    "experiences": [],
    "educations": [],
    "projects": [],
    "certifications": [],
    "gallery": [],
    "theme": {},
    "fonts": {}
}

async def seed():
    existing = await db["profile"].find_one({})
    if existing:
        print("Profile already exists — skipping.")
    else:
        await db["profile"].insert_one(profile)
        print("Profile seeded.")

asyncio.run(seed())
EOF
```

---

## 16. Verify Everything Works

Run through this checklist:

```
□ https://yourdomain.space              → Portfolio page loads
□ https://yourdomain.space/admin        → Admin login page loads
□ Admin login works
□ Profile data shows on the page
□ AI chatbot opens and responds
□ New conversation button clears chat history
□ JD Match Banner: upload a PDF → analysis returned
□ Resume upload works in Admin → Resume tab
□ Telegram bot responds when messaged
□ Telegram notification received when chatbot is used on website
□ Telegram notification received when JD is uploaded
□ Push to GitLab main → pipeline triggers → site updates
```

---

## 17. Second Site on the Same VPS

The same code can serve a second domain as a separate site: its own database, admin account, uploads and secrets, but no Live Apps tab. Below it is called `site2` on `example.com`: put your own key and domain in their place. Both run from the one checkout in `/root/tienmai-bot`, so every push updates both.

| | tienmai.space | example.com |
|---|---|---|
| Backend service | `tienmai-api` (port 8000) | `site2-api` (port 8005) |
| `.env` and uploads | `/root/tienmai-bot` | `/root/site2-bot` |
| Frontend build | `npm run build` → `frontend/dist` | `SITE=site2 npm run build` → `frontend/dist-site2` |
| Database | `tienmai` | `site2` (same cluster) |
| Site texts (title, SEO) | `frontend/sites.js` → `tienmai` | `frontend/sites.local.json` → `site2` (server only, not committed) |

### 17.1 DNS

In hPanel → **Domains → example.com → DNS / Nameservers**, add:

| Type | Name | Points to |
|---|---|---|
| A | `@` | the VPS IP (same as tienmai.space) |
| A | `www` | the VPS IP |

Check with `dig +short example.com` until it returns the VPS IP.

### 17.2 Secrets

```bash
mkdir -p /root/site2-bot
cp /root/tienmai-bot/deploy/second-site.env.example /root/site2-bot/.env
openssl rand -hex 32      # paste as JWT_SECRET — must differ from tienmai.space
nano /root/site2-bot/.env
useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin site2
chown root:site2 /root/site2-bot/.env && chmod 640 /root/site2-bot/.env
mkdir -p /root/site2-bot/uploads && chown -R site2:site2 /root/site2-bot/uploads && chmod 750 /root/site2-bot/uploads
```

The service runs as user `site2`: it reads the shared code in `/root/tienmai-bot` but only its own `.env` (not tienmai's) and writes only its `uploads/`.

`MONGODB_URL` and `GEMINI_API_KEY` can be the same as tienmai.space. `ADMIN_USERNAME` / `ADMIN_PASSWORD` create the first admin on startup while the `site2` database has none; after that the password is changed in Admin → Settings. Leave `TELEGRAM_TOKEN` empty to run without the bot.

### 17.3 Build the Frontend

The site's texts go in `frontend/sites.local.json` (ignored by git, merged into `SITES` in `sites.js` at build time):

```json
{
  "site2": {
    "domain": "example.com", "name": "Owner Name", "title": "Owner Name – Portfolio",
    "description": "Personal portfolio of Owner Name.", "shortDescription": "Personal portfolio of Owner Name.",
    "image": null, "liveApps": false, "profileXml": false
  }
}
```

```bash
cd /root/tienmai-bot/frontend
SITE=site2 npm run build
```

### 17.4 Backend Service

```bash
cp /root/tienmai-bot/deploy/second-site-api.service /etc/systemd/system/site2-api.service
systemctl daemon-reload
systemctl enable --now site2-api
journalctl -u site2-api -n 20      # expect "Admin account created" on the first start
```

### 17.5 Nginx and SSL

```bash
cp /root/tienmai-bot/deploy/second-site-nginx.conf /etc/nginx/sites-available/example.com   # includes snippets/security-headers.conf (§11.2)
ln -s /etc/nginx/sites-available/example.com /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
certbot --nginx -d example.com -d www.example.com   # adds HTTPS + redirect
```

### 17.6 Deploy Script

Add the second build and restart to `/usr/local/bin/deploy-tienmai.sh`:

```bash
cd frontend
npm install --silent
npm run build
SITE=site2 npm run build
cd ..

systemctl restart tienmai-api
systemctl restart site2-api
```

### 17.7 First Login

Open `https://example.com/admin`, sign in with the admin from `.env`, then fill in the profile tabs and pick a model under **AI Models** (the chatbot needs one).

---

## Useful Commands

```bash
# View live app logs
journalctl -u tienmai-api -f

# Restart app
systemctl restart tienmai-api

# Rebuild frontend manually
cd /root/tienmai-bot/frontend && npm run build

# Reload Nginx
systemctl reload nginx

# Check Nginx config
nginx -t

# Check SSL certificate expiry
certbot certificates
```

---

## Cost Summary

| Service | Free Tier | Notes |
|---------|-----------|-------|
| Hostinger VPS | No (~$5–10/mo) | KVM 1 is enough to start |
| Hostinger Domain | No (~$2–15/yr) | `.space` domains are cheap |
| MongoDB Atlas | Yes (M0, 512 MB) | Sufficient for personal use |
| Gemini API | Yes (generous limits) | Upgrade if traffic grows |
| Cloudinary | Yes (25 GB storage) | More than enough |
| GitLab | Yes | Unlimited private repos |
| Telegram Bot | Yes | Always free |
