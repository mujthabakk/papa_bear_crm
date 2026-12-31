"""API gap report: backend doc (CRM_COMPLETE_MOBILE_API.pdf, 2026-11-27) vs the Flutter app.

Usage: python3 docs/build_api_gap_pdf.py docs/PapaBear_CRM_API_Gap_Report.pdf
"""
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
RED = colors.HexColor('#FBE9E9'); AMB = colors.HexColor('#FFF4DD'); GRN = colors.HexColor('#E7F4EC')
MCOL = {'GET': '#2E7D4F', 'POST': '#1F5FA8', 'PATCH': '#9A6A00', 'PUT': '#7A3EA0', 'DELETE': '#B23B3B'}

ss = getSampleStyleSheet()
H1 = ParagraphStyle('H1', parent=ss['Heading1'], fontSize=17, textColor=INK, spaceBefore=4, spaceAfter=6)
H2 = ParagraphStyle('H2', parent=ss['Heading2'], fontSize=12.5, textColor=ACCENT, spaceBefore=8, spaceAfter=3)
B = ParagraphStyle('B', parent=ss['BodyText'], fontSize=9, leading=12.5, textColor=INK)
SM = ParagraphStyle('SM', parent=B, fontSize=7.9, leading=10.2)
SMB = ParagraphStyle('SMB', parent=SM, fontName='Helvetica-Bold')
LBL = ParagraphStyle('LBL', parent=SM, fontName='Helvetica-Bold', textColor=MUTED, spaceBefore=3, spaceAfter=2)
CODE = ParagraphStyle('CODE', fontName='Courier', fontSize=7.3, leading=8.9, textColor=INK)
EPH = ParagraphStyle('EPH', parent=B, fontName='Courier-Bold', fontSize=9.2, leading=12)

story = []
NEW = []  # (method, path, priority) for the summary

