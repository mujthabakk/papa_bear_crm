"""Builds a compact endpoint list PDF from the endpoint definitions in build_api_pdf.py.

Usage: python3 docs/build_api_list_pdf.py docs/PapaBear_CRM_API_List.pdf
"""
import os, sys, re
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, CondPageBreak

OUT = sys.argv[1]
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_api_pdf.py')
src = open(SRC).read()

# Run the helpers + sample objects, then only the endpoints section, with recording ep/h2.
prelude = src.split('# ================================================================ COVER')[0]
endpoints = src.split('# ================================================================ 3 ENDPOINTS')[1] \
               .split('# ================================================================ 4 REPORTS')[0]
ns = {}
sys_argv = sys.argv
sys.argv = ['x', '/dev/null']
exec(prelude, ns)
sys.argv = sys_argv

sections, current = [], None
def rec_h2(title):
    global current
    current = (title, []); sections.append(current)
def rec_ep(method, path, role, desc, params=None, body=None, resp=None, errors=None, notes=None):
    def names(rows):
        out = []
        for r in rows or []:
            n = r[0]
            if n == 'branchId': continue
            out.append(n + ('*' if r[2] == 'Y' else ''))
        return out
    q = names(params)
    if isinstance(body, dict):
        b = list(body.keys())
    else:
        b = names(body if isinstance(body, list) else None)
    current[1].append(dict(method=method, path=path, role=role, desc=desc, query=q, body=b))
ns.update(h2=rec_h2, ep=rec_ep, h1=lambda t: None, p=lambda *a, **k: None, story=[])
exec(endpoints, ns)

EXTRA = {('POST', '/branches/{branchId}/bookings'), ('POST', '/branches/{branchId}/products'),
         ('PATCH', '/branches/{branchId}/products/{productId}'), ('PATCH', '/branches/{branchId}/customers/{customerId}'),
         ('POST', '/branches/{branchId}/bills/{billId}/payments'), ('PATCH', '/branches/{branchId}/salaries/{salaryId}'),
         ('GET', '/branches/{branchId}/salaries/{salaryId}/pdf'), ('DELETE', '/shop/expense-categories/{name}'),
         ('GET', '/reports/branches-compare')}

INK = colors.HexColor('#1F2430'); MUTED = colors.HexColor('#5B6170'); LINE = colors.HexColor('#D9DCE3')
SOFT = colors.HexColor('#F4F5F8'); ACCENT = colors.HexColor('#8A5A2B'); XBG = colors.HexColor('#FFF6E5')
MCOL = {'GET': '#2E7D4F', 'POST': '#1F5FA8', 'PATCH': '#9A6A00', 'PUT': '#7A3EA0', 'DELETE': '#B23B3B'}
ss = getSampleStyleSheet()
T = ParagraphStyle('T', parent=ss['Title'], fontSize=22, textColor=INK, alignment=0, spaceAfter=2)
SUB = ParagraphStyle('SUB', parent=ss['BodyText'], fontSize=10, textColor=MUTED)
H2 = ParagraphStyle('H2', parent=ss['Heading2'], fontSize=12, textColor=ACCENT, spaceBefore=8, spaceAfter=3)
C = ParagraphStyle('C', parent=ss['BodyText'], fontSize=7.6, leading=9.6, textColor=INK)
CB = ParagraphStyle('CB', parent=C, fontName='Helvetica-Bold')
CM = ParagraphStyle('CM', parent=C, fontName='Courier', fontSize=7.4)
CMB = ParagraphStyle('CMB', parent=C, fontName='Courier-Bold', fontSize=7.6)

def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def footer(c, d):
    c.saveState(); c.setFont('Helvetica', 7.5); c.setFillColor(MUTED)
    c.drawString(14*mm, 8*mm, 'PapaBear Shop CRM - API endpoint list v1.0  |  Full details: PapaBear_CRM_API_Spec.pdf')
    c.drawRightString(landscape(A4)[0]-14*mm, 8*mm, 'Page %d' % d.page); c.restoreState()

