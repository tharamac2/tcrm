"""
Tharamac CRM — Complete Project Documentation PDF Generator (v2 — fixed alignment)
Run: python generate_docs.py
Output: TCRM_Documentation.pdf
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import os
from datetime import datetime

OUTPUT = "C:/Users/ADMIN/Desktop/TCRM/TCRM_Documentation.pdf"

# ── Page measurements ──────────────────────────────────────────────────────────
PAGE_W, PAGE_H = A4          # 595.27 x 841.89 pt
L_MARGIN = R_MARGIN = 1.8 * cm
USABLE_W = PAGE_W - L_MARGIN - R_MARGIN   # ≈ 15.74 cm  (~446 pt)
CW = USABLE_W                              # alias

# ── Colours ────────────────────────────────────────────────────────────────────
C_PRIMARY   = colors.HexColor("#2563EB")
C_PRIMARY_D = colors.HexColor("#1E40AF")
C_PRIMARY_L = colors.HexColor("#DBEAFE")
C_ACCENT    = colors.HexColor("#10B981")
C_WARN      = colors.HexColor("#F59E0B")
C_DANGER    = colors.HexColor("#EF4444")
C_GRAY      = colors.HexColor("#6B7280")
C_GRAY_L    = colors.HexColor("#F3F4F6")
C_GRAY_M    = colors.HexColor("#E5E7EB")
C_DARK      = colors.HexColor("#111827")
C_WHITE     = colors.white

# ── Style factory ─────────────────────────────────────────────────────────────
def S(name, **kw):
    base = getSampleStyleSheet()["Normal"]
    return ParagraphStyle(name, parent=base, **kw)

H1    = S("H1",    fontSize=22, textColor=C_PRIMARY,   fontName="Helvetica-Bold",  spaceAfter=6,  spaceBefore=14)
H2    = S("H2",    fontSize=16, textColor=C_PRIMARY_D, fontName="Helvetica-Bold",  spaceAfter=5,  spaceBefore=12)
H3    = S("H3",    fontSize=12, textColor=C_DARK,      fontName="Helvetica-Bold",  spaceAfter=4,  spaceBefore=8)
BODY  = S("BODY",  fontSize=9,  textColor=C_DARK,      leading=14, spaceAfter=4)
SMALL = S("SMALL", fontSize=8,  textColor=C_GRAY,      leading=12, spaceAfter=2)
CODE  = S("CODE",  fontSize=8,  textColor=C_PRIMARY_D, fontName="Courier",
          backColor=C_GRAY_L, leading=11, leftIndent=4, borderPad=2, spaceAfter=3)
BULL  = S("BULL",  fontSize=9,  textColor=C_DARK,      leading=14, leftIndent=10, spaceAfter=2)

# ── Table cell paragraph styles ────────────────────────────────────────────────
TH   = S("TH",   fontSize=8.5, textColor=C_WHITE,     fontName="Helvetica-Bold", leading=12, alignment=TA_LEFT)
TC   = S("TC",   fontSize=8.5, textColor=C_DARK,      leading=12)
TC_S = S("TC_S", fontSize=7.5, textColor=C_DARK,      leading=11)
TC_C = S("TC_C", fontSize=8,   textColor=C_DARK,      leading=11, fontName="Courier")
TC_G = S("TC_G", fontSize=8,   textColor=C_GRAY,      leading=11)
TC_A = S("TC_A", fontSize=8,   textColor=C_ACCENT,    fontName="Helvetica-Bold", leading=11)

METHOD_STYLES = {
    "GET":    S("GET",    fontSize=8, textColor=C_ACCENT,  fontName="Helvetica-Bold"),
    "POST":   S("POST",   fontSize=8, textColor=C_PRIMARY, fontName="Helvetica-Bold"),
    "PUT":    S("PUT",    fontSize=8, textColor=C_WARN,    fontName="Helvetica-Bold"),
    "PATCH":  S("PATCH",  fontSize=8, textColor=C_WARN,    fontName="Helvetica-Bold"),
    "DELETE": S("DELETE", fontSize=8, textColor=C_DANGER,  fontName="Helvetica-Bold"),
}

def p(text, style=TC):
    return Paragraph(text, style)

def ph(text):
    return Paragraph(text, TH)

def HR(color=C_GRAY_M, t=0.5):
    return HRFlowable(width="100%", thickness=t, color=color, spaceAfter=5, spaceBefore=5)

def sp(n=0.3):
    return Spacer(1, n * cm)

# ── Base table style ───────────────────────────────────────────────────────────
def base_tbl(hdr_bg=C_PRIMARY):
    return TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), hdr_bg),
        ("TEXTCOLOR",     (0, 0), (-1, 0), C_WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1,-1), 8.5),
        ("ROWBACKGROUNDS",(0, 1), (-1,-1), [C_WHITE, C_PRIMARY_L]),
        ("GRID",          (0, 0), (-1,-1), 0.4, C_GRAY_M),
        ("TOPPADDING",    (0, 0), (-1,-1), 4),
        ("BOTTOMPADDING", (0, 0), (-1,-1), 4),
        ("LEFTPADDING",   (0, 0), (-1,-1), 6),
        ("RIGHTPADDING",  (0, 0), (-1,-1), 6),
        ("VALIGN",        (0, 0), (-1,-1), "TOP"),
    ])

def make_table(data, col_widths, hdr_bg=C_PRIMARY, extra_styles=None):
    """Build a properly-wrapped table. Header row uses ph(); data cells use p()."""
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = base_tbl(hdr_bg)
    if extra_styles:
        for s in extra_styles:
            style.add(*s)
    t.setStyle(style)
    return t

# ── Page header/footer ─────────────────────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    W, H = A4
    # Header
    canvas.setFillColor(C_PRIMARY)
    canvas.rect(0, H - 1.05*cm, W, 1.05*cm, fill=1, stroke=0)
    canvas.setFillColor(C_WHITE)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(L_MARGIN, H - 0.7*cm, "THARAMAC CRM")
    canvas.setFont("Helvetica", 7.5)
    canvas.drawRightString(W - R_MARGIN, H - 0.7*cm, "Confidential — Internal Documentation")
    # Footer
    canvas.setStrokeColor(C_GRAY_M)
    canvas.line(L_MARGIN, 1.0*cm, W - R_MARGIN, 1.0*cm)
    canvas.setFillColor(C_GRAY)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(L_MARGIN, 0.55*cm, f"Generated: {datetime.now().strftime('%d %B %Y')}")
    canvas.drawCentredString(W/2, 0.55*cm, "Tharamac CRM — Complete Project Documentation")
    canvas.drawRightString(W - R_MARGIN, 0.55*cm, f"Page {doc.page}")
    canvas.restoreState()


# ═══════════════════════════════════════════════════════════════════════════════
def build():
    doc = SimpleDocTemplate(
        OUTPUT, pagesize=A4,
        rightMargin=R_MARGIN, leftMargin=L_MARGIN,
        topMargin=1.8*cm, bottomMargin=1.5*cm,
    )
    story = []
    add = story.append

    # ── COVER PAGE ─────────────────────────────────────────────────────────────
    cover_t  = S("ct", fontSize=36, fontName="Helvetica-Bold", textColor=C_PRIMARY, alignment=TA_CENTER, leading=42)
    cover_s  = S("cs", fontSize=15, textColor=C_GRAY, alignment=TA_CENTER, spaceBefore=4)
    cover_v  = S("cv", fontSize=11, fontName="Helvetica-Bold", textColor=C_WHITE,
                 backColor=C_ACCENT, alignment=TA_CENTER, borderPad=5, spaceBefore=8)
    cover_d  = S("cd", fontSize=9,  textColor=C_GRAY, alignment=TA_CENTER, spaceBefore=3)

    add(sp(2.5))
    add(Paragraph("THARAMAC CRM", cover_t))
    add(sp(0.3))
    add(Paragraph("Complete Project Documentation", cover_s))
    add(sp(0.6))
    add(HRFlowable(width="55%", thickness=2, color=C_PRIMARY, hAlign="CENTER"))
    add(sp(0.4))
    add(Paragraph("Version 4.0.0  &bull;  Production-Ready Enterprise CRM", cover_v))
    add(sp(0.25))
    add(Paragraph(f"Document Date: {datetime.now().strftime('%d %B %Y')}", cover_d))
    add(sp(1.8))

    # KPI boxes — 4 equal columns
    kpi_label = S("kl", fontSize=8,  textColor=C_GRAY,    alignment=TA_CENTER)
    kpi_value = S("kv", fontSize=22, textColor=C_PRIMARY, fontName="Helvetica-Bold", alignment=TA_CENTER, leading=26)
    kpi_data = [
        [p("258+", kpi_value), p("40+", kpi_value), p("90+", kpi_value), p("6", kpi_value)],
        [p("API Endpoints", kpi_label), p("Database Tables", kpi_label), p("React Components", kpi_label), p("User Roles", kpi_label)],
    ]
    kw = CW / 4
    kpi_tbl = Table(kpi_data, colWidths=[kw]*4, rowHeights=[1.1*cm, 0.6*cm])
    kpi_tbl.setStyle(TableStyle([
        ("ALIGN",      (0,0), (-1,-1), "CENTER"),
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("BACKGROUND", (0,0), (-1,-1), C_GRAY_L),
        ("BOX",        (0,0), (-1,-1), 0.5, C_GRAY_M),
        ("INNERGRID",  (0,0), (-1,-1), 0.5, C_GRAY_M),
        ("BOTTOMPADDING",(0,0),(-1,-1), 6),
        ("TOPPADDING",   (0,0),(-1,-1), 6),
    ]))
    add(kpi_tbl)
    add(sp(1.2))

    # Tech badges — 2 rows of 4
    badge_s = S("bs", fontSize=8, fontName="Helvetica-Bold", textColor=C_WHITE,
                backColor=C_PRIMARY, alignment=TA_CENTER, borderPad=3)
    badge_s2 = S("bs2", fontSize=8, fontName="Helvetica-Bold", textColor=C_WHITE,
                 backColor=C_PRIMARY_D, alignment=TA_CENTER, borderPad=3)
    techs = ["FastAPI", "React 18", "TypeScript", "MySQL 8", "SQLAlchemy 2", "Redux Toolkit", "Tailwind CSS", "Celery"]
    bw = CW / 4
    row1 = [p(techs[i], badge_s if i%2==0 else badge_s2) for i in range(4)]
    row2 = [p(techs[i+4], badge_s if i%2==0 else badge_s2) for i in range(4)]
    badge_tbl = Table([row1, row2], colWidths=[bw]*4, rowHeights=[0.55*cm, 0.55*cm])
    badge_tbl.setStyle(TableStyle([
        ("ALIGN",  (0,0),(-1,-1),"CENTER"),
        ("VALIGN", (0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1), 4),
        ("BOTTOMPADDING", (0,0),(-1,-1), 4),
    ]))
    add(badge_tbl)
    add(PageBreak())

    # ── TABLE OF CONTENTS ──────────────────────────────────────────────────────
    add(Paragraph("Table of Contents", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.2))
    toc = [
        ("1.",  "Project Overview",                      "3"),
        ("2.",  "Technology Stack",                      "4"),
        ("3.",  "System Architecture",                   "5"),
        ("4.",  "Role Hierarchy & Access Control",        "6"),
        ("5.",  "Database Models (40+ tables)",           "7"),
        ("6.",  "API Endpoints Reference (258+)",         "10"),
        ("7.",  "Frontend Pages & Routes (47 pages)",     "15"),
        ("8.",  "Feature Modules",                        "17"),
        ("9.",  "AI & Automation Features",               "20"),
        ("10.", "Security & Authentication",              "21"),
        ("11.", "Integrations & External Services",       "22"),
        ("12.", "Environment Configuration",              "23"),
        ("13.", "Setup & Installation",                   "24"),
        ("14.", "Demo Credentials & Seed Data",           "25"),
        ("15.", "Deployment Checklist",                   "26"),
    ]
    toc_data = [[p(f"<b>{n}</b>", SMALL), p(t, BODY), p(pg, S("tr", fontSize=9, alignment=TA_RIGHT, textColor=C_PRIMARY))]
                for n, t, pg in toc]
    toc_tbl = Table(toc_data, colWidths=[1.2*cm, 13.5*cm, 1.0*cm])
    toc_tbl.setStyle(TableStyle([
        ("BOTTOMPADDING", (0,0),(-1,-1), 5),
        ("TOPPADDING",    (0,0),(-1,-1), 5),
        ("LINEBELOW",     (0,0),(-1,-1), 0.3, C_GRAY_M),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]))
    add(toc_tbl)
    add(PageBreak())

    # ── 1. PROJECT OVERVIEW ────────────────────────────────────────────────────
    add(Paragraph("1. Project Overview", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "Tharamac CRM is a full-stack, enterprise-grade Customer Relationship Management system "
        "built for Tharamac's internal business operations. It manages the complete customer lifecycle "
        "from lead capture through deal closure across a strict 4-level role hierarchy. "
        "It includes AI-powered insights, workflow automation, e-signatures, real-time notifications, "
        "and comprehensive analytics.", BODY))
    add(sp(0.2))
    add(Paragraph("Key Business Objectives", H3))
    for obj in [
        "Centralize all lead and deal management across Sales, Marketing, and Accounts teams",
        "Enforce strict data access control based on role hierarchy (L1-L4)",
        "Automate repetitive tasks: follow-up reminders, SLA alerts, recurring billing",
        "Provide real-time analytics and forecasting for executive decision-making",
        "Enable customer-facing portals: quotation signing, meeting booking, surveys",
        "Integrate external channels: WhatsApp, SMS, Telegram, Slack, Google Calendar",
    ]:
        add(Paragraph(f"&bull; {obj}", BULL))
    add(sp(0.3))
    add(Paragraph("Project Scope", H3))

    # Scope table — 3 cols: module | description | status
    c1, c2, c3 = 3.8*cm, 10.2*cm, 1.7*cm
    scope_rows = [
        [ph("Module"), ph("Description"), ph("Status")],
        [p("Lead Management"),  p("Full CRUD, assignment, scoring, bulk actions, CSV import"), p("Complete", TC_A)],
        [p("Deal Pipeline"),    p("7-stage pipeline, payment tracking, approval workflow"), p("Complete", TC_A)],
        [p("Call Logs"),        p("Log calls with live lead search, outcomes, follow-up scheduling"), p("Complete", TC_A)],
        [p("Campaigns"),        p("Marketing campaigns with ROI tracking and lead linking"), p("Complete", TC_A)],
        [p("Tasks"),            p("Create, assign, track with comments and @mentions"), p("Complete", TC_A)],
        [p("Messages"),         p("Team channels, DMs, announcement system with read receipts"), p("Complete", TC_A)],
        [p("Escalations"),      p("Auto and manual escalation with SLA monitoring"), p("Complete", TC_A)],
        [p("Quotations"),       p("Line items, tax, discount, PDF export, e-signature integration"), p("Complete", TC_A)],
        [p("Proposals"),        p("Full proposal builder with PDF download"), p("Complete", TC_A)],
        [p("Recurring Deals"),  p("Subscription billing with MRR calculation"), p("Complete", TC_A)],
        [p("Analytics"),        p("Funnel, heatmap, forecasting, scorecard, period comparison"), p("Complete", TC_A)],
        [p("HR Module"),        p("Leaves, attendance, performance reviews, team availability"), p("Complete", TC_A)],
        [p("AI Features"),      p("Chatbot, smart lead assign, sentiment analysis, deal prediction"), p("Complete", TC_A)],
        [p("Automation"),       p("Workflow engine, auto follow-ups, SLA alerts, Celery tasks"), p("Complete", TC_A)],
        [p("Security"),         p("JWT auth, 2FA (TOTP + OTP), RBAC, audit log, e-signature"), p("Complete", TC_A)],
        [p("Integrations"),     p("WhatsApp, SMS, Telegram, Slack, Google Calendar, Webhooks"), p("Complete", TC_A)],
    ]
    add(make_table(scope_rows, [c1, c2, c3]))
    add(PageBreak())

    # ── 2. TECHNOLOGY STACK ────────────────────────────────────────────────────
    add(Paragraph("2. Technology Stack", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))

    stacks = [
        ("Backend", [
            ("Runtime",       "Python 3.14"),
            ("Framework",     "FastAPI 0.136+ — async ASGI web framework"),
            ("ORM",           "SQLAlchemy 2.0 async — Mapped[] / mapped_column() syntax"),
            ("Migrations",    "Alembic — auto-generated schema migrations"),
            ("Database",      "MySQL 8.4 (production) / SQLite (local dev)"),
            ("Auth",          "python-jose JWT + passlib bcrypt — access + refresh tokens"),
            ("Validation",    "Pydantic v2 + pydantic-settings — all request/response schemas"),
            ("Task Queue",    "Celery 5.6 with Redis broker — background + scheduled tasks"),
            ("HTTP Client",   "httpx — async external API calls (Slack, Telegram, Webhooks)"),
            ("PDF",           "ReportLab 4.4 — invoice, quotation, proposal PDF generation"),
            ("Excel",         "openpyxl 3.1 — report export to Excel (.xlsx)"),
            ("2FA",           "pyotp — TOTP (Time-based OTP) for two-factor authentication"),
            ("QR Codes",      "qrcode + Pillow — vCard and URL QR code generation"),
            ("SMS/WhatsApp",  "Twilio — SMS and WhatsApp Business API"),
            ("Logging",       "structlog — structured JSON logging"),
        ]),
        ("Frontend", [
            ("Framework",     "React 18 with TypeScript (strict mode)"),
            ("Build Tool",    "Vite 5 — fast HMR and optimised production builds"),
            ("Routing",       "React Router DOM v6 — nested routes, protected routes"),
            ("State",         "Redux Toolkit — auth + theme state; local useState for pages"),
            ("HTTP",          "Axios — interceptor-based JWT refresh, error handling"),
            ("Forms",         "React Hook Form + Zod — schema validation, field-level errors"),
            ("Styling",       "Tailwind CSS 3.4 — utility-first, dark mode via CSS variables"),
            ("Charts",        "Recharts 2.12 — bar, line, pie charts"),
            ("Notifications", "react-hot-toast — success/error toasts"),
            ("Icons",         "Lucide React — consistent icon library"),
            ("Dates",         "date-fns — formatting, manipulation, time zones"),
            ("PWA",           "Web App Manifest + Service Worker — installable, offline support"),
        ]),
        ("Infrastructure", [
            ("Database",        "MySQL 8.4 — primary relational database"),
            ("Cache / Broker",  "Redis 7 — Celery message broker + result backend"),
            ("Containers",      "Docker + Docker Compose — full stack orchestration"),
            ("Reverse Proxy",   "Nginx (optional) — static files, SSL termination"),
            ("Version Control", "Git + GitHub — github.com/tharamac2/tcrm"),
        ]),
    ]

    c1s, c2s = 4.2*cm, CW - 4.2*cm
    for title, items in stacks:
        add(Paragraph(title, H3))
        rows = [[ph("Component"), ph("Technology / Library")]]
        for k, v in items:
            rows.append([p(k), p(v)])
        add(make_table(rows, [c1s, c2s], C_PRIMARY_D))
        add(sp(0.25))
    add(PageBreak())

    # ── 3. SYSTEM ARCHITECTURE ─────────────────────────────────────────────────
    add(Paragraph("3. System Architecture", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "The system follows a clean 3-tier architecture: React frontend communicates with FastAPI "
        "backend via RESTful JSON API. The backend uses async SQLAlchemy for MySQL, Redis for "
        "Celery task queuing, and serves static files (avatars, documents, PDFs).", BODY))
    add(sp(0.2))
    add(Paragraph("High-Level Architecture", H3))

    c1, c2, c3 = 3.0*cm, 5.0*cm, CW - 8.0*cm
    arch_rows = [
        [ph("Layer"), ph("Component"), ph("Responsibility")],
        [p("Presentation"),   p("React 18 + TypeScript + Vite"),       p("SPA, routing, state, UI rendering")],
        [p("API Gateway"),    p("FastAPI (ASGI) + Uvicorn"),            p("REST endpoints, JWT validation, request routing")],
        [p("Business Logic"), p("FastAPI route handlers + services"),   p("Hierarchy checks, validations, orchestration")],
        [p("Data Access"),    p("SQLAlchemy 2.0 AsyncSession"),         p("ORM queries, transactions, relationships")],
        [p("Database"),       p("MySQL 8.4"),                           p("Persistent storage — 40+ normalised tables")],
        [p("Background"),     p("Celery + Redis"),                      p("Scheduled tasks, async jobs, email sending")],
        [p("File Storage"),   p("Local /uploads directory"),            p("Avatars, documents, generated PDFs")],
        [p("External APIs"),  p("Twilio / Telegram / Slack / Google"),  p("SMS, WhatsApp, notifications, calendar")],
    ]
    add(make_table(arch_rows, [c1, c2, c3]))
    add(sp(0.3))

    add(Paragraph("Backend Code Structure", H3))
    add(Paragraph(
        "The backend follows a layered pattern: <b>Models</b> (SQLAlchemy ORM) &rarr; "
        "<b>Schemas</b> (Pydantic) &rarr; <b>API Routes</b> (FastAPI) &rarr; "
        "<b>Services</b> (business logic). Route handlers are kept thin.", BODY))
    add(sp(0.15))

    c1, c2 = 5.5*cm, CW - 5.5*cm
    dir_rows = [
        [ph("Path"), ph("Purpose")],
        [p("backend/app/models/",     TC_C), p("40+ SQLAlchemy ORM models (one file per entity)")],
        [p("backend/app/schemas/",    TC_C), p("Pydantic request/response models")],
        [p("backend/app/api/v1/",     TC_C), p("60+ FastAPI router files (one per feature module)")],
        [p("backend/app/services/",   TC_C), p("Business logic: scoring, PDF, Excel, notifications")],
        [p("backend/app/tasks/",      TC_C), p("Celery tasks: escalation, email, automation, reports")],
        [p("backend/app/core/",       TC_C), p("Config, database engine, security (JWT + bcrypt)")],
        [p("backend/seed.py",         TC_C), p("Database seeder — 6 roles, 6 users, sample data")],
        [p("frontend/src/features/",  TC_C), p("40+ page components grouped by feature domain")],
        [p("frontend/src/components/",TC_C), p("Reusable UI: Button, Modal, Table, Badge, etc.")],
        [p("frontend/src/hooks/",     TC_C), p("Custom hooks: useAuth, useNotifications, useSocket")],
        [p("frontend/src/store/",     TC_C), p("Redux slices: authSlice, themeSlice")],
    ]
    add(make_table(dir_rows, [c1, c2], C_PRIMARY_D))
    add(PageBreak())

    # ── 4. ROLE HIERARCHY ──────────────────────────────────────────────────────
    add(Paragraph("4. Role Hierarchy & Access Control", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "Tharamac CRM enforces a strict 4-level hierarchy. Every API endpoint validates the JWT "
        "token's <b>hierarchy_level</b> claim via FastAPI dependency injection. "
        "Level 1 users see only their own data; Level 4 (Founder) has full system access.", BODY))
    add(sp(0.2))

    c1, c2, c3, c4 = 1.4*cm, 2.5*cm, 2.8*cm, CW - 6.7*cm
    role_rows = [
        [ph("Level"), ph("Role"), ph("Department"), ph("Key Permissions")],
        [p("L4"), p("Founder"),    p("Management"), p("Full system access. Configure settings. Suspend any user. All data, all reports.")],
        [p("L3"), p("Admin"),      p("Operations"), p("Manage all users. See all leads, deals, tasks. Assign leads. All reports.")],
        [p("L2"), p("HR"),         p("HR"),         p("Employee directory, leave approvals, performance reviews, team reports.")],
        [p("L2"), p("Accounts"),   p("Finance"),    p("All deals, invoices, payments, financial reports. Cannot access call logs.")],
        [p("L1"), p("Telecaller"), p("Sales"),      p("Own leads only. Log calls. View personal dashboard. Cannot see deals.")],
        [p("L1"), p("Marketing"),  p("Marketing"),  p("Campaigns and linked leads. Read-only on all leads. Cannot see deals.")],
    ]
    tbl = make_table(role_rows, [c1, c2, c3, c4])
    level_colors = [C_PRIMARY_D, C_PRIMARY_D, C_PRIMARY, C_PRIMARY, C_ACCENT, C_ACCENT, C_WARN, C_WARN]
    for i, bg in enumerate(level_colors[1:], 1):
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0,i), (0,i), bg),
            ("TEXTCOLOR",  (0,i), (0,i), C_WHITE),
            ("FONTNAME",   (0,i), (0,i), "Helvetica-Bold"),
        ]))
    add(tbl)
    add(sp(0.3))

    add(Paragraph("Hierarchy Enforcement Rules", H3))
    rules = [
        "Every protected endpoint uses require_level(n) FastAPI dependency — returns 403 if insufficient",
        "Level 1: sees only their own assigned leads, tasks, call logs",
        "Level 2: sees their team's data (direct reports + own)",
        "Level 3+: sees all company-wide data",
        "Messages sent 2+ levels above sender require manager approval before delivery",
        "Escalations auto-route to the next level manager in the reporting chain",
        "Soft deletes (is_deleted=1) only permitted at Level 3+",
        "User suspension/activation only permitted at Level 4 (Founder)",
        "Deal approval required for deals above configured threshold (System Settings)",
    ]
    for r in rules:
        add(Paragraph(f"&bull; {r}", BULL))
    add(PageBreak())

    # ── 5. DATABASE MODELS ─────────────────────────────────────────────────────
    add(Paragraph("5. Database Models", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "All models use SQLAlchemy 2.0 with <b>Mapped[]</b> and <b>mapped_column()</b> syntax. "
        "Primary keys are UUID strings (VARCHAR 36). All tables include <b>created_at</b> "
        "with server_default=func.now(). Soft deletes use is_deleted=1 — rows never physically removed.", BODY))
    add(sp(0.2))

    c1m, c2m = 4.8*cm, CW - 4.8*cm
    model_groups = [
        ("Core", C_PRIMARY, [
            ("roles",          "6 system roles with hierarchy_level and JSON permissions"),
            ("users",          "Email, password_hash, role_id, manager_id, department, status"),
            ("leads",          "Contact info, source, status, priority, assigned_to, follow-up date"),
            ("deals",          "Title, stage (7 stages), value, payment_status, invoice_number, owner"),
            ("tasks",          "Title, category, assigned_to, due_date, status, priority"),
            ("call_logs",      "lead_id, telecaller_id, called_at, outcome, duration, notes"),
            ("campaigns",      "Name, channel, budget, spent, status, target_leads"),
            ("activity_logs",  "All user actions: user_id, action, entity_type, entity_id, IP"),
            ("notifications",  "In-app alerts: user_id, title, body, type, is_read"),
            ("escalations",    "Type, source_entity, current_level, status, escalated_to"),
        ]),
        ("Communication", C_PRIMARY_D, [
            ("messages",            "Sender, recipient/channel, content, tag, priority, approval status"),
            ("channels",            "Name, type, min_level_to_post; members via channel_members"),
            ("channel_members",     "channel_id + user_id join table"),
            ("announcements",       "Title, body, priority, target_role, auto read receipt tracking"),
            ("announcement_reads",  "user_id + announcement_id + read_at timestamp"),
            ("email_templates",     "Name, subject, body, category, is_html flag"),
            ("tracked_emails",      "Pixel per email: open_count, first_opened_at, last_opened_at"),
            ("sms_logs",            "lead_id, to_number, message, gateway_sid, status"),
        ]),
        ("Sales", C_PRIMARY, [
            ("quotations",     "Quote number, items JSON, tax_percent, discount, total, e-sig status"),
            ("proposals",      "Executive summary, scope, deliverables JSON, pricing JSON, timeline"),
            ("products",       "Name, code, category, unit, price, tax_percent, discount_percent"),
            ("recurring_deals","Amount, frequency, next_billing, times_billed, status (MRR calc)"),
            ("deal_approvals", "deal_id, requested_by, approver_id, threshold_value, status"),
            ("payment_logs",   "deal_id, gateway, amount, gateway_payment_id, paid_at"),
            ("documents",      "file_path, entity_type, entity_id, mime_type, file_size"),
        ]),
        ("HR & People", C_PRIMARY_D, [
            ("leave_requests",     "user_id, leave_type, from_date, to_date, days, status, reviewer"),
            ("leave_balances",     "Per user per year: casual/sick/earned totals and used counts"),
            ("attendance",         "user_id, date, check_in, check_out, hours_worked, status"),
            ("performance_reviews","employee_id, period, ratings JSON, overall_rating, strengths"),
            ("goals",              "user_id, metric, target, achieved, period_start, period_end"),
        ]),
        ("Productivity", C_PRIMARY, [
            ("task_comments",       "task_id, user_id, content, mentions (comma-sep user IDs)"),
            ("shared_notes",        "entity_type, entity_id, content, created_by, updated_by"),
            ("video_call_schedules","Title, platform, meeting_link, scheduled_at, host_id"),
            ("booking_slots",       "Slug, user_id, duration, available_days, start/end time"),
            ("bookings",            "slot_id, guest name/email/phone, booked_date, booked_time"),
            ("surveys",             "Title, questions JSON, public token, deal_id link"),
            ("survey_responses",    "survey_id, answers JSON, nps_score, respondent info"),
            ("dashboard_widgets",   "user_id, widget_type, config JSON, position_x/y, width/height"),
        ]),
        ("Security & Config", C_PRIMARY_D, [
            ("two_factor_auth",       "user_id, secret, method (totp/email), is_enabled"),
            ("otp_codes",             "user_id, code, purpose, expires_at, is_used flag"),
            ("notification_settings", "Telegram chat_id, Slack webhook, per-event toggles per user"),
            ("system_settings",       "Key-value store: 12 company-wide configurable settings"),
            ("webhooks",              "URL, events list, secret, success_count, failure_count"),
            ("esignatures",           "entity_type/id, one-time token, signer details, signature_data"),
            ("workflow_rules",        "trigger_entity, trigger_event, conditions JSON, actions JSON"),
            ("workflow_logs",         "rule_id, entity, actions_taken JSON, status, executed_at"),
            ("onboarding_steps",      "user_id, step_key, is_completed, completed_at"),
            ("feedback",              "submitted_by, type, subject, body, is_anonymous, status"),
        ]),
    ]

    for group_title, hdr_color, items in model_groups:
        add(Paragraph(group_title, H3))
        rows = [[ph("Table Name"), ph("Description")]]
        for name, desc in items:
            rows.append([p(name, TC_C), p(desc)])
        add(make_table(rows, [c1m, c2m], hdr_color))
        add(sp(0.2))
    add(PageBreak())

    # ── 6. API ENDPOINTS ───────────────────────────────────────────────────────
    add(Paragraph("6. API Endpoints Reference", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "All endpoints are prefixed with <b>/api/v1</b>. Protected endpoints require "
        "<b>Authorization: Bearer &lt;token&gt;</b> header. "
        "The system has <b>258+ endpoints</b> across 60+ router modules.", BODY))
    add(sp(0.2))

    # Column widths for endpoint tables
    ew = [1.3*cm, 4.5*cm, 1.5*cm, CW - 7.3*cm]

    def ep_table(group_name, prefix, endpoints):
        add(Paragraph(f"{group_name}  —  {prefix}", H3))
        rows = [[ph("Method"), ph("Endpoint"), ph("Access"), ph("Description")]]
        for method, path, access, desc in endpoints:
            ms = METHOD_STYLES.get(method, TC)
            rows.append([p(method, ms), p(path, TC_C), p(access, TC_G), p(desc)])
        add(make_table(rows, ew))
        add(sp(0.2))

    ep_table("Authentication", "/auth", [
        ("POST", "/login",   "Public", "Login with email/password — returns access + refresh tokens"),
        ("POST", "/refresh", "Public", "Exchange refresh_token for a new token pair"),
        ("POST", "/logout",  "L1+",    "Invalidate current session"),
        ("GET",  "/me",      "L1+",    "Get current user profile with role details"),
    ])
    ep_table("Users & Roles", "/users | /roles", [
        ("GET",   "/users",             "L2+", "Paginated user list, scoped by hierarchy level"),
        ("POST",  "/users",             "L3+", "Create user with role assignment"),
        ("GET",   "/users/{id}",        "L1+", "Get user profile"),
        ("PUT",   "/users/{id}",        "L1+", "Update user profile"),
        ("PATCH", "/users/{id}/status", "L4",  "Activate or suspend user account"),
        ("GET",   "/users/{id}/team",   "L2+", "Get direct reports of a user"),
        ("GET",   "/roles",             "L3+", "List all system roles"),
        ("POST",  "/roles",             "L4",  "Create new role"),
        ("PUT",   "/roles/{id}",        "L4",  "Update role permissions JSON"),
    ])
    ep_table("Leads", "/leads", [
        ("GET",    "/leads",                "L1+", "Paginated leads — scoped: own / team / all by level"),
        ("POST",   "/leads",                "L1+", "Create lead — auto-assigns to creator"),
        ("GET",    "/leads/stats",          "L2+", "Lead counts grouped by status"),
        ("GET",    "/leads/search",         "L1+", "Full-text search across name, email, phone, company"),
        ("GET",    "/leads/{id}",           "L1+", "Get lead detail"),
        ("PUT",    "/leads/{id}",           "L1+", "Update lead fields"),
        ("DELETE", "/leads/{id}",           "L3+", "Soft delete (is_deleted=1)"),
        ("PATCH",  "/leads/{id}/status",    "L1+", "Change lead status"),
        ("POST",   "/leads/{id}/assign",    "L2+", "Re-assign lead to another user"),
        ("POST",   "/leads/{id}/follow-up", "L1+", "Schedule next follow-up datetime"),
        ("GET",    "/leads/{id}/score",     "L1+", "AI lead score 0-100 — Hot / Warm / Cold"),
        ("GET",    "/leads/{id}/call-logs", "L1+", "All call logs for this lead"),
        ("GET",    "/leads/{id}/timeline",  "L1+", "Chronological activity timeline for lead"),
    ])
    ep_table("Call Logs", "/call-logs", [
        ("GET",  "/call-logs",       "L1+", "Paginated call logs (own for L1, all for L2+)"),
        ("POST", "/call-logs",       "L1+", "Log a call with outcome, duration, notes"),
        ("GET",  "/call-logs/{id}",  "L1+", "Get single call log"),
        ("PUT",  "/call-logs/{id}",  "L1+", "Edit call log (L1: within 30-minute window only)"),
        ("GET",  "/call-logs/stats", "L1+", "Today / week / month counts + outcome breakdown"),
    ])
    ep_table("Deals & Approvals", "/deals | /deal-approvals", [
        ("GET",   "/deals",                     "L2+", "Paginated deals with stage/payment filter"),
        ("POST",  "/deals",                     "L2+", "Create deal"),
        ("GET",   "/deals/pipeline",            "L2+", "Stage-by-stage summary with value totals"),
        ("GET",   "/deals/revenue",             "L2+", "Revenue metrics: total pipeline, received, outstanding"),
        ("PATCH", "/deals/{id}/stage",          "L2+", "Move deal to a different stage"),
        ("PATCH", "/deals/{id}/payment",        "L2+", "Update payment status and amount received"),
        ("GET",   "/deal-approvals",            "L2+", "List pending / decided approval requests"),
        ("POST",  "/deal-approvals",            "L1+", "Request manager approval for a high-value deal"),
        ("POST",  "/deal-approvals/{id}/decide","L2+", "Approve or reject a deal approval request"),
    ])
    ep_table("Tasks & Comments", "/tasks | /task-comments", [
        ("GET",    "/tasks",              "L1+", "Task list — own for L1, all for L2+"),
        ("POST",   "/tasks",              "L2+", "Create and assign task"),
        ("GET",    "/tasks/today",        "L1+", "Tasks due today for current user"),
        ("GET",    "/tasks/overdue",      "L2+", "All overdue tasks company-wide"),
        ("PATCH",  "/tasks/{id}/status",  "L1+", "Update task status"),
        ("GET",    "/task-comments/{id}", "L1+", "Get comments for a task"),
        ("POST",   "/task-comments/{id}", "L1+", "Add comment with optional @mentions"),
        ("DELETE", "/task-comments/{id}", "L1+", "Delete own comment"),
    ])
    ep_table("Analytics & AI", "/analytics | /chatbot | /predictions | /smart-assign | /sentiment", [
        ("POST", "/chatbot/ask",                 "L1+", "AI chatbot — natural language CRM queries"),
        ("GET",  "/smart-assign/recommendation", "L2+", "Best telecaller recommendation for next assignment"),
        ("POST", "/smart-assign/bulk",           "L2+", "Auto-assign a batch of leads to best telecaller"),
        ("POST", "/sentiment/analyze",           "L1+", "Rule-based sentiment analysis on any text"),
        ("GET",  "/sentiment/lead/{id}",         "L1+", "Aggregate sentiment from lead's call notes"),
        ("GET",  "/predictions/deal/{id}",       "L1+", "Deal win probability prediction (0-100%)"),
        ("GET",  "/predictions/pipeline",        "L2+", "Weighted revenue forecast across all active deals"),
        ("GET",  "/analytics/funnel",            "L2+", "Lead-to-converted conversion funnel with rates"),
        ("GET",  "/analytics/lost-reasons",      "L2+", "Lost leads analysis grouped by source"),
        ("GET",  "/analytics/heatmap",           "L1+", "Call activity heatmap — day of week x hour"),
        ("GET",  "/analytics/forecast",          "L2+", "6-month revenue forecast using linear regression"),
        ("GET",  "/analytics/scorecard",         "L1+", "Telecaller performance scorecard with grade A-D"),
    ])
    ep_table("Quotations, Proposals & E-Signature", "/quotations | /proposals | /esignatures", [
        ("GET",  "/quotations",                      "L1+",   "List quotations"),
        ("POST", "/quotations",                      "L1+",   "Create quotation with line items, tax, discount"),
        ("PUT",  "/quotations/{id}",                 "L1+",   "Update quotation"),
        ("GET",  "/quotations/{id}/pdf",             "L1+",   "Download quotation as branded PDF"),
        ("GET",  "/proposals",                       "L1+",   "List proposals"),
        ("POST", "/proposals",                       "L1+",   "Create proposal with scope, pricing, timeline"),
        ("GET",  "/proposals/{id}/pdf",              "L1+",   "Download proposal as PDF"),
        ("POST", "/esignatures",                     "L1+",   "Create e-signature request — returns share URL"),
        ("GET",  "/esignatures/public/{token}",      "Public","View signature request details"),
        ("POST", "/esignatures/public/{token}/sign", "Public","Submit drawn signature (canvas PNG + IP)"),
    ])
    ep_table("Reports & Exports", "/reports | /exports | /comparison", [
        ("GET", "/reports/leads",            "L2+", "Leads report by source, status, date range"),
        ("GET", "/reports/revenue",          "L2+", "Monthly revenue + breakdown by owner"),
        ("GET", "/reports/telecaller",       "L2+", "Calls made + leads converted per telecaller"),
        ("GET", "/exports/leads/pdf",        "L2+", "Download full leads list as PDF"),
        ("GET", "/exports/leads/excel",      "L2+", "Download full leads list as Excel (.xlsx)"),
        ("GET", "/exports/deals/pdf",        "L2+", "Download deals report as PDF"),
        ("GET", "/exports/deals/excel",      "L2+", "Download deals report as Excel"),
        ("GET", "/exports/deals/{id}/invoice","L2+","Download deal invoice as branded PDF"),
        ("GET", "/comparison",               "L2+", "Period comparison: weekly / monthly / quarterly"),
    ])
    ep_table("HR & People", "/leaves | /attendance | /performance-reviews | /goals", [
        ("GET",  "/leaves",                 "L1+", "List leave requests (own for L1, all for L2+)"),
        ("POST", "/leaves",                 "L1+", "Apply for leave"),
        ("POST", "/leaves/{id}/review",     "L2+", "Approve or reject leave request"),
        ("GET",  "/leaves/balance",         "L1+", "Own leave balance: casual / sick / earned"),
        ("POST", "/attendance/check-in",    "L1+", "Record daily check-in with timestamp"),
        ("POST", "/attendance/check-out",   "L1+", "Record daily check-out, calculates hours worked"),
        ("GET",  "/attendance/today",       "L1+", "Today's attendance status for current user"),
        ("GET",  "/team-availability",      "L2+", "Who is present / on-leave / WFH today"),
        ("POST", "/performance-reviews",    "L2+", "Submit star-rating performance review"),
        ("GET",  "/goals",                  "L1+", "List goals with live achieved % from DB"),
        ("POST", "/goals",                  "L2+", "Create performance goal for a user"),
        ("GET",  "/goals/my",               "L1+", "Current user's active goals with progress"),
    ])
    ep_table("Security & 2FA", "/2fa | /notification-settings", [
        ("GET",  "/2fa/status",                       "L1+", "Check whether 2FA is enabled for current user"),
        ("POST", "/2fa/setup/totp",                   "L1+", "Generate TOTP secret + otpauth:// QR URI"),
        ("POST", "/2fa/setup/totp/verify",            "L1+", "Verify TOTP code from authenticator app"),
        ("POST", "/2fa/disable",                      "L1+", "Disable 2FA for current user"),
        ("POST", "/2fa/send-otp",                     "L1+", "Send 6-digit email OTP (10-min expiry)"),
        ("POST", "/2fa/verify-otp",                   "L1+", "Verify email OTP"),
        ("GET",  "/notification-settings",            "L1+", "Get Telegram / Slack / email settings"),
        ("PUT",  "/notification-settings",            "L1+", "Update notification channel preferences"),
        ("POST", "/notification-settings/test-telegram","L1+","Send test message to Telegram chat"),
        ("POST", "/notification-settings/test-slack", "L1+", "Send test message to Slack channel"),
    ])
    ep_table("Public APIs — No Auth Required", "/book | /survey | /esignatures/public", [
        ("GET",  "/booking/public/{slug}",          "Public", "Get booking page info (title, host, slots)"),
        ("POST", "/booking/public/{slug}/book",     "Public", "Submit a guest meeting booking"),
        ("GET",  "/surveys/public/{token}",         "Public", "Get survey questions and metadata"),
        ("POST", "/surveys/public/{token}/respond", "Public", "Submit survey response with NPS score"),
        ("GET",  "/esignatures/public/{token}",     "Public", "View e-signature request"),
        ("POST", "/esignatures/public/{token}/sign","Public", "Submit drawn canvas signature"),
    ])
    add(PageBreak())

    # ── 7. FRONTEND PAGES ──────────────────────────────────────────────────────
    add(Paragraph("7. Frontend Pages & Routes", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "The frontend has <b>47 pages</b> across 40+ feature directories. "
        "All protected routes use the ProtectedRoute component with minLevel checks.", BODY))
    add(sp(0.2))

    c1, c2, c3, c4 = 4.0*cm, 4.0*cm, 1.5*cm, CW - 9.5*cm
    pages = [
        [ph("Route"),              ph("Component"),            ph("Access"), ph("Description")],
        [p("/login",TC_C),         p("LoginPage"),             p("Public"),  p("Login with demo credential hints")],
        [p("/dashboard",TC_C),     p("DashboardPage"),         p("L1+"),     p("Role-aware: renders 6 different dashboards")],
        [p("/leads",TC_C),         p("LeadsPage"),             p("L1+"),     p("Lead table with score badges, bulk actions, CSV/Excel import")],
        [p("/leads/:id",TC_C),     p("LeadDetailPage"),        p("L1+"),     p("Tabs: Call Logs, Tasks, Timeline, Notes, Documents, Email")],
        [p("/call-logs",TC_C),     p("CallLogsPage"),          p("L1+"),     p("Call history with live lead search dropdown in form")],
        [p("/campaigns",TC_C),     p("CampaignsPage"),         p("Mktg+"),   p("Campaign list with lead count and budget tracking")],
        [p("/deals",TC_C),         p("DealsPage"),             p("L2+"),     p("Deal table with invoice download, approval request, documents")],
        [p("/quotations",TC_C),    p("QuotationsPage"),        p("L2+"),     p("Quotation builder with line items, PDF, e-sign button")],
        [p("/proposals",TC_C),     p("ProposalsPage"),         p("L2+"),     p("Proposal builder with scope/pricing/timeline, PDF export")],
        [p("/recurring-deals",TC_C),p("RecurringDealsPage"),   p("L2+"),     p("Subscriptions with MRR and ARR stats")],
        [p("/payment-logs",TC_C),  p("PaymentLogsPage"),       p("L2+"),     p("Payment history by gateway with totals by method")],
        [p("/tasks",TC_C),         p("TasksPage"),             p("L1+"),     p("Task list with comments modal per row (click icon)")],
        [p("/calendar",TC_C),      p("CalendarPage"),          p("L1+"),     p("Monthly calendar showing follow-ups + task due dates")],
        [p("/messages",TC_C),      p("MessagesPage"),          p("L1+"),     p("Channel messaging with tag and priority selectors")],
        [p("/announcements",TC_C), p("AnnouncementsPage"),     p("L1+"),     p("Company announcements with per-user read receipts")],
        [p("/escalations",TC_C),   p("EscalationsPage"),       p("L2+"),     p("Escalation list — acknowledge and resolve actions")],
        [p("/video-calls",TC_C),   p("VideoCallsPage"),        p("L1+"),     p("Meeting scheduler: Google Meet, Zoom, Teams")],
        [p("/whatsapp",TC_C),      p("WhatsAppPage"),          p("L1+"),     p("WhatsApp composer with pre-built message templates")],
        [p("/sms",TC_C),           p("SMSPage"),               p("L1+"),     p("SMS composer via Twilio with quick templates")],
        [p("/email-tracking",TC_C),p("EmailTrackingPage"),     p("L1+"),     p("Sent email stats: open rate, first opened, total opens")],
        [p("/analytics",TC_C),     p("AnalyticsPage"),         p("L2+"),     p("Funnel, heatmap, forecast chart, scorecard, lost reasons")],
        [p("/leaderboard",TC_C),   p("LeaderboardPage"),       p("L1+"),     p("Top performers by calls / conversions / revenue")],
        [p("/goals",TC_C),         p("GoalsPage"),             p("L1+"),     p("Performance goals with live progress bars")],
        [p("/comparison",TC_C),    p("ComparisonPage"),        p("L2+"),     p("Period-over-period comparison with % change badges")],
        [p("/reports",TC_C),       p("ReportsPage"),           p("L2+"),     p("Reports with date range filter and PDF/Excel exports")],
        [p("/dashboard-builder",TC_C),p("DashboardBuilderPage"),p("L1+"),   p("Custom widget dashboard: add, position, remove widgets")],
        [p("/products",TC_C),      p("ProductCatalogPage"),    p("L1+"),     p("Product/service catalog with categories and pricing")],
        [p("/workflows",TC_C),     p("WorkflowsPage"),         p("L2+"),     p("Automation rule builder: trigger + conditions + actions")],
        [p("/deal-approvals",TC_C),p("DealApprovalsPage"),     p("L2+"),     p("Approve or reject pending deal approval requests")],
        [p("/leaves",TC_C),        p("LeavesPage"),            p("L1+"),     p("Apply for leave; managers approve/reject; balance shown")],
        [p("/attendance",TC_C),    p("AttendancePage"),        p("L1+"),     p("Daily check-in / check-out with hours worked tracking")],
        [p("/performance",TC_C),   p("PerformanceReviewsPage"),p("L2+"),     p("Star-rating performance reviews with strengths/goals")],
        [p("/team-availability",TC_C),p("TeamAvailabilityPage"),p("L2+"),   p("Who is present / on-leave / WFH today (live refresh)")],
        [p("/booking",TC_C),       p("BookingManagePage"),     p("L1+"),     p("Create public meeting booking pages with a slug URL")],
        [p("/surveys",TC_C),       p("SurveysPage"),           p("L1+"),     p("Build NPS + custom question surveys with public token")],
        [p("/webhooks",TC_C),      p("WebhooksPage"),          p("L3+"),     p("Configure outgoing webhooks with HMAC signing")],
        [p("/email-templates",TC_C),p("EmailTemplatesPage"),   p("L2+"),     p("Email template CRUD: name, subject, body, category")],
        [p("/users",TC_C),         p("UsersPage"),             p("L3+"),     p("User management: create, assign role, view list")],
        [p("/audit",TC_C),         p("AuditPage"),             p("L3+"),     p("Filterable audit log by entity type and date range")],
        [p("/settings",TC_C),      p("SettingsPage"),          p("L3+"),     p("12 company-wide configurable system settings")],
        [p("/qr",TC_C),            p("QRPage"),                p("L1+"),     p("vCard contact QR + URL-to-QR generator with download")],
        [p("/2fa",TC_C),           p("TwoFactorPage"),         p("L1+"),     p("TOTP authenticator setup + email OTP 2FA")],
        [p("/notification-settings",TC_C),p("NotifSettingsPage"),p("L1+"),  p("Telegram / Slack / email toggle + test buttons")],
        [p("/profile",TC_C),       p("ProfilePage"),           p("L1+"),     p("Avatar upload, password change")],
        [p("/book/:slug",TC_C),    p("PublicBookingPage"),     p("PUBLIC"),  p("Guest: pick time slot, fill details, confirm booking")],
        [p("/survey/:token",TC_C), p("PublicSurveyPage"),      p("PUBLIC"),  p("Guest: answer questions, submit NPS score")],
        [p("/sign/:token",TC_C),   p("SignaturePage"),         p("PUBLIC"),  p("Guest: draw signature on canvas, IP recorded")],
    ]
    tbl = make_table(pages, [c1, c2, c3, c4])
    for i, row in enumerate(pages[1:], 1):
        if isinstance(row[2], Paragraph) and "PUBLIC" in row[2].text:
            tbl.setStyle(TableStyle([("BACKGROUND", (0,i),(-1,i), colors.HexColor("#F0FDF4"))]))
    add(tbl)
    add(PageBreak())

    # ── 8. FEATURE MODULES ─────────────────────────────────────────────────────
    add(Paragraph("8. Feature Modules", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))

    c1f, c2f = 4.2*cm, CW - 4.2*cm
    feature_groups = [
        ("Lead Management", C_PRIMARY, [
            ("Lead Scoring",        "AI scores 0-100 based on source, status, call activity, follow-up recency. Displays Hot (70+) / Warm (40-69) / Cold badge on every row."),
            ("Bulk Actions",        "Select multiple leads via checkboxes. Apply: set status, set priority, or delete (L3+ only). Works on current page selection."),
            ("CSV/Excel Import",    "Upload .csv or .xlsx. Duplicate detection by email/phone skips existing leads. Returns import/duplicate/invalid counts."),
            ("Full-Text Search",    "Real-time search across contact_name, email, phone, company_name with 300ms debounce."),
            ("Activity Timeline",   "Chronological feed of all changes, calls logged, and notes for a lead."),
            ("Follow-up Scheduler", "Set next_follow_up date. Celery reminder emails telecaller at 9 AM IST on due day."),
        ]),
        ("Communication", C_PRIMARY_D, [
            ("Channel Messaging",    "Team channels with tag selector (general / issue / idea / announcement) and priority (normal / high / critical)."),
            ("@Mentions in Tasks",   "Comment syntax '@name' triggers in-app notification to the tagged user instantly."),
            ("Announcement System",  "Post to all staff or filter by role/level. Each user sees a 'Mark read' button. Admins see per-announcement reader list."),
            ("Email Composer",       "Send email to lead from the Lead Detail page. Automatically attaches a 1x1 pixel tracking image."),
            ("Email Open Tracking",  "Track when recipient opens emails. Records open_count, first_opened_at, last_opened_at in tracked_emails table."),
            ("WhatsApp Business",    "Send via Twilio API. Pre-built templates: follow-up, quotation sent, payment reminder, meeting reminder, welcome."),
            ("SMS Gateway",          "Twilio SMS with 160-char enforced limit. Quick-fill templates. All sends logged in sms_logs."),
        ]),
        ("Sales Pipeline", C_PRIMARY, [
            ("7-Stage Deal Pipeline","enquiry > quotation > negotiation > order_confirmed > invoiced > payment_received > closed_lost"),
            ("Invoice PDF",          "One-click branded invoice PDF from any deal row. Shows deal value, amount received, and outstanding balance."),
            ("Deal Approval",        "Deals above threshold trigger a manager approval request. Both parties notified. Audit trail recorded."),
            ("Recurring Deals",      "Set billing frequency (monthly / quarterly / semi-annual / annual). Celery auto-creates new deals on billing date. MRR and ARR displayed."),
            ("Payment Log",          "Record payments by gateway: Razorpay, Stripe, UPI, bank transfer, cheque, cash. Auto-updates deal.amount_received."),
            ("E-Signature",          "Generate a shareable /sign/:token URL. Guest draws signature on HTML canvas. IP + timestamp stored. Status: pending > signed."),
            ("Product Catalog",      "Manage products/services with category, unit, price, tax%, discount%. Use to populate quotation line items."),
        ]),
        ("Analytics & Reporting", C_PRIMARY_D, [
            ("Conversion Funnel",    "Visual horizontal bars showing new > contacted > interested > converted with conversion rates at each step."),
            ("Call Heatmap",         "7-day x 24-hour grid. Cell colour intensity = call volume. Instantly identifies peak calling hours."),
            ("Revenue Forecast",     "Linear regression on 6 months of historical revenue. Extrapolated 3-12 months ahead. Actual vs forecast line chart."),
            ("Performance Scorecard","Per-telecaller: calls made, answer rate %, leads converted, conversion rate %, overall score 0-100, grade A/B/C/D."),
            ("Period Comparison",    "Side-by-side current vs previous period with % change arrows for leads, revenue, calls, conversions."),
            ("Custom Dashboard",     "Drag-add widgets (stat card, bar chart, pie chart, etc.) backed by live DB queries. Per-user configuration."),
            ("PDF & Excel Exports",  "All major reports downloadable as PDF (ReportLab branded) or Excel (openpyxl formatted). Date range filter supported."),
        ]),
    ]

    for grp, hdr, items in feature_groups:
        add(Paragraph(grp, H3))
        rows = [[ph("Feature"), ph("Description")]]
        for f, d in items:
            rows.append([p(f"<b>{f}</b>"), p(d)])
        add(make_table(rows, [c1f, c2f], hdr))
        add(sp(0.25))
    add(PageBreak())

    # ── 9. AI & AUTOMATION ─────────────────────────────────────────────────────
    add(Paragraph("9. AI & Automation Features", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph("AI Chatbot (Floating Widget)", H3))
    add(Paragraph(
        "The chatbot bubble in the bottom-right corner accepts natural language questions and "
        "queries the live MySQL database for answers. Rule-based intent matching — "
        "no external AI API or API key required.", BODY))
    add(sp(0.1))

    c1c, c2c = 5.5*cm, CW - 5.5*cm
    chat_rows = [
        [ph("Example Question"), ph("What the Backend Queries")],
        [p("How many leads do we have?"),  p("SELECT COUNT(*) FROM leads WHERE is_deleted=0, grouped by status")],
        [p("What is our total revenue?"),  p("SELECT SUM(amount_received) FROM deals WHERE is_deleted=0")],
        [p("Who is the top performer?"),   p("JOIN CallLog+User, GROUP BY user, ORDER BY COUNT(calls) DESC LIMIT 3")],
        [p("What is our conversion rate?"),p("converted leads / total leads * 100")],
        [p("How many overdue tasks?"),     p("tasks WHERE due_date < NOW() AND status IN (pending, in_progress)")],
        [p("How many active campaigns?"),  p("campaigns WHERE status='active' AND is_deleted=0")],
        [p("How many calls today?"),       p("call_logs WHERE called_at >= today_start")],
        [p("Any overdue deals?"),          p("deals WHERE payment_due_date < today AND payment_status IN (pending, partial)")],
    ]
    add(make_table(chat_rows, [c1c, c2c], C_PRIMARY_D))
    add(sp(0.3))

    add(Paragraph("Celery Scheduled Tasks", H3))
    c1t, c2t, c3t = 4.5*cm, 2.5*cm, CW - 7.0*cm
    celery_rows = [
        [ph("Task Name"), ph("Schedule"), ph("What It Does")],
        [p("check_escalations",        TC_C), p("Every 15 min"),   p("Creates escalations for leads with missed follow-ups and overdue payment deals")],
        [p("mark_overdue_tasks",       TC_C), p("Daily midnight"),  p("Updates tasks past due_date to status='overdue'")],
        [p("send_followup_reminders",  TC_C), p("Daily 9AM IST"),   p("Emails each telecaller their today's follow-up list")],
        [p("send_daily_summary",       TC_C), p("Daily 6PM IST"),   p("Email KPI digest to Founder + Admin users")],
        [p("create_auto_followup_tasks",TC_C),p("Daily 8AM"),       p("Auto-creates follow-up tasks for leads due today with no existing task")],
        [p("check_sla_breaches",       TC_C), p("Hourly"),          p("Notifies managers when new leads haven't been contacted within SLA hours")],
        [p("process_recurring_deals",  TC_C), p("Daily 1AM"),       p("Creates new deal records when recurring deal billing date arrives; updates next_billing")],
        [p("send_weekly_report",       TC_C), p("Monday 8AM IST"),  p("Weekly HTML email summary with leads, calls, revenue KPIs to Founder + Admin")],
    ]
    add(make_table(celery_rows, [c1t, c2t, c3t]))
    add(PageBreak())

    # ── 10. SECURITY ───────────────────────────────────────────────────────────
    add(Paragraph("10. Security & Authentication", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph("JWT Authentication Flow", H3))
    for i, step in enumerate([
        "Client sends POST /auth/login with email + password",
        "Server verifies password hash (bcrypt). Returns access_token (30 min) + refresh_token (7 days)",
        "Client stores tokens in localStorage. Axios request interceptor injects Authorization: Bearer header automatically",
        "On 401 response: Axios interceptor calls POST /auth/refresh with the refresh_token",
        "On refresh success: retries the original request with the new access_token",
        "On refresh failure: clears localStorage, redirects user to /login",
        "JWT payload: { sub: user_id, level: hierarchy_level, type: 'access'|'refresh', exp }",
    ], 1):
        add(Paragraph(f"{i}. {step}", BULL))
    add(sp(0.2))

    add(Paragraph("Two-Factor Authentication (2FA)", H3))
    add(Paragraph(
        "Users can enable 2FA via the /2fa page. Two methods supported: "
        "<b>TOTP</b> (Google Authenticator / Authy / any RFC 6238 app) and "
        "<b>Email OTP</b> (6-digit code, 10-minute expiry, stored hashed).", BODY))
    add(sp(0.2))

    add(Paragraph("Security Patterns", H3))
    sec_rows = [
        [ph("Pattern"),         ph("Implementation")],
        [p("Password Hashing"), p("bcrypt via passlib — passwords never stored in plaintext")],
        [p("JWT Tokens"),       p("HS256 signed — 30-min access + 7-day refresh pair")],
        [p("Role Enforcement"), p("require_level(n) FastAPI dependency injected into every protected route handler")],
        [p("Input Validation"), p("Pydantic v2 schemas on all request bodies — rejects malformed input before DB touch")],
        [p("SQL Injection"),    p("SQLAlchemy ORM exclusively — zero raw SQL queries in the codebase")],
        [p("Soft Deletes"),     p("is_deleted=1 flag — data never physically removed; full audit trail preserved")],
        [p("CORS"),             p("CORS_ORIGINS env var — restricts allowed browser origins in production")],
        [p("Audit Log"),        p("Every create/update/delete writes to activity_logs with user_id, action, IP address")],
        [p("E-Signature"),      p("One-time token, IP recording on submission, canvas PNG stored as Base64")],
        [p("File Uploads"),     p("Extension whitelist (.pdf, .doc, .xlsx, .png, .jpg), 25 MB size limit, UUID-renamed files")],
        [p("Rate Limiting"),    p("Configurable via nginx upstream rate_limit (recommended for production deployment)")],
    ]
    add(make_table(sec_rows, [3.8*cm, CW - 3.8*cm], C_PRIMARY_D))
    add(PageBreak())

    # ── 11. INTEGRATIONS ───────────────────────────────────────────────────────
    add(Paragraph("11. Integrations & External Services", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))

    # Fixed: 4 columns with controlled widths so nothing overflows
    c1i, c2i, c3i, c4i = 2.8*cm, 2.2*cm, 5.0*cm, CW - 10.0*cm
    int_rows = [
        [ph("Service"),      ph("Type"),       ph("Configuration"),                                   ph("Use Case")],
        [p("Twilio"),        p("SMS + WA"),    p("TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER"), p("Send SMS to leads; WhatsApp Business via sandbox or official API")],
        [p("Telegram"),      p("Notify"),      p("TELEGRAM_BOT_TOKEN in backend/.env; chat ID per user in notification settings"), p("Push CRM alerts to personal Telegram chat")],
        [p("Slack"),         p("Notify"),      p("Incoming Webhook URL — set per user in /notification-settings"), p("Post CRM alerts to any Slack channel")],
        [p("Google Calendar"),p("Calendar"),   p("No API key — generates .ics export file + Google Calendar deeplink URL"), p("Export follow-ups and meetings as calendar events")],
        [p("Webhooks"),      p("Events"),      p("URL + secret + event list — configured in /webhooks page"), p("Push signed CRM events to Zapier, n8n, or any HTTP endpoint")],
        [p("SMTP Email"),    p("Email"),       p("SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD in .env"), p("Send tracked emails, OTP codes, weekly reports, reminders")],
        [p("ReportLab"),     p("PDF"),         p("Python package — no API key needed"),               p("Branded invoice, quotation, proposal, and report PDFs")],
        [p("openpyxl"),      p("Excel"),       p("Python package — no API key needed"),               p("Export lead, deal, call log data as formatted .xlsx files")],
    ]
    add(make_table(int_rows, [c1i, c2i, c3i, c4i]))
    add(PageBreak())

    # ── 12. ENVIRONMENT CONFIG ─────────────────────────────────────────────────
    add(Paragraph("12. Environment Configuration", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph("File: <b>backend/.env</b>", H3))

    c1e, c2e, c3e, c4e = 4.8*cm, 3.2*cm, 1.8*cm, CW - 9.8*cm
    env_rows = [
        [ph("Variable"),                ph("Default / Example"),          ph("Required"), ph("Purpose")],
        [p("DATABASE_URL",TC_C),        p("mysql+aiomysql://user:pass@localhost/tharamac_crm"), p("Yes"),    p("Async MySQL connection for FastAPI routes")],
        [p("DATABASE_URL_SYNC",TC_C),   p("mysql+pymysql://user:pass@localhost/tharamac_crm"), p("Yes"),    p("Synchronous connection for Celery tasks")],
        [p("JWT_SECRET_KEY",TC_C),      p("change-this-in-production"),   p("Yes"),       p("HMAC secret for JWT token signing (use 256-bit random)")],
        [p("JWT_ACCESS_EXPIRY_MINUTES",TC_C), p("30"),                   p("No"),        p("Access token lifetime in minutes")],
        [p("JWT_REFRESH_EXPIRY_DAYS",TC_C),  p("7"),                    p("No"),        p("Refresh token lifetime in days")],
        [p("REDIS_URL",TC_C),           p("redis://localhost:6379/0"),    p("Celery"),    p("Redis connection for result backend")],
        [p("CELERY_BROKER_URL",TC_C),   p("redis://localhost:6379/1"),    p("Celery"),    p("Celery task broker URL")],
        [p("SMTP_HOST",TC_C),           p("smtp.gmail.com"),              p("Email"),     p("SMTP server hostname")],
        [p("SMTP_USERNAME",TC_C),       p("noreply@tharamac.com"),        p("Email"),     p("Sender email address")],
        [p("SMTP_PASSWORD",TC_C),       p("app-specific-password"),       p("Email"),     p("SMTP password or app-specific password")],
        [p("TWILIO_ACCOUNT_SID",TC_C),  p("ACxxxxxxxxxxxxx"),             p("SMS/WA"),    p("Twilio account SID")],
        [p("TWILIO_AUTH_TOKEN",TC_C),   p("xxxxxxxxxxxxxxx"),             p("SMS/WA"),    p("Twilio auth token")],
        [p("TWILIO_FROM_NUMBER",TC_C),  p("+14155238886"),                p("SMS"),       p("Twilio sender phone number")],
        [p("TELEGRAM_BOT_TOKEN",TC_C),  p("123456:ABCDxxxxxxxx"),         p("Telegram"),  p("Bot token from @BotFather on Telegram")],
        [p("CORS_ORIGINS",TC_C),        p("http://localhost:5173"),        p("Yes"),       p("Comma-separated allowed origins")],
        [p("ESCALATION_SLA_HOURS",TC_C),p("4"),                           p("No"),        p("Hours until SLA breach alert fires for uncontacted leads")],
        [p("COMPANY_NAME",TC_C),        p("Tharamac"),                    p("No"),        p("Shown in emails and PDFs")],
        [p("DEFAULT_CURRENCY",TC_C),    p("INR"),                         p("No"),        p("Default currency for deals and quotations")],
        [p("TIMEZONE",TC_C),            p("Asia/Kolkata"),                 p("No"),        p("Server timezone for Celery scheduled task timing")],
    ]
    add(make_table(env_rows, [c1e, c2e, c3e, c4e]))
    add(sp(0.3))
    add(Paragraph("File: <b>frontend/.env</b>", H3))
    add(Paragraph("VITE_API_URL=http://localhost:8000", CODE))
    add(PageBreak())

    # ── 13. SETUP & INSTALLATION ───────────────────────────────────────────────
    add(Paragraph("13. Setup & Installation", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph("Prerequisites", H3))
    for req in ["Python 3.11+ (tested on 3.14)", "Node.js 18+ and npm 9+",
                "MySQL 8.0+ OR MariaDB 10.4+", "Redis 7+ (for Celery background tasks)", "Git"]:
        add(Paragraph(f"&bull; {req}", BULL))
    add(sp(0.3))

    def step(n, label, cmd):
        add(Paragraph(f"<b>Step {n}: {label}</b>", BODY))
        add(Paragraph(cmd, CODE))
        add(sp(0.1))

    add(Paragraph("Option A — Local Development (No Docker)", H3))
    step(1, "Clone repository",           "git clone https://github.com/tharamac2/tcrm.git && cd tcrm")
    step(2, "Create MySQL database",      "mysql -u root -e \"CREATE DATABASE tharamac_crm; CREATE USER 'tharamac_user'@'localhost' IDENTIFIED BY 'tharamac_password'; GRANT ALL PRIVILEGES ON tharamac_crm.* TO 'tharamac_user'@'localhost'; FLUSH PRIVILEGES;\"")
    step(3, "Install backend dependencies","cd backend && pip install -r requirements.txt")
    step(4, "Configure backend",          "cp .env.example backend/.env  # then edit DATABASE_URL and JWT_SECRET_KEY")
    step(5, "Start backend",              "cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload")
    step(6, "Seed database",              "cd backend && python seed.py   # run in a second terminal")
    step(7, "Install frontend dependencies","cd frontend && npm install")
    step(8, "Start frontend",             "cd frontend && VITE_API_URL=http://localhost:8000 npm run dev")
    step(9, "Open browser",               "Navigate to http://localhost:5173")
    add(sp(0.3))

    add(Paragraph("Option B — Docker Compose (Full Stack)", H3))
    step(1, "Copy environment file",   "cp .env.example .env")
    step(2, "Edit secrets",            "# Update JWT_SECRET_KEY, SMTP_PASSWORD, database passwords in .env")
    step(3, "Build and start",         "docker-compose up --build -d")
    step(4, "Wait for API startup",    "docker-compose logs -f api   # wait for 'Application startup complete'")
    step(5, "Seed the database",       "docker-compose exec api python seed.py")
    step(6, "Open browser",            "http://localhost:5173")
    add(PageBreak())

    # ── 14. DEMO CREDENTIALS ───────────────────────────────────────────────────
    add(Paragraph("14. Demo Credentials & Seed Data", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph(
        "These credentials are created by <b>seed.py</b>. All passwords follow the pattern "
        "<b>RoleName@1234</b>. Change all passwords before any production use.", BODY))
    add(sp(0.2))

    c1cr, c2cr, c3cr, c4cr, c5cr = 4.5*cm, 3.0*cm, 2.2*cm, 1.5*cm, CW - 11.2*cm
    cred_rows = [
        [ph("Email"),                      ph("Password"),      ph("Role"),       ph("Level"), ph("What They See")],
        [p("founder@tharamac.com"),         p("Founder@1234"),   p("Founder"),     p("L4"),     p("Everything: all data, all reports, system config, user management")],
        [p("admin@tharamac.com"),           p("Admin@1234"),     p("Admin"),       p("L3"),     p("All leads, deals, tasks, escalations, users, all reports")],
        [p("hr@tharamac.com"),              p("Hr@1234"),        p("HR"),          p("L2"),     p("Employee directory, leaves, performance reviews, announcements")],
        [p("accounts@tharamac.com"),        p("Accounts@1234"),  p("Accounts"),    p("L2"),     p("All deals, invoices, payments, recurring deals, financial reports")],
        [p("telecaller@tharamac.com"),      p("Tele@1234"),      p("Telecaller"),  p("L1"),     p("Own leads only, call logs, personal dashboard, goals")],
        [p("marketing@tharamac.com"),       p("Market@1234"),    p("Marketing"),   p("L1"),     p("Campaigns, linked leads, read-only lead list, analytics")],
    ]
    add(make_table(cred_rows, [c1cr, c2cr, c3cr, c4cr, c5cr]))
    add(sp(0.3))

    add(Paragraph("Sample Seed Data Created", H3))
    seed_rows = [
        [ph("Entity"),   ph("Count"), ph("Details")],
        [p("Roles"),     p("6"),      p("Telecaller, Marketing, HR, Accounts, Admin, Founder — all with hierarchy_level set")],
        [p("Users"),     p("6"),      p("One user per role — see credentials table above")],
        [p("Campaigns"), p("2"),      p("Google Ads (active, budget INR 50,000) and Facebook Lead Gen (active, budget INR 30,000)")],
        [p("Leads"),     p("5"),      p("Mixed statuses: interested, contacted, new, converted, not_interested — all assigned to telecaller")],
        [p("Deals"),     p("3"),      p("Stages: quotation (INR 2.5L), negotiation (INR 1.8L, partial paid), payment_received (INR 3.2L, fully paid)")],
        [p("Tasks"),     p("3"),      p("Follow-up (telecaller), send quote (accounts), internal sync (admin)")],
        [p("Channels"),  p("2"),      p("general (all staff can post) and announcements (HR+ can post only)")],
    ]
    add(make_table(seed_rows, [2.0*cm, 1.5*cm, CW - 3.5*cm], C_PRIMARY_D))
    add(PageBreak())

    # ── 15. DEPLOYMENT CHECKLIST ───────────────────────────────────────────────
    add(Paragraph("15. Deployment Checklist", H1))
    add(HR(C_PRIMARY, 1.5))
    add(sp(0.1))
    add(Paragraph("Production Security Checklist", H3))
    checklist = [
        ("Change JWT_SECRET_KEY",      "Replace with a cryptographically random 256-bit value (python -c \"import secrets; print(secrets.token_hex(32))\")"),
        ("Set DEBUG=false",            "In backend/.env — disables FastAPI auto-reload and verbose error responses"),
        ("Strong DB password",         "Never use 'tharamac_password' in production — change to a strong random password"),
        ("Configure CORS_ORIGINS",     "Set to your actual frontend domain (e.g. https://crm.tharamac.com)"),
        ("Enable HTTPS",               "Via nginx reverse proxy or cloud load balancer with SSL certificate"),
        ("Redis authentication",       "Set Redis password with requirepass in redis.conf"),
        ("SMTP credentials",           "Configure real SMTP credentials for email sending (OTP, reports, reminders)"),
        ("Set SLA hours",              "ESCALATION_SLA_HOURS = your business SLA requirement (default 4 hours)"),
        ("Change demo passwords",      "Change all 6 demo user passwords immediately after first login"),
        ("Enable 2FA",                 "Require 2FA for all Admin and Founder accounts via /2fa page"),
        ("Health monitoring",          "Monitor GET /health endpoint — returns 200 with version string"),
        ("Configure webhooks",         "Set up critical-alert webhooks to Slack/Teams/PagerDuty in /webhooks"),
        ("Backup strategy",            "Schedule daily MySQL dumps and weekly offsite backup of /uploads directory"),
    ]

    check_rows = [[ph("Item"), ph("Action Required")]]
    for item, action in checklist:
        check_rows.append([p(f"[ ]  {item}"), p(action)])
    add(make_table(check_rows, [4.5*cm, CW - 4.5*cm], C_PRIMARY_D))
    add(sp(0.4))

    add(Paragraph("GitHub Repository", H3))
    add(Paragraph("https://github.com/tharamac2/tcrm", CODE))
    add(Paragraph(
        "Repository contains the complete source code, Docker Compose configuration, "
        "environment example file, seed script, and this documentation generator.", BODY))
    add(sp(0.5))
    add(HR(C_PRIMARY, 1))
    add(sp(0.2))
    footer_s = S("fs", fontSize=8, textColor=C_GRAY, alignment=TA_CENTER)
    add(Paragraph(
        f"Tharamac CRM v4.0.0  &bull;  Generated {datetime.now().strftime('%d %B %Y')}  &bull;  Confidential Internal Documentation",
        footer_s))

    # Build
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    size = os.path.getsize(OUTPUT) / 1024
    print(f"PDF generated: {OUTPUT}  ({size:.0f} KB)")


if __name__ == "__main__":
    build()
