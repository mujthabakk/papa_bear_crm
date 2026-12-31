import json, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
                                Preformatted, KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents

OUT = sys.argv[1]
INK = colors.HexColor('#1F2430'); MUTED = colors.HexColor('#5B6170'); LINE = colors.HexColor('#D9DCE3')
SOFT = colors.HexColor('#F4F5F8'); ACCENT = colors.HexColor('#8A5A2B')
MCOL = {'GET': '#2E7D4F', 'POST': '#1F5FA8', 'PATCH': '#9A6A00', 'PUT': '#7A3EA0', 'DELETE': '#B23B3B'}

ss = getSampleStyleSheet()
H1 = ParagraphStyle('H1', parent=ss['Heading1'], fontSize=18, textColor=INK, spaceBefore=6, spaceAfter=8)
H2 = ParagraphStyle('H2', parent=ss['Heading2'], fontSize=13, textColor=ACCENT, spaceBefore=10, spaceAfter=4)
B = ParagraphStyle('B', parent=ss['BodyText'], fontSize=9, leading=12.5, textColor=INK)
SM = ParagraphStyle('SM', parent=B, fontSize=8, leading=10.5)
SMB = ParagraphStyle('SMB', parent=SM, fontName='Helvetica-Bold')
LBL = ParagraphStyle('LBL', parent=SM, fontName='Helvetica-Bold', textColor=MUTED, spaceBefore=4, spaceAfter=2)
CODE = ParagraphStyle('CODE', fontName='Courier', fontSize=7.4, leading=9, textColor=INK)
EPH = ParagraphStyle('EPH', parent=B, fontName='Courier-Bold', fontSize=9.5, leading=12)

story = []

class Doc(SimpleDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ('H1', 'H2'):
            lvl = 0 if f.style.name == 'H1' else 1
            key = 'k%d' % id(f)
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.getPlainText(), key, level=lvl, closed=lvl > 0)
            if True:
                self.notify('TOCEntry', (lvl, f.getPlainText(), self.page, key))

def footer(c, d):
    c.saveState(); c.setFont('Helvetica', 7.5); c.setFillColor(MUTED)
    c.drawString(18*mm, 10*mm, 'PapaBear Shop CRM - Backend API Specification v1.0')
    c.drawRightString(A4[0]-18*mm, 10*mm, 'Page %d' % d.page); c.restoreState()

def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def p(t, st=B): story.append(Paragraph(t, st))
def h1(t): story.append(CondPageBreak(60*mm)); story.append(Paragraph(t, H1))
def h2(t): story.append(CondPageBreak(30*mm)); story.append(Paragraph(t, H2))
def bullets(items):
    for i in items: story.append(Paragraph('&bull; ' + i, B))

def table(rows, widths, header=True, size=SM):
    data = [[Paragraph(c if isinstance(c, str) else str(c), SMB if (header and r == 0) else size) for c in row]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w*mm for w in widths], repeatRows=1 if header else 0)
    st = [('GRID', (0, 0), (-1, -1), 0.4, LINE), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
          ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
          ('TOPPADDING', (0, 0), (-1, -1), 2.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5)]
    if header: st.append(('BACKGROUND', (0, 0), (-1, 0), SOFT))
    t.setStyle(TableStyle(st)); return t

def code(obj):
    txt = obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=True)
    pre = Preformatted(txt, CODE)
    t = Table([[pre]], colWidths=[174*mm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), SOFT), ('BOX', (0, 0), (-1, -1), 0.4, LINE),
                           ('LEFTPADDING', (0, 0), (-1, -1), 6), ('TOPPADDING', (0, 0), (-1, -1), 4),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    return t

def ep(method, path, role, desc, params=None, body=None, resp=None, errors=None, notes=None):
    head = Paragraph('<font color="%s">%s</font>&nbsp;&nbsp;%s' % (MCOL[method], method, esc(path)), EPH)
    meta = Paragraph('<b>Role:</b> %s&nbsp;&nbsp;&nbsp;%s' % (role, desc), SM)
    block = [Spacer(1, 5), head, meta]
    if params:
        block += [Paragraph('Query / path parameters', LBL),
                  table([['Name', 'Type', 'Req', 'Description']] + params, [32, 24, 10, 108])]
    if body:
        block += [Paragraph('Request body (application/json)', LBL)]
        if isinstance(body, list):
            block += [table([['Field', 'Type', 'Req', 'Rules / description']] + body, [32, 24, 10, 108])]
        else:
            block += [code(body)]
    first = KeepTogether(block)
    story.append(first)
    if resp is not None:
        story.append(Paragraph('Response 200 / 201 (data)', LBL)); story.append(code(resp))
    if errors:
        story.append(Paragraph('Errors', LBL))
        story.append(table([['HTTP', 'code', 'When']] + errors, [14, 46, 114]))
    if notes:
        story.append(Paragraph('Notes', LBL))
        for n in notes: story.append(Paragraph('&bull; ' + n, SM))
    story.append(Spacer(1, 4))
    story.append(Table([['']], colWidths=[174*mm], rowHeights=[0.1],
                       style=[('LINEBELOW', (0, 0), (-1, -1), 0.4, LINE)]))

OWN = 'owner'; DESK = 'owner, receptionist'
BR = ['branchId', 'string', 'Y', 'Branch id in path (e.g. "mg"). Receptionist only for open branches.']
SEARCH = ['search', 'string', 'N', 'Free-text filter (case-insensitive). Phone digits also matched.']
PAGE = ['page / limit', 'int', 'N', 'Pagination. Default page=1, limit=50, max 200.']

# ---------------------------------------------------------------- sample objects
SESSION = {"role": "owner", "displayName": "Owner"}
SHOP = {"name": "Glow Unisex Salon", "address": "Kochi - three branches", "phone": "+91 98470 22001",
        "discountLimitPercent": 10, "receptionistEnabled": True, "commissionEnabled": True, "commissionPercent": 10,
        "overtimeRate": 100, "paidLeavePerYear": 12, "workingDays": 27, "weeklyOff": "Monday",
        "expenseCategories": ["Rent", "Electricity", "Products", "Food", "Cleaning", "Staff advance",
                              "Owner withdrawal", "Salary", "Others"]}
SERVICE = {"id": "sv1", "name": "Haircut", "price": 350, "minutes": 30, "active": True}
STAFF = {"id": "st1", "branchId": "mg", "code": "EMP-101", "name": "Rahul K", "roleTitle": "Senior stylist",
         "phone": "9847011220", "joining": "2023-04-01", "payKind": "monthly", "monthlySalary": 22000,
         "dailyRate": 0, "hourlyRate": 0, "commissionPercent": 0, "upiMasked": "rahul@okaxis",
         "skills": ["Haircut", "Beard trim"], "startHour": 10, "endHour": 19, "active": True,
         "advanceBalance": 2000,
         "today": {"mark": "present", "checkIn": "2026-11-29T09:58:00+05:30", "checkOut": None,
                   "late": False, "overtimeHours": 0}}
BOOKING = {"id": "b3", "branchId": "mg", "customerName": "Priya Nair", "phone": "9847011111", "serviceId": "sv1",
           "serviceName": "Haircut", "minutes": 30, "staffId": "st1", "staffName": "Rahul K",
           "start": "2026-11-29T10:30:00+05:30", "end": "2026-11-29T11:00:00+05:30",
           "status": "upcoming", "source": "online"}
LINE_S = {"kind": "service", "serviceId": "sv1", "productId": None, "name": "Haircut", "qty": 1, "price": 350,
          "amount": 350, "staffId": "st1", "staffName": "Rahul K"}
LINE_P = {"kind": "product", "serviceId": None, "productId": "p3", "name": "Conditioner 200ml", "qty": 1,
          "price": 220, "amount": 220, "staffId": "st1", "staffName": "Rahul K"}
BILL = {"id": "bl_9f2", "branchId": "mg", "number": "PB-2417", "at": "2026-11-29T11:05:00+05:30",
        "customerId": "c12", "customerName": "Priya Nair", "phone": "9847011111", "source": "online",
        "bookingId": "b3", "lines": [LINE_S, LINE_P], "subtotal": 570, "discount": 20, "total": 550,
        "tender": {"cash": 200, "upi": 350, "card": 0, "total": 550, "summary": "Cash + UPI"},
        "balance": 0, "note": "Prefers short sides", "voided": False, "voidedAt": None, "createdBy": "Reception"}
CASH = {"id": "ce_31", "branchId": "mg", "kind": "cash_out", "amount": 300, "category": "Food",
        "reason": "Tea and snacks", "staffId": None, "fromBill": False, "at": "2026-11-29T12:10:00+05:30",
        "actor": "Reception"}
PRODUCT = {"id": "p3", "branchId": "mg", "name": "Conditioner 200ml", "brand": "Dove", "category": "Hair",
           "unit": "ml", "purchasePrice": 90, "sellingPrice": 220, "qty": 14, "minimum": 6, "use": "retail",
           "supplier": "Glow Supply", "low": False, "stockValue": 1260}
MOVE = {"id": "sm1", "productId": "p1", "productName": "Hair colour 5.0", "reason": "purchase", "qty": 8,
        "at": "2026-11-23T12:00:00+05:30", "actor": "Reception", "note": "Weekly colour stock",
        "supplier": "Hue Traders", "billNumber": "HT-441"}
LEAVE = {"id": "lv_4", "branchId": "mg", "staffId": "st2", "staffName": "Anil M", "type": "casual",
         "from": "2026-12-02", "to": "2026-12-03", "halfDay": False, "days": 2, "reason": "Family function",
         "status": "pending", "decisionNote": None, "decidedBy": None, "decidedAt": None,
         "createdAt": "2026-11-29T10:00:00+05:30"}
CUSTOMER = {"id": "c12", "branchId": "mg", "name": "Priya Nair", "phone": "9847011111", "gender": "F",
            "notes": "Prefers short sides", "visits": 7, "spend": 5400, "firstVisit": "2026-03-14",
            "lastVisit": "2026-11-29"}
WAIT = {"id": "w1", "name": "Arjun", "phone": "9847099001", "serviceId": "sv4", "serviceName": "Hair spa",
        "minutes": 60, "at": "2026-11-29T11:40:00+05:30", "expected": "12:30"}