total = sum(len(e) for _, e in sections)
extras = sum(1 for _, es in sections for e in es if (e['method'], e['path']) in EXTRA)
roles = {}
for _, es in sections:
    for e in es:
        k = 'Owner only' if e['role'] == 'owner' else 'Public' if e['role'] == 'public' else 'Owner + receptionist'
        roles[k] = roles.get(k, 0) + 1

story = [Paragraph('PapaBear Shop CRM - API Endpoint List', T),
         Paragraph('Version 1.0  |  29 November 2026  |  Base URL <font face="Courier">/api/v1</font>  |  '
                   'Auth: <font face="Courier">Authorization: Bearer &lt;token&gt;</font> (all except Public)', SUB),
         Spacer(1, 5)]
summary = [['Total endpoints', str(total)], ['Used by the app now', str(total - extras)],
           ['Extra (no screen yet, tagged EXTRA)', str(extras)]] + [[k, str(v)] for k, v in sorted(roles.items())]
st = Table([[Paragraph(a, CB), Paragraph(b, C)] for a, b in summary], colWidths=[70*mm, 25*mm])
st.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), 0.4, LINE), ('BACKGROUND', (0, 0), (0, -1), SOFT),
                        ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
story += [st, Spacer(1, 4),
          Paragraph('<b>How to read:</b> <font face="Courier">{branchId}</font> = branch id in the path (every branch endpoint). '
                    'Field marked <b>*</b> = required. Query = URL query / path params; Body = JSON body fields. '
                    'Response format: <font face="Courier">{"success": true, "data": ...}</font>; errors: '
                    '<font face="Courier">{"success": false, "error": {"code", "message"}}</font>. '
                    'Request/response examples, validation messages and business rules are in PapaBear_CRM_API_Spec.pdf.', C)]

W = [9, 15, 78, 27, 72, 48, 20]  # mm, total 269
n = 0
for title, eps in sections:
    story.append(CondPageBreak(30*mm))
    story.append(Paragraph('%s  (%d)' % (title, len(eps)), H2))
    rows = [[Paragraph(h, CB) for h in ('#', 'Method', 'Endpoint', 'Role', 'Purpose', 'Query / Body fields', 'Status')]]
    style = [('GRID', (0, 0), (-1, -1), 0.4, LINE), ('BACKGROUND', (0, 0), (-1, 0), SOFT),
             ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3),
             ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]
    for e in eps:
        n += 1
        extra = (e['method'], e['path']) in EXTRA
        fields = []
        if e['query']: fields.append('<b>Query:</b> ' + esc(', '.join(e['query'])))
        if e['body']: fields.append('<b>Body:</b> ' + esc(', '.join(e['body'])))
        role = {'owner': 'Owner', 'public': 'Public'}.get(e['role'], 'Owner + Reception')
        rows.append([Paragraph(str(n), C),
                     Paragraph('<font color="%s"><b>%s</b></font>' % (MCOL[e['method']], e['method']), CMB),
                     Paragraph(esc(e['path']), CM), Paragraph(role, C), Paragraph(esc(e['desc']), C),
                     Paragraph('<br/>'.join(fields) or '-', C),
                     Paragraph('<b>EXTRA</b>' if extra else 'App', C)])
        if extra: style.append(('BACKGROUND', (0, len(rows)-1), (-1, len(rows)-1), XBG))
    t = Table(rows, colWidths=[w*mm for w in W], repeatRows=1)
    t.setStyle(TableStyle(style)); story.append(t)

doc = SimpleDocTemplate(OUT, pagesize=landscape(A4), leftMargin=14*mm, rightMargin=14*mm, topMargin=12*mm,
                        bottomMargin=14*mm, title='PapaBear Shop CRM - API Endpoint List')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print('ok', total, 'endpoints,', extras, 'extra')