class Doc(SimpleDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ('H1', 'H2'):
            lvl = 0 if f.style.name == 'H1' else 1
            key = 'k%d' % id(f)
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(f.getPlainText(), key, level=lvl, closed=lvl > 0)
            self.notify('TOCEntry', (lvl, f.getPlainText(), self.page, key))

def footer(c, d):
    c.saveState(); c.setFont('Helvetica', 7.5); c.setFillColor(MUTED)
    c.drawString(18*mm, 10*mm, 'PapaBear Shop CRM - API Gap Report for backend (review of CRM_COMPLETE_MOBILE_API.pdf)')
    c.drawRightString(A4[0]-18*mm, 10*mm, 'Page %d' % d.page); c.restoreState()

def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def p(t, st=B): story.append(Paragraph(t, st))
def h1(t): story.append(CondPageBreak(70*mm)); story.append(Paragraph(t, H1))
def h2(t): story.append(CondPageBreak(35*mm)); story.append(Paragraph(t, H2))
def bullets(items, st=B):
    for i in items: story.append(Paragraph('&bull; ' + i, st))

TAGBG = {'MISSING': RED, 'ERROR': RED, 'P1': RED, 'PARTIAL': AMB, 'P2': AMB, 'OK': GRN, 'P3': GRN, 'EXTRA': SOFT}
def table(rows, widths, tagcol=None):
    data = [[Paragraph(c if isinstance(c, str) else str(c), SMB if r == 0 else SM) for c in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w*mm for w in widths], repeatRows=1)
    st = [('GRID', (0, 0), (-1, -1), 0.4, LINE), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
          ('LEFTPADDING', (0, 0), (-1, -1), 3.5), ('RIGHTPADDING', (0, 0), (-1, -1), 3.5),
          ('TOPPADDING', (0, 0), (-1, -1), 2.2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2.2),
          ('BACKGROUND', (0, 0), (-1, 0), SOFT)]
    if tagcol is not None:
        for r, row in enumerate(rows[1:], start=1):
            bg = TAGBG.get(str(row[tagcol]).split()[0])
            if bg: st.append(('BACKGROUND', (tagcol, r), (tagcol, r), bg))
    t.setStyle(TableStyle(st)); return t

def code(obj):
    txt = obj if isinstance(obj, str) else json.dumps(obj, indent=2)
    t = Table([[Preformatted(txt, CODE)]], colWidths=[174*mm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), SOFT), ('BOX', (0, 0), (-1, -1), 0.4, LINE),
                           ('LEFTPADDING', (0, 0), (-1, -1), 6), ('TOPPADDING', (0, 0), (-1, -1), 3),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    return t

def ep(method, path, role, prio, desc, query=None, body=None, resp=None, rules=None):
    NEW.append((method, path, prio, role))
    head = Paragraph('<font color="%s">%s</font>&nbsp;&nbsp;/api/crm/v1%s&nbsp;&nbsp;<font size="7.5" color="#B23B3B">[NEW - %s]</font>'
                     % (MCOL[method], method, esc(path), prio), EPH)
    blk = [Spacer(1, 4), head, Paragraph('<b>Role:</b> %s &nbsp;&nbsp; %s' % (role, desc), SM)]
    if query: blk += [Paragraph('Query', LBL), Paragraph(esc(query), ParagraphStyle('q', parent=SM, fontName='Courier'))]
    if body is not None: blk += [Paragraph('Request body', LBL), code(body)]
    story.append(KeepTogether(blk))
    if resp is not None: story.extend([Paragraph('Response data', LBL), code(resp)])
    if rules:
        story.append(Paragraph('Rules', LBL))
        for r in rules: story.append(Paragraph('&bull; ' + r, SM))
    story.append(Spacer(1, 3))

O = 'Owner / Admin'; D = 'Owner + Reception'

# ============================================================ COVER
story += [Spacer(1, 30*mm),
          Paragraph('PapaBear Shop CRM', ParagraphStyle('T', parent=H1, fontSize=28, leading=34)),
          Paragraph('API Gap Report for the Backend', ParagraphStyle('T2', parent=H1, fontSize=17, textColor=ACCENT)),
          Spacer(1, 5*mm),
          Paragraph('Review of <b>CRM_COMPLETE_MOBILE_API.pdf</b> (Shop CRM Mobile API Collection Guide, updated 2026-11-27, '
                    'base URL <font face="Courier">/api/crm/v1</font>) against every screen and action in the Flutter app.', B),
          Spacer(1, 3*mm),
          Paragraph('Date: 29 November 2026 &nbsp;|&nbsp; Audience: backend developer', B),
          Spacer(1, 6*mm)]
PH = '__SUMMARY__'
story.append(PH)
story += [Spacer(1, 6*mm),
          Paragraph('<b>Method.</b> Every endpoint, field and sample in the backend document was compared with what the app '
                    'screens show and save (41 screens, 38 save actions, 37 reports). '
                    '<b>The live server was not called</b> for this review; issues marked ERROR come from the document '
                    'itself (sample values, missing fields, contradictions). Please confirm them against the real server.', B),
          Spacer(1, 3*mm),
          Paragraph('<b>Priority.</b> <b>P1</b> = app screen cannot work without it. <b>P2</b> = screen works but shows wrong or '
                    'incomplete data. <b>P3</b> = nice to have / later.', B),
          PageBreak()]
toc = TableOfContents()
toc.levelStyles = [ParagraphStyle('TOC1', parent=B, fontName='Helvetica-Bold', fontSize=10, leading=14),
                   ParagraphStyle('TOC2', parent=B, fontSize=8.8, leading=11.5, leftIndent=12)]
story += [Paragraph('Contents', ParagraphStyle('CT', parent=H1)), toc, PageBreak()]

# ============================================================ 1 ERRORS
h1('1. Errors and contradictions in the current API document')
p('These need a fix or a decision before the app is connected. Ordered by impact.')
ERR = [
 ['#', 'Type', 'Where', 'Problem', 'Fix requested'],
 ['E1', 'ERROR', '09 Cash - GET /cash/day', 'Sample: cash_in 500, sales_paid 1200, expected <b>500</b>. Expected ignores sales. '
  'Close sample then gives difference 700, which is wrong. Also the seeded 1200 bill was paid by <b>UPI</b>, which must never count as drawer cash.',
  'expected = opening + CASH part of today\'s bills + cash_in - cash_out. Return sales_cash, sales_upi, sales_card separately.'],
 ['E2', 'ERROR', '08 Bills - POST /bills', 'Only one pay_mode (cash|upi|card|mixed). With "mixed" there is no split, so the drawer cash, '
  'payment-mode report and owner dashboard split cannot be calculated. App lets the desk split one bill into cash + UPI + card.',
  'Add "payments": {"cash": 200, "upi": 350, "card": 0}. Keep pay_mode as derived label. paid = sum, balance = total - paid.'],
 ['E3', 'ERROR', '04 Staff - skills', 'skills are free slugs ("haircut","color","spa") but services are records ("Hair Spa", id 2). '
  'The walk-in availability check matches staff skills to the chosen service, so text slugs will never match reliably.',
  'Store skills as service ids: "service_ids": [1,2]. Return [{id,name}].'],
 ['E4', 'ERROR', 'Dates (05 Bookings, 12 Activity)', 'Request sends local "2026-11-27 15:30:00" (no zone), response returns '
  '"2026-11-27T10:00:00.000000Z" (UTC). A 15:30 booking comes back as 10:00Z; the app would show the wrong time or wrong day near midnight.',
  'Return ISO 8601 with +05:30 (Asia/Kolkata), or document clearly that all responses are UTC and requests are IST. "Today" filters must use IST.'],
 ['E5', 'ERROR', '04 Staff - pay_kind', 'Only monthly|daily|hourly. App also has salary_plus_commission and commission_only, and stores daily_rate / hourly_rate separately.',
  'pay_kind: monthly|daily|hourly|salary_plus_commission|commission_only; add daily_rate, hourly_rate.'],
 ['E6', 'ERROR', '09 Salary - POST /salary/:id/paid', 'No body. App sends mode (Cash|UPI|Bank) and reference. Cash salary must create a cash-out entry; advance recovery must reduce staff advance balance.',
  'Body {"mode","reference"}; side effects listed in section 5.'],
 ['E7', 'ERROR', '09 Expenses vs cash out', 'Expenses are a separate table from cash entries. The app records expenses as <b>cash out with a category</b> (Rent, Food, ...). '
  'Two places = double counting in profit, or rent paid in cash not leaving the drawer.',
  'Decide one source. Recommended: expense paid in cash creates the cash-out entry (or cash-out with expense category = expense). Profit uses one of them only.'],
 ['E8', 'ERROR', '03 Branches - status vs is_active', 'Branch has both status ("open") and is_active, and /toggle flips is_active. The app has one flag: open or paused (paused = receptionist cannot use it).',
  'Document which field means paused. Receptionist calls on a paused branch must return 403.'],
 ['E9', 'PARTIAL', 'All endpoints', 'Role permissions not documented. As written, a receptionist could void bills, decide leave, see salary, edit settings.',
  'Enforce the permission table in section 6 on the server.'],
 ['E10', 'PARTIAL', 'All endpoints', 'Error format not documented. App shows error.message in a toast and needs field errors for forms.',
  'Document 422 shape: {"success":false,"status":422,"message":"...","errors":{"field":["..."]}}. Use 409 for business rule blocks (day closed, stock, already paid).'],
 ['E11', 'PARTIAL', 'Money and qty fields', 'Returned as strings ("22000.00", "8.00"). Works, but every screen must parse.', 'Return numbers, or confirm strings are always used so the app parses consistently.'],
 ['E12', 'PARTIAL', 'Branch param naming', 'Query uses branch_id, bodies use crm_branch_id. Some lists (salary, expenses, activity, alerts) do not say if they are branch-scoped.',
  'Accept branch_id everywhere (query for GET, body for POST). State branch scope per list.'],
 ['E13', 'PARTIAL', 'Pagination', 'Laravel paginator nested data.data; meta fields not listed; branches list not paginated.', 'Document current_page, last_page, per_page, total; allow per_page up to 200.'],
 ['E14', 'PARTIAL', 'Folder counts', 'Folder counts do not match documented endpoints: Auth 6 vs 5, Shop & Branches 8 vs 6, Bookings 7 vs 5, Stock 7 vs 6. Cover says 70+, about 62 are documented.',
  'Add the missing ones to the doc (or fix counts).'],
 ['E15', 'PARTIAL', 'Bill number', 'SEED0001 / B000002, shop-wide. App shows per-branch numbers (PB-2417).', 'Confirm format. Recommended per-branch sequence with branch prefix; atomic increment.'],
 ['E16', 'PARTIAL', '08 Bills - void', 'Does not say: owner only, restores product stock, removes from sales/cash/commission, updates customer visits/spend.', 'Document and implement those side effects.'],
 ['E17', 'PARTIAL', '06 Attendance status', 'present|absent|leave|half. App also needs weekly_off (and unmarked when no row).', 'Add weekly_off. Return unmarked for staff without a row on that date.'],
 ['E18', 'PARTIAL', '09 Salary status', '"draft" vs app "unpaid". OK as mapping, but a paid row must be locked (no generate/upsert overwrite).', 'Return 409 when generate/upsert touches a paid row.'],
 ['E19', 'SECURITY', 'Page 2 test accounts', 'Admin password and owner/desk passwords for the <b>production</b> URL are printed in a shared PDF.', 'Use a staging URL for QA, or rotate these passwords before real shop data goes in.'],
]
story.append(table(ERR, [9, 16, 30, 66, 53], tagcol=1))

# ============================================================ 2 MODULE CHECK
h1('2. Module check: app needs vs current API')
p('OK = usable as is. PARTIAL = exists but needs fields/params (section 4). MISSING = new endpoint needed (section 3).')
MC = [
 ['App screen / need', 'Current API', 'Status', 'What is needed'],
 ['Login (2 roles)', 'POST /auth/login (email)', 'OK', 'App will switch to email login; role from user.user_type.slug (owner|manager|admin = owner UI, receptionist = desk UI).'],
 ['Session restore / logout', 'GET /auth/me, POST /auth/logout', 'OK', ''],
 ['Settings - Shop details', 'GET/PUT /shop', 'PARTIAL', 'Add address (shop has only city).'],
 ['Settings - Salary rules, discount limit, commission', '-', 'MISSING', 'GET/PUT /settings (3.1).'],
 ['Settings - Expense categories', '-', 'MISSING', 'GET/POST/DELETE /expense-categories (3.1).'],
 ['Settings - Logins (enable desk, change passwords)', 'PUT /users/:id', 'OK', 'Enable/disable = users.status; password via PUT /users/:id {password}. Disabling must revoke tokens.'],
 ['Settings - Services and prices', '/services CRUD', 'OK', 'duration_minutes = app minutes.'],
 ['Settings - Skills and hours', 'PUT /staff/:id', 'PARTIAL', 'Needs service_ids skills (E3) + start_hour / end_hour.'],
 ['Settings - Backup', '-', 'MISSING', '/backup/summary, /backup/export (3.12). P3.'],
 ['Branches page / switcher', '/branches list, create, update, toggle', 'PARTIAL', 'Add manager, opening_cash, GET /branches/:id with today summary; clarify paused flag (E8).'],
 ['Owner dashboard', 'GET /dashboard/owner', 'PARTIAL', 'Needs branch_id + payment split, expected cash, month profit, who-is-in (4.10).'],
 ['Counter (desk home)', 'GET /dashboard/today', 'PARTIAL', 'Needs cash in hand, opening, online vs walk-in, present/absent/leave counts, low stock, waiting count (4.10).'],
 ['Today summary', '-', 'MISSING', 'Served by reports (3.10).'],
 ['Staff list / detail / add / deactivate', '/staff CRUD', 'PARTIAL', 'Missing fields (4.3); status filter; detail with salary rows.'],
 ['Attendance day + month grid', 'GET /attendance, POST /attendance/mark, PUT /attendance/:id', 'PARTIAL', 'from/to range for month grid, weekly_off, overtime_hours, day-lock and owner-only past edit (4.5).'],
 ['Leave list / detail / request / decide', 'GET/POST /leave, POST /leave/:id/decide', 'PARTIAL', 'GET /leave/:id missing; type, half_day, decision note missing (4.6).'],
 ['Bookings board / detail / status', '/bookings CRUD + /status', 'PARTIAL', 'Add duration, end time, search; overlap check on create.'],
 ['Check availability (walk-in)', '-', 'MISSING', 'POST /bookings/availability (3.2). P1.'],
 ['Seat walk-in now', 'POST /bookings (partly)', 'MISSING', 'POST /bookings/walk-in with server clash check (3.2).'],
 ['Owner clash override + report', '-', 'MISSING', 'POST /bookings/override, GET /bookings/overrides (3.2).'],
 ['Waiting list', '-', 'MISSING', 'GET/POST/DELETE /waiting (3.3). P1.'],
 ['Bills list / receipt / new bill / void', '/bills list, create, show, void', 'PARTIAL', 'Split payments (E2), booking link, note, gender, search, discount limit, day lock (4.7).'],
 ['Collect pending due', '-', 'MISSING', 'POST /bills/:id/payments (3.4). P3.'],
 ['Customers list / detail', '/customers CRUD', 'PARTIAL', 'visits, spend, first/last visit, gender; detail with visit history (4.4).'],
 ['Find customer by phone (bill modal)', '-', 'MISSING', 'GET /customers/lookup?phone= (3.4).'],
 ['Cash page / cash in-out', '/cash/entries, /cash/day', 'PARTIAL', 'Fix expected (E1); staff_id for Staff advance; reason; actor.'],
 ['Day close / unlock / history', 'POST /cash/day/close', 'PARTIAL', 'Unlock and history missing (3.5).'],
 ['Stock list / add stock / stock out / correction', '/stock, /stock/in, /out, /correct', 'PARTIAL', 'supplier, cost price, supplier bill no on stock-in; reason enum on stock-out (4.8).'],
 ['Product detail with history / stock ledger', '-', 'MISSING', 'GET /stock/:id with movements, GET /stock/movements (3.6).'],
 ['Salary list / payslip / payroll / bonus / pay', '/salary, /generate, /upsert, /:id/paid', 'PARTIAL', 'Payslip detail and adjustments missing; pay body (E6); pay kinds (E5) (3.7, 4.9).'],
 ['Sales hub, Expenses hub, Profit, All reports (37)', '-', 'MISSING', 'GET /reports, GET /reports/:key, GET /reports/profit (3.10). P1 for owner.'],
 ['Notifications list / detail / read', '/alerts, /:id/read, /read-all', 'PARTIAL', 'GET /alerts/:id, unread_count, audience owner/desk, branch filter, auto triggers (3.8, 4.11).'],
 ['Activity log', 'GET /activity', 'PARTIAL', 'branch_id, actor, date, search filters; every write must log (4.12).'],
 ['CRM users and user types', '/users, /user-types', 'EXTRA', 'Not used by current app screens (only Logins page uses /users). Keep.'],
 ['Update own profile', 'PUT /auth/profile', 'EXTRA', 'No screen in app yet. Keep.'],
]
story.append(table(MC, [44, 42, 17, 71], tagcol=2))

# ============================================================ 3 NEW ENDPOINTS
h1('3. Missing endpoints (to add)')
p('Written in the same style as the current API: base <font face="Courier">/api/crm/v1</font>, Sanctum Bearer, '
  'snake_case, <font face="Courier">branch_id</font> query/body override, envelope {success, status, message, data}.')

h2('3.1 Settings and expense categories')
ep('GET', '/settings', O, 'P1', 'Salary rules page, discount limit, commission, logins switch. Desk gets discount_limit_percent and expense categories only.',
   resp={"address": "MG Road, Ernakulam, Kochi", "discount_limit_percent": 10, "receptionist_enabled": True,
         "commission_enabled": True, "commission_percent": 10, "overtime_rate": 100, "paid_leave_per_year": 12,
         "working_days": 27, "weekly_off": "Monday", "late_grace_minutes": 10})
ep('PUT', '/settings', O, 'P1', 'Update any of the fields above (partial update).',
   body={"discount_limit_percent": 10, "commission_enabled": True, "commission_percent": 10, "overtime_rate": 100,
         "paid_leave_per_year": 12, "working_days": 27, "weekly_off": "Monday", "receptionist_enabled": True},
   rules=['receptionist_enabled=false: block receptionist login (403) and revoke their tokens.', 'Log activity, e.g. "Desk discount limit set to 10%".'])
ep('GET', '/expense-categories', D, 'P1', 'Category picker on Cash out.',
   resp=[{"id": 1, "name": "Rent", "system": False}, {"id": 8, "name": "Salary", "system": True}, {"id": 6, "name": "Staff advance", "system": True}])
ep('POST', '/expense-categories', O, 'P2', 'Add category (unique name).', body={"name": "Laundry"}, resp={"id": 10, "name": "Laundry", "system": False})
ep('DELETE', '/expense-categories/:id', O, 'P3', 'Delete category. System categories (Salary, Staff advance) cannot be deleted (422).')

h2('3.2 Availability, walk-in and clash override')
ep('POST', '/bookings/availability', D, 'P1', '"Check availability" modal. Who can take this service now or next.',
   body={"branch_id": 1, "crm_service_id": 2, "crm_staff_id": 1},
   resp={"blocked": True, "headline": "Walk-in blocked",
         "detail": "Anu Krishnan has an online booking at 10:30. This hair spa would not finish in time. Online bookings stay first.",
         "requested": {"id": 1, "name": "Anu Krishnan"},
         "options": [{"crm_staff_id": 3, "name": "Meera S", "start": "2026-11-29T10:15:00+05:30", "now": True, "label": "Free now"},
                     {"crm_staff_id": 1, "name": "Anu Krishnan", "start": "2026-11-29T11:45:00+05:30", "now": False, "label": "Free at 11:45"}]},
   rules=['Eligible staff: active, today not absent/leave, service in skills, inside shift.',
          'Slot free if [start, start + duration] does not pass shift end and does not overlap a booked/arrived booking of that staff.',
          'Check now; if busy, step every 15 minutes to shift end. Sort free-now first, then by time.',
          'Requested staff absent/leave -> blocked "X is not on the floor". No skill -> blocked "X does not do <service>".',
          'crm_staff_id optional. No one free -> blocked "Nobody is free for this service" (app offers waiting list).'])
ep('POST', '/bookings/walk-in', D, 'P1', 'Seat a walk-in now: creates booking status arrived, source walkin, scheduled_at = now.',
   body={"branch_id": 1, "crm_service_id": 2, "crm_staff_id": 3, "customer_name": "Walk-in", "phone": ""},
   resp={"id": 77, "status": "arrived", "source": "walkin", "scheduled_at": "2026-11-29T10:15:00+05:30", "duration_minutes": 60},
   rules=['Server re-runs the clash check; return 409 if the stylist is no longer free.'])
ep('POST', '/bookings/override', O, 'P2', 'Owner forces a walk-in onto a booked stylist. Saves an override record with reason.',
   body={"branch_id": 1, "crm_service_id": 2, "crm_staff_id": 1, "customer_name": "Walk-in", "phone": "", "reason": "Regular customer, short trim"},
   resp={"booking": {"id": 78, "status": "arrived"}, "override": {"id": 5, "staff": "Anu Krishnan", "service": "Hair Spa", "reason": "Regular customer, short trim", "actor": "Shop Owner"}},
   rules=['reason required. Alert "Clash override" to owner. Activity log.'])
ep('GET', '/bookings/overrides', O, 'P2', 'Clash override report.', query='branch_id= from= to=')

h2('3.3 Waiting list')
ep('GET', '/waiting', D, 'P1', 'Waiting list page and counter banner (count).', query='branch_id= search=',
   resp=[{"id": 1, "customer_name": "Arjun", "phone": "9847099001", "crm_service_id": 4, "service": "Hair spa", "duration_minutes": 60,
          "added_at": "2026-11-29T11:40:00+05:30", "expected": "12:30"}])
ep('POST', '/waiting', D, 'P1', 'Add to waiting list.', body={"branch_id": 1, "customer_name": "Arjun", "phone": "9847099001", "crm_service_id": 4, "expected": "12:30"},
   rules=['name and 10-digit phone required ("Name and phone are required.").'])
ep('DELETE', '/waiting/:id', D, 'P1', 'Remove / seated.')

h2('3.4 Customers and bills')
ep('GET', '/customers/lookup', D, 'P1', '"Find by phone" in the bill form. Prefills name, gender, notes.', query='phone=9895011111 branch_id=',
   resp={"found": True, "customer": {"id": 1, "name": "Asha Thomas", "phone": "9895011111", "gender": "F", "notes": "VIP", "visits": 7, "spend": "5400.00"}},
   rules=['Not found: 200 with found=false, customer=null.'])
ep('POST', '/bills/:id/payments', D, 'P3', 'Collect a pending due later (Pending dues report).', body={"cash": 0, "upi": 300, "card": 0},
   rules=['Sum must be <= balance. Updates paid, balance, status (paid when balance = 0).'])

h2('3.5 Cash day')
ep('POST', '/cash/day/unlock', O, 'P1', 'Owner unlocks a closed day (desk then can bill / add cash again).', body={"branch_id": 1, "day_date": "2026-11-29"},
   rules=['Alert "Day unlocked" to desk. Activity log.'])
ep('GET', '/cash/days', O, 'P2', 'Past day closes (Cash difference report, day close history).', query='branch_id= from=2026-11-01 to=2026-11-30',
   resp=[{"day_date": "2026-11-28", "opening": "2000.00", "expected": "4680.00", "actual": "4560.00", "difference": "-120.00", "status": "closed", "closed_by": "Reception Desk"}])

h2('3.6 Stock detail and ledger')
ep('GET', '/stock/:id', D, 'P1', 'Product page: item + movement history.',
   resp={"id": 1, "name": "Hair colour 5.0", "qty": "2.00", "reorder_level": "6.00", "low": True,
         "movements": [{"id": 10, "type": "in", "reason": "purchase", "qty": 8, "supplier": "Hue Traders", "supplier_bill_no": "HT-441",
                        "note": "Weekly colour stock", "actor": "Reception Desk", "created_at": "2026-11-23T12:00:00+05:30"}]})
ep('GET', '/stock/movements', D, 'P2', 'Stock history, stock in/out, damaged, supplier reports.',
   query='branch_id= crm_stock_item_id= reason=purchase|sold|used|damaged|expired|correction from= to= per_page=')

h2('3.7 Salary payslip and adjustments')
ep('GET', '/salary/:id', O, 'P1', 'Payslip page with full breakdown.',
   resp={"id": 1, "month": "2026-11", "status": "unpaid", "pay_kind": "salary_plus_commission",
         "staff": {"id": 1, "name": "Anu Krishnan", "code": "EMP-101", "role": "Senior Stylist", "upi": "anu@okaxis"},
         "working_days": 27, "present": 24, "half_days": 1, "paid_leave": 1, "unpaid_leave": 1, "late_days": 2,
         "overtime_hours": 4, "overtime_rate": "100.00", "hours_worked": 0, "monthly_salary": "22000.00", "daily_rate": "0.00", "hourly_rate": "0.00",
         "per_day": "814.81", "base": "22000.00", "unpaid_deduction": "1222.22", "ot": "400.00", "commission_percent": "10.00", "commission": "3150.00",
         "bonus": "500.00", "bonus_reason": "Diwali", "other_deduction": "0.00", "deduction_reason": None, "advance_recovery": "1000.00",
         "gross": "26050.00", "deductions": "2222.22", "net": "23827.78", "paid_mode": None, "paid_on": None, "reference": None})
ep('POST', '/salary/:id/adjust', O, 'P1', 'Add bonus or deduction with reason (amounts add up).', body={"type": "bonus", "amount": 500, "reason": "Diwali"},
   rules=['type bonus|deduction; amount > 0; reason required. 409 if paid.'])

h2('3.8 Alerts')
ep('GET', '/alerts/:id', D, 'P2', 'Notification detail page; marks read.', resp={"id": 1, "title": "Stock is low", "body": "Hair colour 5.0 is down to 2g.", "branch_id": 1,
   "branch_name": "MG Road", "is_read": True, "link": {"type": "stock", "id": 1}, "created_at": "2026-11-29T09:10:00+05:30"})

h2('3.9 Staff and branch detail')
ep('GET', '/branches/:id', O, 'P2', 'Single branch with today summary (Branches page card).',
   resp={"id": 1, "name": "MG Road", "manager": "Owner", "opening_cash": "2000.00", "status": "open", "today_sales": 8450, "active_staff": 9, "low_stock": 2, "pending_leave": 1})

h2('3.10 Reports, sales, expenses, profit')
ep('GET', '/reports', D, 'P1', 'All reports catalog. Desk receives only the 9 Today reports.',
   resp=[{"key": "daily-sales", "group": "Sales", "title": "Daily sales", "blurb": "Bills, discount and payment split for today."}])
ep('GET', '/reports/:key', D, 'P1', 'One report (Sales hub, Expenses hub, Today summary, All reports).',
   query='branch_id= date=2026-11-29 month=2026-11 from= to= format=json|csv',
   resp={"key": "staff-sales", "title": "Staff-wise sales", "period": "2026-11",
         "rows": [{"title": "Anu Krishnan", "value": 48200, "value_text": "INR 48,200", "meta": "", "link": {"type": "staff", "id": 1}}],
         "total": {"label": "Total", "value": 182300}},
   rules=['Keys and contents: section 7. link.type = staff|stock|bill|booking|leave|salary|customer|profit (app opens that screen).',
          'Voided bills excluded everywhere.'])
ep('GET', '/reports/profit', O, 'P1', 'Simple profit page.', query='branch_id= month=2026-11',
   resp={"month": "2026-11", "sales": 182300, "expenses": 14200, "stock_purchases": 9800, "salaries_paid": 64000, "profit": 94300},
   rules=['expenses = cash out this month excluding Salary and Staff advance (or the expenses table - see E7, but only one).',
          'stock_purchases = purchase movements x cost price. salaries_paid = salary rows paid this month.'])
ep('GET', '/reports/profit/:part', O, 'P2', 'Profit line drill-down. part = sales|expenses|stock|salaries.', query='branch_id= month=')

h2('3.11 Activity filters')
p('Not a new endpoint: add filters to GET /activity -> <font face="Courier">branch_id, actor, from, to, search</font> (see 4.12).', SM)

h2('3.12 Backup (P3)')
ep('GET', '/backup/summary', O, 'P3', 'Backup page counts.', resp={"bills": 412, "customers": 188, "staff": 9, "stock_items": 6, "cash_entries": 96, "activity": 1240})
ep('POST', '/backup/export', O, 'P3', '"Prepare export": queue a ZIP (CSV/JSON).', body={"branch_id": None, "format": "csv"}, resp={"job_id": 12, "status": "queued"})
ep('GET', '/backup/export/:id', O, 'P3', 'Poll export; returns signed download URL.', resp={"job_id": 12, "status": "ready", "url": "https://.../export-12.zip"})

# ============================================================ 4 FIELDS
h1('4. Missing fields and params on existing endpoints')
def fields(title, rows):
    h2(title); story.append(table([['Field / param', 'Type', 'Pri', 'Why the app needs it']] + rows, [42, 24, 10, 98], tagcol=2))

fields('4.1 Shop (GET/PUT /shop)', [['address', 'string', 'P2', 'Shown on Shop details and receipts.']])
fields('4.2 Branch (/branches)', [
 ['manager', 'string', 'P2', 'Branches page; default "Owner".'], ['opening_cash', 'decimal', 'P1', 'Drawer float; used in expected cash.'],
 ['bill_prefix / bill_sequence', 'string / int', 'P3', 'Per-branch bill numbers (E15).'], ['paused meaning', '-', 'P1', 'See E8.']])
fields('4.3 Staff (/staff)', [
 ['service_ids (skills)', 'int[]', 'P1', 'Availability matching (E3).'], ['start_hour, end_hour', 'int', 'P1', 'Shift; availability, late mark, utilisation report.'],
 ['code', 'string', 'P2', 'EMP-101 on staff and payslip.'], ['upi', 'string', 'P2', 'Payout handle on staff page and payslip.'],
 ['advance_balance', 'decimal', 'P1', 'Advance report; salary recovery.'], ['daily_rate, hourly_rate', 'decimal', 'P1', 'Pay kinds (E5).'],
 ['today', 'object', 'P1', 'In list: {status, in_time, out_time, late}. Counter / board / dashboard "who is in".'],
 ['?status=active|inactive|all', 'query', 'P2', 'Staff page filter chips.'], ['GET /staff/:id -> salary_rows[]', 'array', 'P2', 'Staff detail page.']])
fields('4.4 Customer (/customers)', [
 ['gender', 'string', 'P2', 'Bill form.'], ['visits, spend', 'int, decimal', 'P1', 'Customer list and page; updated on bill create / void.'],
 ['first_visit, last_visit', 'datetime', 'P2', 'Customer page; new vs repeat report.'], ['GET /customers/:id -> bills[]', 'array', 'P1', 'Visit history.'],
 ['search matches phone digits', 'query', 'P2', 'Customers page search.']])
fields('4.5 Attendance (/attendance)', [
 ['status weekly_off', 'enum', 'P2', 'E17.'], ['overtime_hours', 'decimal', 'P2', 'Late and OT report, salary.'],
 ['?from=&to=', 'query', 'P1', 'Month grid (owner edits past days there).'], ['late auto', 'rule', 'P2', 'late = in_time after start_hour + 10 min (grace from settings).'],
 ['day lock', 'rule', 'P1', 'Receptionist cannot mark when day closed (409). Only owner edits past dates (403).']])
fields('4.6 Leave (/leave)', [
 ['type', 'casual|sick|unpaid', 'P1', 'Leave form and report; unpaid leave affects salary.'], ['half_day', 'bool', 'P1', 'Leave form.'],
 ['decision_note', 'string', 'P2', 'Decide form. Body: {"status":"approved","note":"..."}'], ['staff name in list', 'object', 'P2', 'Leave list.'],
 ['?search=&crm_staff_id=', 'query', 'P2', 'Leave page search.'], ['approve side effect', 'rule', 'P1', 'Approved days create attendance status leave.']])
fields('4.7 Bills (/bills)', [
 ['payments {cash, upi, card}', 'object', 'P1', 'E2. Drawer cash, payment report, dashboard split.'], ['crm_booking_id', 'int', 'P1', 'Bill from a booking: booking -> done, bill source online/walkin.'],
 ['source', 'online|walkin', 'P2', 'Online vs walk-in report (from booking).'], ['note, gender', 'string', 'P2', 'Saved to customer.'],
 ['balance', 'decimal', 'P1', 'Pending dues report (total - paid).'], ['items[].crm_staff_id on products', 'int', 'P3', 'Optional, for sales credit.'],
 ['?search=&customer_id=&from=&to=', 'query', 'P1', 'Bills page search (bill no, name, phone); customer history.'],
 ['discount limit', 'rule', 'P1', 'Receptionist discount <= subtotal x discount_limit_percent (422).'], ['day lock', 'rule', 'P1', '409 when day closed.'],
 ['customer upsert', 'rule', 'P1', 'If no crm_customer_id: find by phone or create; update visits/spend/last_visit.'],
 ['stock check', 'rule', 'P1', '409 if product qty is short; write "sold" movement with bill no.']])
fields('4.8 Stock (/stock, /stock/in, /out, /correct)', [
 ['supplier, supplier_bill_no, cost_price', 'on /stock/in', 'P1', 'Stock-in form; cost_price > 0 updates item cost.'],
 ['reason enum on /stock/out', 'used|damaged|expired', 'P1', 'Damaged/expired report needs a fixed value, not free text.'],
 ['low', 'bool', 'P2', 'qty <= reorder_level, for badges.'], ['?low=1&search=&kind=', 'query', 'P2', 'Stock page filter; bill form uses kind=retail.'],
 ['supplier on item', 'string', 'P3', 'Product page.'], ['/stock/correct owner only', 'rule', 'P1', 'Desk must get 403.'],
 ['low stock alert', 'rule', 'P2', 'When an item newly drops to reorder level: alert to owner and desk.']])
fields('4.9 Salary (/salary)', [
 ['branch_id, status, search', 'query', 'P2', 'Salary page.'], ['POST /salary/generate per staff', 'body', 'P1', 'App creates payroll for ONE staff: {month, crm_staff_id, pay_kind, monthly_salary, daily_rate, hourly_rate, hours_worked, present_days, commission_percent}.'],
 ['breakdown fields', 'see 3.7', 'P1', 'Payslip page.'], ['advance_recovery', 'decimal', 'P1', 'Recovered on pay.'],
 ['/paid body {mode, reference}', 'object', 'P1', 'E6.'], ['commission rule', 'rule', 'P1', 'Sum of that staff\'s SERVICE lines on non-void bills in the month x commission %.']])
fields('4.10 Dashboards', [
 ['/dashboard/today: opening_cash, expected_cash', 'decimal', 'P1', 'Counter "Cash in hand" tile.'],
 ['/dashboard/today: online_bookings, walkin_bills', 'int', 'P2', 'Counter tile.'],
 ['/dashboard/today: present, absent, on_leave', 'int', 'P1', 'Counter "On the floor" tile.'],
 ['/dashboard/today: low_stock[], waiting_count', 'array, int', 'P2', 'Counter sections.'],
 ['/dashboard/owner: ?branch_id', 'query', 'P1', 'Owner dashboard is per selected branch.'],
 ['/dashboard/owner: payments_today {cash, upi, card}', 'object', 'P1', '"Today by payment" chart.'],
 ['/dashboard/owner: expected_cash, month_profit, who_is_in[]', 'mixed', 'P1', 'Tiles and staff chips.']])
fields('4.11 Alerts', [
 ['branch_id, branch_name', 'int, string', 'P2', 'Owner sees all branches with branch label.'], ['audience (for_owner, for_desk)', 'bool', 'P1', 'Desk must not see owner-only alerts (e.g. leave waiting).'],
 ['unread_count', 'int', 'P1', 'Bell badge.'], ['link {type, id}', 'object', 'P2', 'Open related screen.'],
 ['auto triggers', 'rule', 'P1', 'Leave waiting (owner), Leave decided (desk), Day closed / unlocked (both), Clash override (owner), Branch change (both), Stock is low (both).']])
fields('4.12 Activity', [
 ['?branch_id=&actor=&from=&to=&search=', 'query', 'P2', 'Activity page filters.'], ['branch_name, role', 'string', 'P2', 'Activity rows.'],
 ['log every write', 'rule', 'P1', 'Bills, cash, attendance, leave, stock, salary, settings, branches, logout.']])

# ============================================================ 5 RULES
h1('5. Business rules the server must enforce')
bullets([
 '<b>Day lock:</b> after day close, receptionist cannot create bills, cash entries or mark attendance (409 "The day is closed."). Owner unlocks.',
 '<b>Expected cash</b> = opening + cash part of today\'s non-void bills + cash in - cash out. UPI and card are not drawer cash.',
 '<b>Bill create</b> in one DB transaction: validate, stock decrement + "sold" movement, bill number increment, booking -> done, customer upsert. '
 'Payment total may be less than bill (pending due) but not more (+0.50 tolerance).',
 '<b>Bill void</b> (owner only): restore stock once (correction movement), exclude from sales/cash/commission, reverse customer visits/spend.',
 '<b>Staff advance:</b> cash out with category "Staff advance" needs crm_staff_id and adds to advance_balance. Salary advance_recovery reduces it on pay.',
 '<b>Salary pay:</b> mode Cash -> create cash out (category Salary, amount = net). Paid rows are locked (409).',
 '<b>Salary formula:</b> per_day = monthly / working_days; unpaid_days = unpaid_leave + half_days x 0.5; base by pay_kind (monthly/salary+commission = monthly; '
 'daily = daily_rate x (present + half x 0.5); hourly = hourly_rate x hours; commission_only = 0); unpaid_deduction only for monthly kinds; '
 'gross = base + OT + commission + bonus; net = gross - unpaid_deduction - advance_recovery - other_deduction.',
 '<b>Leave approve:</b> creates attendance "leave" for those dates; staff on leave/absent hidden from walk-in availability.',
 '<b>Online bookings first:</b> walk-in cannot be placed over a booked slot unless owner override with reason.',
 '<b>Stock never negative.</b> Every qty change writes a movement.',
 '<b>Phone</b> = exactly 10 digits (strip +91, spaces). <b>Times</b> in Asia/Kolkata for "today" and "this month".'])

# ============================================================ 6 PERMISSIONS
h1('6. Role permissions')
story.append(table([['Owner / Manager / Admin only', 'Owner + Receptionist'],
 ['Owner dashboard, branches create/update/toggle, settings + expense categories (write), services (write), staff create/update/delete, '
  'CRM users and user types, salary (all), reports except Today set, profit, activity, backup, bill void, day unlock, '
  'edit past attendance, leave decide, stock correct, stock item create/update, clash override, access to paused branches, unlimited discount.',
  'Login/profile, today dashboard, bookings (list/create/status), availability, walk-in, waiting list, bills create/list/show, '
  'customers, cash entries, day close, mark today attendance, leave create/list, stock list/in/out, alerts (desk audience), '
  'Today reports: daily-sales, pending-dues, today-bookings, cashbook, day-close, current-stock, low-stock, daily-attendance, leave-report.']],
 [87, 87]))

# ============================================================ 7 REPORT KEYS
h1('7. Report keys for GET /reports/:key')
R = [['key', 'Period', 'Rows'],
 ['daily-sales', 'date', 'Bills count, sales, discount, cash/UPI/card'], ['monthly-sales', 'month', 'Sales per day + month total'],
 ['service-sales', 'month', 'Per service: amount, times'], ['product-sales', 'month', 'Per product: qty sold'],
 ['staff-sales', 'month', 'Per staff: service amount'], ['payment-mode', 'date', 'Cash, UPI, card'],
 ['discounts', 'month', 'Bills with discount'], ['pending-dues', 'all', 'Bills with balance > 0'],
 ['today-bookings', 'date', 'Customer, status, time, service'], ['online-vs-walkin', 'month', 'Count + amount per source'],
 ['noshow', 'range', 'No-show / cancelled bookings'], ['clash', 'range', 'Overrides: staff, service, reason'],
 ['utilisation', 'date', 'Per staff: booked minutes vs shift minutes'], ['cashbook', 'date/range', 'Cash entries with actor'],
 ['day-close', 'date', 'Expected, counted, difference'], ['cash-diff', 'range', 'Closed days with difference'],
 ['expenses', 'month', 'Cash out by category'], ['profit', 'month', 'Sales, expenses, stock, salaries, profit'],
 ['current-stock', 'now', 'Qty, value'], ['stock-in', 'range', 'Purchases with supplier'], ['stock-out', 'range', 'Sold/used/damaged/expired'],
 ['damaged', 'range', 'Damaged + expired with value'], ['low-stock', 'now', 'Items at or below reorder level'],
 ['stock-ledger', 'range', 'All movements'], ['suppliers', 'range', 'Entries and amount per supplier'],
 ['daily-attendance', 'date', 'Status, in time, late'], ['monthly-attendance', 'month', 'Present, half, paid leave per staff'],
 ['late-ot', 'month', 'Late days, OT hours'], ['leave-report', 'range', 'Staff, type, status'],
 ['salary-register', 'month', 'Net, status'], ['advances', 'now', 'Advance balance per staff'], ['commission', 'month', 'Commission per staff'],
 ['payslips', 'all', 'All salary rows'], ['customers', 'all', 'Phone, visits, spend'], ['new-repeat', 'month', 'New vs returning count'],
 ['visits', 'range', 'Recent bills by customer'], ['activity', 'range', 'Actor, action, time']]
story.append(table(R, [36, 22, 116]))

# ============================================================ 8 MAPPING
h1('8. Value mapping (API -> app)')
story.append(table([['Area', 'API value', 'App value'],
 ['Booking status', 'booked | arrived | done | no_show | cancelled', 'upcoming | arrived | completed | noShow | cancelled'],
 ['Booking source', 'online | walkin | phone', 'online | walkIn (phone treated as online)'],
 ['Attendance', 'present | absent | leave | half (+ weekly_off)', 'present | absent | leave | halfDay | weeklyOff | unmarked'],
 ['Stock kind', 'retail | in_shop', 'retail | inShop'], ['Cash type', 'in | out', 'cashIn | cashOut'],
 ['Salary status', 'draft | paid', 'unpaid | paid'], ['Role', 'user_type.slug admin | manager | owner | receptionist', 'owner UI | receptionist UI'],
 ['Fields', 'duration_minutes, reorder_level, cost_price, sell_price, scheduled_at', 'minutes, minimum, purchasePrice, sellingPrice, start']],
 [30, 72, 72]))

# ============================================================ 9 ORDER
h1('9. Suggested build order')
bullets(['<b>Round 1 (P1, unblocks the desk):</b> E1, E2, E3, E4 fixes; settings; expense categories; availability + walk-in; waiting list; '
         'customer lookup; bill fields (payments, booking link, rules); cash unlock; stock detail; dashboard fields; alert audience + unread; permissions.',
         '<b>Round 2 (P1/P2, owner):</b> reports + profit; salary payslip, adjust, pay body, pay kinds; staff fields; attendance range; leave fields; branch fields; activity filters.',
         '<b>Round 3 (P3):</b> override report, pending-due payments, backup export, bill numbering per branch.'])

# ---------------------------------------------------------------- summary on cover
p1 = sum(1 for n in NEW if n[2] == 'P1'); p2 = sum(1 for n in NEW if n[2] == 'P2'); p3 = sum(1 for n in NEW if n[2] == 'P3')
errs = sum(1 for r in ERR[1:] if r[1] == 'ERROR')
summ = table([['Check', 'Result'],
 ['Endpoints documented in backend PDF', 'about 62 (cover says 70+)'],
 ['Errors in the document (must fix)', '%d ERROR + 1 SECURITY + %d PARTIAL' % (errs, len(ERR) - 1 - errs - 1)],
 ['App needs fully covered (OK)', '%d of %d' % (sum(1 for r in MC[1:] if r[2] == 'OK'), sum(1 for r in MC[1:] if r[2] != 'EXTRA'))],
 ['App needs partly covered (fields missing)', str(sum(1 for r in MC[1:] if r[2] == 'PARTIAL'))],
 ['App needs with no API (MISSING)', str(sum(1 for r in MC[1:] if r[2] == 'MISSING'))],
 ['New endpoints to add', '%d  (P1: %d, P2: %d, P3: %d)' % (len(NEW), p1, p2, p3)],
 ['Biggest gaps', 'Reports/profit, availability + walk-in, waiting list, split payments, settings, salary payslip']],
 [80, 94])
story[story.index(PH)] = summ

doc = Doc(OUT, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=15*mm, bottomMargin=16*mm,
          title='PapaBear Shop CRM - API Gap Report', author='PapaBear CRM')
doc.multiBuild(story, onFirstPage=footer, onLaterPages=footer)
print('ok', len(NEW), 'new endpoints', p1, p2, p3)