SALARY = {"id": "sal-st1-2026-11", "staffId": "st1", "staffName": "Rahul K", "month": "2026-11",
          "payKind": "salary_plus_commission", "workingDays": 27, "present": 24, "halfDays": 1, "paidLeave": 1,
          "unpaidLeave": 1, "lateDays": 2, "overtimeHours": 4, "overtimeRate": 100, "monthlySalary": 22000,
          "dailyRate": 0, "hourlyRate": 0, "hoursWorked": 0, "commissionPercent": 10, "commission": 3150,
          "bonus": 500, "bonusReason": "Diwali", "otherDeduction": 0, "deductionReason": None,
          "advanceRecovery": 1000,
          "computed": {"perDay": 814.81, "unpaidDays": 1.5, "payableDays": 24.5, "basePay": 22000,
                       "unpaidDeduction": 1222.22, "overtimePay": 400, "gross": 26050, "deductions": 2222.22,
                       "net": 23827.78},
          "status": "unpaid", "paidMode": None, "paidOn": None, "reference": None}
NOTE = {"id": "n1", "branchId": "mg", "branchName": "MG Road", "title": "Stock is low",
        "body": "Hair colour 5.0 is down to 2g. The minimum is 6g.", "at": "2026-11-29T09:10:00+05:30",
        "read": False, "forOwner": True, "forDesk": True}
ACT = {"id": "a91", "at": "2026-11-29T11:05:00+05:30", "actor": "Reception", "roleLabel": "Reception",
       "action": "Created bill PB-2417 - Priya Nair - INR 550", "branchId": "mg", "branchName": "MG Road",
       "entity": "bill", "entityId": "bl_9f2"}
BRANCH = {"id": "mg", "name": "MG Road", "address": "MG Road, Kochi", "phone": "+91 98470 22001",
          "manager": "Owner", "open": True, "billSequence": 2417, "openingCash": 2000, "dayClosed": False,
          "summary": {"todaySales": 8450, "staffActive": 9, "lowStock": 2, "pendingLeaves": 1}}

def env(data): return {"success": True, "data": data}

# ================================================================ COVER
story += [Spacer(1, 40*mm), Paragraph('PapaBear Shop CRM', ParagraphStyle('T', parent=H1, fontSize=30, leading=36)),
          Paragraph('Backend REST API Specification', ParagraphStyle('T2', parent=H1, fontSize=18, textColor=ACCENT)),
          Spacer(1, 6*mm),
          Paragraph('Version 1.0 &nbsp;|&nbsp; 29 November 2026 &nbsp;|&nbsp; For the backend developer', B),
          Spacer(1, 10*mm),
          Paragraph('This document lists every API the Flutter app needs to replace its in-memory mock data '
                    '(<font face="Courier">lib/data/mock/</font>). It was produced by reading every page, modal and '
                    'controller action in the app. For each endpoint you get the path, role, parameters, request '
                    'body, response, errors and the business rules the server must enforce.', B),
          Spacer(1, 6*mm),
          table([['Area', 'Count'],
                 ['App screens / routes reviewed', '41 (owner + reception, incl. detail pages and modals)'],
                 ['Write actions in the app (controller methods)', '38 - all mapped to endpoints'],
                 ['Endpoints in this spec', '89'],
                 ['Reports', '37 report ids (one generic report endpoint + profit)'],
                 ['Data entities', '17']], [90, 84]),
          PageBreak()]
toc = TableOfContents()
toc.levelStyles = [ParagraphStyle('TOC1', parent=B, fontSize=10.5, leading=15, fontName='Helvetica-Bold'), ParagraphStyle('TOC2', parent=B, fontSize=9, leading=12, leftIndent=12)]
story += [Paragraph('Contents', ParagraphStyle('CT', parent=H1)), toc, PageBreak()]

# ================================================================ 1 CONVENTIONS
h1('1. Conventions')
h2('1.1 Base URL, format, time and money')
bullets(['Base URL: <font face="Courier">https://api.&lt;domain&gt;/api/v1</font>. JSON in and out, UTF-8.',
         'All timestamps ISO 8601 with offset, shop timezone <b>Asia/Kolkata (+05:30)</b>. Dates as '
         '<font face="Courier">YYYY-MM-DD</font>, months as <font face="Courier">YYYY-MM</font>.',
         '"Today", "this month", day close and bill dates are computed in shop time, not UTC.',
         'Money in INR, number with 2 decimals (store as DECIMAL(12,2)). Never floats in the DB.',
         'Phone numbers stored as 10 digits only (strip spaces, +91, dashes). Validation: exactly 10 digits.',
         'IDs are opaque strings (UUID/ULID recommended). Bill numbers are human: <font face="Courier">PB-{sequence}</font> per branch.',
         'Enum values on the wire use snake_case (see section 2.1).'])
h2('1.2 Authentication and roles')
bullets(['Two logins only: <b>owner</b> and <b>receptionist</b> (no per-staff logins in v1).',
         'Login returns a JWT access token (short-lived, e.g. 12h) and a refresh token. Send '
         '<font face="Courier">Authorization: Bearer &lt;token&gt;</font> on every call.',
         'Owner can call every endpoint for every branch. Receptionist can only call endpoints marked '
         '"owner, receptionist", and only for branches that are <b>open</b>.',
         'Passwords must be stored hashed (bcrypt/argon2). The mock keeps them in plain text in ShopSettings - do not copy that.',
         'If <font face="Courier">receptionistEnabled=false</font>, receptionist login and all existing receptionist tokens are rejected.'])
h2('1.3 Branch scoping')
p('Almost all operational data (staff, bookings, bills, cash, stock, leave, customers, waiting list, salary) '
  'belongs to one branch. Those endpoints are nested under <font face="Courier">/branches/{branchId}/...</font>. '
  'Shop settings, services, notifications and activity are shop-wide. The app\'s "Switch branch" is client-side; '
  'the server enforces that a receptionist cannot read or write a paused branch (403 BRANCH_PAUSED).')
h2('1.4 Response envelope')
story.append(code({"success": True, "data": {"...": "..."}, "meta": {"page": 1, "limit": 50, "total": 132}}))
story.append(Spacer(1, 3))
story.append(code({"success": False, "error": {"code": "DAY_CLOSED",
                   "message": "The day is closed. The owner can unlock it.", "fields": {"discount": "Desk discount limit is 10%."}}}))
p('<font face="Courier">meta</font> appears only on paginated lists. Error <font face="Courier">message</font> is '
  'shown directly to the user in a toast, so keep it short and human (the app\'s current messages are listed per endpoint).')
h2('1.5 Common error codes')
story.append(table([['HTTP', 'code', 'Meaning'],
    ['400', 'VALIDATION_ERROR', 'Missing / invalid field. Put per-field text in error.fields.'],
    ['401', 'UNAUTHENTICATED', 'Missing, expired or revoked token.'],
    ['401', 'INVALID_CREDENTIALS', 'Password does not match this login.'],
    ['403', 'FORBIDDEN', 'Role not allowed (e.g. receptionist calling an owner endpoint).'],
    ['403', 'RECEPTIONIST_DISABLED', 'Receptionist login is disabled in settings.'],
    ['403', 'BRANCH_PAUSED', 'Branch is paused; only owner may access.'],
    ['404', 'NOT_FOUND', 'Entity id does not exist in this branch.'],
    ['409', 'DAY_CLOSED', 'Branch day is closed; bills / cash / attendance locked for the desk.'],
    ['409', 'INSUFFICIENT_STOCK', 'Product quantity lower than requested.'],
    ['409', 'ALREADY_PAID', 'Salary slip already paid.'],
    ['409', 'SLOT_BLOCKED', 'Walk-in would clash with an online booking.'],
    ['422', 'DISCOUNT_LIMIT', 'Receptionist discount above shop limit.'],
    ['422', 'PAYMENT_EXCEEDS_TOTAL', 'Tender total higher than bill total (+0.50 tolerance).']], [14, 46, 114]))

# ================================================================ 2 DATA MODELS
h1('2. Data models')
h2('2.1 Enums (wire values)')
story.append(table([['Enum', 'Values', 'UI label'],
    ['UserRole', 'owner | receptionist', 'Owner / Manager, Reception'],
    ['BookingStatus', 'upcoming | arrived | completed | no_show | cancelled', 'Upcoming, Arrived, Done, No-show, Cancelled'],
    ['BookingSource', 'online | walk_in', 'Online, Walk-in'],
    ['AttendanceMark', 'present | absent | half_day | leave | weekly_off | unmarked', 'Present ... Not marked'],
    ['LeaveType', 'casual | sick | unpaid', 'Casual, Sick, Unpaid'],
    ['LeaveStatus', 'pending | approved | rejected', ''],
    ['CashKind', 'cash_in | cash_out', 'Cash in, Cash out'],
    ['ProductUse', 'retail | in_shop', 'For sale, Used in services'],
    ['StockReason', 'purchase | sold | used | damaged | expired | correction', 'Stock in, Sold, Used in service, Damaged, Expired, Count correction'],
    ['SalaryStatus', 'unpaid | paid', ''],
    ['PayKind', 'monthly | daily | hourly | salary_plus_commission | commission_only', 'Monthly salary, Daily wage, Hourly pay, Salary + commission, Commission only'],
    ['PaymentMode (salary)', 'Cash | UPI | Bank', 'Cash creates a cash-out entry'],
    ['BillLine.kind', 'service | product', '']], [30, 74, 70]))

def model(name, desc, rows):
    h2(name); p(desc)
    story.append(table([['Field', 'Type', 'Notes']] + rows, [36, 30, 108]))

model('2.2 ShopSettings (one row per shop)', 'Shop-wide brand line, desk rules and salary rules.', [
    ['name / address / phone', 'string', 'Shown on receipts and Shop details.'],
    ['discountLimitPercent', 'decimal', 'Max discount a receptionist can give, % of subtotal. Owner unlimited.'],
    ['receptionistEnabled', 'bool', 'Turns the reception login on/off.'],
    ['commissionEnabled / commissionPercent', 'bool / decimal', 'Shop default commission rule.'],
    ['overtimeRate', 'decimal', 'INR per overtime hour.'],
    ['paidLeavePerYear', 'int', 'Paid leave allowance per staff per year.'],
    ['workingDays', 'int', 'Working days per month used for per-day salary.'],
    ['weeklyOff', 'string', 'Day name, e.g. "Monday".'],
    ['expenseCategories', 'string[]', 'Cash-out categories. "Salary" and "Staff advance" are reserved (see rules).'],
    ['ownerPasswordHash / receptionistPasswordHash', 'string', 'Hashed; never returned by the API.']])
model('2.3 Branch', 'A shop location. Holds its own desk state.', [
    ['id, name, address, phone, manager', 'string', 'manager defaults to "Owner".'],
    ['open', 'bool', 'Paused branches are hidden from the receptionist.'],
    ['billSequence', 'int', 'Next bill number. New branch starts at 1001. Increment atomically.'],
    ['openingCash', 'decimal', 'Drawer float at start of the business day.'],
    ['dayClosed / countedCash', 'bool / decimal?', 'Today\'s close state. Reset each new business day (see DayClose).']])
