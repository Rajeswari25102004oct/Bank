# Digital Bank Account Opening System — Project Documentation

## 1. Project Title
**Digital Bank Account Opening System**

## 2. Objective (Why this project?)
Customers can apply for a bank account **anytime, anywhere** without visiting a branch. This improves:
- **Accessibility** (remote onboarding)
- **Convenience** (paperless workflow)
- **Speed** (automated AI/OCR checks + officer approval)

## 3. Technology Stack
- **Frontend**: HTML, CSS, Bootstrap, JavaScript
- **Backend**: Python, Flask
- **Database**: PostgreSQL (via SQLAlchemy + psycopg2)
- **AI/OCR**: Tesseract OCR (`pytesseract`) + Pillow
- **Camera Simulation**: Browser webcam capture + optional OpenCV quality checks

## 4. User Roles
### 4.1 Customer
- Register / Login
- Fill online application form
- Upload KYC documents
- Capture iris image (laptop camera simulation)
- Submit application and track status

### 4.2 Bank Officer
- Login (officer role)
- View submitted applications
- Review KYC + iris capture
- Approve / Reject with notes

## 5. Modules Implemented
### 5.1 Online Account Application
Customer fills:
- Name (from registration)
- Email (from registration)
- Phone
- Address
- Account type (Savings/Current/Salary)

### 5.2 Document Upload (KYC)
Customer uploads **3 required documents**:
- **Aadhaar**
- **PAN**
- **Photo**

Features:
- Upload + download documents
- **Delete wrong upload** and re-upload correct document
- Re-uploading the same doc type auto-replaces the old one

### 5.3 Iris Verification (Laptop Camera Simulation)
Customer uses browser webcam:
- Start camera
- Capture image
- Save capture

Notes:
- Capture is compressed (JPEG) to avoid request size errors
- Optional OpenCV checks reject blurry/too-small captures

### 5.4 AI Document Verification (OCR)
Runs during **Submit application**:
- Uses **Tesseract OCR** for Aadhaar & PAN
- Aadhaar detection:
  - finds **12-digit Aadhaar pattern** OR keywords
- PAN detection:
  - finds PAN pattern like **ABCDE1234F** OR keywords
- **Name Match**:
  - extracts name from Aadhaar OCR + PAN OCR
  - validates both names match (tolerant token comparison)

If OCR is not available, submission shows:
- **FAIL — OCR not available**

### 5.5 Bank Officer Verification Dashboard
Officer can:
- Filter applications (pending/approved/rejected)
- Review application details, documents, iris image
- Approve/Reject with notes

### 5.6 Customer Banking Dashboard
Customer can:
- Track application status
- See AI verification result/reason
- See uploads and delete/re-upload if needed

## 6. Workflow (End-to-End)
1. Customer registers
2. Customer fills application form
3. Customer uploads Aadhaar, PAN, Photo
4. Customer completes iris capture
5. Customer submits application
6. System runs AI/OCR checks (AI verification result stored)
7. Officer reviews and approves/rejects
8. Customer sees final status

## 7. Application Status Values
Common status flow:
- `draft` → `submitted` → `pending_officer` → `approved` / `rejected`

## 8. Database Design (Tables)
The SQL schema is available in:
- `database.sql`

Main tables:
- `users`: stores customer/officer accounts
- `account_applications`: stores application form + status + AI result
- `kyc_documents`: stores Aadhaar/PAN/Photo file metadata
- `iris_captures`: stores iris capture metadata

## 9. Project Structure
Key files/folders:
- `app.py`: run server entry point (supports `PORT`)
- `app/`: Flask app package
  - `__init__.py`: app factory + DB init
  - `models.py`: SQLAlchemy models
  - `routes.py`: customer/officer/auth routes
  - `templates/`: HTML pages (Bootstrap)
  - `static/`: CSS/JS
- `uploads/`
  - `kyc_documents/<application_id>/...`
  - `iris/...`
- `ai_verification.py`: OCR + AI checks (Aadhaar/PAN + name match)
- `iris_verification.py`: optional OpenCV capture checks
- `database.sql`: PostgreSQL schema script (or equivalent)

## 10. Setup & Run (Windows PowerShell)
### 10.1 Database Setup (PostgreSQL)
1. Create DB in pgAdmin or psql:

```sql
CREATE DATABASE "TestDB";
```

2. Set your connection string in `.env`:
   - `DATABASE_URL=postgresql://postgres:sql%40123@localhost:5432/TestDB`

### 10.2 Run Application
1. Install dependencies and start the server:

```powershell
cd d:\ntk
py -m pip install -r requirements.txt
py app.py
```

2. Open the application:
- `http://127.0.0.1:5001` (if `PORT=5001` in `.env`)

## 11. OCR (Tesseract) Setup
To enable AI verification:
1. Install Tesseract OCR (Windows)
2. Set in `.env` the path:
   - `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe`
3. Restart the app and submit again

## 12. Test Plan (Demo Steps)
- Register customer
- Fill application form (phone/address)
- Upload Aadhaar, PAN, Photo
- Capture iris
- Submit application → check AI verification result
- Login as officer → review → approve/reject
- Return to customer dashboard → verify final status

