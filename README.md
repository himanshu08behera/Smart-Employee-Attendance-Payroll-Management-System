# PayrollPro — Smart Employee Attendance & Payroll Management System (Django)

A modular full-stack Django web application featuring **Company (Admin) and Employee portals**, **daily expiring QR code attendance with webcam scanning**, **leave approval workflows**, and **automated ReportLab PDF salary slip generation**.

---

## Key Features
- **Dual-Portal Multi-Company Architecture:** Companies register to receive a unique Company Code (e.g., `CMP1001`) and manage departments/employees; employees activate accounts using Company Code + Employee ID + registered phone number.
- **Daily QR Code Attendance & Webcam Scanner:** Generates date-locked random QR codes per employee daily (`qrcode`, `Pillow`) and validates check-in/check-out scans via webcam (`scanner.js`), rejecting expired, cross-company, or duplicate scans.
- **Automated Attendance Classification & Movement Log:** Tracks exact check-in/check-out timestamps and classifies daily status (`Present`, `Half Day`, `Absent`) using configurable company hour thresholds.
- **Leave Management Workflow:** Employees submit leave requests; approved leaves automatically mark attendance records as `Leave`.
- **Automated Payroll Engine & Reports:** Calculates working days (excluding Sundays), paid days (`Present + 0.5 × Half Day + Paid Leave`), allowances, and deductions—exporting **PDF salary slips** (`reportlab`), **CSV/printable monthly reports**, and salary forecasts.
- **Demo Data Seeder & Unit Tests:** Includes a custom `seed_demo` management command and automated Django `TestCase` coverage.

---

## Tech Stack
- **Backend:** Python, Django (`>=5.2`), Django ORM, SQLite
- **QR & Document Generation:** `qrcode`, `Pillow`, `reportlab` (PDF salary slips)
- **Frontend:** Django Templates, HTML, CSS, JavaScript (`main.js`, `scanner.js`)

---

## Screenshots

### Portal Landing Page
![Landing Page](screenshotss/landing.png)

### Company Admin Panel (Dashboard, Employees & Payroll Report)
![Company Dashboard](screenshotss/company-dashboard.png)
![Employees Directory](screenshotss/employees.png)
![Monthly Attendance & Payroll Report](screenshotss/payroll-report.png)

### Employee Portal (Dashboard, Daily QR Code & Leave Requests)
![Employee Dashboard](screenshotss/employee-dashboard.png)
![Employee Daily QR Code](screenshotss/employee-qr.png)
![Employee Leave Management](screenshotss/employee-leaves.png)

---

## Architecture Overview
```text
Smart-Employee-Attendance-Payroll-Management-System/
├── SmartAttendancePayroll/     # Project settings & root URL configuration
├── accounts/                   # Company/Employee registration, activation & auth
├── employees/                  # Department & Employee CRUD, search & filtering
├── attendance/                 # Attendance, DailyQR, ScanLog models & QR scanner
├── leaves/                     # Leave request, approval & auto-attendance sync
├── payroll/                    # SalarySlip, calculation engine (utils.py), PDF/CSV reports
├── dashboard/                  # Role-based dashboards, announcements & seed_demo command
├── screenshots/                # Application screenshots
├── static/                     # CSS & JavaScript (main.js, scanner.js)
├── templates/                  # Shared HTML templates
└── requirements.txt
```

---

## Salary Calculation Logic
- **Per-Day Salary:** `Monthly Salary / Working Days in Month` *(Sundays excluded)*
- **Paid Days:** `Present Days + (Half Days × 0.5) + Paid Leaves`
- **Net Salary:** `(Per-Day Salary × Paid Days) + Allowances - Deductions`

---

## Run Locally

1. **Clone the repository and create a virtual environment**
```bash
git clone https://github.com/himanshu08behera/Smart-Employee-Attendance-Payroll-Management-System.git
cd Smart-Employee-Attendance-Payroll-Management-System
python -m venv venv
```

Activate the virtual environment:
- **Windows:** `venv\Scripts\activate`
- **Mac / Linux:** `source venv/bin/activate`

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Apply migrations, load sample data, and start the server**
```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser *(use `localhost` / `127.0.0.1` so the browser allows webcam access for the QR scanner)*.

### Demo Credentials (created by `seed_demo`)
- **Company Admin:** Username `democompany` | Password `Demo@123`
- **Employee Portal:** Company Code `CMP1001` | Employee ID `EMP001` | Password `Emp@1234`

---

## Running Tests
```bash
python manage.py test
```
