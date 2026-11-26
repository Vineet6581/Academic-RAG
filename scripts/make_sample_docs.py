"""Generate a small enterprise document corpus (fictional company "Nimbus Systems Pvt. Ltd.")
in every format the system supports: PDF, Word, HTML, Markdown and TXT."""
from pathlib import Path

import docx
from fpdf import FPDF

OUT = Path(__file__).resolve().parent.parent / "docs_corpus"

LEAVE = {
    "title": "Nimbus Systems - Leave and Attendance Policy (v3.2, effective 1 April 2025)",
    "sections": [
        ("1. Scope", "This policy applies to all full-time employees of Nimbus Systems Pvt. Ltd. in India. Interns and contract staff are covered by their individual agreements. The policy is owned by the Human Resources department and reviewed every year in March."),
        ("2. Annual (Earned) Leave", "Every full-time employee earns 24 days of paid annual leave per calendar year, credited at 2 days per month. A maximum of 10 unused annual leave days may be carried forward into the next year; any balance above 10 days lapses on 31 December. Annual leave of more than 5 consecutive working days must be applied for at least 14 days in advance through the HRMS portal and approved by the reporting manager."),
        ("3. Sick Leave", "Employees receive 12 days of paid sick leave per year. Sick leave cannot be carried forward. A medical certificate from a registered medical practitioner is required for sick leave longer than 3 consecutive days."),
        ("4. Casual Leave", "Employees receive 6 days of casual leave per year for personal matters. Casual leave cannot be combined with annual leave and cannot exceed 2 consecutive days."),
        ("5. Parental Leave", "Birthing mothers are entitled to 26 weeks of paid maternity leave in line with the Maternity Benefit (Amendment) Act, 2017. Fathers and secondary caregivers receive 15 working days of paid paternity leave, to be taken within 6 months of the child's birth or adoption. Adoptive mothers of a child below 3 months receive 12 weeks of leave."),
        ("6. Public Holidays", "The company observes 10 public holidays each year. The holiday calendar is published by HR in the first week of December for the following year. Employees may also choose 2 optional (restricted) holidays from a published list."),
        ("7. Attendance and Working Hours", "Standard working hours are 9:30 AM to 6:30 PM, Monday to Friday, including a one-hour lunch break. Core collaboration hours are 11:00 AM to 4:00 PM, during which employees are expected to be reachable. Attendance is recorded through the biometric system in office or through the HRMS check-in for remote days."),
        ("8. Leave Without Pay", "Leave without pay (LWP) of up to 30 days may be granted in exceptional circumstances with approval from both the reporting manager and the HR Business Partner. LWP beyond 30 days requires approval from the Head of HR."),
        ("9. Leave Encashment", "On resignation or retirement, unused annual leave up to a maximum of 30 days is encashed at the employee's basic salary rate. Sick leave and casual leave are not encashable."),
    ],
}

SECURITY = {
    "title": "Nimbus Systems - Information Security Policy",
    "sections": [
        ("Purpose", "This policy protects the confidentiality, integrity and availability of Nimbus Systems information assets. It applies to all employees, contractors and third parties who access company systems. The Chief Information Security Officer (CISO) owns this policy."),
        ("Passwords", "Passwords must be at least 14 characters long and include upper-case letters, lower-case letters, numbers and symbols. Passwords must be changed every 90 days and the last 12 passwords cannot be reused. Accounts are locked for 30 minutes after 5 consecutive failed login attempts."),
        ("Multi-Factor Authentication", "Multi-factor authentication (MFA) is mandatory for email, VPN, the HRMS portal, source code repositories and all cloud consoles. The approved authenticator is Microsoft Authenticator; SMS codes are only allowed as a temporary fallback for up to 7 days."),
        ("Data Classification", "Information is classified into four levels: Public, Internal, Confidential and Restricted. Restricted data includes customer personal data, payment card data, source code and unreleased financial results. Restricted data must be encrypted at rest using AES-256 and in transit using TLS 1.2 or higher, and must never be stored on personal devices or shared through personal email."),
        ("Devices", "Only company-issued laptops with full-disk encryption (BitLocker) and the approved endpoint protection agent may connect to the corporate network. Screens must lock automatically after 5 minutes of inactivity. USB mass-storage devices are blocked by default; exceptions require CISO approval."),
        ("Incident Reporting", "Any suspected security incident, including phishing emails, lost devices or unusual account activity, must be reported to the Security Operations Centre within 1 hour by emailing security@nimbussystems.example or calling extension 4357. Lost or stolen laptops must also be reported to the local police within 24 hours. Under the DPDP Act 2023, personal data breaches are notified to the Data Protection Board as required by law."),
        ("Acceptable Use", "Company systems are for business use. Installing unlicensed software, using unapproved generative AI tools with Confidential or Restricted data, and disabling security controls are prohibited. Violations may lead to disciplinary action up to and including termination."),
        ("Security Training", "All employees must complete security awareness training within 30 days of joining and a refresher course every 12 months. Quarterly phishing simulations are run by the security team."),
    ],
}