model('2.4 Service', 'Price list shared by all branches.', [
    ['id, name', 'string', 'name must match staff skills (skills store service names or ids - prefer ids).'],
    ['price', 'decimal', '> 0'], ['minutes', 'int', '> 0. Drives booking end time and availability.'],
    ['active', 'bool', 'Recommended (soft delete).']])
model('2.5 Staff', 'Employee of a branch.', [
    ['id, branchId, code', 'string', 'code auto: EMP-{100 + count}.'],
    ['name, roleTitle, phone', 'string', 'roleTitle default "Stylist". Phone 10 digits.'],
    ['joining', 'date', 'Set to creation date.'],
    ['payKind', 'PayKind', 'Default monthly.'],
    ['monthlySalary, dailyRate, hourlyRate, commissionPercent', 'decimal', 'Used by payroll by payKind.'],
    ['upiMasked', 'string', 'Payout handle, default "UPI not set".'],
    ['skills', 'string[]', 'Service names/ids this person can do.'],
    ['startHour, endHour', 'int 0-23', 'Shift. Default 10-19.'],
    ['active', 'bool', 'Inactive staff hidden from desk and availability.'],
    ['advanceBalance', 'decimal', 'Outstanding advance to recover from salary.'],
    ['today', 'object', 'Derived from AttendanceDay for today: mark, checkIn, checkOut, late, overtimeHours.']])
model('2.6 AttendanceDay', 'One row per staff per date (replaces StaffMember.today + attendanceEdits map).', [
    ['staffId, date', 'string, date', 'Unique together.'],
    ['mark', 'AttendanceMark', ''],
    ['checkIn / checkOut', 'datetime?', 'checkIn set when marked present/half_day; cleared otherwise.'],
    ['late', 'bool', 'checkIn after startHour:10.'],
    ['overtimeHours', 'decimal', ''], ['editedBy / editedAt', 'string / datetime', 'Audit for past edits.']])
model('2.7 Booking', 'Online booking or walk-in seat on the board.', [
    ['id, branchId, customerName, phone', 'string', 'Walk-in default name "Walk-in", phone may be empty.'],
    ['serviceId, serviceName, minutes', '', 'Snapshot of service at booking time.'],
    ['staffId', 'string', ''], ['start', 'datetime', 'end = start + minutes (computed).'],
    ['status', 'BookingStatus', ''], ['source', 'BookingSource', '']])
model('2.8 Bill and BillLine', 'Sales invoice. Lines can be services or retail products.', [
    ['id, branchId, number', 'string', 'number = "PB-" + branch.billSequence.'],
    ['at', 'datetime', 'Server time.'],
    ['customerId, customerName, phone', 'string', 'Customer upserted by phone.'],
    ['source', 'BookingSource', 'From linked booking, else walk_in.'],
    ['bookingId', 'string?', 'Optional link to the board.'],
    ['lines[]', 'BillLine', 'kind, serviceId?, productId?, name, qty (int >=1), price, staffId, staffName. amount = price*qty.'],
    ['discount', 'decimal', '0 <= discount <= subtotal.'],
    ['tender', 'object', 'cash, upi, card (each >= 0).'],
    ['subtotal / total / balance', 'decimal', 'Computed: total = subtotal - discount; balance = total - tender.total (pending dues).'],
    ['note', 'string?', 'Customer note.'], ['voided / voidedAt / voidedBy', 'bool / datetime / string', 'Owner only.']])
model('2.9 CashEntry', 'Manual drawer movement. Bill cash is NOT stored here - it is summed from bills.', [
    ['id, branchId, kind', '', 'cash_in | cash_out'], ['amount', 'decimal', '> 0'],
    ['category', 'string', 'One of expenseCategories.'], ['reason', 'string', 'Required.'],
    ['staffId', 'string?', 'Required when category = "Staff advance" (the mock guesses from the reason text - replace with an explicit id).'],
    ['at, actor', 'datetime, string', ''], ['fromBill', 'bool', 'Reserved; false for manual entries.']])
model('2.10 DayClose', 'One row per branch per business day.', [
    ['branchId, date', '', 'Unique.'], ['openingCash', 'decimal', ''],
    ['expected', 'decimal', 'opening + bill cash today + cash_in today - cash_out today.'],
    ['counted', 'decimal?', 'Entered at close.'], ['difference', 'decimal', 'counted - expected.'],
    ['closed', 'bool', 'Locks bills / cash / desk attendance.'], ['closedBy / closedAt / unlockedBy / unlockedAt', '', 'Audit.']])
model('2.11 Product and StockMove', 'Inventory per branch. Every quantity change writes a StockMove.', [
    ['Product: id, name, brand, category, unit, supplier', 'string', 'unit e.g. gram, ml, piece.'],
    ['purchasePrice, sellingPrice', 'decimal', 'sellingPrice 0 for in-shop items.'],
    ['qty, minimum', 'decimal', 'low = qty <= minimum. stockValue = qty * purchasePrice.'],
    ['use', 'ProductUse', 'Only retail products can be billed.'],
    ['StockMove: productId, reason, qty', '', 'qty is signed: + in, - out.'],
    ['at, actor, note, supplier?, billNumber?', '', 'supplier / billNumber for purchases; billNumber = sales bill for "sold".']])
model('2.12 LeaveRequest', '', [
    ['id, branchId, staffId, type', '', ''], ['from, to', 'date', 'Server swaps if from > to.'],
    ['halfDay', 'bool', ''], ['reason', 'string', 'Required.'], ['status', 'LeaveStatus', 'Starts pending.'],
    ['decisionNote, decidedBy, decidedAt', '', 'Owner only.']])
model('2.13 Customer', 'Per branch, unique by phone within the branch (decide with client if it should be shop-wide).', [
    ['id, name, phone, gender?, notes?', 'string', ''], ['visits, spend', 'int, decimal', 'Maintained on bill create / void.'],
    ['firstVisit, lastVisit', 'datetime', '']])
model('2.14 WaitEntry', 'Waiting bench when nobody is free.', [
    ['id, name, phone', 'string', 'Phone 10 digits.'], ['serviceId, serviceName, minutes', '', 'Snapshot.'],
    ['at', 'datetime', 'When added.'], ['expected', 'string', 'Free text, e.g. "12:30" or "after Rahul".']])
model('2.15 SalarySlip (SalaryDraft)', 'One per staff per month.', [
    ['id', 'string', 'Deterministic: sal-{staffId}-{yyyy}-{m}.'], ['staffId, month', '', 'Unique together.'],
    ['payKind + rates', '', 'Copied from staff at payroll creation.'],
    ['workingDays, present, halfDays, paidLeave, unpaidLeave, lateDays, overtimeHours, hoursWorked', 'numbers', 'From attendance for the month.'],
    ['overtimeRate, monthlySalary, commission, commissionPercent', 'decimal', ''],
    ['bonus, bonusReason, otherDeduction, deductionReason, advanceRecovery', '', 'Adjustments.'],
    ['status, paidMode, paidOn, reference', '', 'Once paid the slip is immutable.'],
    ['computed', 'object', 'See rule 7.6 - return computed values so the app does not recalc.']])
model('2.16 ClashOverride', 'Audit of walk-ins the owner forced onto a booked stylist.', [
    ['id, at, staffId, staffName, customerName, serviceName, reason, actor', '', 'reason required.']])
model('2.17 Notification and ActivityEntry', '', [
    ['Notification: id, branchId, branchName, title, body, at', '', 'Generated by server (rule 7.9).'],
    ['read', 'bool', 'Per user role recommended (owner vs desk read state).'],
    ['forOwner, forDesk', 'bool', 'Audience.'],
    ['Activity: id, at, actor, roleLabel, action, branchId, branchName', '', 'Written on every mutation (rule 7.10).'],
    ['entity, entityId', 'string', 'Recommended so the UI can deep-link.']])

# ================================================================ 3 ENDPOINTS
h1('3. Endpoints')
h2('3.1 Auth')
ep('POST', '/auth/login', 'public', 'Login page. Pick role and enter password.',
   body=[['role', 'UserRole', 'Y', 'owner | receptionist'], ['password', 'string', 'Y', 'Trimmed before compare.']],
   resp={"token": "eyJ...", "refreshToken": "rt_...", "expiresIn": 43200, "session": SESSION,
         "defaultBranchId": "mg", "home": "/owner/dashboard"},
   errors=[['401', 'INVALID_CREDENTIALS', 'Password does not match this login.'],
           ['403', 'RECEPTIONIST_DISABLED', 'The receptionist login is disabled.']])
ep('POST', '/auth/refresh', 'public', 'Swap refresh token for a new access token.',
   body=[['refreshToken', 'string', 'Y', '']], resp={"token": "eyJ...", "expiresIn": 43200})
ep('POST', '/auth/logout', DESK, 'Sign out. Revoke refresh token, log activity "Signed out".', resp={"ok": True})
ep('GET', '/auth/me', DESK, 'Restore session on app start.', resp={"session": SESSION, "shop": {"name": SHOP["name"]}})

h2('3.2 Bootstrap')
ep('GET', '/bootstrap', DESK, 'One call after login: everything the shell needs (sidebar, branch switcher, badges, pickers).',
   params=[['branchId', 'string', 'N', 'Active branch; defaults to first open branch.']],
   resp={"session": SESSION, "shop": SHOP, "services": [SERVICE], "branches": [{k: BRANCH[k] for k in ("id", "name", "open")}],
         "activeBranchId": "mg", "unreadNotifications": 3, "serverTime": "2026-11-29T11:00:00+05:30"},
   notes=['shop for a receptionist must exclude password fields (always) and may hide salary rules.',
          'serverTime lets the app replace its local shopNow() clock.'])

h2('3.3 Shop settings (Settings pages)')
ep('GET', '/shop', OWN, 'Settings > Shop details, Salary rules, Expense categories, Logins.', resp=SHOP)
ep('PATCH', '/shop', OWN, 'Edit shop details (name, address, phone). Activity: "Updated shop details".',
   body=[['name', 'string', 'N', ''], ['address', 'string', 'N', ''], ['phone', 'string', 'N', '']], resp=SHOP)
ep('PATCH', '/shop/rules', OWN, 'Salary rules page: discount limit, commission, overtime, leave, working days.',
   body=[['discountLimitPercent', 'decimal', 'N', '0-100. Activity "Desk discount limit set to X%".'],
         ['commissionEnabled', 'bool', 'N', 'Activity "Commission on at X%" / "Commission turned off".'],
         ['commissionPercent', 'decimal', 'N', '0-100'], ['overtimeRate', 'decimal', 'N', '>= 0'],
         ['paidLeavePerYear', 'int', 'N', '>= 0'], ['workingDays', 'int', 'N', '1-31'],
         ['weeklyOff', 'string', 'N', 'Monday..Sunday']], resp=SHOP)
