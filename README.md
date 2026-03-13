# Digital Bank Account Opening System (Flask + PostgreSQL)

## Features
- **Online Account Application** (customer fills details)
- **Document Upload (KYC)** (Aadhaar + PAN + Photo)
- **Iris Verification (Laptop Camera Simulation)** (browser webcam snapshot)
- **AI Document Verification** (OCR via Tesseract when available; falls back safely)
- **Bank Officer Verification Dashboard** (review + approve/reject)
- **Customer Banking Dashboard** (track status + downloads)

## Tech used
- **Frontend**: HTML, CSS, Bootstrap, JavaScript
- **Backend**: Python, Flask
- **Database**: PostgreSQL (via SQLAlchemy + psycopg2)

## Setup (Windows / PowerShell)

### 1) Create PostgreSQL database
Create a database named `TestDB` (or any name you want in pgAdmin/psql):

```sql
CREATE DATABASE "TestDB";
```

### 2) Create virtual environment + install dependencies
From `d:\ntk`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3) Configure environment variables
Copy `.env.example` to `.env` and update values:

- `SECRET_KEY`
- `DATABASE_URL` (PostgreSQL connection string)
- Optional: `DEFAULT_OFFICER_EMAIL`, `DEFAULT_OFFICER_PASSWORD`

Example `DATABASE_URL`:
`postgresql://postgres:sql%40123@localhost:5432/TestDB`

### 4) Run the app

```powershell
python app.py
```

Open the site at `http://127.0.0.1:5001`.

#### If port 5001 is already used (other project)
Run on another port (example: 5002):

```powershell
$env:PORT=5002
python app.py
```

## How to use

### Customer flow
1. Register as customer
2. Go to **Application form** and save details
3. Upload **KYC** (Aadhaar + PAN + Photo)
4. Capture **Iris** (webcam simulation)
5. Click **Submit application** (runs AI checks + sends to officer)

### Officer flow
1. Set `DEFAULT_OFFICER_EMAIL` and `DEFAULT_OFFICER_PASSWORD` in `.env` (first run creates it)
2. Login with that officer account
3. Open **Officer Dashboard** → Review → Approve/Reject

## Notes / Next upgrades (optional)
- **Enable OCR**: Install Tesseract OCR on Windows and ensure `tesseract` is available in PATH.
  - After that, the module in `ai_verification.py` will extract text for Aadhaar/PAN checks.
- Replace the demo checks with stronger validation + fraud detection (OpenCV pipelines, liveness, etc.)
- Add email/SMS notifications
- Add admin role and audit logs
- Add multi-application history per user