EXPENSE_HTML = """<!DOCTYPE html>
<html><head><title>Travel and Expense Policy</title><style>body{font-family:sans-serif}</style></head>
<body>
<h1>Nimbus Systems - Travel and Expense Policy</h1>
<p>This policy explains how employees book business travel and claim reimbursement for business expenses. It is owned by the Finance department.</p>
<h2>1. Approval</h2>
<p>All business travel must be pre-approved by the reporting manager in the Travel Desk portal. International travel additionally requires approval from the department head at least 21 days before departure.</p>
<h2>2. Air Travel</h2>
<p>Employees in bands L1 to L4 travel in economy class for all flights. Employees in band L5 and above may book business class for flights longer than 6 hours. Flights must be booked through the corporate Travel Desk at least 7 days in advance whenever possible.</p>
<h2>3. Hotels</h2>
<table>
<tr><th>City category</th><th>Maximum room rate per night</th></tr>
<tr><td>Metro cities (Mumbai, Delhi NCR, Bengaluru, Chennai, Hyderabad, Pune, Kolkata)</td><td>INR 7,500</td></tr>
<tr><td>Other Indian cities</td><td>INR 4,500</td></tr>
<tr><td>International</td><td>USD 200</td></tr>
</table>
<h2>4. Daily Allowance</h2>
<p>A per diem (daily allowance) for meals and local incidentals is paid at INR 1,500 per day for domestic travel and USD 60 per day for international travel. Alcohol is never reimbursable.</p>
<h2>5. Local Conveyance</h2>
<p>Taxi and ride-hailing expenses for business purposes are reimbursed at actuals. Use of a personal car is reimbursed at INR 12 per kilometre and a personal two-wheeler at INR 5 per kilometre.</p>
<h2>6. Submitting Claims</h2>
<p>Expense claims must be submitted in the Expense portal within 30 days of the expense date, with itemised receipts for every expense above INR 500. Claims submitted after 60 days will not be reimbursed. Approved claims are paid with the next monthly payroll cycle.</p>
<h2>7. Corporate Card</h2>
<p>Employees who travel more than 4 times a quarter may apply for a corporate credit card. The corporate card must not be used for personal expenses; any personal charge must be repaid within 7 days.</p>
</body></html>
"""

REMOTE_MD = """# Nimbus Systems - Hybrid and Remote Work Guidelines

These guidelines describe how employees work from home and from the office under the hybrid model introduced in January 2024.

## Eligibility

All full-time employees who have completed their **probation period of 6 months** are eligible for hybrid work. Roles that require physical presence (facilities, lab and data-centre staff) are excluded.

## Office Attendance

- Hybrid employees must work from the office at least **3 days per week**.
- Tuesday and Thursday are **anchor days** when whole teams are expected in the office.
- Fully remote arrangements need approval from the department head and HR and are reviewed every 6 months.

## Home Office Setup

- Employees receive a one-time **home office allowance of INR 15,000** to buy a chair, desk or monitor.
- A monthly **internet reimbursement of up to INR 1,000** is paid against a valid bill.
- Company laptops must connect through the corporate VPN when accessing internal systems.

## Working From Another Location

Working from another city in India for up to **20 days per year** is allowed with manager approval. Working from outside India is not permitted for more than **14 days** in a calendar year and always requires prior approval from HR and Legal because of tax and data-protection rules.

## Communication Norms

- Be reachable on Microsoft Teams during core hours (11:00 AM to 4:00 PM).
- Respond to messages from teammates within **4 working hours**.
- Cameras should be on for team meetings unless bandwidth is poor.
- Avoid scheduling meetings after 7:00 PM IST unless working with other time zones.

## Health and Safety

Employees should take a short break every hour and report ergonomic issues to the Facilities team. The Employee Assistance Programme (EAP) offers free, confidential counselling 24x7.
"""

