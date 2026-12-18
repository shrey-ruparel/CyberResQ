# CyberResQ

**India's cyber-safety platform.** Understand cyber threats, check your exposure, practise spotting scams
and get help fast. Built with Django.

Live: <https://cyberresq.onrender.com>

## Features

| Area | What it does |
|---|---|
| **Cyber Crimes** | Encyclopedia of cyber crimes with how they work, impact, prevention tips and reporting steps. Trending by views. |
| **Training Vertices (Academy)** | 7 interactive missions (UPI fraud, digital arrest, phishing, investment scams, ransomware, social media, cyber hygiene) with lessons, quizzes, XP, ranks and a printable certificate. Progress is saved in the browser, so no account is needed. |
| **Message Analyzer** | Paste an SMS/WhatsApp/email and get a phishing verdict with highlighted red flags. Uses a DistilBERT model when available, otherwise a rule-based engine. |
| **URL Security Scan** | Checks a link against VirusTotal, URLhaus and PhishTank, plus WHOIS age, SSL, look-alike domains and an AI risk summary. |
| **Phone Exposure Check** | Parses Indian numbers (carrier, line type), flags risky patterns and known leaks. |
| **Email Breach Check** | Looks up an email in the XposedOrNot breach database. |
| **Password Strength Scan** | Runs entirely in the browser; passwords are never sent anywhere. |
| **Phishing Simulation, Risk Calculator, Dark Web, Aadhaar & Citizen Safety guides** | Hands-on awareness pages. |
| **AI Chatbot** | Google Gemini assistant focused on Indian cyber law and official reporting channels. |
| **Report / Need Help** | Step-by-step reporting guide pointing to 1930 and cybercrime.gov.in. |
| **Admin panel** | Manage crimes (with images), chatbot settings and conversation analytics. Audit-logged. |
| **हिन्दी** | One-click Hindi translation. |

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env          # optional: add API keys
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py setup_data   # sample crimes (+ admin if ADMIN_EMAIL/ADMIN_PASSWORD are set)
.\.venv\Scripts\python.exe manage.py runserver
```

Open <http://127.0.0.1:8000>. The admin sign-in is at `/admin-access/`.

Run the tests:

```powershell
.\.venv\Scripts\python.exe manage.py test main
```

### Environment variables

All are optional locally; see [.env.example](.env.example).

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Required in production (`DEBUG=false`). |
| `DEBUG` | Defaults to `true` locally, `false` on Render. |
| `DATABASE_URL` | Postgres connection string. SQLite is used when unset. |
| `ALLOWED_HOSTS` | Extra comma-separated hostnames (the Render hostname is added automatically). |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | AI chatbot. A key saved in the admin panel takes priority. |
| `GROQ_API_KEY`, `VIRUSTOTAL_API_KEY` | Extra signals for the URL and phone scanners. |
| `ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Admin account created by `setup_data`. |

### Optional: ML message classifier

The analyzer falls back to rules unless the trained model is present at `main/ai_model/saved_model_v3/`.
To train it:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe main\ai_model\train_cybersafe_model.py
.\.venv\Scripts\python.exe main\ai_model\evaluate_model.py
```

### Optional: video lessons

Drop `.mp4` or `.webm` files into `static/video/` and they appear on the Academy page automatically.

## Deploy to Render

The repo includes a [render.yaml](render.yaml) blueprint (web service plus a Postgres database):

1. Push this repository to GitHub.
2. Render Dashboard → **New → Blueprint** → select the repository.
3. Fill in the optional secrets it asks for (`GEMINI_API_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, …).

[build.sh](build.sh) installs dependencies, collects static files, runs migrations and seeds the starter content.

> Free-tier notes: the service sleeps after inactivity, Render's free Postgres expires after 30 days (point
> `DATABASE_URL` at a free Neon database for a permanent one), and uploaded crime images are stored on the
> instance disk, so they are lost on redeploy.

## Project structure

```
cysafe_project/      Django settings and root URLs
main/
  views.py           Pages and JSON APIs
  training.py        Academy course content (modules, lessons, quizzes, ranks)
  models.py          Crimes, chatbot config/conversations, audit log, admin user
  ai_model/          URL checker, phone checker and the DistilBERT classifier scripts
  management/        setup_data and maintenance commands
  tests/             Test suite
templates/           Django templates (main/, admin/, 404/500)
static/              CSS, JS (academy.js, fx.js, i18n.js, main.js), images
```

## Need help now?

If you are a victim of cybercrime in India, call **1930** or report at **[cybercrime.gov.in](https://cybercrime.gov.in)**.
