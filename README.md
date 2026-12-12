# PayrollPro - Smart Attendance & Payroll (Django)

Daily QR code attendance + leave management + automatic salary slips.
Two sides: **Company** (admin) and **Employee**.

## How to run
```
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo        # optional: demo company with data
python manage.py runserver
```
Open http://127.0.0.1:8000/  (use localhost, the browser allows webcam only on localhost or https)

Demo logins (after seed_demo):
- Company  : username `democompany`  password `Demo@123`
- Employee : company code `CMP1001`, Employee ID `EMP001`, password `Emp@1234`

Run the test cases: `python manage.py test`

## How it works
1. Company registers -> gets a **company code** (example CMP1234).
2. Company adds departments and employees (only these people can use the employee side).
3. Employee opens "I am an Employee" -> **Activate account** with company code + Employee ID + registered phone number, sets a password.
4. Every day the employee opens **My QR Code**. A new random QR is created for that day (valid only that date).
5. Company opens **QR Scanner** (webcam). 1st scan = check-in, 2nd scan = check-out.
   - hours >= full day hours -> Present, >= half day hours -> Half Day, less -> Absent (set in Company Settings)
   - QR of another company / old date / fake QR is rejected, duplicate scans are ignored
6. Every scan is saved in **Movement Log** (who came, when, when left).
7. Employees apply leave, company approves -> attendance is marked as Leave automatically.
8. Company generates salary slips (PDF), monthly report (CSV / print) and salary prediction.

## Salary formula
- per day salary = monthly salary / working days of the month (Sundays are off)
- paid days = present + (half days x 0.5) + paid leave
- net salary = per day salary x paid days + allowances - deductions

## Project structure (one app for one work)
- accounts   : company/employee register, login, activation, settings, change password
- employees  : Department, Employee model + CRUD + search/filter
- attendance : Attendance, DailyQR, ScanLog models, QR generate + scanner
- leaves     : leave apply / approve / reject
- payroll    : SalarySlip, salary calculation (payroll/utils.py), PDF, reports, prediction
- dashboard  : dashboards of both sides, announcements, seed_demo command
- templates/ , static/css/style.css , static/js (main.js, scanner.js)