ONBOARDING_TXT = """NIMBUS SYSTEMS - NEW EMPLOYEE ONBOARDING GUIDE

Welcome to Nimbus Systems! This guide covers your first 90 days.

BEFORE DAY 1
- Submit identity proof (Aadhaar or passport), PAN card, education certificates and relieving letter from your previous employer through the pre-joining portal.
- Complete the background verification consent form. Background verification is carried out by an external agency and usually takes 10 working days.

DAY 1
- Report to the reception at 9:30 AM. Your buddy and HR coordinator will meet you.
- Collect your company laptop and ID card from the IT help desk on the ground floor.
- Set up multi-factor authentication with the IT team before accessing email.
- Attend the induction session from 11:00 AM to 1:00 PM covering company values, policies and benefits.

FIRST WEEK
- Every new joiner is assigned a buddy for the first 3 months. The buddy is a peer from your team who helps you settle in.
- Enrol in health insurance through the benefits portal within 15 days of joining. The group health insurance covers the employee, spouse, two children and parents, with a sum insured of INR 5 lakh per family.
- Open a salary account with one of the partner banks if you do not want to use an existing account.

FIRST 30 DAYS
- Complete mandatory e-learning: Code of Conduct, Information Security Awareness, POSH (Prevention of Sexual Harassment) and Data Privacy. All four must be finished within 30 days.
- Agree your 90-day goals with your manager.

PROBATION
- The probation period is 6 months. A probation review meeting is held with your manager in month 5. On successful completion you receive a confirmation letter from HR.
- The notice period during probation is 30 days; after confirmation it is 60 days.

PAYROLL AND BENEFITS
- Salary is credited on the last working day of every month.
- Provident Fund (PF) is contributed at 12% of basic salary by both employee and employer.
- Employees can contribute to the National Pension System (NPS) through payroll.

USEFUL CONTACTS
- HR help desk: hr@nimbussystems.example
- IT help desk: extension 4848
- Payroll queries: payroll@nimbussystems.example
"""

CODE_OF_CONDUCT = {
    "title": "Nimbus Systems - Code of Business Conduct",
    "sections": [
        ("Our Commitment", "Nimbus Systems is committed to acting with integrity, respect and fairness. This Code applies to every director, employee and contractor. Breaches of the Code may result in disciplinary action, including termination of employment."),
        ("Gifts and Hospitality", "Employees may accept gifts from business partners only if their value does not exceed INR 3,000 per occasion. Gifts of cash or cash equivalents such as gift cards are never permitted. Any gift above the limit must be declared to the Compliance team within 7 days and returned or handed over."),
        ("Conflicts of Interest", "Employees must disclose any situation where personal interests may conflict with the interests of the company, such as a financial interest in a supplier or a relative working for a competitor. Disclosures are made annually and whenever a new conflict arises, using the Conflict of Interest form."),
        ("Anti-Bribery", "Offering, paying or accepting bribes or facilitation payments is strictly prohibited, in line with the Prevention of Corruption Act, 1988. Payments to government officials of any kind require prior written approval from Legal."),
        ("Workplace Respect", "Nimbus Systems has zero tolerance for harassment and discrimination. Complaints of sexual harassment are handled by the Internal Committee (IC) under the POSH Act, 2013, and must be resolved within 90 days of the complaint."),
        ("Speaking Up (Whistleblower Policy)", "Employees can report concerns confidentially through the Ethics Hotline at 1800-123-4567 or ethics@nimbussystems.example. Reports can be made anonymously. Retaliation against anyone who raises a concern in good faith is prohibited."),
        ("Social Media", "Employees must not share confidential company information on social media and must make clear that personal opinions are their own. Only the Corporate Communications team may speak to the media on behalf of the company."),
    ],
}


def write_pdf(doc, path):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    nl = {"new_x": "LMARGIN", "new_y": "NEXT"}
    pdf.multi_cell(0, 8, doc["title"], **nl)
    pdf.ln(4)
    for heading, body in doc["sections"]:
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(0, 7, heading, **nl)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, body, **nl)
        pdf.ln(3)
    pdf.output(str(path))


def write_docx(doc, path):
    d = docx.Document()
    d.add_heading(doc["title"], level=1)
    for heading, body in doc["sections"]:
        d.add_heading(heading, level=2)
        d.add_paragraph(body)
    d.save(str(path))


def main():
    OUT.mkdir(exist_ok=True)
    write_pdf(LEAVE, OUT / "Leave_and_Attendance_Policy.pdf")
    write_docx(SECURITY, OUT / "Information_Security_Policy.docx")
    write_pdf(CODE_OF_CONDUCT, OUT / "Code_of_Business_Conduct.pdf")
    (OUT / "Travel_and_Expense_Policy.html").write_text(EXPENSE_HTML, encoding="utf-8")
    (OUT / "Hybrid_Remote_Work_Guidelines.md").write_text(REMOTE_MD, encoding="utf-8")
    (OUT / "Onboarding_Guide.txt").write_text(ONBOARDING_TXT, encoding="utf-8")
    for p in sorted(OUT.iterdir()):
        print(f"{p.stat().st_size:7d} bytes  {p.name}")


if __name__ == "__main__":
    main()