ep('PATCH', '/shop/access/receptionist', OWN, 'Logins page: enable / disable reception login.',
   body=[['enabled', 'bool', 'Y', 'Disabling revokes receptionist tokens.']], resp={"receptionistEnabled": False})
ep('PUT', '/shop/access/password', OWN, 'Logins page: change owner or receptionist password.',
   body=[['target', 'string', 'Y', 'owner | receptionist'], ['password', 'string', 'Y', 'Min 4 chars ("Use at least 4 characters.")'],
         ['currentPassword', 'string', 'N', 'Recommended when target = owner.']], resp={"ok": True})
ep('GET', '/shop/expense-categories', DESK, 'Category picker on the Cash out modal.', resp=SHOP["expenseCategories"])
ep('POST', '/shop/expense-categories', OWN, 'Add category. Ignore duplicates / empty.',
   body=[['name', 'string', 'Y', 'Trimmed, unique.']], resp=SHOP["expenseCategories"] + ["Laundry"])
ep('DELETE', '/shop/expense-categories/{name}', OWN, 'Recommended: remove a category (not in app yet). Reserved: Salary, Staff advance.', resp={"ok": True})

h2('3.4 Services and prices')
ep('GET', '/services', DESK, 'Services page, bill modal, availability modal, waiting list picker.',
   params=[['includeInactive', 'bool', 'N', 'Default false.']], resp=[SERVICE, {"id": "sv3", "name": "Hair colour", "price": 1800, "minutes": 90, "active": True}])
ep('POST', '/services', OWN, 'Add service.', body=[['name', 'string', 'Y', 'Unique'], ['price', 'decimal', 'Y', '> 0'], ['minutes', 'int', 'Y', '> 0']],
   resp=SERVICE, errors=[['400', 'VALIDATION_ERROR', 'Name, price and duration are required.']])
ep('PATCH', '/services/{serviceId}', OWN, 'Edit price / duration. Old bills keep their snapshot price.',
   body=[['price', 'decimal', 'N', '> 0'], ['minutes', 'int', 'N', '> 0'], ['name', 'string', 'N', ''], ['active', 'bool', 'N', '']], resp=SERVICE)

h2('3.5 Branches')
ep('GET', '/branches', DESK, 'Branches page and branch switcher. Receptionist receives only open branches, without summary.',
   resp=[BRANCH])
ep('GET', '/branches/{branchId}', DESK, 'Single branch with today summary.', params=[BR], resp=BRANCH)
ep('POST', '/branches', OWN, 'Add branch. billSequence starts at 1001, openingCash 0, empty lists.',
   body=[['name', 'string', 'Y', '"Name the branch."'], ['address', 'string', 'N', 'Default "Address not set"'],
         ['phone', 'string', 'N', ''], ['manager', 'string', 'N', 'Default "Owner"'], ['openingCash', 'decimal', 'N', 'Default 0']],
   resp=BRANCH, notes=['Notification "Branch change" to owner + desk.'])
ep('PATCH', '/branches/{branchId}', OWN, 'Edit branch details.', params=[BR],
   body=[['name', 'string', 'N', ''], ['address', 'string', 'N', ''], ['phone', 'string', 'N', ''], ['manager', 'string', 'N', ''],
         ['openingCash', 'decimal', 'N', 'Default float for next day.']], resp=BRANCH)
ep('PATCH', '/branches/{branchId}/status', OWN, 'Open / pause branch.', params=[BR], body=[['open', 'bool', 'Y', '']],
   resp={"id": "kk", "open": False}, notes=['Activity "Opened X" / "Paused X" + Branch change notification.'])

h2('3.6 Dashboard, Counter and Today summary')
ep('GET', '/branches/{branchId}/dashboard', OWN, 'Owner dashboard tiles and panels.', params=[BR],
   resp={"todaySales": 8450, "monthSales": 182300, "expectedCash": 6120, "monthExpenses": 14200,
         "paymentToday": {"cash": 3100, "upi": 4650, "card": 700},
         "pendingLeaves": {"count": 1, "top": [{"id": "lv_4", "staffName": "Anil M", "type": "casual"}]},
         "lowStock": {"count": 2, "names": ["Hair colour 5.0", "Shampoo 1L"]},
         "monthProfit": 61200,
         "whoIsIn": [{"staffId": "st1", "name": "Rahul K", "mark": "present"}]})
ep('GET', '/branches/{branchId}/counter', DESK, 'Counter page (desk home).', params=[BR],
   resp={"branchName": "MG Road", "serverTime": "2026-11-29T11:00:00+05:30", "openingCash": 2000, "expectedCash": 6120,
         "todaySales": 8450, "todayBillCount": 14, "onlineBookingsToday": 9, "walkInBillsToday": 6,
         "presentCount": 7, "absentCount": 1, "leaveCount": 1,
         "nextBookings": [BOOKING], "lowStock": [{"id": "p1", "name": "Hair colour 5.0", "qty": 2, "unit": "gram"}],
         "waitingCount": 2, "dayClosed": False},
   notes=['nextBookings = today, status upcoming, sorted by start, limit 4.'])
ep('GET', '/branches/{branchId}/today', DESK, 'Today summary page: list of today\'s report cards. Each opens /reports/{id}.', params=[BR],
   resp=[{"id": "daily-sales", "title": "Daily sales", "headline": "INR 8,450"}, {"id": "pending-dues", "title": "Pending dues", "headline": "INR 0"}],
   notes=['Report ids on this page: daily-sales, pending-dues, today-bookings, cashbook, day-close, current-stock, low-stock, daily-attendance, leave-report.',
          'Receptionist may only open these report ids (desk sees today\'s numbers only).'])

h2('3.7 Staff (owner)')
ep('GET', '/branches/{branchId}/staff', DESK, 'Staff page (owner). Receptionist gets active staff only, no salary fields (for pickers, attendance, booking board).',
   params=[BR, ['status', 'string', 'N', 'active (default) | inactive | all'], SEARCH, ['skill', 'string', 'N', 'Service id/name filter']],
   resp=[STAFF])
ep('GET', '/branches/{branchId}/staff/{staffId}', OWN, 'Staff detail page: profile, pay, advance, hours, skills, salary rows.',
   params=[BR], resp=dict(STAFF, salaryRows=[{"id": "sal-st1-2026-11", "month": "2026-11", "status": "unpaid", "net": 23827.78}]))
ep('POST', '/branches/{branchId}/staff', OWN, 'Add staff. Also creates an unpaid salary slip for the current month.', params=[BR],
   body=[['name', 'string', 'Y', ''], ['phone', 'string', 'Y', '10 digits ("Name and phone are required.")'],
         ['roleTitle', 'string', 'N', 'Default Stylist'], ['salary', 'decimal', 'N', 'monthlySalary'],
         ['upi', 'string', 'N', ''], ['skills', 'string[]', 'N', 'Service ids'],
         ['startHour / endHour', 'int', 'N', 'Default 10 / 19'], ['payKind', 'PayKind', 'N', 'Default monthly']],
   resp=STAFF)
ep('PATCH', '/branches/{branchId}/staff/{staffId}', OWN, 'Edit profile, skills and hours (Settings > Skills and hours).', params=[BR],
   body=[['name, roleTitle, phone, upi', 'string', 'N', ''], ['skills', 'string[]', 'N', ''], ['startHour, endHour', 'int', 'N', 'start < end'],
         ['payKind, monthlySalary, dailyRate, hourlyRate, commissionPercent', '', 'N', '']], resp=STAFF)
ep('PATCH', '/branches/{branchId}/staff/{staffId}/status', OWN, 'Mark inactive / Reactivate.', params=[BR],
   body=[['active', 'bool', 'Y', '']], resp={"id": "st1", "active": False})

h2('3.8 Attendance')
ep('GET', '/branches/{branchId}/attendance', DESK, 'Attendance page: day view of active staff.',
   params=[BR, ['date', 'date', 'N', 'Default today']],
   resp={"date": "2026-11-29", "dayClosed": False, "rows": [{"staffId": "st1", "name": "Rahul K", "mark": "present",
         "checkIn": "2026-11-29T09:58:00+05:30", "checkOut": None, "late": False, "overtimeHours": 0}],
         "counts": {"present": 7, "absent": 1, "leave": 1, "unmarked": 0}})
ep('GET', '/branches/{branchId}/attendance/month', DESK, 'Month grid on the attendance page (owner edits past days here).',
   params=[BR, ['month', 'YYYY-MM', 'Y', ''], ['staffId', 'string', 'N', '']],
   resp={"month": "2026-11", "staff": [{"staffId": "st1", "name": "Rahul K", "days": {"2026-11-01": "present", "2026-11-03": "weekly_off"}}]})
ep('PUT', '/branches/{branchId}/attendance/{staffId}', DESK, 'Mark today (Present, Absent, Half day, Leave, Weekly off).',
   params=[BR], body=[['mark', 'AttendanceMark', 'Y', ''], ['checkOut', 'datetime', 'N', 'Optional check-out'],
                      ['overtimeHours', 'decimal', 'N', '']],
   resp={"staffId": "st1", "date": "2026-11-29", "mark": "present", "checkIn": "2026-11-29T10:14:00+05:30", "late": True},
   errors=[['409', 'DAY_CLOSED', 'The day is closed. (receptionist only)'], ['404', 'NOT_FOUND', 'Staff member was not found.']],
   notes=['present/half_day: keep existing checkIn or set now; late = checkIn > startHour:10.',
          'Other marks clear checkIn/checkOut.'])
ep('PUT', '/branches/{branchId}/attendance/{staffId}/{date}', OWN, 'Edit past attendance.', params=[BR, ['date', 'date', 'Y', '']],
   body=[['mark', 'AttendanceMark', 'Y', '']], resp={"staffId": "st1", "date": "2026-11-26", "mark": "half_day"},
   errors=[['403', 'FORBIDDEN', 'Only the owner can edit past attendance.']],
   notes=['If the slip for that month is already paid, reject or flag (recommend 409 ALREADY_PAID).'])

h2('3.9 Leave')
ep('GET', '/branches/{branchId}/leaves', DESK, 'Leave page list.', params=[BR, ['status', 'LeaveStatus', 'N', ''], ['staffId', 'string', 'N', ''], SEARCH, PAGE],
   resp=[LEAVE], notes=['search matches staff name, reason, type label.'])
