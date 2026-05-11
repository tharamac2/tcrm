"""
Generates complete Tharamac CRM project documentation as a PDF.
Run: python generate_docs.py
Output: TCRM_Documentation.pdf
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, ListFlowable, ListItem, KeepTogether,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate
from reportlab.lib.units import inch
import os
from datetime import datetime

OUTPUT = "C:/Users/ADMIN/Desktop/TCRM/TCRM_Documentation.pdf"

# ── Color palette ──────────────────────────────────────────────────────────────
PRIMARY   = colors.HexColor("#2563EB")
PRIMARY_D = colors.HexColor("#1E40AF")
PRIMARY_L = colors.HexColor("#DBEAFE")
ACCENT    = colors.HexColor("#10B981")
WARN      = colors.HexColor("#F59E0B")
DANGER    = colors.HexColor("#EF4444")
GRAY      = colors.HexColor("#6B7280")
GRAY_L    = colors.HexColor("#F3F4F6")
GRAY_M    = colors.HexColor("#E5E7EB")
DARK      = colors.HexColor("#111827")
WHITE     = colors.white

# ── Styles ─────────────────────────────────────────────────────────────────────
styles = getSampleStyleSheet()

def S(name, **kw):
    return ParagraphStyle(name, parent=styles["Normal"], **kw)

H1 = S("H1", fontSize=26, textColor=PRIMARY, fontName="Helvetica-Bold", spaceAfter=6, spaceBefore=12)
H2 = S("H2", fontSize=17, textColor=PRIMARY_D, fontName="Helvetica-Bold", spaceAfter=6, spaceBefore=14, borderPad=4)
H3 = S("H3", fontSize=13, textColor=DARK, fontName="Helvetica-Bold", spaceAfter=4, spaceBefore=10)
H4 = S("H4", fontSize=11, textColor=GRAY, fontName="Helvetica-Bold", spaceAfter=3, spaceBefore=6)
BODY = S("BODY", fontSize=9.5, textColor=DARK, leading=15, spaceAfter=4)
BODY_SM = S("BODY_SM", fontSize=8.5, textColor=GRAY, leading=13)
CODE = S("CODE", fontSize=8, fontName="Courier", textColor=PRIMARY_D, backColor=GRAY_L, leading=12, leftIndent=6, rightIndent=6, borderPad=3, spaceAfter=3)
BULLET = S("BULLET", fontSize=9.5, textColor=DARK, leading=14, leftIndent=12, spaceAfter=2, bulletIndent=4)
CAPTION = S("CAPTION", fontSize=8, textColor=GRAY, alignment=TA_CENTER, spaceAfter=6)

def HR(color=GRAY_M, thickness=0.5):
    return HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=6, spaceBefore=6)

def tbl_style(header_bg=PRIMARY, row_alt=PRIMARY_L, font_size=8.5):
    return TableStyle([
        ("BACKGROUND",    (0,0), (-1,0),  header_bg),
        ("TEXTCOLOR",     (0,0), (-1,0),  WHITE),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), font_size),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [WHITE, row_alt]),
        ("GRID",          (0,0), (-1,-1), 0.4, GRAY_M),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("RIGHTPADDING",  (0,0), (-1,-1), 6),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("WORDWRAP",      (0,0), (-1,-1), "LTR"),
    ])

def badge(text, bg=PRIMARY, fg=WHITE):
    s = ParagraphStyle("badge", fontSize=7.5, fontName="Helvetica-Bold",
                       textColor=fg, backColor=bg, borderPad=2, leading=10)
    return Paragraph(text, s)

# ── Page template with header/footer ─────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    W, H = A4
    # Header bar
    canvas.setFillColor(PRIMARY)
    canvas.rect(0, H-1.1*cm, W, 1.1*cm, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(1.5*cm, H-0.75*cm, "THARAMAC CRM")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(W-1.5*cm, H-0.75*cm, "Confidential — Internal Documentation")
    # Footer
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(1.5*cm, 0.6*cm, f"Generated: {datetime.now().strftime('%d %B %Y')}")
    canvas.drawCentredString(W/2, 0.6*cm, "Tharamac CRM — Complete Project Documentation")
    canvas.drawRightString(W-1.5*cm, 0.6*cm, f"Page {doc.page}")
    canvas.setStrokeColor(GRAY_M)
    canvas.line(1.5*cm, 1.0*cm, W-1.5*cm, 1.0*cm)
    canvas.restoreState()


def build():
    doc = SimpleDocTemplate(
        OUTPUT, pagesize=A4,
        rightMargin=1.8*cm, leftMargin=1.8*cm,
        topMargin=2.2*cm, bottomMargin=1.8*cm,
        onFirstPage=on_page, onLaterPages=on_page,
    )

    story = []
    add = story.append
    def sp(n=0.3): add(Spacer(1, n*cm))

    # ══════════════════════════════════════════════════════════════════
    # COVER PAGE
    # ══════════════════════════════════════════════════════════════════
    sp(3)
    cover_title = ParagraphStyle("ct", fontSize=38, fontName="Helvetica-Bold",
                                  textColor=PRIMARY, alignment=TA_CENTER, leading=44)
    cover_sub   = ParagraphStyle("cs", fontSize=16, fontName="Helvetica",
                                  textColor=GRAY, alignment=TA_CENTER, spaceBefore=6)
    cover_ver   = ParagraphStyle("cv", fontSize=11, fontName="Helvetica-Bold",
                                  textColor=WHITE, backColor=ACCENT,
                                  alignment=TA_CENTER, borderPad=6, spaceBefore=8)
    cover_date  = ParagraphStyle("cd", fontSize=9, textColor=GRAY, alignment=TA_CENTER, spaceBefore=4)

    add(Paragraph("THARAMAC CRM", cover_title))
    sp(0.3)
    add(Paragraph("Complete Project Documentation", cover_sub))
    sp(0.8)
    add(HRFlowable(width="60%", thickness=2, color=PRIMARY, hAlign="CENTER"))
    sp(0.6)
    add(Paragraph("Version 4.0.0  •  Production-Ready Enterprise CRM", cover_ver))
    sp(0.3)
    add(Paragraph(f"Document Date: {datetime.now().strftime('%d %B %Y')}", cover_date))
    sp(2)

    # Stats boxes
    stats = [
        ["258+", "API Endpoints"],
        ["40+",  "Database Tables"],
        ["90+",  "React Components"],
        ["6",    "User Roles"],
    ]
    stat_data = [[
        Paragraph(f'<font size="22" color="{PRIMARY.hexval()}"><b>{s[0]}</b></font>', S("st", alignment=TA_CENTER)),
        Paragraph(f'<font size="9" color="{GRAY.hexval()}">{s[1]}</font>', S("sl", alignment=TA_CENTER)),
    ] for s in stats]
    flat = []
    for row in stat_data:
        flat.append(row[0])
        flat.append(row[1])
    stat_tbl = Table(
        [[flat[0], flat[2], flat[4], flat[6]],
         [flat[1], flat[3], flat[5], flat[7]]],
        colWidths=[4*cm]*4, rowHeights=[1.1*cm, 0.7*cm]
    )
    stat_tbl.setStyle(TableStyle([
        ("ALIGN",  (0,0), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("BOX",    (0,0), (0,-1),  0.5, GRAY_M),
        ("BOX",    (1,0), (1,-1),  0.5, GRAY_M),
        ("BOX",    (2,0), (2,-1),  0.5, GRAY_M),
        ("BOX",    (3,0), (3,-1),  0.5, GRAY_M),
        ("BACKGROUND", (0,0), (-1,-1), GRAY_L),
    ]))
    add(stat_tbl)
    sp(2)

    # Tech badges row
    techs = ["FastAPI", "React 18", "TypeScript", "MySQL 8", "SQLAlchemy 2", "Redux Toolkit", "Tailwind CSS", "Celery"]
    badge_data = [Paragraph(f'<font size="8" color="white"><b> {t} </b></font>',
                  S(f"tb{i}", backColor=PRIMARY if i%2==0 else PRIMARY_D, alignment=TA_CENTER, borderPad=3)) for i,t in enumerate(techs)]
    badge_tbl = Table([badge_data], colWidths=[2.1*cm]*8, rowHeights=[0.55*cm])
    badge_tbl.setStyle(TableStyle([("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    add(badge_tbl)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # TABLE OF CONTENTS
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("Table of Contents", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.3)

    toc_entries = [
        ("1.", "Project Overview", "3"),
        ("2.", "Technology Stack", "4"),
        ("3.", "System Architecture", "5"),
        ("4.", "Role Hierarchy & Access Control", "6"),
        ("5.", "Database Models (40+ tables)", "7"),
        ("6.", "API Endpoints Reference (258+)", "10"),
        ("7.", "Frontend Pages & Routes", "15"),
        ("8.", "Feature Modules", "17"),
        ("9.", "AI & Automation Features", "20"),
        ("10.", "Security & Authentication", "21"),
        ("11.", "Integrations & External Services", "22"),
        ("12.", "Environment Configuration", "23"),
        ("13.", "Setup & Installation", "24"),
        ("14.", "Demo Credentials", "25"),
        ("15.", "Deployment Guide", "25"),
    ]
    toc_data = [[Paragraph(f"<b>{e[0]}</b>", BODY_SM), Paragraph(e[1], BODY), Paragraph(e[2], S("p", alignment=TA_RIGHT, fontSize=9))] for e in toc_entries]
    toc_tbl = Table(toc_data, colWidths=[1*cm, 13.5*cm, 1.5*cm])
    toc_tbl.setStyle(TableStyle([
        ("FONTSIZE",      (0,0), (-1,-1), 9.5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("LINEBELOW",     (0,0), (-1,-1), 0.3, GRAY_M),
        ("TEXTCOLOR",     (2,0), (2,-1),  PRIMARY),
    ]))
    add(toc_tbl)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 1. PROJECT OVERVIEW
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("1. Project Overview", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)
    add(Paragraph(
        "Tharamac CRM is a full-stack, enterprise-grade Customer Relationship Management system "
        "built for Tharamac's internal business operations. The system manages the complete customer lifecycle — "
        "from lead capture through deal closure — across a strict 4-level role hierarchy. "
        "It includes advanced features such as AI-powered insights, workflow automation, e-signatures, "
        "real-time notifications, and comprehensive analytics.", BODY))
    sp(0.3)

    add(Paragraph("Key Business Objectives", H3))
    objectives = [
        "Centralize all lead and deal management across sales, marketing, and accounts teams",
        "Enforce strict data access control based on role hierarchy (L1–L4)",
        "Automate repetitive tasks: follow-up reminders, SLA alerts, recurring billing",
        "Provide real-time analytics and forecasting for executive decision-making",
        "Enable customer-facing portals for quotation signing, booking, and surveys",
        "Integrate with external channels: WhatsApp, SMS, Telegram, Slack, Google Calendar",
    ]
    for o in objectives:
        add(Paragraph(f"• {o}", BULLET))
    sp(0.3)

    add(Paragraph("Project Scope", H3))
    scope_data = [
        ["Module", "Description", "Status"],
        ["Lead Management", "Full CRUD, assignment, scoring, bulk actions, CSV import", "Complete"],
        ["Deal Pipeline", "7-stage Kanban, payment tracking, approval workflow", "Complete"],
        ["Call Logs", "Log calls with lead search, outcomes, follow-up scheduling", "Complete"],
        ["Campaigns", "Marketing campaigns with ROI tracking and lead linking", "Complete"],
        ["Tasks", "Create, assign, track with comments and @mentions", "Complete"],
        ["Messages & Channels", "Team channels, DMs, announcement system", "Complete"],
        ["Escalations", "Auto and manual escalation with SLA monitoring", "Complete"],
        ["Quotations", "Line items, PDF export, e-signature integration", "Complete"],
        ["Proposals", "Full proposal builder with PDF download", "Complete"],
        ["Recurring Deals", "Subscription billing with MRR calculation", "Complete"],
        ["Analytics", "Funnel, heatmap, forecasting, scorecard, comparison", "Complete"],
        ["HR Module", "Leaves, attendance, performance reviews", "Complete"],
        ["AI Features", "Chatbot, smart assign, sentiment, deal prediction", "Complete"],
        ["Automation", "Workflow engine, auto follow-ups, Celery tasks", "Complete"],
        ["Security", "JWT auth, 2FA (TOTP + OTP), RBAC, audit log", "Complete"],
        ["Integrations", "WhatsApp, SMS, Telegram, Slack, Google Calendar, Webhooks", "Complete"],
    ]
    t = Table(scope_data, colWidths=[4*cm, 9*cm, 3*cm])
    t.setStyle(tbl_style())
    for i, row in enumerate(scope_data[1:], 1):
        t.setStyle(TableStyle([("TEXTCOLOR", (2,i), (2,i), ACCENT), ("FONTNAME", (2,i), (2,i), "Helvetica-Bold")]))
    add(t)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 2. TECHNOLOGY STACK
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("2. Technology Stack", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    stack_sections = [
        ("Backend", [
            ("Runtime", "Python 3.14"),
            ("Framework", "FastAPI 0.136+ — async ASGI web framework"),
            ("ORM", "SQLAlchemy 2.0 async — Mapped[] / mapped_column() syntax"),
            ("Migrations", "Alembic — auto-generated schema migrations"),
            ("Database", "MySQL 8.4 (production) / SQLite (local development)"),
            ("Auth", "python-jose JWT + passlib bcrypt — access + refresh tokens"),
            ("Validation", "Pydantic v2 + pydantic-settings — all request/response schemas"),
            ("Task Queue", "Celery 5.6 with Redis broker — background + scheduled tasks"),
            ("HTTP Client", "httpx — async external API calls (Slack, Telegram, Webhooks)"),
            ("PDF", "ReportLab 4.4 — invoice, quotation, proposal PDF generation"),
            ("Excel", "openpyxl 3.1 — report export to Excel"),
            ("2FA", "pyotp — TOTP (Time-based OTP) for two-factor authentication"),
            ("QR Codes", "qrcode + Pillow — vCard and URL QR generation"),
            ("SMS", "Twilio — SMS and WhatsApp Business API"),
            ("Logging", "structlog — structured JSON logging"),
        ]),
        ("Frontend", [
            ("Framework", "React 18 with TypeScript (strict mode)"),
            ("Build Tool", "Vite 5 — fast HMR and optimised production builds"),
            ("Routing", "React Router DOM v6 — nested routes, protected routes"),
            ("State", "Redux Toolkit — auth state; local useState for page state"),
            ("HTTP", "Axios — interceptor-based JWT refresh, error handling"),
            ("Forms", "React Hook Form + Zod — schema validation, field-level errors"),
            ("Styling", "Tailwind CSS 3.4 — utility-first, dark mode via CSS variables"),
            ("Charts", "Recharts 2.12 — bar, line, pie, funnel charts"),
            ("Notifications", "react-hot-toast — success/error toasts"),
            ("Icons", "Lucide React — consistent icon library"),
            ("Date", "date-fns — formatting, manipulation, time zones"),
            ("PWA", "Web App Manifest + Service Worker — installable, offline support"),
        ]),
        ("Infrastructure", [
            ("Database", "MySQL 8.4 — primary relational database"),
            ("Cache / Broker", "Redis 7 — Celery message broker + result backend"),
            ("Containers", "Docker + Docker Compose — full stack orchestration"),
            ("Reverse Proxy", "Nginx (optional) — static files, SSL termination"),
            ("Version Control", "Git + GitHub — https://github.com/tharamac2/tcrm"),
        ]),
    ]

    for section_title, items in stack_sections:
        add(Paragraph(section_title, H3))
        data = [["Component", "Technology / Library"]] + [[k, v] for k, v in items]
        t = Table(data, colWidths=[4*cm, 12*cm])
        t.setStyle(tbl_style(PRIMARY_D))
        add(t)
        sp(0.3)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 3. SYSTEM ARCHITECTURE
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("3. System Architecture", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    add(Paragraph("High-Level Architecture", H3))
    add(Paragraph(
        "The system follows a clean 3-tier architecture: React frontend communicates with FastAPI "
        "backend via RESTful JSON API. The backend uses async SQLAlchemy to interact with MySQL, "
        "Redis for caching and task queuing, and Celery workers for background processing.", BODY))
    sp(0.3)

    arch_data = [
        ["Layer", "Component", "Responsibility"],
        ["Presentation", "React 18 + TypeScript + Vite", "SPA, routing, state management, UI rendering"],
        ["API Gateway", "FastAPI (ASGI) + Uvicorn", "REST endpoints, JWT validation, request routing"],
        ["Business Logic", "FastAPI route handlers + services", "Hierarchy checks, validations, orchestration"],
        ["Data Access", "SQLAlchemy 2.0 AsyncSession", "ORM queries, transactions, relationship loading"],
        ["Database", "MySQL 8.4", "Persistent storage — 40+ normalised tables"],
        ["Background", "Celery + Redis", "Scheduled tasks, async jobs, email sending"],
        ["File Storage", "Local filesystem (/uploads)", "Avatars, documents, generated PDFs"],
        ["External APIs", "Twilio / Telegram / Slack / Google", "SMS, WhatsApp, notifications, calendar"],
    ]
    t = Table(arch_data, colWidths=[3.5*cm, 5.5*cm, 7*cm])
    t.setStyle(tbl_style())
    add(t)
    sp(0.4)

    add(Paragraph("Backend Code Structure", H3))
    add(Paragraph(
        "The backend follows a layered pattern: <b>Models</b> (SQLAlchemy ORM) → "
        "<b>Schemas</b> (Pydantic validation) → <b>API Routes</b> (FastAPI endpoints) → "
        "<b>Services</b> (business logic). Every route handler is thin — "
        "business logic lives in service functions, not routes.", BODY))
    sp(0.2)

    dir_data = [
        ["Path", "Purpose"],
        ["backend/app/models/", "40+ SQLAlchemy ORM models (one file per entity)"],
        ["backend/app/schemas/", "Pydantic request/response models"],
        ["backend/app/api/v1/", "60+ FastAPI router files (one per feature module)"],
        ["backend/app/services/", "Business logic: scoring, PDF, Excel, notifications"],
        ["backend/app/tasks/", "Celery task modules: escalation, email, automation"],
        ["backend/app/core/", "Config, database engine, security (JWT + bcrypt)"],
        ["backend/seed.py", "Database seeder — 6 roles, 6 users, sample data"],
        ["frontend/src/features/", "40+ page components grouped by feature"],
        ["frontend/src/components/", "Reusable UI (Button, Modal, Table, Badge, etc.)"],
        ["frontend/src/hooks/", "Custom hooks: useAuth, useNotifications, useSocket"],
        ["frontend/src/store/", "Redux slices: authSlice, themeSlice"],
    ]
    t = Table(dir_data, colWidths=[5.5*cm, 10.5*cm])
    t.setStyle(tbl_style(PRIMARY_D))
    add(t)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 4. ROLE HIERARCHY
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("4. Role Hierarchy & Access Control", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)
    add(Paragraph(
        "Tharamac CRM enforces a strict 4-level hierarchy. Every API endpoint validates the JWT token's "
        "<b>hierarchy_level</b> claim using FastAPI dependency injection. "
        "Level 1 users can only see their own assigned data; Level 4 (Founder) has full system access.", BODY))
    sp(0.3)

    role_data = [
        ["Level", "Role", "Dept.", "Key Permissions"],
        ["L4", "Founder", "Management",
         "Full system access. Configure settings. Suspend any user. All reports."],
        ["L3", "Admin", "Operations",
         "Manage all users. See all leads/deals/tasks. Assign leads. All reports."],
        ["L2", "HR", "HR",
         "Employee directory, leave approvals, performance reviews, team reports."],
        ["L2", "Accounts", "Finance",
         "All deals, invoices, payments, financial reports. Cannot access call logs."],
        ["L1", "Telecaller", "Sales",
         "Own leads only. Log calls. View personal dashboard. Cannot see deals."],
        ["L1", "Marketing", "Marketing",
         "Campaigns + linked leads. Read-only on all leads. Cannot see deals."],
    ]
    t = Table(role_data, colWidths=[1.5*cm, 2.5*cm, 3*cm, 9*cm])
    t.setStyle(tbl_style())
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,1), (0,1), PRIMARY_D),
        ("BACKGROUND", (0,2), (0,2), PRIMARY),
        ("BACKGROUND", (0,3), (0,3), ACCENT),
        ("BACKGROUND", (0,4), (0,4), ACCENT),
        ("BACKGROUND", (0,5), (0,5), WARN),
        ("BACKGROUND", (0,6), (0,6), WARN),
        ("TEXTCOLOR",  (0,1), (0,6), WHITE),
        ("FONTNAME",   (0,1), (0,6), "Helvetica-Bold"),
    ]))
    add(t)
    sp(0.3)

    add(Paragraph("Hierarchy Enforcement Rules", H3))
    rules = [
        "Every protected endpoint uses require_level(n) FastAPI dependency — returns 403 if insufficient level",
        "Level 1: sees only their own assigned leads, tasks, call logs",
        "Level 2: sees their team's data (direct reports + own)",
        "Level 3+: sees all company-wide data",
        "Messages sent 2+ levels above sender require manager approval before delivery",
        "Escalations auto-route to the next level manager in the reporting chain",
        "Soft deletes (is_deleted=1) only permitted at Level 3+",
        "User suspension/activation only permitted at Level 4 (Founder)",
        "Deal approval required for deals above configured threshold (configurable in Settings)",
    ]
    for r in rules: add(Paragraph(f"• {r}", BULLET))
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 5. DATABASE MODELS
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("5. Database Models", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)
    add(Paragraph(
        "All models use SQLAlchemy 2.0 with <b>Mapped[]</b> and <b>mapped_column()</b> syntax. "
        "Primary keys are UUID strings (VARCHAR 36). All tables include <b>created_at</b> with server_default=func.now(). "
        "Soft deletes use is_deleted=1 — rows are never physically deleted.", BODY))
    sp(0.3)

    models = [
        ("Core", [
            ("roles", "6 system roles with hierarchy_level and JSON permissions"),
            ("users", "All staff — email, password_hash, role_id, manager_id, status"),
            ("leads", "Contact info, source, status, priority, assigned_to, follow-up"),
            ("deals", "Title, stage, value, payment_status, invoice_number, owner"),
            ("tasks", "Title, category, assigned_to, due_date, status, priority"),
            ("call_logs", "lead_id, telecaller_id, called_at, outcome, duration, notes"),
            ("campaigns", "name, channel, budget, spent, status, target_leads"),
            ("activity_logs", "All user actions — user_id, action, entity_type, entity_id"),
            ("notifications", "In-app notifications — user_id, title, body, type, is_read"),
            ("escalations", "type, source_entity, current_level, status, escalated_to"),
        ]),
        ("Communication", [
            ("messages", "Sender, recipient/channel, content, tag, priority, approval"),
            ("channels", "Name, type, min_level_to_post, members via channel_members"),
            ("channel_members", "channel_id + user_id join table"),
            ("announcements", "Title, body, priority, target_role, read receipts"),
            ("announcement_reads", "user_id + announcement_id + read_at"),
            ("email_templates", "Name, subject, body, category, is_html"),
            ("tracked_emails", "Tracking pixel per email — open_count, first/last opened"),
            ("sms_logs", "lead_id, to_number, message, gateway_sid, status"),
        ]),
        ("Sales", [
            ("quotations", "Quote number, items JSON, tax, discount, total, status, e-sig"),
            ("proposals", "Executive summary, scope, deliverables, pricing, timeline"),
            ("products", "Name, code, category, unit, price, tax_percent, discount"),
            ("recurring_deals", "Amount, frequency, next_billing, times_billed, MRR"),
            ("deal_approvals", "deal_id, requested_by, approver_id, threshold, status"),
            ("payment_logs", "deal_id, gateway, amount, gateway_payment_id, status"),
            ("documents", "file_path, entity_type, entity_id, mime_type, file_size"),
        ]),
        ("HR & People", [
            ("leave_requests", "user_id, leave_type, from_date, to_date, status, reviewer"),
            ("leave_balances", "Per user per year — casual/sick/earned totals and used"),
            ("attendance", "user_id, date, check_in, check_out, hours_worked, status"),
            ("performance_reviews", "employee_id, period, ratings JSON, overall_rating"),
            ("goals", "user_id, metric, target, achieved, period_start/end"),
        ]),
        ("Productivity", [
            ("task_comments", "task_id, user_id, content, mentions (comma-sep user IDs)"),
            ("shared_notes", "entity_type, entity_id, content, created_by, updated_by"),
            ("video_call_schedules", "title, platform, meeting_link, scheduled_at, host_id"),
            ("booking_slots", "slug, user_id, duration, available_days, start/end time"),
            ("bookings", "slot_id, guest details, booked_date, booked_time, status"),
            ("surveys", "title, questions JSON, token (public URL), deal_id"),
            ("survey_responses", "survey_id, answers JSON, nps_score, respondent info"),
            ("dashboard_widgets", "user_id, widget_type, config JSON, position, size"),
        ]),
        ("Security & Config", [
            ("two_factor_auth", "user_id, secret, method (totp/email), is_enabled"),
            ("otp_codes", "user_id, code, purpose, expires_at, is_used"),
            ("notification_settings", "Telegram/Slack/email toggles per user"),
            ("system_settings", "Key-value store for company-wide configuration"),
            ("webhooks", "URL, events list, secret, success/failure counts"),
            ("esignatures", "entity_type/id, token, signer details, signature_data"),
            ("workflow_rules", "trigger_entity, trigger_event, conditions/actions JSON"),
            ("workflow_logs", "rule_id, entity, actions_taken, status"),
            ("onboarding_steps", "user_id, step_key, is_completed, completed_at"),
            ("feedback", "submitted_by, type, subject, body, is_anonymous, status"),
        ]),
    ]

    for group, items in models:
        add(Paragraph(group, H3))
        data = [["Table Name", "Description"]] + items
        t = Table(data, colWidths=[4.5*cm, 11.5*cm])
        t.setStyle(tbl_style(PRIMARY_D if group != "Core" else PRIMARY))
        add(t)
        sp(0.25)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 6. API ENDPOINTS
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("6. API Endpoints Reference", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)
    add(Paragraph(
        "All endpoints are prefixed with <b>/api/v1</b>. Protected endpoints require "
        "<b>Authorization: Bearer &lt;token&gt;</b> header. The system has <b>258+ endpoints</b> "
        "across 60+ router modules.", BODY))
    sp(0.3)

    endpoint_groups = [
        ("Authentication", "/auth", [
            ("POST", "/login",   "Public",  "Login with email/password — returns access + refresh tokens"),
            ("POST", "/refresh", "Public",  "Refresh tokens using refresh_token"),
            ("POST", "/logout",  "L1+",     "Invalidate session"),
            ("GET",  "/me",      "L1+",     "Get current user profile with role"),
        ]),
        ("Users & Roles", "/users | /roles", [
            ("GET",   "/users",             "L2+",  "Paginated user list (scoped by level)"),
            ("POST",  "/users",             "L3+",  "Create user with role assignment"),
            ("GET",   "/users/{id}",        "L1+",  "Get user profile"),
            ("PUT",   "/users/{id}",        "L1+",  "Update user profile"),
            ("PATCH", "/users/{id}/status", "L4",   "Activate or suspend user"),
            ("GET",   "/users/{id}/team",   "L2+",  "Get direct reports"),
            ("GET",   "/roles",             "L3+",  "List all roles"),
            ("POST",  "/roles",             "L4",   "Create new role"),
            ("PUT",   "/roles/{id}",        "L4",   "Update role permissions"),
        ]),
        ("Leads", "/leads", [
            ("GET",   "/leads",                "L1+",  "Paginated leads (scoped: own/team/all)"),
            ("POST",  "/leads",                "L1+",  "Create lead (auto-assigns to creator)"),
            ("GET",   "/leads/stats",          "L2+",  "Lead counts grouped by status"),
            ("GET",   "/leads/search",         "L1+",  "Full-text search — name, email, phone"),
            ("GET",   "/leads/{id}",           "L1+",  "Get lead detail"),
            ("PUT",   "/leads/{id}",           "L1+",  "Update lead fields"),
            ("DELETE","/leads/{id}",           "L3+",  "Soft delete lead"),
            ("PATCH", "/leads/{id}/status",    "L1+",  "Change lead status"),
            ("POST",  "/leads/{id}/assign",    "L2+",  "Re-assign lead to another user"),
            ("POST",  "/leads/{id}/follow-up", "L1+",  "Schedule next follow-up datetime"),
            ("GET",   "/leads/{id}/score",     "L1+",  "Get AI lead score (0-100, Hot/Warm/Cold)"),
            ("GET",   "/leads/{id}/call-logs", "L1+",  "All call logs for this lead"),
            ("GET",   "/leads/{id}/timeline",  "L1+",  "Activity timeline for lead"),
        ]),
        ("Call Logs", "/call-logs", [
            ("GET",  "/call-logs",       "L1+", "Paginated call logs (own or all)"),
            ("POST", "/call-logs",       "L1+", "Log a new call with outcome"),
            ("GET",  "/call-logs/{id}",  "L1+", "Get single call log"),
            ("PUT",  "/call-logs/{id}",  "L1+", "Edit (L1: within 30 min window only)"),
            ("GET",  "/call-logs/stats", "L1+", "Today/week/month counts + outcomes"),
        ]),
        ("Deals", "/deals", [
            ("GET",   "/deals",                 "L2+", "Paginated deals with stage/payment filter"),
            ("POST",  "/deals",                 "L2+", "Create deal"),
            ("GET",   "/deals/pipeline",        "L2+", "Stage summary with value totals"),
            ("GET",   "/deals/revenue",         "L2+", "Revenue metrics"),
            ("PATCH", "/deals/{id}/stage",      "L2+", "Move deal to new stage"),
            ("PATCH", "/deals/{id}/payment",    "L2+", "Update payment status + amount"),
            ("GET",   "/deal-approvals",        "L2+", "List pending/decided approvals"),
            ("POST",  "/deal-approvals",        "L1+", "Request manager approval for deal"),
            ("POST",  "/deal-approvals/{id}/decide", "L2+", "Approve or reject deal"),
        ]),
        ("Tasks & Comments", "/tasks | /task-comments", [
            ("GET",   "/tasks",              "L1+", "Task list (own for L1, all for L2+)"),
            ("POST",  "/tasks",              "L2+", "Create and assign task"),
            ("GET",   "/tasks/today",        "L1+", "Tasks due today for current user"),
            ("GET",   "/tasks/overdue",      "L2+", "All overdue tasks"),
            ("PATCH", "/tasks/{id}/status",  "L1+", "Update task status"),
            ("GET",   "/task-comments/{id}", "L1+", "Get comments for a task"),
            ("POST",  "/task-comments/{id}", "L1+", "Add comment with optional @mentions"),
            ("DELETE","/task-comments/{id}", "L1+", "Delete own comment"),
        ]),
        ("Analytics & Intelligence", "/analytics | /chatbot | /predictions", [
            ("POST", "/chatbot/ask",              "L1+", "AI chatbot — natural language CRM queries"),
            ("GET",  "/smart-assign/recommendation", "L2+","Best telecaller for next lead assignment"),
            ("POST", "/smart-assign/bulk",        "L2+", "Auto-assign batch of leads"),
            ("POST", "/sentiment/analyze",        "L1+", "Sentiment analysis on any text"),
            ("GET",  "/sentiment/lead/{id}",      "L1+", "Aggregate sentiment from lead call notes"),
            ("GET",  "/predictions/deal/{id}",    "L1+", "Deal win probability prediction"),
            ("GET",  "/predictions/pipeline",     "L2+", "Weighted revenue forecast"),
            ("GET",  "/analytics/funnel",         "L2+", "Lead conversion funnel"),
            ("GET",  "/analytics/lost-reasons",   "L2+", "Lost leads analysis by source"),
            ("GET",  "/analytics/heatmap",        "L1+", "Call activity heatmap (day × hour)"),
            ("GET",  "/analytics/forecast",       "L2+", "6-month revenue forecast"),
            ("GET",  "/analytics/scorecard",      "L1+", "Telecaller performance scorecard"),
        ]),
        ("Quotations & Proposals", "/quotations | /proposals", [
            ("GET",  "/quotations",            "L1+", "List quotations"),
            ("POST", "/quotations",            "L1+", "Create quotation with line items"),
            ("PUT",  "/quotations/{id}",       "L1+", "Update quotation"),
            ("GET",  "/quotations/{id}/pdf",   "L1+", "Download quotation as PDF"),
            ("GET",  "/proposals",             "L1+", "List proposals"),
            ("POST", "/proposals",             "L1+", "Create proposal"),
            ("GET",  "/proposals/{id}/pdf",    "L1+", "Download proposal as PDF"),
            ("POST", "/esignatures",           "L1+", "Request e-signature from client"),
            ("GET",  "/esignatures/public/{token}", "Public", "Public: view signature request"),
            ("POST", "/esignatures/public/{token}/sign", "Public", "Public: submit drawn signature"),
        ]),
        ("Reports & Exports", "/reports | /exports | /comparison", [
            ("GET", "/reports/leads",       "L2+", "Leads by source, status, date range"),
            ("GET", "/reports/revenue",     "L2+", "Monthly revenue + by owner breakdown"),
            ("GET", "/reports/telecaller",  "L2+", "Calls made + conversions per telecaller"),
            ("GET", "/exports/leads/pdf",   "L2+", "Download leads as PDF"),
            ("GET", "/exports/leads/excel", "L2+", "Download leads as Excel (.xlsx)"),
            ("GET", "/exports/deals/pdf",   "L2+", "Download deals as PDF"),
            ("GET", "/exports/deals/excel", "L2+", "Download deals as Excel"),
            ("GET", "/exports/deals/{id}/invoice", "L2+","Deal invoice PDF"),
            ("GET", "/comparison",          "L2+", "Period comparison (weekly/monthly/quarterly)"),
        ]),
        ("HR & People", "/leaves | /attendance | /performance-reviews | /goals", [
            ("GET",  "/leaves",                    "L1+", "List leave requests"),
            ("POST", "/leaves",                    "L1+", "Apply for leave"),
            ("POST", "/leaves/{id}/review",        "L2+", "Approve or reject leave"),
            ("GET",  "/leaves/balance",            "L1+", "Own leave balance"),
            ("POST", "/attendance/check-in",       "L1+", "Record daily check-in"),
            ("POST", "/attendance/check-out",      "L1+", "Record daily check-out"),
            ("GET",  "/attendance/today",          "L1+", "Today's attendance status"),
            ("GET",  "/team-availability",         "L2+", "Who is in/out/on-leave today"),
            ("POST", "/performance-reviews",       "L2+", "Submit performance review"),
            ("GET",  "/goals",                     "L1+", "List goals"),
            ("POST", "/goals",                     "L2+", "Create performance goal"),
            ("GET",  "/goals/my",                  "L1+", "Current user's active goals"),
        ]),
        ("Security", "/2fa | /notification-settings", [
            ("GET",  "/2fa/status",              "L1+", "Check if 2FA is enabled"),
            ("POST", "/2fa/setup/totp",          "L1+", "Generate TOTP secret + QR code URI"),
            ("POST", "/2fa/setup/totp/verify",   "L1+", "Verify TOTP code to activate 2FA"),
            ("POST", "/2fa/disable",             "L1+", "Disable 2FA"),
            ("POST", "/2fa/send-otp",            "L1+", "Send OTP via email"),
            ("POST", "/2fa/verify-otp",          "L1+", "Verify email OTP"),
            ("GET",  "/notification-settings",   "L1+", "Get Telegram/Slack/email config"),
            ("PUT",  "/notification-settings",   "L1+", "Update notification preferences"),
            ("POST", "/notification-settings/test-telegram", "L1+", "Send Telegram test message"),
            ("POST", "/notification-settings/test-slack",    "L1+", "Send Slack test message"),
        ]),
        ("Public APIs (No Auth)", "/book | /survey | /esignatures/public", [
            ("GET",  "/booking/public/{slug}",         "Public", "Get booking page info"),
            ("POST", "/booking/public/{slug}/book",    "Public", "Submit a meeting booking"),
            ("GET",  "/surveys/public/{token}",        "Public", "Get survey questions"),
            ("POST", "/surveys/public/{token}/respond","Public", "Submit survey response"),
            ("GET",  "/esignatures/public/{token}",    "Public", "View signature request"),
            ("POST", "/esignatures/public/{token}/sign","Public","Submit drawn e-signature"),
        ]),
    ]

    for group_name, prefix, endpoints in endpoint_groups:
        add(Paragraph(f"{group_name}  —  {prefix}", H3))
        data = [["Method", "Endpoint", "Access", "Description"]]
        for method, path, access, desc in endpoints:
            mc = {"GET": ACCENT, "POST": PRIMARY, "PUT": WARN, "PATCH": WARN, "DELETE": DANGER}.get(method, GRAY)
            data.append([
                Paragraph(f'<b>{method}</b>', S(f"m{method}", textColor=mc, fontSize=8, fontName="Helvetica-Bold")),
                Paragraph(path, CODE),
                Paragraph(access, BODY_SM),
                Paragraph(desc, BODY_SM),
            ])
        t = Table(data, colWidths=[1.4*cm, 5*cm, 1.6*cm, 7.8*cm])
        t.setStyle(tbl_style(font_size=8))
        add(t)
        sp(0.25)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 7. FRONTEND PAGES
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("7. Frontend Pages & Routes", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    pages = [
        ["/login",                  "LoginPage",               "Public",    "Email/password login with demo credential hints"],
        ["/dashboard",              "DashboardPage",           "L1+",       "Role-aware: renders Founder/Admin/HR/Accounts/Telecaller/Marketing dashboard"],
        ["/leads",                  "LeadsPage",               "L1+",       "Lead table with scoring badges, bulk actions, CSV/Excel import, search"],
        ["/leads/:id",              "LeadDetailPage",          "L1+",       "Lead info + tabs: Call Logs, Tasks, Timeline, Notes, Documents, Email"],
        ["/call-logs",              "CallLogsPage",            "L1+",       "Call history with live lead search dropdown in Log Call form"],
        ["/campaigns",              "CampaignsPage",           "Mktg+",     "Campaign list with lead count, budget tracking"],
        ["/deals",                  "DealsPage",               "L2+",       "Deal table with invoice download, approval request, documents"],
        ["/quotations",             "QuotationsPage",          "L2+",       "Quotation builder with line items, PDF export, e-sign request"],
        ["/proposals",              "ProposalsPage",           "L2+",       "Proposal builder with scope/deliverables/pricing, PDF export"],
        ["/recurring-deals",        "RecurringDealsPage",      "L2+",       "Subscriptions with MRR, ARR stats"],
        ["/payment-logs",           "PaymentLogsPage",         "L2+",       "Payment history by gateway with totals"],
        ["/tasks",                  "TasksPage",               "L1+",       "Task list with comments modal per row"],
        ["/calendar",               "CalendarPage",            "L1+",       "Monthly calendar — follow-ups + task due dates"],
        ["/messages",               "MessagesPage",            "L1+",       "Channel messaging with tag/priority selectors"],
        ["/announcements",          "AnnouncementsPage",       "L1+",       "Company announcements with read receipts"],
        ["/escalations",            "EscalationsPage",         "L2+",       "Escalation management — acknowledge, resolve"],
        ["/video-calls",            "VideoCallsPage",          "L1+",       "Meeting scheduler — Google Meet, Zoom, Teams"],
        ["/whatsapp",               "WhatsAppPage",            "L1+",       "WhatsApp message composer with templates"],
        ["/sms",                    "SMSPage",                 "L1+",       "SMS composer via Twilio with quick templates"],
        ["/email-tracking",         "EmailTrackingPage",       "L1+",       "Sent email tracking — open rate, first opened"],
        ["/analytics",              "AnalyticsPage",           "L2+",       "Funnel, heatmap, forecast, scorecard, lost reasons"],
        ["/leaderboard",            "LeaderboardPage",         "L1+",       "Top performers by calls/conversions/revenue"],
        ["/goals",                  "GoalsPage",               "L1+",       "Performance goals with progress bars"],
        ["/comparison",             "ComparisonPage",          "L2+",       "Period-over-period metric comparison"],
        ["/reports",                "ReportsPage",             "L2+",       "Reports with date filter, PDF/Excel exports"],
        ["/dashboard-builder",      "DashboardBuilderPage",    "L1+",       "Custom widget dashboard (drag-add-remove)"],
        ["/products",               "ProductCatalogPage",      "L1+",       "Product/service catalog with categories"],
        ["/workflows",              "WorkflowsPage",           "L2+",       "Automation rule builder"],
        ["/deal-approvals",         "DealApprovalsPage",       "L2+",       "Approve or reject deal approval requests"],
        ["/leaves",                 "LeavesPage",              "L1+",       "Apply/approve leaves with balance tracker"],
        ["/attendance",             "AttendancePage",          "L1+",       "Daily check-in/out with hours tracking"],
        ["/performance",            "PerformanceReviewsPage",  "L2+",       "Star-rating reviews with strengths/goals"],
        ["/team-availability",      "TeamAvailabilityPage",    "L2+",       "Who is present/on-leave/WFH today"],
        ["/booking",                "BookingManagePage",       "L1+",       "Create public meeting booking pages"],
        ["/surveys",                "SurveysPage",             "L1+",       "Create NPS + custom surveys"],
        ["/webhooks",               "WebhooksPage",            "L3+",       "Configure outgoing webhooks"],
        ["/email-templates",        "EmailTemplatesPage",      "L2+",       "Email template CRUD with categories"],
        ["/users",                  "UsersPage",               "L3+",       "User management with role assignment"],
        ["/audit",                  "AuditPage",               "L3+",       "Filterable audit log viewer"],
        ["/settings",               "SettingsPage",            "L3+",       "12 configurable system settings"],
        ["/qr",                     "QRPage",                  "L1+",       "vCard + URL QR code generator"],
        ["/2fa",                    "TwoFactorPage",           "L1+",       "TOTP setup + email OTP 2FA"],
        ["/notification-settings",  "NotifSettingsPage",       "L1+",       "Telegram/Slack webhook + event toggles"],
        ["/profile",                "ProfilePage",             "L1+",       "Avatar upload, password change"],
        ["/calendar-sync",          "CalendarPage",            "L1+",       ".ics export + Google Calendar deeplink"],
        ["/book/:slug",             "PublicBookingPage",       "PUBLIC",    "Guest booking form — time slot selection"],
        ["/survey/:token",          "PublicSurveyPage",        "PUBLIC",    "Guest survey form — NPS + custom questions"],
        ["/sign/:token",            "SignaturePage",           "PUBLIC",    "Guest e-signature — draw on canvas"],
    ]
    pages_data = [["Route", "Component", "Access", "Description"]] + pages
    t = Table(pages_data, colWidths=[4*cm, 4.5*cm, 1.5*cm, 6*cm])
    t.setStyle(tbl_style(font_size=7.5))
    for i, row in enumerate(pages[1:], 2):
        if row[2] == "PUBLIC":
            t.setStyle(TableStyle([("BACKGROUND", (0,i), (-1,i), colors.HexColor("#F0FDF4"))]))
    add(t)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 8. FEATURE MODULES
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("8. Feature Modules", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    feature_groups = [
        ("Lead Management", [
            ("Lead Scoring", "AI scores each lead 0–100 based on source, status, call activity, recency. Hot (70+), Warm (40–69), Cold (<40)"),
            ("Bulk Actions", "Select multiple leads → set status/priority or delete in one click. Requires L3+ for delete"),
            ("CSV/Excel Import", "Upload .csv or .xlsx file. Duplicate detection by email/phone. Skips invalid rows with report"),
            ("Lead Search", "Real-time full-text search across contact_name, email, phone, company_name"),
            ("Lead Timeline", "Chronological activity feed showing all changes, calls, notes for a lead"),
            ("Follow-up Scheduler", "Set next_follow_up date — triggers Celery reminder and calendar export"),
        ]),
        ("Communication", [
            ("Channel Messaging", "Team channels with tag (general/issue/idea/announcement) and priority selectors"),
            ("@Mentions", "Task comments support @mention syntax — triggers in-app notification to tagged user"),
            ("Announcement System", "Broadcast to all or specific role/level. Read receipts show who has read each announcement"),
            ("Email Composer", "Send tracked email directly to lead from detail page. 1×1 pixel open tracking"),
            ("WhatsApp Business", "Send WhatsApp messages via Twilio API. Pre-built templates (follow-up, payment, welcome)"),
            ("SMS Gateway", "Twilio SMS with 160-char limit and quick templates. Logs stored in sms_logs table"),
        ]),
        ("Sales Pipeline", [
            ("7-Stage Deal Pipeline", "enquiry → quotation → negotiation → order_confirmed → invoiced → payment_received → closed_lost"),
            ("Invoice PDF", "Auto-generate branded invoice PDF from any deal. Shows value, received, outstanding amounts"),
            ("Deal Approval Workflow", "Deals above threshold require manager approval. Notification sent on request and decision"),
            ("Recurring Deals", "Set billing frequency (monthly/quarterly/annual). Celery task auto-creates new deals on billing date. MRR displayed"),
            ("Payment Log", "Record payments by gateway (Razorpay, Stripe, UPI, bank transfer). Auto-updates deal amount_received"),
            ("Quotation E-Signature", "Send sign link to client. Client draws signature on canvas. IP address + timestamp recorded"),
        ]),
        ("Analytics & Reporting", [
            ("Conversion Funnel", "Visual funnel showing lead-to-converted drop-off with conversion rates at each stage"),
            ("Call Heatmap", "Grid of day × hour showing call volume intensity. Identifies peak call times"),
            ("Revenue Forecast", "Linear regression on 6 months of historical data extrapolated 3–12 months ahead"),
            ("Performance Scorecard", "Per-telecaller: calls made, answer rate, leads converted, conversion %, overall grade A-D"),
            ("Period Comparison", "Side-by-side current vs previous period for leads, revenue, calls, conversions with % change"),
            ("Custom Dashboard", "Drag-and-drop widget builder. Each user can add stat cards, charts for their key metrics"),
            ("PDF/Excel Exports", "Any report downloadable as PDF or Excel with date range filters"),
        ]),
    ]

    for group_name, features in feature_groups:
        add(Paragraph(group_name, H3))
        data = [["Feature", "Description"]] + features
        t = Table(data, colWidths=[4*cm, 12*cm])
        t.setStyle(tbl_style(PRIMARY_D))
        add(t)
        sp(0.3)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 9. AI & AUTOMATION
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("9. AI & Automation Features", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    add(Paragraph("AI Chatbot", H3))
    add(Paragraph(
        "The floating chatbot widget in the bottom-right corner accepts natural language questions "
        "and queries the live database for answers. It uses rule-based intent matching — "
        "no external AI API required.", BODY))
    questions = [
        "How many leads do we have? → queries lead count by status",
        "What's our total revenue? → sums deal.amount_received",
        "Who is the top performer? → joins CallLog → User by call volume",
        "What's our conversion rate? → converted / total leads × 100",
        "How many overdue tasks? → tasks past due_date with pending status",
        "How many campaigns are active? → Campaign.status = 'active'",
    ]
    for q in questions: add(Paragraph(f"• {q}", BULLET))
    sp(0.3)

    add(Paragraph("Celery Scheduled Tasks", H3))
    celery_data = [
        ["Task", "Schedule", "What it does"],
        ["check_escalations", "Every 15 min", "Creates escalations for leads with missed follow-ups and overdue deals"],
        ["mark_overdue_tasks", "Daily midnight", "Updates tasks past due_date to status='overdue'"],
        ["send_followup_reminders", "Daily 9AM IST", "Emails telecallers with their today's follow-up list"],
        ["send_daily_summary", "Daily 6PM IST", "Email digest with KPIs to Founder + Admin users"],
        ["create_auto_followup_tasks", "Daily 8AM", "Creates follow-up tasks for leads with follow-up due today (no existing task)"],
        ["check_sla_breaches", "Every hour", "Notifies managers when leads haven't been contacted within SLA hours"],
        ["process_recurring_deals", "Daily 1AM", "Creates new deals when recurring deal billing date arrives. Updates next_billing"],
        ["send_weekly_report", "Monday 8AM IST", "Weekly HTML email summary to Founder and Admin with leads, calls, revenue"],
    ]
    t = Table(celery_data, colWidths=[5*cm, 3*cm, 8*cm])
    t.setStyle(tbl_style())
    add(t)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 10. SECURITY
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("10. Security & Authentication", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    add(Paragraph("JWT Authentication Flow", H3))
    jwt_steps = [
        "Client sends POST /auth/login with email + password",
        "Server verifies password hash (bcrypt). Returns access_token (30 min) + refresh_token (7 days)",
        "Client stores tokens in localStorage. Axios request interceptor injects Authorization: Bearer header",
        "On 401 response: axios interceptor calls POST /auth/refresh with refresh_token",
        "On refresh success: retries original request with new access_token",
        "On refresh failure: clears localStorage, redirects to /login",
        "JWT payload: { sub: user_id, level: hierarchy_level, type: 'access'|'refresh', exp }",
    ]
    for s in jwt_steps: add(Paragraph(f"{jwt_steps.index(s)+1}. {s}", BULLET))
    sp(0.3)

    add(Paragraph("Two-Factor Authentication (2FA)", H3))
    add(Paragraph(
        "Users can enable 2FA via the /2fa page. Two methods are supported: "
        "<b>TOTP</b> (Google Authenticator/Authy) and <b>Email OTP</b> (6-digit code, 10-min expiry).", BODY))
    sp(0.2)

    add(Paragraph("Security Patterns", H3))
    sec_data = [
        ["Pattern", "Implementation"],
        ["Password Hashing", "bcrypt with passlib — never stored in plaintext"],
        ["JWT Tokens", "HS256 signed, 30-min access + 7-day refresh token pair"],
        ["Role Enforcement", "require_level(n) FastAPI dependency — injected into every protected route"],
        ["Input Validation", "Pydantic v2 schemas on all request bodies — rejects malformed input"],
        ["SQL Injection", "SQLAlchemy ORM only — no raw SQL queries anywhere in the codebase"],
        ["Soft Deletes", "is_deleted=1 flag — data never physically removed, audit trail preserved"],
        ["Rate Limiting", "Configurable via nginx upstream (recommended for production)"],
        ["CORS", "Configurable CORS_ORIGINS env var — restricts browser origins"],
        ["Audit Log", "Every create/update/delete writes to activity_logs with user_id + IP address"],
        ["E-Signature", "One-time token, IP recording, canvas PNG stored as Base64"],
        ["File Uploads", "Extension whitelist, 25MB size limit, UUID-renamed filenames"],
    ]
    t = Table(sec_data, colWidths=[4*cm, 12*cm])
    t.setStyle(tbl_style(PRIMARY_D))
    add(t)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 11. INTEGRATIONS
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("11. Integrations & External Services", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    integrations = [
        ["Service", "Type", "Configuration", "Use Case"],
        ["Twilio", "SMS + WhatsApp", "TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER", "Send SMS to leads; WhatsApp Business messages via sandbox or API"],
        ["Telegram", "Notifications", "TELEGRAM_BOT_TOKEN in backend, chat ID per user in settings", "Push CRM notifications to personal Telegram chat"],
        ["Slack", "Notifications", "Incoming Webhook URL configured per user in notification settings", "Post CRM alerts to Slack channels"],
        ["Google Calendar", "Calendar", "No API key needed — generates .ics + gcal deeplink URLs", "Export follow-ups + meetings as calendar events"],
        ["Webhooks", "Events", "URL + secret + event list configured in /webhooks page", "Push CRM events to Zapier, n8n, custom apps. HMAC-signed payloads"],
        ["SMTP Email", "Email", "SMTP_HOST, SMTP_PORT, SMTP_USERNAME, SMTP_PASSWORD env vars", "Send tracked emails, OTP codes, weekly reports, reminders"],
        ["ReportLab", "PDF", "Python package (no API key)", "Generate invoices, quotations, proposals, and report PDFs"],
        ["openpyxl", "Excel", "Python package (no API key)", "Export lead, deal, and call log data as formatted Excel files"],
    ]
    t = Table(integrations, colWidths=[2.5*cm, 2.5*cm, 6*cm, 5*cm])
    t.setStyle(tbl_style(font_size=8))
    add(t)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 12. ENVIRONMENT CONFIGURATION
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("12. Environment Configuration", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)
    add(Paragraph("File: backend/.env", H3))

    env_vars = [
        ["Variable", "Default / Example", "Required", "Purpose"],
        ["DATABASE_URL", "mysql+aiomysql://user:pass@localhost/tharamac_crm", "Yes", "Async MySQL connection for FastAPI"],
        ["DATABASE_URL_SYNC", "mysql+pymysql://user:pass@localhost/tharamac_crm", "Yes", "Sync connection for Celery tasks"],
        ["JWT_SECRET_KEY", "change-this-in-production", "Yes", "HMAC secret for JWT signing"],
        ["JWT_ACCESS_EXPIRY_MINUTES", "30", "No", "Access token lifetime (minutes)"],
        ["JWT_REFRESH_EXPIRY_DAYS", "7", "No", "Refresh token lifetime (days)"],
        ["REDIS_URL", "redis://localhost:6379/0", "Celery", "Redis connection for caching"],
        ["CELERY_BROKER_URL", "redis://localhost:6379/1", "Celery", "Celery task broker"],
        ["SMTP_HOST", "smtp.gmail.com", "Email", "SMTP server hostname"],
        ["SMTP_USERNAME", "noreply@tharamac.com", "Email", "SMTP sender address"],
        ["SMTP_PASSWORD", "app-specific-password", "Email", "SMTP password / app password"],
        ["TWILIO_ACCOUNT_SID", "ACxxxxx", "SMS/WA", "Twilio account SID"],
        ["TWILIO_AUTH_TOKEN", "xxxxxxx", "SMS/WA", "Twilio auth token"],
        ["TWILIO_FROM_NUMBER", "+14155238886", "SMS", "Twilio sender phone number"],
        ["TELEGRAM_BOT_TOKEN", "123456:ABCDxxx", "Telegram", "Bot token from @BotFather"],
        ["CORS_ORIGINS", "http://localhost:5173", "Yes", "Comma-separated allowed origins"],
        ["ESCALATION_SLA_HOURS", "4", "No", "Hours before SLA breach alert fires"],
        ["COMPANY_NAME", "Tharamac", "No", "Displayed in emails and PDFs"],
        ["DEFAULT_CURRENCY", "INR", "No", "Default currency for deals"],
        ["TIMEZONE", "Asia/Kolkata", "No", "Server timezone for scheduled tasks"],
    ]
    t = Table(env_vars, colWidths=[4.5*cm, 4.5*cm, 2*cm, 5*cm])
    t.setStyle(tbl_style(font_size=8))
    add(t)
    sp(0.3)

    add(Paragraph("File: frontend/.env", H3))
    add(Paragraph("VITE_API_URL=http://localhost:8000", CODE))
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 13. SETUP & INSTALLATION
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("13. Setup & Installation", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)

    add(Paragraph("Prerequisites", H3))
    prereqs = ["Python 3.11+ (tested on 3.14)", "Node.js 18+ and npm", "MySQL 8.0+ OR MariaDB 10.4+",
               "Redis 7+ (for Celery tasks)", "Git"]
    for p in prereqs: add(Paragraph(f"• {p}", BULLET))
    sp(0.3)

    add(Paragraph("Option A — Local Development (No Docker)", H3))
    steps_local = [
        ("Clone repository", "git clone https://github.com/tharamac2/tcrm.git && cd tcrm"),
        ("Create MySQL DB", "mysql -u root -e \"CREATE DATABASE tharamac_crm; CREATE USER 'tharamac_user'@'localhost' IDENTIFIED BY 'tharamac_password'; GRANT ALL PRIVILEGES ON tharamac_crm.* TO 'tharamac_user'@'localhost'; FLUSH PRIVILEGES;\""),
        ("Backend dependencies", "cd backend && pip install -r requirements.txt"),
        ("Configure backend", "Copy .env.example to backend/.env and update DATABASE_URL, JWT_SECRET_KEY"),
        ("Start backend", "cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"),
        ("Seed database", "cd backend && python seed.py  (in a second terminal)"),
        ("Frontend dependencies", "cd frontend && npm install"),
        ("Start frontend", "cd frontend && VITE_API_URL=http://localhost:8000 npm run dev"),
        ("Open browser", "Navigate to http://localhost:5173"),
    ]
    for i, (label, cmd) in enumerate(steps_local, 1):
        add(Paragraph(f"<b>Step {i}: {label}</b>", BODY))
        add(Paragraph(cmd, CODE))
        sp(0.1)

    sp(0.3)
    add(Paragraph("Option B — Docker Compose (Full Stack)", H3))
    steps_docker = [
        ("Copy env file", "cp .env.example .env"),
        ("Edit secrets", "Update JWT_SECRET_KEY, SMTP_PASSWORD, etc. in .env"),
        ("Build and start", "docker-compose up --build -d"),
        ("Wait for health", "docker-compose logs -f api  (wait for 'Application startup complete')"),
        ("Seed database", "docker-compose exec api python seed.py"),
        ("Open browser", "http://localhost:5173"),
    ]
    for i, (label, cmd) in enumerate(steps_docker, 1):
        add(Paragraph(f"<b>Step {i}: {label}</b>", BODY))
        add(Paragraph(cmd, CODE))
        sp(0.1)
    add(PageBreak())

    # ══════════════════════════════════════════════════════════════════
    # 14. DEMO CREDENTIALS
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("14. Demo Credentials", H1))
    add(HR(PRIMARY, 1.5))
    sp(0.2)
    add(Paragraph(
        "These credentials are created by seed.py. All passwords follow the pattern: "
        "<b>RoleName@1234</b>. Change all passwords before any production use.", BODY))
    sp(0.3)

    creds = [
        ["Email", "Password", "Role", "Level", "What they see"],
        ["founder@tharamac.com", "Founder@1234", "Founder", "L4", "Everything — all data, all reports, system config"],
        ["admin@tharamac.com", "Admin@1234", "Admin", "L3", "All leads, deals, tasks, escalations, users"],
        ["hr@tharamac.com", "Hr@1234", "HR", "L2", "Employee directory, leaves, performance, announcements"],
        ["accounts@tharamac.com", "Accounts@1234", "Accounts", "L2", "All deals, invoices, payments, financial reports"],
        ["telecaller@tharamac.com", "Tele@1234", "Telecaller", "L1", "Own leads only, call logs, personal dashboard"],
        ["marketing@tharamac.com", "Market@1234", "Marketing", "L1", "Campaigns, linked leads, read-only lead list"],
    ]
    t = Table(creds, colWidths=[5*cm, 3.5*cm, 2.5*cm, 1.5*cm, 5.5*cm])
    t.setStyle(tbl_style())
    add(t)
    sp(0.4)

    add(Paragraph("Sample Seed Data", H3))
    seed_data = [
        ["Entity", "Count", "Details"],
        ["Roles", "6", "Telecaller, Marketing, HR, Accounts, Admin, Founder"],
        ["Users", "6", "One per role — see credentials above"],
        ["Campaigns", "2", "Google Ads (active, ₹50,000 budget), Facebook Lead Gen (active, ₹30,000)"],
        ["Leads", "5", "Mix of statuses: interested, contacted, new, converted, not_interested"],
        ["Deals", "3", "Stages: quotation (₹2.5L), negotiation (₹1.8L, partial paid), payment_received (₹3.2L)"],
        ["Tasks", "3", "Follow-up, send quote, internal — assigned to telecaller + accounts"],
        ["Channels", "2", "general (all staff), announcements (HR+ can post)"],
    ]
    t = Table(seed_data, colWidths=[3*cm, 2*cm, 11*cm])
    t.setStyle(tbl_style(PRIMARY_D))
    add(t)

    # ══════════════════════════════════════════════════════════════════
    # 15. DEPLOYMENT
    # ══════════════════════════════════════════════════════════════════
    add(Paragraph("15. Deployment Guide", H2))
    add(HR())
    sp(0.2)

    add(Paragraph("Production Checklist", H3))
    checklist = [
        "Change JWT_SECRET_KEY to a random 256-bit value",
        "Set DEBUG=false in backend/.env",
        "Use strong database password — never use defaults in production",
        "Configure CORS_ORIGINS to your actual frontend domain",
        "Enable HTTPS via nginx or a cloud load balancer",
        "Set up Redis with password authentication",
        "Configure SMTP credentials for email sending",
        "Set ESCALATION_SLA_HOURS to your business SLA requirement",
        "Change all 6 demo user passwords immediately after first login",
        "Enable 2FA for all admin-level accounts",
        "Set up monitoring on /health endpoint",
        "Configure webhook URL for critical alerts",
    ]
    for c in checklist: add(Paragraph(f"☐  {c}", BULLET))

    sp(0.4)
    add(Paragraph("GitHub Repository", H3))
    add(Paragraph("https://github.com/tharamac2/tcrm", CODE))
    add(Paragraph("Latest commit on <b>main</b> branch: 7ffa302 — All features implemented, verified 200 OK.", BODY))

    sp(0.6)
    add(HR(PRIMARY, 1))
    sp(0.2)
    footer_style = ParagraphStyle("fs", fontSize=8, textColor=GRAY, alignment=TA_CENTER)
    add(Paragraph(
        f"Tharamac CRM v4.0.0 — Generated {datetime.now().strftime('%d %B %Y')} — Confidential Internal Documentation",
        footer_style
    ))

    # Build PDF
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"PDF generated: {OUTPUT}")
    size_mb = os.path.getsize(OUTPUT) / 1024 / 1024
    print(f"File size: {size_mb:.2f} MB")


if __name__ == "__main__":
    build()