ep('GET', '/branches/{branchId}/leaves/{leaveId}', DESK, 'Leave detail page.', params=[BR], resp=LEAVE)
ep('POST', '/branches/{branchId}/leaves', DESK, 'Leave request modal (Counter quick action / Leave page).', params=[BR],
   body=[['staffId', 'string', 'Y', ''], ['type', 'LeaveType', 'Y', ''], ['from', 'date', 'Y', ''], ['to', 'date', 'Y', ''],
         ['halfDay', 'bool', 'Y', ''], ['reason', 'string', 'Y', '"Add a reason for the leave."']],
   resp=LEAVE, notes=['Notification "Leave waiting" to owner.'])
ep('POST', '/branches/{branchId}/leaves/{leaveId}/decision', OWN, 'Approve / reject.', params=[BR],
   body=[['status', 'string', 'Y', 'approved | rejected'], ['note', 'string', 'N', 'decisionNote']],
   resp=dict(LEAVE, status="approved", decidedBy="Owner"),
   errors=[['403', 'FORBIDDEN', 'Only the owner can decide leave.'], ['400', 'VALIDATION_ERROR', 'Choose approve or reject.']],
   notes=['If approved and today is inside from..to: set today attendance = leave and clear check-in.',
          'Approved future days should create AttendanceDay(mark=leave) rows.',
          'Notification "Leave decided" to desk.'])

h2('3.10 Bookings, availability and walk-ins')
ep('GET', '/branches/{branchId}/bookings', DESK, 'Bookings board: columns per active staff for a day.',
   params=[BR, ['date', 'date', 'N', 'Default today'], ['staffId', 'string', 'N', ''], ['status', 'BookingStatus', 'N', ''],
           SEARCH],
   resp={"date": "2026-11-29", "columns": [{"staffId": "st1", "staffName": "Rahul K", "startHour": 10, "endHour": 19,
         "mark": "present", "bookings": [BOOKING]}]},
   notes=['search matches staff name (shows full column) or customer name / phone (filters cards).'])
ep('GET', '/branches/{branchId}/bookings/{bookingId}', DESK, 'Booking detail page.', params=[BR], resp=BOOKING)
ep('POST', '/branches/{branchId}/bookings', DESK, 'Create online/advance booking (needed for the online channel; no form in the app yet).', params=[BR],
   body=[['customerName', 'string', 'Y', ''], ['phone', 'string', 'Y', '10 digits'], ['serviceId', 'string', 'Y', ''],
         ['staffId', 'string', 'Y', 'Must have the skill'], ['start', 'datetime', 'Y', 'Inside staff shift, no overlap'],
         ['source', 'BookingSource', 'N', 'Default online']], resp=BOOKING,
   errors=[['409', 'SLOT_BLOCKED', 'Overlaps an upcoming/arrived booking or runs past endHour.']])
ep('PATCH', '/branches/{branchId}/bookings/{bookingId}/status', DESK, 'Mark Arrived / No-show / Cancelled / Done.', params=[BR],
   body=[['status', 'BookingStatus', 'Y', '']], resp=dict(BOOKING, status="arrived"))
ep('POST', '/branches/{branchId}/availability', DESK, 'Check availability modal. Runs the slot algorithm (rule 7.5).', params=[BR],
   body=[['serviceId', 'string', 'Y', ''], ['staffId', 'string', 'N', 'Requested stylist']],
   resp={"service": SERVICE, "requested": {"id": "st1", "name": "Rahul K"}, "blocked": True, "headline": "Walk-in blocked",
         "detail": "Rahul K has an online booking at 10:30. This haircut would not finish in time. Online bookings stay first.",
         "options": [{"staffId": "st3", "staffName": "Meera S", "start": "2026-11-29T10:15:00+05:30", "now": True, "label": "Free now"},
                     {"staffId": "st1", "staffName": "Rahul K", "start": "2026-11-29T11:45:00+05:30", "now": False, "label": "Free at 11:45"}]})
ep('POST', '/branches/{branchId}/walk-ins', DESK, 'Seat a walk-in now with a free stylist (creates an arrived walk_in booking).', params=[BR],
   body=[['serviceId', 'string', 'Y', ''], ['staffId', 'string', 'Y', ''], ['name', 'string', 'N', 'Default Walk-in'], ['phone', 'string', 'N', '']],
   resp={"bookingId": "b_77", "booking": dict(BOOKING, id="b_77", status="arrived", source="walk_in")},
   errors=[['409', 'SLOT_BLOCKED', 'Server re-checks availability; reject if stylist not free now.']])
ep('POST', '/branches/{branchId}/walk-ins/override', OWN, 'Owner forces a walk-in onto a booked stylist. Writes ClashOverride.', params=[BR],
   body=[['serviceId', 'string', 'Y', ''], ['staffId', 'string', 'Y', ''], ['reason', 'string', 'Y', 'Required'],
         ['name', 'string', 'N', ''], ['phone', 'string', 'N', '']],
   resp={"bookingId": "b_78", "override": {"id": "co_1", "staffName": "Rahul K", "serviceName": "Haircut", "reason": "Regular VIP", "actor": "Owner"}},
   notes=['Activity "Override: Haircut forced onto Rahul K. <reason>" + notification "Clash override" to owner.'])

h2('3.11 Waiting list')
ep('GET', '/branches/{branchId}/waiting', DESK, 'Waiting list page + counter banner.', params=[BR, SEARCH], resp=[WAIT])
ep('POST', '/branches/{branchId}/waiting', DESK, 'Add to waiting list (from availability modal).', params=[BR],
   body=[['name', 'string', 'Y', ''], ['phone', 'string', 'Y', '10 digits ("Name and phone are required.")'],
         ['serviceId', 'string', 'Y', '"Choose a service."'], ['expected', 'string', 'N', 'Free text']], resp=WAIT)
ep('DELETE', '/branches/{branchId}/waiting/{waitId}', DESK, 'Remove / seated.', params=[BR], resp={"ok": True})

h2('3.12 Customers')
ep('GET', '/branches/{branchId}/customers', DESK, 'Customers page.', params=[BR, SEARCH, PAGE,
   ['sort', 'string', 'N', 'lastVisit (default) | spend | visits | name']], resp=[CUSTOMER])
ep('GET', '/branches/{branchId}/customers/lookup', DESK, '"Find by phone" in the bill modal. Pre-fills name, gender, notes.',
   params=[BR, ['phone', 'string', 'Y', '10 digits']], resp={"found": True, "customer": CUSTOMER},
   notes=['Return found=false with customer=null (200) when not found.'])
ep('GET', '/branches/{branchId}/customers/{customerId}', DESK, 'Customer page: tiles + visit history.', params=[BR],
   resp=dict(CUSTOMER, visitHistory=[{"billId": "bl_9f2", "number": "PB-2417", "at": "2026-11-29T11:05:00+05:30",
                                      "total": 550, "services": ["Haircut"], "staff": ["Rahul K"]}]))
ep('PATCH', '/branches/{branchId}/customers/{customerId}', DESK, 'Recommended: edit name / gender / notes.', params=[BR],
   body=[['name', 'string', 'N', ''], ['gender', 'string', 'N', ''], ['notes', 'string', 'N', '']], resp=CUSTOMER)

h2('3.13 Bills (billing, receipt, void)')
ep('GET', '/branches/{branchId}/bills', DESK, 'Bills page.', params=[BR, ['date', 'date', 'N', 'Default today'],
   ['from / to', 'date', 'N', 'Range (owner)'], ['includeVoided', 'bool', 'N', 'Default true (voided shown struck)'],
   ['source', 'BookingSource', 'N', ''], ['customerId', 'string', 'N', ''], SEARCH, PAGE],
   resp=[{k: BILL[k] for k in ("id", "number", "at", "customerName", "phone", "source", "total", "balance", "voided")} | {"tenderSummary": "Cash + UPI"}],
   notes=['search matches bill number, customer name, phone digits.'])
ep('GET', '/branches/{branchId}/bills/{billId}', DESK, 'Receipt page (full bill).', params=[BR],
   resp=dict(BILL, shop={"name": SHOP["name"], "branchName": "MG Road", "address": "MG Road, Kochi", "phone": SHOP["phone"]}))
ep('POST', '/branches/{branchId}/bills', DESK, 'New bill modal. Single DB transaction - see rule 7.2.', params=[BR],
   body={"name": "Priya Nair", "phone": "9847011111", "gender": "F", "note": "Prefers short sides", "bookingId": "b3",
         "lines": [{"kind": "service", "serviceId": "sv1", "qty": 1, "price": 350, "staffId": "st1"},
                   {"kind": "product", "productId": "p3", "qty": 1, "price": 220, "staffId": "st1"}],
         "discount": 20, "tender": {"cash": 200, "upi": 350, "card": 0}},
   resp=BILL,
   errors=[['409', 'DAY_CLOSED', 'The day is closed. The owner can unlock it.'],
           ['400', 'VALIDATION_ERROR', 'Add the customer name. / Enter a 10-digit phone number. / Add a service or a product.'],
           ['400', 'VALIDATION_ERROR', 'That discount does not fit this bill. / Payment cannot be negative.'],
           ['422', 'DISCOUNT_LIMIT', 'Desk discount limit is 10%.'],
           ['422', 'PAYMENT_EXCEEDS_TOTAL', 'Payment is higher than the bill.'],
           ['409', 'INSUFFICIENT_STOCK', '<product> does not have enough stock.'],
           ['404', 'NOT_FOUND', 'That booking is no longer on the board. / A product on this bill is missing.']],
   notes=['Server takes price from the request (desk may change it) but should log when it differs from the service price; '
          'name / staffName are filled from ids.', 'Partial payment is allowed: balance > 0 becomes a pending due.'])
ep('POST', '/branches/{branchId}/bills/{billId}/void', OWN, 'Void a bill. Restores product stock (correction moves).', params=[BR],
   body=[['reason', 'string', 'N', 'Recommended']], resp=dict(BILL, voided=True, voidedAt="2026-11-29T15:00:00+05:30"),
   errors=[['403', 'FORBIDDEN', 'Only the owner can void a bill.'], ['404', 'NOT_FOUND', 'Bill was not found.']],
   notes=['Idempotent: voiding an already-voided bill must not restore stock twice.',
          'Recommended: also reverse customer visits / spend.'])
ep('POST', '/branches/{branchId}/bills/{billId}/payments', DESK, 'Recommended: collect a pending due later (Pending dues report).', params=[BR],
   body=[['cash / upi / card', 'decimal', 'Y', 'Sum <= balance']], resp=dict(BILL, balance=0))

h2('3.14 Cash and day close')
ep('GET', '/branches/{branchId}/cash', DESK, 'Cash page: drawer summary + entries.', params=[BR, ['date', 'date', 'N', 'Default today'], ['kind', 'CashKind', 'N', ''], ['category', 'string', 'N', '']],
   resp={"date": "2026-11-29", "openingCash": 2000, "cashFromBills": 3100, "upiFromBills": 4650, "cardFromBills": 700,
         "manualIn": 500, "manualOut": 1480, "expectedCash": 4120, "dayClosed": False, "entries": [CASH]})
ep('POST', '/branches/{branchId}/cash', DESK, 'Cash in / Cash out modal.', params=[BR],
   body=[['kind', 'CashKind', 'Y', ''], ['amount', 'decimal', 'Y', '> 0 ("Enter an amount.")'], ['category', 'string', 'Y', 'From expenseCategories'],
         ['reason', 'string', 'Y', '"Add a reason."'], ['staffId', 'string', 'C', 'Required when category = Staff advance']],
   resp=CASH, errors=[['409', 'DAY_CLOSED', 'The day is closed.']],
   notes=['cash_out + "Staff advance": add amount to staff.advanceBalance.'])
ep('GET', '/branches/{branchId}/day-close', DESK, 'Day close page.', params=[BR, ['date', 'date', 'N', 'Default today']],
   resp={"date": "2026-11-29", "openingCash": 2000, "cashFromBills": 3100, "manualIn": 500, "manualOut": 1480,
         "expected": 4120, "counted": None, "difference": None, "closed": False, "upi": 4650, "card": 700,
         "pastCloses": [{"date": "2026-11-28", "expected": 4680, "counted": 4560, "difference": -120}]})
ep('POST', '/branches/{branchId}/day-close', DESK, 'Close the day with counted cash.', params=[BR],
   body=[['counted', 'decimal', 'Y', '>= 0 ("Counted cash cannot be negative.")']],
   resp={"date": "2026-11-29", "expected": 4120, "counted": 4100, "difference": -20, "closed": True},
   notes=['Activity "Day closed. Difference INR -20" + notification "Day closed" to owner and desk.',
          'Next business day: new DayClose row; openingCash = branch default (or counted, per client decision).'])
ep('POST', '/branches/{branchId}/day-close/unlock', OWN, 'Unlock a closed day.', params=[BR, ['date', 'date', 'N', 'Default today']],
   resp={"closed": False}, errors=[['403', 'FORBIDDEN', 'Only the owner can unlock the day.']])

h2('3.15 Stock (inventory)')
ep('GET', '/branches/{branchId}/products', DESK, 'Stock page.', params=[BR, SEARCH, ['use', 'ProductUse', 'N', ''], ['low', 'bool', 'N', 'Only low stock'], ['category', 'string', 'N', '']],
   resp={"totals": {"products": 6, "lowCount": 2, "stockValue": 7550}, "items": [PRODUCT]},
   notes=['Bill modal uses use=retail for the product picker.'])
ep('GET', '/branches/{branchId}/products/{productId}', DESK, 'Product page: details + move history.', params=[BR], resp=dict(PRODUCT, moves=[MOVE]))
ep('POST', '/branches/{branchId}/products', OWN, 'Add product (needed - the app seeds products but has no add form yet).', params=[BR],
   body=[['name, brand, category, unit, supplier', 'string', 'Y', ''], ['purchasePrice', 'decimal', 'Y', '>= 0'],
         ['sellingPrice', 'decimal', 'N', 'Required if use = retail'], ['qty', 'decimal', 'N', 'Opening qty -> purchase move'],
         ['minimum', 'decimal', 'Y', ''], ['use', 'ProductUse', 'Y', '']], resp=PRODUCT)
ep('PATCH', '/branches/{branchId}/products/{productId}', OWN, 'Edit product prices / minimum / details.', params=[BR],
   body=[['sellingPrice, purchasePrice, minimum', 'decimal', 'N', ''], ['name, brand, category, unit, supplier', 'string', 'N', '']], resp=PRODUCT)
ep('POST', '/branches/{branchId}/products/{productId}/stock-in', DESK, 'Add stock modal (purchase).', params=[BR],
   body=[['qty', 'decimal', 'Y', '> 0 ("Enter a quantity.")'], ['supplier', 'string', 'N', ''], ['purchasePrice', 'decimal', 'N', 'If > 0 updates product.purchasePrice'],
         ['billNumber', 'string', 'N', 'Supplier invoice no.'], ['note', 'string', 'N', 'Default "Stock in"']],
   resp={"product": PRODUCT, "move": MOVE})
ep('POST', '/branches/{branchId}/products/{productId}/stock-out', DESK, 'Stock out: used / damaged / expired.', params=[BR],
   body=[['qty', 'decimal', 'Y', '> 0'], ['reason', 'StockReason', 'Y', 'used | damaged | expired'], ['note', 'string', 'N', 'Default reason label']],
   resp={"product": dict(PRODUCT, qty=13), "move": dict(MOVE, reason="used", qty=-1, supplier=None, billNumber=None)},
   errors=[['409', 'INSUFFICIENT_STOCK', '<product> does not have enough stock.']],
   notes=['If product becomes low: notification "Stock is low" (owner + desk).'])
ep('POST', '/branches/{branchId}/products/{productId}/correction', OWN, 'Physical count correction: set absolute qty.', params=[BR],
   body=[['qty', 'decimal', 'Y', '>= 0, new absolute quantity'], ['note', 'string', 'N', 'Default "Physical count"']],
   resp={"product": PRODUCT, "move": dict(MOVE, reason="correction", qty=-2)},
   errors=[['403', 'FORBIDDEN', 'Only the owner can correct stock.']])
ep('GET', '/branches/{branchId}/stock-moves', DESK, 'Stock history / ledger.', params=[BR, ['productId', 'string', 'N', ''], ['reason', 'StockReason', 'N', ''],
   ['from / to', 'date', 'N', ''], PAGE], resp=[MOVE])

h2('3.16 Salary / payroll (owner)')
ep('GET', '/branches/{branchId}/salaries', OWN, 'Salary page: slips for a month.', params=[BR, ['month', 'YYYY-MM', 'N', 'Default current'], ['status', 'SalaryStatus', 'N', ''], SEARCH],
   resp={"month": "2026-11", "totals": {"net": 182400, "paid": 64000, "unpaid": 118400}, "items": [SALARY]},
   notes=['search matches staff name and payKind label.'])
ep('GET', '/branches/{branchId}/salaries/{salaryId}', OWN, 'Payslip page.', params=[BR],
   resp=dict(SALARY, staff={"name": "Rahul K", "code": "EMP-101", "roleTitle": "Senior stylist", "upiMasked": "rahul@okaxis"}))
ep('POST', '/branches/{branchId}/salaries', OWN, 'Create / recalculate payroll for a staff and month (upsert, unpaid only).', params=[BR],
   body=[['staffId', 'string', 'Y', '"Pick a staff member."'], ['month', 'YYYY-MM', 'Y', ''], ['payKind', 'PayKind', 'Y', ''],
         ['monthly', 'decimal', 'C', 'Required > 0 for monthly / salary_plus_commission'], ['dailyRate', 'decimal', 'C', 'Required > 0 for daily'],
         ['hourlyRate, hoursWorked', 'decimal', 'C', 'Required for hourly'], ['presentDays', 'int', 'C', 'Used for daily'],
         ['commissionPercent', 'decimal', 'C', 'For commission kinds, >= 0']],
   resp=SALARY, errors=[['409', 'ALREADY_PAID', 'This month is already paid.']],
   notes=['Also updates the staff pay settings (payKind and rates).',
          'commission = sum of this staff\'s SERVICE line amounts on non-voided bills in that month x commissionPercent / 100.',
          'Attendance counts (present, halfDays, paidLeave, unpaidLeave, lateDays, overtimeHours) computed from AttendanceDay.'])
ep('POST', '/branches/{branchId}/salaries/{salaryId}/adjustments', OWN, 'Add bonus or deduction.', params=[BR],
   body=[['type', 'string', 'Y', 'bonus | deduction'], ['amount', 'decimal', 'Y', '> 0'], ['reason', 'string', 'Y', '"Amount and reason are required."']],
   resp=SALARY, notes=['Amounts accumulate. Recommended: store adjustments as separate rows for audit.'])
ep('PATCH', '/branches/{branchId}/salaries/{salaryId}', OWN, 'Recommended: set advanceRecovery for the slip.', params=[BR],
   body=[['advanceRecovery', 'decimal', 'N', '<= staff.advanceBalance']], resp=SALARY)
ep('POST', '/branches/{branchId}/salaries/{salaryId}/pay', OWN, 'Mark salary paid.', params=[BR],
   body=[['mode', 'string', 'Y', 'Cash | UPI | Bank'], ['reference', 'string', 'N', 'Default "Paid"']],
   resp=dict(SALARY, status="paid", paidMode="UPI", paidOn="2026-11-30T18:00:00+05:30", reference="UPI 334455"),
   errors=[['409', 'ALREADY_PAID', 'This salary is already paid.'], ['404', 'NOT_FOUND', 'Salary row was not found.']],
   notes=['Cash: create cash_out entry, category Salary, amount = net, reason "Salary <name>".',
          'advanceRecovery > 0: staff.advanceBalance -= advanceRecovery (min 0).'])
ep('GET', '/branches/{branchId}/salaries/{salaryId}/pdf', OWN, 'Recommended: payslip PDF download / share.', params=[BR], resp="application/pdf binary")

h2('3.17 Reports, sales, expenses and profit')
ep('GET', '/reports', DESK, 'All reports page: catalog grouped by section. Receptionist gets only the Today ids.',
   resp=[{"id": "daily-sales", "group": "Sales", "title": "Daily sales", "blurb": "Bills, discount and payment split for today."}])
ep('GET', '/branches/{branchId}/reports/{reportId}', DESK, 'Report view page (also used by Sales, Expenses and Today hubs).',
   params=[BR, ['reportId', 'string', 'Y', 'See section 4'], ['date', 'date', 'N', 'For daily reports, default today'],
           ['month', 'YYYY-MM', 'N', 'For monthly reports, default current'], ['format', 'string', 'N', 'json (default) | csv | pdf']],
   resp={"id": "staff-sales", "title": "Staff-wise sales", "period": "2026-11",
         "rows": [{"title": "Rahul K", "value": 48200, "valueText": "INR 48,200", "meta": "",
                   "link": {"type": "staff", "id": "st1"}}],
         "total": {"label": "Total", "value": 182300}},
   notes=['Return raw numbers plus a display string; link tells the app which inner screen to open '
          '(staff, product, bill, booking, leave, salary, customer, profit).'])
ep('GET', '/branches/{branchId}/profit', OWN, 'Simple profit page (month).', params=[BR, ['month', 'YYYY-MM', 'N', '']],
   resp={"month": "2026-11", "sales": 182300, "expenses": 14200, "stockPurchases": 9800, "salariesPaid": 64000, "profit": 94300})
ep('GET', '/branches/{branchId}/profit/{part}', OWN, 'Profit line drill-down.', params=[BR, ['part', 'string', 'Y', 'sales | expenses | stock | salaries | result'], ['month', 'YYYY-MM', 'N', '']],
   resp={"part": "expenses", "rows": [CASH]},
   notes=['sales: month bills; expenses: month cash_out excluding Salary & Staff advance; stock: purchase moves x purchasePrice; salaries: slips paid this month.'])
ep('GET', '/reports/branches-compare', OWN, 'Recommended: all branches side by side for the Branches page.', params=[['month', 'YYYY-MM', 'N', '']],
   resp=[{"branchId": "mg", "name": "MG Road", "todaySales": 8450, "monthSales": 182300, "monthProfit": 94300}])

h2('3.18 Notifications')
ep('GET', '/notifications', DESK, 'Notifications page + bell badge. Owner: all branches. Desk: active branch, forDesk only.',
   params=[['branchId', 'string', 'N', 'Required for receptionist'], ['unread', 'bool', 'N', ''], PAGE],
   resp={"unread": 3, "items": [NOTE]})
ep('GET', '/notifications/{notificationId}', DESK, 'Notification detail page. Marks as read.', resp=dict(NOTE, read=True, link={"type": "product", "id": "p1"}))
ep('POST', '/notifications/{notificationId}/read', DESK, 'Mark one read.', resp={"ok": True})
ep('POST', '/notifications/read-all', DESK, 'Mark all visible to this role read.', body=[['branchId', 'string', 'N', 'Desk scope']], resp={"updated": 3})
p('Recommended: push via FCM / Web Push for "Leave waiting", "Stock is low" and "Day closed".', SM)

h2('3.19 Activity log and backup')
ep('GET', '/activity', OWN, 'Activity page.', params=[['branchId', 'string', 'N', 'All branches if empty'], ['actor', 'string', 'N', 'Owner | Reception'],
   ['from / to', 'date', 'N', ''], SEARCH, PAGE], resp=[ACT])
ep('GET', '/backup/summary', OWN, 'Backup page counts.', params=[['branchId', 'string', 'N', '']],
   resp={"bills": 412, "customers": 188, "staff": 9, "products": 6, "cashEntries": 96, "activity": 1240})
ep('POST', '/backup/export', OWN, '"Prepare export" button. Async job building a ZIP of CSV/JSON.', body=[['branchId', 'string', 'N', 'All if empty'], ['format', 'string', 'N', 'csv | json']],
   resp={"jobId": "exp_12", "status": "queued"})
ep('GET', '/backup/export/{jobId}', OWN, 'Poll export status; returns signed download URL when ready.',
   resp={"jobId": "exp_12", "status": "ready", "url": "https://.../exp_12.zip", "expiresAt": "2026-11-30T11:00:00+05:30"})

# ================================================================ 4 REPORTS
h1('4. Report catalog (reportId values)')
p('All served by <font face="Courier">GET /branches/{branchId}/reports/{reportId}</font>. Row = title / value / meta / link. '
  '"Period" says which date filter applies. Desk = also allowed for receptionist (Today summary).')
R = [
 ['daily-sales', 'Sales', 'day', 'Y', 'Bills count, Sales, Discount, Cash/UPI/Card for the day.'],
 ['monthly-sales', 'Sales', 'month', '', 'One row per day with sales total + Month total.'],
 ['service-sales', 'Sales', 'month', '', 'Per service: amount, meta "N times" (qty sum). Service lines only.'],
 ['product-sales', 'Sales', 'month', '', 'Per product: qty sold. link product.'],
 ['staff-sales', 'Sales', 'month', '', 'Per staff: service line amount. link staff.'],
 ['payment-mode', 'Sales', 'day', '', 'Cash, UPI, Card collected from bills.'],
 ['discounts', 'Sales', 'month', '', 'Bills with discount > 0: number, discount, customer. link bill.'],
 ['pending-dues', 'Sales', 'all', 'Y', 'Live bills with balance > 1: customer, balance, number. link bill.'],
 ['today-bookings', 'Bookings', 'day', 'Y', 'Bookings: customer, status, "time - service". link booking.'],
 ['online-vs-walkin', 'Bookings', 'month', '', 'Online bills count + amount; walk-in bills count + amount.'],
 ['noshow', 'Bookings', 'all', '', 'Bookings no_show / cancelled. link booking.'],
 ['clash', 'Bookings', 'all', '', 'ClashOverride rows: staff, service, reason.'],
 ['utilisation', 'Bookings', 'day', '', 'Per active staff: booked minutes vs shift minutes. link staff.'],
 ['cashbook', 'Cash', 'day/range', 'Y', 'Cash entries: reason, +/- amount, "category - actor".'],
 ['day-close', 'Cash', 'day', 'Y', 'Expected, Counted, Difference.'],
 ['cash-diff', 'Cash', 'range', '', 'Closed days: date, difference, counted vs expected.'],
 ['expenses', 'Cash', 'month', '', 'Cash out grouped by category.'],
 ['profit', 'Cash', 'month', '', 'Sales, Expenses, Stock purchases, Salaries paid, Simple profit. link profit part.'],
 ['current-stock', 'Inventory', 'now', 'Y', 'Product, qty + unit, stock value. link product.'],
 ['stock-in', 'Inventory', 'range', '', 'Purchase moves: product, +qty, supplier.'],
 ['stock-out', 'Inventory', 'range', '', 'Moves with qty < 0: reason, qty, note.'],
 ['damaged', 'Inventory', 'range', '', 'damaged / expired moves and value (qty x purchasePrice).'],
 ['low-stock', 'Inventory', 'now', 'Y', 'Products qty <= minimum. link product.'],
 ['stock-ledger', 'Inventory', 'range', '', 'All moves: note, qty, date.'],
 ['suppliers', 'Inventory', 'range', '', 'Per supplier: entries count (recommend also amount).'],
 ['daily-attendance', 'People', 'day', 'Y', 'Active staff: mark, late / check-in time. link staff.'],
 ['monthly-attendance', 'People', 'month', '', 'Per slip: present, half days, paid leave.'],
 ['late-ot', 'People', 'month', '', 'Per slip: late days, OT hours.'],
 ['leave-report', 'People', 'range', 'Y', 'Leaves: staff, status, type. link leave.'],
 ['salary-register', 'People', 'month', '', 'Per slip: net, status. link salary.'],
 ['advances', 'People', 'now', '', 'Staff with advanceBalance > 0.'],
 ['commission', 'People', 'month', '', 'Per slip: commission, rule %. link salary.'],
 ['payslips', 'People', 'all', '', 'All slips: staff, month, net. link salary.'],
 ['customers', 'Customers', 'all', '', 'Customer, phone, "visits - spend". link customer.'],
 ['new-repeat', 'Customers', 'month', '', 'New this month (firstVisit in month) vs returning.'],
 ['visits', 'Customers', 'range', '', 'Recent bills: customer, total, services. link bill.'],
 ['activity', 'Control', 'range', '', 'Activity: actor, action, time.']]
story.append(table([['reportId', 'Group', 'Period', 'Desk', 'Rows']] + R, [30, 20, 18, 10, 96]))

# ================================================================ 5 PAGE MAP
h1('5. Page to API map')
p('Every screen in the app and the calls it needs. Owner routes are <font face="Courier">/owner/...</font>, reception routes <font face="Courier">/reception/...</font>; '
  'desk pages exist under both prefixes.')
PM = [
 ['/login', 'POST /auth/login', ''],
 ['App shell (sidebar, branch switcher, bell)', 'GET /bootstrap, GET /branches, GET /notifications?unread', 'POST /auth/logout'],
 ['Counter', 'GET .../counter', 'Modals below'],
 ['  Bill modal', 'GET /services, GET .../staff, GET .../products?use=retail, GET .../customers/lookup', 'POST .../bills'],
 ['  Availability modal', 'POST .../availability', 'POST .../walk-ins, POST .../walk-ins/override, POST .../waiting'],
 ['  Cash in / out modal', 'GET /shop/expense-categories, GET .../staff', 'POST .../cash'],
 ['  Leave modal', 'GET .../staff', 'POST .../leaves'],
 ['  Stock-in modal', 'GET .../products', 'POST .../products/{id}/stock-in'],
 ['Notifications / detail', 'GET /notifications, GET /notifications/{id}', 'POST .../read, POST /notifications/read-all'],
 ['Bookings / detail', 'GET .../bookings, GET .../bookings/{id}', 'PATCH .../bookings/{id}/status'],
 ['Waiting list', 'GET .../waiting', 'DELETE .../waiting/{id}'],
 ['Bills / Receipt', 'GET .../bills, GET .../bills/{id}', 'POST .../bills/{id}/void (owner)'],
 ['Cash', 'GET .../cash', 'POST .../cash'],
 ['Day close', 'GET .../day-close', 'POST .../day-close, POST .../day-close/unlock (owner)'],
 ['Attendance', 'GET .../attendance, GET .../attendance/month', 'PUT .../attendance/{staffId}, PUT .../attendance/{staffId}/{date} (owner)'],
 ['Leave / detail', 'GET .../leaves, GET .../leaves/{id}', 'POST .../leaves, POST .../leaves/{id}/decision (owner)'],
 ['Customers / detail', 'GET .../customers, GET .../customers/{id}', ''],
 ['Stock / Product', 'GET .../products, GET .../products/{id}', 'stock-in, stock-out, correction (owner)'],
 ['Today summary / report', 'GET .../today, GET .../reports/{id}', ''],
 ['Owner: Dashboard', 'GET .../dashboard', ''],
 ['Owner: Branches', 'GET /branches, GET /reports/branches-compare', 'POST /branches, PATCH /branches/{id}, PATCH .../status'],
 ['Owner: Sales / Expenses hubs', 'GET .../reports/{id}', ''],
 ['Owner: Profit / part', 'GET .../profit, GET .../profit/{part}', ''],
 ['Owner: Staff / detail', 'GET .../staff?status=, GET .../staff/{id}', 'POST .../staff, PATCH .../staff/{id}/status'],
 ['Owner: Salary / Payslip', 'GET .../salaries, GET .../salaries/{id}', 'POST .../salaries, .../adjustments, .../pay'],
 ['Owner: All reports / view', 'GET /reports, GET .../reports/{id}', ''],
 ['Settings: Shop details', 'GET /shop', 'PATCH /shop'],
 ['Settings: Services and prices', 'GET /services', 'POST /services, PATCH /services/{id}'],
 ['Settings: Skills and hours', 'GET .../staff', 'PATCH .../staff/{id}'],
 ['Settings: Logins', 'GET /shop', 'PATCH /shop/access/receptionist, PUT /shop/access/password'],
 ['Settings: Expense categories', 'GET /shop/expense-categories', 'POST /shop/expense-categories'],
 ['Settings: Salary rules', 'GET /shop', 'PATCH /shop/rules'],
 ['Settings: Backup', 'GET /backup/summary', 'POST /backup/export, GET /backup/export/{jobId}'],
 ['Owner: Activity', 'GET /activity', '']]
story.append(table([['Screen', 'Load (read)', 'Actions (write)']] + PM, [46, 66, 62]))

# ================================================================ 6 ACTION MAP
h1('6. App action to endpoint map')
p('Each method in <font face="Courier">lib/data/mock/crm_controller.dart</font> and the endpoint that replaces it.')
AM = [['login', 'POST /auth/login'], ['logout', 'POST /auth/logout'], ['markAttendance', 'PUT .../attendance/{staffId}'],
 ['editPastAttendance', 'PUT .../attendance/{staffId}/{date}'], ['addLeave', 'POST .../leaves'], ['decideLeave', 'POST .../leaves/{id}/decision'],
 ['addCash', 'POST .../cash'], ['createBill', 'POST .../bills'], ['voidBill', 'POST .../bills/{id}/void'],
 ['setBookingStatus', 'PATCH .../bookings/{id}/status'], ['addArrivedWalkIn', 'POST .../walk-ins'], ['overrideClash', 'POST .../walk-ins/override'],
 ['checkAvailability (state)', 'POST .../availability'], ['addWaiting', 'POST .../waiting'], ['removeWaiting', 'DELETE .../waiting/{id}'],
 ['stockIn', 'POST .../products/{id}/stock-in'], ['stockOut', 'POST .../products/{id}/stock-out'], ['correctStock', 'POST .../products/{id}/correction'],
 ['addStaff', 'POST .../staff'], ['setStaffActive', 'PATCH .../staff/{id}/status'], ['createPayroll', 'POST .../salaries'],
 ['addSalaryAdjustment', 'POST .../salaries/{id}/adjustments'], ['markSalaryPaid', 'POST .../salaries/{id}/pay'],
 ['closeDay', 'POST .../day-close'], ['unlockDay', 'POST .../day-close/unlock'], ['updateShop', 'PATCH /shop'],
 ['setDiscountLimit', 'PATCH /shop/rules'], ['setCommission', 'PATCH /shop/rules'], ['setReceptionistEnabled', 'PATCH /shop/access/receptionist'],
 ['setPassword', 'PUT /shop/access/password'], ['addCategory', 'POST /shop/expense-categories'], ['addService', 'POST /services'],
 ['updateService', 'PATCH /services/{id}'], ['switchBranch', 'client-side; server enforces BRANCH_PAUSED'], ['addBranch', 'POST /branches'],
 ['updateBranch', 'PATCH /branches/{id}'], ['setBranchOpen', 'PATCH /branches/{id}/status'], ['markNotificationRead', 'POST /notifications/{id}/read'],
 ['markAllNotificationsRead', 'POST /notifications/read-all']]
story.append(table([['Controller method', 'Endpoint']] + AM, [60, 114]))

# ================================================================ 7 RULES
h1('7. Business rules the server must enforce')
h2('7.1 Day lock')
bullets(['When the branch day is closed: receptionist cannot create bills, cash entries or mark attendance (409 DAY_CLOSED). '
         'Owner can still mark attendance; owner bill/cash creation is also blocked until unlock (matches app).'])
h2('7.2 Create bill (one transaction)')
bullets(['Validate name, phone (10 digits), at least one line, 0 <= discount <= subtotal.',
         'Receptionist: discount <= subtotal x discountLimitPercent / 100 (+0.01 tolerance). Owner: no limit.',
         'tender parts >= 0 and tender.total - total <= 0.50. Less than total is allowed (pending due).',
         'Product lines: product must exist and qty <= stock; decrement qty and write StockMove(reason=sold, qty=-n, billNumber).',
         'number = "PB-" + billSequence, then billSequence + 1 (row lock / atomic increment - no duplicates).',
         'bookingId: booking must exist; source = booking.source; booking -> completed and name/phone updated.',
         'Customer upsert by phone: new -> visits 1, spend total, first/lastVisit now; existing -> visits+1, spend+=total, lastVisit, name, note & gender if given.',
         'Activity "Created bill PB-xxxx - name - INR total". Low-stock notification if any product newly drops to minimum.'])
h2('7.3 Void bill')
bullets(['Owner only. Restore product qty with correction moves "Restored after void PB-xxxx". Only once per bill.',
         'Voided bills excluded from all sales, cash, commission and report totals.'])
h2('7.4 Cash')
bullets(['expectedCash = openingCash + sum(today bill tender.cash) + sum(today cash_in) - sum(today cash_out).',
         'UPI and card are not drawer cash.',
         'Staff advance cash-out increases staff.advanceBalance. Salary paid in Cash creates a cash_out (category Salary).',
         'Month expenses exclude categories Salary and Staff advance.'])
h2('7.5 Availability algorithm (walk-ins)')
bullets(['Eligible staff: active, today mark not absent/leave, skill list contains the service.',
         'For each: cursor = max(now, shift start). Slot is free if [start, start+minutes] does not cross shift end and does not overlap '
         'any upcoming/arrived booking of that staff. If free at cursor -> "Free now"; else probe every 15 minutes until shift end -> "Free at HH:mm".',
         'Sort: free-now first, then by start time.',
         'Requested stylist absent / on leave -> blocked, "X is not on the floor". Lacks the skill -> blocked, "X does not do <service>".',
         'Requested stylist not free now -> "Walk-in blocked" with conflict time. Online bookings always stay first; only the owner may override with a reason.',
         'No requested stylist and nobody free now -> blocked "Nobody is free for this service" (offer waiting list).'])
h2('7.6 Salary calculation')
story.append(code(
 "perDay          = workingDays == 0 ? 0 : monthlySalary / workingDays\n"
 "unpaidDays      = unpaidLeave + halfDays * 0.5\n"
 "payableDays     = present + halfDays * 0.5\n"
 "basePay         = monthly | salary_plus_commission -> monthlySalary\n"
 "                  daily            -> dailyRate * payableDays\n"
 "                  hourly           -> hourlyRate * hoursWorked\n"
 "                  commission_only  -> 0\n"
 "unpaidDeduction = (monthly | salary_plus_commission) ? unpaidDays * perDay : 0\n"
 "overtimePay     = overtimeHours * overtimeRate\n"
 "commission      = (salary_plus_commission | commission_only)\n"
 "                  ? sum(service line amounts by this staff, month, not voided) * commissionPercent / 100 : 0\n"
 "gross           = basePay + overtimePay + commission + bonus\n"
 "deductions      = unpaidDeduction + advanceRecovery + otherDeduction\n"
 "net             = gross - deductions"))
bullets(['Paid slips are immutable (409 ALREADY_PAID on create/adjust/pay).',
         'Paying: status paid, paidMode, paidOn now, reference (default "Paid"); Cash -> cash_out; advanceBalance -= advanceRecovery (min 0).',
         'New staff gets an unpaid slip for the current month at creation.'])
h2('7.7 Attendance')
bullets(['late = checkIn after startHour:10 (10-minute grace). Weekly off day from shop.weeklyOff.',
         'Approved leave covering today sets mark = leave and clears check-in. Staff on absent/leave are hidden from walk-in availability.',
         'The mock invents past days pseudo-randomly; the real API must return stored AttendanceDay rows (unmarked if none).'])
h2('7.8 Stock')
bullets(['Every qty change writes a StockMove (signed qty). Stock never goes negative.',
         'Stock-in with purchasePrice > 0 updates product.purchasePrice. Stock purchases for profit = purchase moves x product purchasePrice '
         '(recommend storing unit cost on the move).'])
h2('7.9 Notifications (server generated)')
story.append(table([['Trigger', 'Title', 'To owner', 'To desk'],
    ['Leave request created', 'Leave waiting', 'Y', ''], ['Leave approved / rejected', 'Leave decided', '', 'Y'],
    ['Day closed', 'Day closed', 'Y', 'Y'], ['Day unlocked', 'Day unlocked', 'Y', 'Y'],
    ['Owner clash override', 'Clash override', 'Y', ''], ['Branch added / paused / opened', 'Branch change', 'Y', 'Y'],
    ['Any product newly reaches qty <= minimum', 'Stock is low', 'Y', 'Y']], [70, 40, 32, 32]))
h2('7.10 Activity log')
bullets(['Every successful write appends an ActivityEntry: actor (Owner / Reception), roleLabel, action text, branch, entity, entityId.',
         'Use the same action sentences as the app (e.g. "Marked Rahul K present", "Stock in - Shampoo 1L - 6", "Paid salary for Rahul K by UPI").',
         'Activity is append-only; never editable through the API.'])
h2('7.11 Permissions summary')
story.append(table([['Owner only', 'Owner + receptionist'],
    ['Dashboard, branches CRUD, staff CRUD, salary, profit, all reports, activity, backup, all settings, void bill, '
     'unlock day, edit past attendance, decide leave, stock correction, add/edit product, clash override, '
     'paused-branch access, unlimited discount.',
     'Counter, today summary + its 9 reports, bookings, availability, walk-ins, waiting list, bills create/read, '
     'cash in/out, day close, today attendance, leave request, customers, stock in/out, notifications (desk).']], [87, 87]))

h1('8. Open points to confirm with the client')
bullets(['Customers per branch or shared across the shop? (mock: per branch).',
         'Opening cash for a new day: fixed per branch, or yesterday\'s counted amount?',
         'Should receptionist see the staff advance balance / salary fields? (spec: no).',
         'Online booking source: website / WhatsApp / third-party? Defines who calls POST /bookings and its auth (API key recommended).',
         'Taxes (GST) on bills are not in the app; add tax fields now if invoices must be GST-compliant.',
         'SMS / WhatsApp receipt sending (receipt page share) - needs a provider endpoint.',
         'Recommended additions not in the UI yet: add product, edit customer, collect pending due, delete category, payslip PDF.'])

doc = Doc(OUT, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm,
          title='PapaBear Shop CRM - Backend API Specification', author='PapaBear CRM')
doc.multiBuild(story, onFirstPage=footer, onLaterPages=footer)
print('ok')
