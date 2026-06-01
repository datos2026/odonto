"""ODONTO Admin Panel — Super administrador de base de datos + Presupuesto
Streamlit app con CRUD completo para 17 tablas y formulario profesional de presupuesto.
Autenticacion contra tabla User con nivel >= 2.
Ejecutar: streamlit run Administrar/admin.py
"""

import os
import sys
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

_BE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if _BE not in sys.path:
    sys.path.insert(0, _BE)

import streamlit as st
import pandas as pd
from sqlalchemy import inspect, func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash
from fpdf import FPDF

from flask import Flask as _Flask
from models import (
    Appointment, Arancel, ChangeLog, ClinicalSymbol, Configuracion,
    Consultorio, Contact, Multimedia, Mutual, Odontologo, Patient,
    Payment, Presupuesto, PresupuestoItem, ReminderLog, Tooth,
    Treatment, TreatmentCatalog, User, db,
)

# ── Flask / DB ──────────────────────────────────────────────────
app = _Flask(__name__)
DB_PATH = os.path.join(_BE, "instance", "odonto.sqlite3")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["TESTING"] = True
db.init_app(app)

with app.app_context():
    db.create_all()

# ── Catalog ─────────────────────────────────────────────────────
TABLE_REGISTRY: list[dict[str, Any]] = [
    {"model": Consultorio,      "label": "Consultorio",      "desc": "Datos del consultorio"},
    {"model": Odontologo,       "label": "Odontologo",       "desc": "Profesional dental"},
    {"model": User,             "label": "User (SuperAdmin)", "desc": "Usuarios superadmin legacy"},
    {"model": Patient,          "label": "Patient",           "desc": "Pacientes"},
    {"model": Appointment,      "label": "Appointment",       "desc": "Turnos"},
    {"model": Payment,          "label": "Payment",           "desc": "Pagos"},
    {"model": Tooth,            "label": "Tooth",             "desc": "Piezas dentales"},
    {"model": Treatment,        "label": "Treatment",         "desc": "Tratamientos"},
    {"model": Contact,          "label": "Contact",           "desc": "Contactos / agenda"},
    {"model": TreatmentCatalog, "label": "TreatmentCatalog",  "desc": "Catalogo de tratamientos"},
    {"model": ClinicalSymbol,   "label": "ClinicalSymbol",    "desc": "Simbolos clinicos del odontograma"},
    {"model": Arancel,          "label": "Arancel",           "desc": "Aranceles / honorarios"},
    {"model": Configuracion,    "label": "Configuracion",     "desc": "Config consultorio/odontologo"},
    {"model": Mutual,           "label": "Mutual",            "desc": "Mutuales / obras sociales"},
    {"model": ChangeLog,        "label": "ChangeLog",         "desc": "Auditoria de cambios"},
    {"model": ReminderLog,      "label": "ReminderLog",       "desc": "Recordatorios enviados"},
    {"model": Multimedia,       "label": "Multimedia",        "desc": "Fotos y videos pacientes"},
]

# ── Streamlit config ────────────────────────────────────────────
st.set_page_config(page_title="ODONTO Admin", page_icon="\u2695", layout="wide", initial_sidebar_state="collapsed")

# ── CSS ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    :root {
        --ink: #1a1a2e; --ink-secondary: #555; --ink-tertiary: #888;
        --surface: #fff; --surface-alt: #f5f6f8;
        --border: rgba(0,0,0,0.07);
        --brand: #1a5c7a; --brand-light: #e8f2f6;
        --success: #1a7a4a; --danger: #b33a3a;
    }
    .stApp { background: var(--surface-alt); }
    .stApp > header { display: none !important; }
    .main > .block-container { max-width: 1000px; padding: 1.5rem 2rem; }
    .main > .block-container.wide { max-width: 1400px; }

    .app-title { font-size: 1.5rem; font-weight: 600; color: var(--ink); margin-bottom: 0; }
    .app-title small { font-size: 0.85rem; font-weight: 400; color: var(--ink-tertiary); }
    .app-sub { color: var(--ink-tertiary); font-size: 0.9rem; margin: 0 0 1rem 0; }

    div[data-testid="stHorizontalBlock"] { gap: 0.3rem; }
    .stButton > button { border-radius: 6px; font-size: 0.8rem; padding: 0.25rem 0.8rem; border: 1px solid var(--border); background: var(--surface); color: var(--ink); }
    .stButton > button:hover { border-color: var(--brand); background: var(--brand-light); color: var(--brand); }

    .login-box { max-width: 380px; margin: 10vh auto; background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 2rem 2.5rem; }
    .login-box .stButton > button { width: 100%; }

    .stat-box { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 0.4rem 0.8rem; font-size: 0.82rem; color: var(--ink-secondary); display: inline-block; }

    .section-title { font-size: 0.85rem; font-weight: 600; color: var(--ink-secondary);
                     text-transform: uppercase; letter-spacing: 0.04em;
                     margin: 1rem 0 0.4rem 0; padding-bottom: 0.25rem;
                     border-bottom: 1px solid var(--border); }

    .card { background: var(--surface); border: 1px solid var(--border);
            border-radius: 8px; padding: 1rem 1.2rem; margin-bottom: 0.75rem; }

    .total-row { font-size: 1.1rem; font-weight: 700; color: var(--ink);
                 text-align: right; padding: 0.5rem 0; border-top: 2px solid var(--brand); }

    .footer-data { font-size: 0.75rem; color: var(--ink-tertiary); line-height: 1.5; }
    .footer-data strong { color: var(--ink-secondary); }

    .app-footer { text-align: center; color: var(--ink-tertiary); font-size: 0.78rem; border-top: 1px solid var(--border); padding-top: 1rem; margin-top: 2rem; }
</style>
""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════
# SESSION
# ═════════════════════════════════════════════════════════════════
def _init_state():
    for k in ("auth", "table", "edit_id", "edit_table", "show_new_form"):
        if k not in st.session_state:
            st.session_state[k] = None
    for k in ("mode", "items", "paciente_id", "pac_apellido", "pac_nombre",
              "pac_documento", "pac_telefono", "pac_direccion",
              "edit_desc", "edit_precio", "edit_detalle", "saved_id", "search_msg"):
        if k not in st.session_state:
            st.session_state[k] = None
    if st.session_state.mode is None:
        st.session_state.mode = "admin"
    if st.session_state.items is None:
        st.session_state.items = []

# ═════════════════════════════════════════════════════════════════
# AUTH
# ═════════════════════════════════════════════════════════════════
def _login(username: str, password: str) -> str | None:
    user = User.query.filter_by(nombre=username).first()
    if not user:
        return "Usuario no encontrado"
    if not check_password_hash(user.password_hash, password):
        return "Clave incorrecta"
    if user.nivel < 2:
        return "Se requiere nivel superadmin (nivel >= 2)"
    st.session_state.auth = {"id": user.id, "nombre": user.nombre, "nivel": user.nivel}
    return None

# ═════════════════════════════════════════════════════════════════
# HELPERS (Admin)
# ═════════════════════════════════════════════════════════════════
def _model_to_df(model, limit=200):
    rows = model.query.order_by(model.id.desc()).limit(limit).all()
    if not rows:
        return pd.DataFrame()
    mapper = inspect(model)
    cols = [c.name for c in mapper.columns]
    data = [{c: getattr(r, c) for c in cols} for r in rows]
    return pd.DataFrame(data)

def _apply_row(model, row: dict, pk_col="id"):
    pk_val = row.get(pk_col)
    inst = model.query.get(pk_val) if pk_val else None
    if not inst:
        inst = model()
    mapper = inspect(model)
    for c in mapper.columns.keys():
        if c == pk_col and pk_val:
            continue
        v = row.get(c)
        col_type = str(type(getattr(model, c).type))
        if v is None or (isinstance(v, float) and pd.isna(v)):
            setattr(inst, c, None)
        elif "BOOLEAN" in col_type.upper():
            setattr(inst, c, bool(v))
        elif "DATE" in col_type.upper():
            if isinstance(v, str):
                try:
                    v = datetime.strptime(v[:10], "%Y-%m-%d").date()
                except ValueError:
                    v = None
            setattr(inst, c, v)
        elif any(t in col_type.upper() for t in ("NUMERIC", "DECIMAL")):
            setattr(inst, c, Decimal(str(v)))
        elif "FLOAT" in col_type.upper():
            setattr(inst, c, float(v))
        elif "INTEGER" in col_type.upper():
            setattr(inst, c, int(v))
        elif "TEXT" in col_type.upper() or "STRING" in col_type.upper():
            setattr(inst, c, str(v) if v else "")
        else:
            setattr(inst, c, v)
    if not pk_val:
        db.session.add(inst)
    return inst

# ═════════════════════════════════════════════════════════════════
# LOGIN
# ═════════════════════════════════════════════════════════════════
def _render_login():
    st.markdown('<div class="login-box">', unsafe_allow_html=True)
    st.markdown("<h2>\u2695 ODONTO Admin</h2>", unsafe_allow_html=True)
    username = st.text_input("Usuario", placeholder="admin", key="login_user")
    password = st.text_input("Clave", type="password", placeholder="****", key="login_pass")
    if st.button("Ingresar", type="primary", use_container_width=True):
        err = _login(username, password)
        if err:
            st.error(err)
        else:
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════
# ADMIN — TABLE CRUD
# ═════════════════════════════════════════════════════════════════
def _render_table_selector(current_label):
    st.markdown("### Tablas")
    pills = st.columns(len(TABLE_REGISTRY))
    for i, t in enumerate(TABLE_REGISTRY):
        with pills[i]:
            kind = "primary" if t["label"] == current_label else "secondary"
            if st.button(t["label"], type=kind, key=f"atab_{i}", use_container_width=True):
                st.session_state.table = t["label"]
                st.session_state.edit_id = None
                st.session_state.edit_table = None
                st.session_state.show_new_form = None
                st.rerun()

def _render_new_form(model, label):
    st.markdown(f'<h3>Nuevo registro &mdash; {label}</h3>', unsafe_allow_html=True)
    mapper = inspect(model)
    cols = [c for c in mapper.columns.keys() if c != "id"]
    with st.form(key=f"new_form_{label}"):
        vals = {}
        for c in cols:
            col_type = str(type(getattr(model, c).type))
            if "BOOLEAN" in col_type.upper():
                vals[c] = st.checkbox(c.replace("_", " ").title(), key=f"nf_{label}_{c}")
            elif "DATE" in col_type.upper():
                vals[c] = st.date_input(c.replace("_", " ").title(), value=date.today(), key=f"nf_{label}_{c}")
            elif any(t in col_type.upper() for t in ("NUMERIC", "DECIMAL", "FLOAT")):
                vals[c] = st.number_input(c.replace("_", " ").title(), value=0.0, format="%.2f", key=f"nf_{label}_{c}")
            elif "INTEGER" in col_type.upper():
                vals[c] = st.number_input(c.replace("_", " ").title(), value=0, step=1, key=f"nf_{label}_{c}")
            elif "TEXT" in col_type.upper():
                vals[c] = st.text_area(c.replace("_", " ").title(), key=f"nf_{label}_{c}")
            else:
                vals[c] = st.text_input(c.replace("_", " ").title(), key=f"nf_{label}_{c}")
        c1, c2 = st.columns([1, 1])
        with c1:
            saved = st.form_submit_button("Guardar", type="primary", use_container_width=True)
        with c2:
            cancelled = st.form_submit_button("Cancelar", use_container_width=True)
        if saved:
            try:
                inst = model()
                for c, v in vals.items():
                    col_type = str(type(getattr(model, c).type))
                    if "DATE" in col_type.upper():
                        setattr(inst, c, v)
                    elif "BOOLEAN" in col_type.upper():
                        setattr(inst, c, bool(v))
                    elif any(t in col_type.upper() for t in ("NUMERIC", "DECIMAL")):
                        setattr(inst, c, Decimal(str(v)))
                    elif "FLOAT" in col_type.upper():
                        setattr(inst, c, float(v))
                    elif "INTEGER" in col_type.upper():
                        setattr(inst, c, int(v))
                    elif "TEXT" in col_type.upper() or "STRING" in col_type.upper():
                        setattr(inst, c, str(v) if v else "")
                    else:
                        setattr(inst, c, v)
                db.session.add(inst)
                db.session.commit()
                st.success("Guardado")
                st.session_state.show_new_form = None
                st.rerun()
            except Exception as e:
                db.session.rollback()
                st.error(f"Error: {e}")
        if cancelled:
            st.session_state.show_new_form = None
            st.rerun()

def _render_crud(entry):
    model = entry["model"]
    label = entry["label"]
    desc = entry["desc"]

    st.markdown(
        f'<h2 style="font-size:1.2rem;font-weight:600;">{label}</h2>'
        f'<p style="color:#888;font-size:0.85rem;margin:-0.25rem 0 0.75rem 0;">{desc}</p>',
        unsafe_allow_html=True,
    )

    mapper = inspect(model)
    pk_col = mapper.primary_key[0].name

    col1, col2, col3 = st.columns([1.2, 5, 1.5])
    with col1:
        if st.button("+ Nuevo", type="primary", use_container_width=True, key=f"btn_new_{label}"):
            st.session_state.show_new_form = label
            st.rerun()
    with col3:
        st.markdown(
            f'<span class="stat-box">{model.query.count()} registros</span>',
            unsafe_allow_html=True,
        )

    if st.session_state.get("show_new_form") == label:
        _render_new_form(model, label)
        return

    df = _model_to_df(model, limit=500)
    if df.empty:
        st.info("No hay registros.")
        return

    edited = st.data_editor(
        df, key=f"editor_{label}", use_container_width=True, hide_index=True,
        num_rows="dynamic",
        column_config={
            "id": st.column_config.NumberColumn("id", disabled=True, width="small"),
            "password_hash": st.column_config.TextColumn("password_hash", width="medium"),
        },
    )

    if st.button("Guardar cambios", type="primary", key=f"save_{label}", use_container_width=True):
        try:
            orig_ids = set(int(i) for i in df[pk_col] if pd.notna(i))
            new_ids = set(int(i) for i in edited[pk_col] if pd.notna(i))
            for oid in orig_ids - new_ids:
                inst = model.query.get(int(oid))
                if inst:
                    db.session.delete(inst)
            for _, row in edited.iterrows():
                _apply_row(model, row.where(pd.notna(row), None).to_dict(), pk_col)
            db.session.commit()
            st.success("Cambios guardados")
            st.rerun()
        except Exception as e:
            db.session.rollback()
            st.error(f"Error al guardar: {e}")

# ═════════════════════════════════════════════════════════════════
# PRESUPUESTO — HELPERS
# ═════════════════════════════════════════════════════════════════
def _dec(v) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def _fmt(v) -> str:
    if v is None:
        return "$0,00"
    d = _dec(v)
    return f"${d:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _presupuesto_reset():
    for k in ("items", "paciente_id", "pac_apellido", "pac_nombre",
              "pac_documento", "pac_telefono", "pac_direccion",
              "edit_desc", "edit_precio", "edit_detalle", "saved_id", "search_msg"):
        st.session_state[k] = None
    st.session_state.items = []

def _get_consultorio():
    return Consultorio.query.filter_by(activo=True).first()

def _get_odontologo(cid: int):
    return Odontologo.query.filter_by(consultorio_id=cid, activo=True).first()

# ═════════════════════════════════════════════════════════════════
# PRESUPUESTO — PDF
# ═════════════════════════════════════════════════════════════════
def _generar_pdf(p: Presupuesto, consultorio: Consultorio, odontologo: Odontologo) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.add_page()

    ML, MR, PW = 18, 18, 210
    CW = PW - ML - MR

    BRAND = (26, 92, 122)
    GRAY = (100, 100, 100)
    WHITE = (255, 255, 255)

    pdf.set_fill_color(*BRAND)
    pdf.rect(0, 0, PW, 6, style="F")

    pdf.set_y(12)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*BRAND)
    pdf.cell(120, 6, (consultorio.nombre if consultorio else "CONSULTORIO").upper(),
             new_x="LMARGIN", new_y="TOP")
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(CW - 120, 6, f"Presupuesto N° {p.numero}  |  {p.fecha_creacion.strftime('%d/%m/%Y %H:%M')}",
             new_x="LMARGIN", new_y="NEXT", align="R")
    pdf.set_draw_color(*BRAND)
    pdf.set_line_width(0.4)
    pdf.line(ML, pdf.get_y(), PW - MR, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 8, "PRESUPUESTO ODONTOLOGICO", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(2)

    pdf.set_fill_color(*BRAND)
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(CW, 5, "DATOS", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    nombre = f"{p.paciente_apellido.upper()}, {p.paciente_nombre.upper()}".strip(", ")
    if not nombre:
        nombre = "(no indicado)"
    lines = [
        f"Apellido y Nombre: {nombre}",
        f"Documento: {p.paciente_documento or '(no indicado)'}          Telefono: {p.paciente_telefono or '(no indicado)'}",
    ]
    if p.paciente_direccion:
        lines.append(f"Domicilio: {p.paciente_direccion}")
    for line in lines:
        pdf.cell(0, 4.5, line, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    pdf.set_fill_color(*BRAND)
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 8)
    col_w = [16, 70, 24, CW - 16 - 70 - 24]
    headers = ["CODIGO", "DESCRIPCION", "PRECIO", "DETALLE"]
    pdf.set_x(ML)
    for i, h in enumerate(headers):
        pdf.cell(col_w[i], 5, h, border=1, fill=True, align="C" if i in (0, 2) else "L")
    pdf.ln()

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 8)
    fill = False
    for item in p.items:
        pdf.set_fill_color(245, 246, 248)
        pdf.set_x(ML)
        pdf.cell(col_w[0], 5.5, item.codigo, border=1, align="C", fill=fill)
        pdf.cell(col_w[1], 5.5, item.descripcion[:60], border=1, fill=fill)
        pdf.cell(col_w[2], 5.5, _fmt(item.precio), border=1, align="R", fill=fill)
        pdf.cell(col_w[3], 5.5, item.detalle[:40], border=1, fill=fill)
        pdf.ln()
        fill = not fill

    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*BRAND)
    pdf.cell(CW, 7, f"TOTAL: {_fmt(p.total)}", new_x="LMARGIN", new_y="NEXT", align="R")
    pdf.ln(2)

    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 4, f"Validez del presupuesto: {p.validez}", new_x="LMARGIN", new_y="NEXT")
    if p.notas.strip():
        pdf.ln(2)
        pdf.cell(0, 4, f"Notas: {p.notas}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_draw_color(*BRAND)
    pdf.set_line_width(0.3)
    pdf.line(ML, pdf.get_y(), PW - MR, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4, "DATOS DEL CONSULTORIO", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GRAY)
    if consultorio:
        for text in filter(None, [
            f"Dir: {consultorio.direccion}, {consultorio.localidad}, {consultorio.provincia}" if consultorio.direccion else None,
            f"Tel: {consultorio.telefono}" if consultorio.telefono else None,
            f"Email: {consultorio.email}" if consultorio.email else None,
            f"CUIT: {consultorio.cuil_cuit}" if consultorio.cuil_cuit else None,
        ]):
            pdf.cell(0, 3.5, text, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4, "PROFESIONAL", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GRAY)
    if odontologo:
        for text in filter(None, [
            f"Odontologo: {odontologo.nombre}",
            f"CUIT: {odontologo.cuil_cuit}" if odontologo.cuil_cuit else None,
            f"Tel: {odontologo.telefono}" if odontologo.telefono else None,
            f"Email: {odontologo.email}" if odontologo.email else None,
        ]):
            pdf.cell(0, 3.5, text, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_draw_color(*GRAY)
    pdf.line(ML, pdf.get_y(), ML + 50, pdf.get_y())
    pdf.ln(1)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 3, "Firma del profesional", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.cell(0, 3, "Documento generado electronicamente.", new_x="LMARGIN", new_y="NEXT", align="C")

    return bytes(pdf.output())

# ═════════════════════════════════════════════════════════════════
# PRESUPUESTO — FORMULARIO
# ═════════════════════════════════════════════════════════════════
def _render_presupuesto():
    consultorio = _get_consultorio()
    odontologo = _get_odontologo(consultorio.id if consultorio else None)
    c_name = consultorio.nombre if consultorio else "CONSULTORIO"

    # Header
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:1rem;margin-bottom:1rem;'
        f'padding-bottom:0.5rem;border-bottom:2px solid #1a5c7a;">'
        f'  <div style="font-size:1.4rem;font-weight:700;color:#1a5c7a;">{c_name}</div>'
        f'  <div style="font-size:0.78rem;color:#888;">Presupuesto Odontologico</div>'
        f'  <div style="margin-left:auto;font-size:0.82rem;color:#555;">{datetime.now().strftime("%d/%m/%Y %H:%M")}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Mensaje de guardado exitoso
    if st.session_state.saved_id:
        st.success(f"Presupuesto guardado correctamente (N° {st.session_state.saved_id})")
        if st.button("\u2716 Cerrar", key="close_saved"):
            _presupuesto_reset()
            st.rerun()

    # ── DATOS DE LA PERSONA ──
    st.markdown('<div class="section-title">Datos <span style="font-weight:400;color:#888;">(opcional — quien solicita el presupuesto)</span></div>',
                unsafe_allow_html=True)

    col_a, col_nm, col_d = st.columns(3)
    with col_a:
        st.session_state.pac_apellido = st.text_input("Apellido",
            value=st.session_state.pac_apellido or "", key="bp_apellido")
    with col_nm:
        st.session_state.pac_nombre = st.text_input("Nombre",
            value=st.session_state.pac_nombre or "", key="bp_nombre")
    with col_d:
        st.session_state.pac_documento = st.text_input("Documento",
            value=st.session_state.pac_documento or "", key="bp_doc")

    col_t, col_dr = st.columns(2)
    with col_t:
        st.session_state.pac_telefono = st.text_input("Telefono",
            value=st.session_state.pac_telefono or "", key="bp_tel")
    with col_dr:
        st.session_state.pac_direccion = st.text_input("Direccion",
            value=st.session_state.pac_direccion or "", key="bp_dir")

    if st.session_state.search_msg:
        if st.session_state.search_msg.startswith("OK"):
            st.success(st.session_state.search_msg)
        else:
            st.warning(st.session_state.search_msg)
        st.session_state.search_msg = None

    st.caption("Complete los campos manualmente. Si la persona ya es paciente, use la busqueda por numero para auto-completar.")
    with st.expander("Buscar paciente existente"):
        col_n, col_b = st.columns([3, 1])
        with col_n:
            nro = st.number_input("N° Paciente", min_value=0, step=1, key="bp_nro")
        with col_b:
            st.write("&nbsp;")
            if st.button("Buscar", key="bp_buscar", use_container_width=True):
                pac = Patient.query.filter_by(legacy_number=int(nro)).first()
                if pac:
                    st.session_state.paciente_id = pac.id
                    for attr, field in [("last_name","pac_apellido"),("first_name","pac_nombre"),
                                        ("document_number","pac_documento"),("phone","pac_telefono"),
                                        ("address","pac_direccion")]:
                        st.session_state[field] = getattr(pac, attr)
                    st.session_state.search_msg = f"OK Datos cargados desde: {pac.last_name}, {pac.first_name}"
                else:
                    st.session_state.search_msg = f"ERROR No se encontro paciente N° {int(nro)}"
                st.rerun()

    notas = st.text_area("Notas / observaciones", key="bp_notas", placeholder="Notas adicionales...")

    # ── ITEMS ──
    st.markdown('<div class="section-title">Items del presupuesto</div>', unsafe_allow_html=True)

    if st.session_state.items:
        df = pd.DataFrame(st.session_state.items)
        st.dataframe(df[["codigo","descripcion","precio","detalle"]].rename(
            columns={"codigo":"Cod.","descripcion":"Descripcion","precio":"Precio","detalle":"Detalle"}),
            use_container_width=True, hide_index=True)

        # Delete buttons (2 per row)
        cols = st.columns(4)
        for i, item in enumerate(st.session_state.items):
            with cols[i % 4]:
                if st.button(f"X {item['codigo']}", key=f"bpd_{i}", use_container_width=True):
                    st.session_state.items.pop(i)
                    st.rerun()

        total = sum(Decimal(str(i["precio"])) for i in st.session_state.items)
        st.markdown(f'<div class="total-row">Total: {_fmt(total)}</div>', unsafe_allow_html=True)
    else:
        st.info("No hay items. Agregue usando el formulario de abajo.")
        st.markdown(f'<div class="total-row">Total: {_fmt(0)}</div>', unsafe_allow_html=True)

    # ── AGREGAR ITEM ──
    st.markdown("### Agregar item")
    with st.container(border=True):
        col_c, col_bc = st.columns([3, 1])
        with col_c:
            codigo = st.text_input("Codigo de trabajo", key="bp_codigo",
                placeholder="Ej: 01.01, o 999999 para generico")
        with col_bc:
            st.write("&nbsp;")
            if st.button("Buscar codigo", key="bp_buscar_code", use_container_width=True):
                a = Arancel.query.filter_by(codigo=codigo.strip()).first()
                if a:
                    st.session_state.edit_desc = a.descripcion
                    st.session_state.edit_precio = float(a.importe)
                else:
                    t = TreatmentCatalog.query.filter_by(code=codigo.strip()).first()
                    st.session_state.edit_desc = t.name if t else codigo.strip()
                    st.session_state.edit_precio = 0.0
                st.rerun()

        col_d, col_p, col_det = st.columns([3, 1, 3])
        with col_d:
            desc = st.text_input("Descripcion", key="bp_desc",
                value=st.session_state.edit_desc or "")
        with col_p:
            precio = st.number_input("Precio $", key="bp_precio",
                value=float(st.session_state.edit_precio or 0.0), format="%.2f", step=100.0)
        with col_det:
            detalle = st.text_input("Detalle", key="bp_detalle",
                value=st.session_state.edit_detalle or "")

        if st.button("+ Agregar item", type="primary", key="bp_add", use_container_width=True):
            if not desc.strip():
                st.warning("La descripcion no puede estar vacia")
            else:
                st.session_state.items.append({
                    "codigo": codigo.strip() or "999999",
                    "descripcion": desc.strip(),
                    "precio": float(precio),
                    "detalle": detalle.strip(),
                })
                for k in ("edit_codigo","edit_desc","edit_precio","edit_detalle"):
                    st.session_state[k] = None
                st.rerun()

    # ── ACCIONES ──
    st.markdown('<div class="section-title">Acciones</div>', unsafe_allow_html=True)
    col_s, col_pdf, col_lim, _ = st.columns([1.5, 1.5, 1.5, 4])
    with col_s:
        if st.button("Guardar Presupuesto", type="primary", key="bp_guardar", use_container_width=True):
            if not st.session_state.items:
                st.warning("Agregue al menos un item al presupuesto")
            else:
                try:
                    with app.app_context():
                        ultimo = db.session.query(func.max(Presupuesto.numero)).scalar() or 0
                        cid = consultorio.id if consultorio else 1
                        oid = odontologo.id if odontologo else 1
                        total = sum(Decimal(str(i["precio"])) for i in st.session_state.items)
                        p = Presupuesto(
                            consultorio_id=cid, odontologo_id=oid,
                            patient_id=st.session_state.paciente_id,
                            numero=ultimo + 1, validez="30 dias",
                            total=_dec(total), notas=notas.strip(),
                            paciente_apellido=(st.session_state.pac_apellido or "").strip(),
                            paciente_nombre=(st.session_state.pac_nombre or "").strip(),
                            paciente_documento=(st.session_state.pac_documento or "").strip(),
                            paciente_telefono=(st.session_state.pac_telefono or "").strip(),
                            paciente_direccion=(st.session_state.pac_direccion or "").strip(),
                        )
                        db.session.add(p)
                        db.session.flush()
                        for idx, item in enumerate(st.session_state.items):
                            db.session.add(PresupuestoItem(
                                presupuesto_id=p.id, codigo=item["codigo"],
                                descripcion=item["descripcion"],
                                precio=_dec(item["precio"]),
                                detalle=item.get("detalle",""), orden=idx,
                            ))
                        db.session.commit()
                        st.session_state.saved_id = p.numero
                        st.session_state.items = []
                        st.rerun()
                except Exception as e:
                    db.session.rollback()
                    st.error(f"Error al guardar: {e}")

    with col_pdf:
        if st.button("Ver PDF", key="bp_pdf", use_container_width=True):
            if not st.session_state.items:
                st.warning("Agregue al menos un item")
            else:
                try:
                    with app.app_context():
                        ultimo = db.session.query(func.max(Presupuesto.numero)).scalar() or 0
                        cid = consultorio.id if consultorio else 1
                        oid = odontologo.id if odontologo else 1
                        total = sum(Decimal(str(i["precio"])) for i in st.session_state.items)
                        temp = Presupuesto(
                            id=0, consultorio_id=cid, odontologo_id=oid,
                            patient_id=st.session_state.paciente_id,
                            numero=ultimo + 1, total=_dec(total),
                            paciente_apellido=(st.session_state.pac_apellido or "").strip(),
                            paciente_nombre=(st.session_state.pac_nombre or "").strip(),
                            paciente_documento=(st.session_state.pac_documento or "").strip(),
                            paciente_telefono=(st.session_state.pac_telefono or "").strip(),
                            paciente_direccion=(st.session_state.pac_direccion or "").strip(),
                            validez="30 dias", notas=notas.strip(),
                            fecha_creacion=datetime.utcnow(),
                        )
                        temp.items = []
                        for idx, item in enumerate(st.session_state.items):
                            temp.items.append(PresupuestoItem(
                                id=idx, presupuesto_id=0, codigo=item["codigo"],
                                descripcion=item["descripcion"],
                                precio=_dec(item["precio"]),
                                detalle=item.get("detalle",""), orden=idx,
                            ))
                        pdf_bytes = _generar_pdf(temp, consultorio, odontologo)
                        st.download_button(
                            label="Descargar PDF",
                            data=pdf_bytes,
                            file_name=f"presupuesto_{temp.numero}.pdf",
                            mime="application/pdf", key="dl_pdf",
                        )
                except Exception as e:
                    st.error(f"Error al generar PDF: {e}")

    with col_lim:
        if st.button("Limpiar", key="bp_limpiar", use_container_width=True):
            _presupuesto_reset()
            st.rerun()

    # ── FOOTER ──
    st.markdown('<div class="section-title">Datos del consultorio y profesional</div>', unsafe_allow_html=True)
    st.markdown('<div class="card footer-data">', unsafe_allow_html=True)
    if consultorio:
        st.markdown(
            f"<strong>{consultorio.nombre}</strong><br>"
            f"{consultorio.direccion}, {consultorio.localidad}, {consultorio.provincia}<br>"
            f"Tel: {consultorio.telefono} &nbsp;|&nbsp; Email: {consultorio.email}<br>"
            f"CUIT: {consultorio.cuil_cuit}",
            unsafe_allow_html=True,
        )
    if odontologo:
        st.markdown(
            f"<br><strong>Profesional:</strong> {odontologo.nombre}"
            f" &nbsp;|&nbsp; CUIT: {odontologo.cuil_cuit}"
            f" &nbsp;|&nbsp; Tel: {odontologo.telefono}"
            f" &nbsp;|&nbsp; Email: {odontologo.email}",
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════
# PRESUPUESTO — HISTORIAL
# ═════════════════════════════════════════════════════════════════
def _render_historial():
    st.markdown('<h1 style="font-size:1.4rem;">Presupuestos guardados</h1>', unsafe_allow_html=True)

    with app.app_context():
        presupuestos = Presupuesto.query.order_by(Presupuesto.fecha_creacion.desc()).limit(100).all()

    if not presupuestos:
        st.info("No hay presupuestos guardados.")
        return

    st.markdown(f"Total: {len(presupuestos)} presupuestos")

    for p in presupuestos:
        with st.container(border=True):
            col_l, col_r, col_a = st.columns([2, 1, 1])
            with col_l:
                st.markdown(f"**N° {p.numero}** &mdash; {p.paciente_apellido}, {p.paciente_nombre}")
                st.caption(p.fecha_creacion.strftime("%d/%m/%Y %H:%M"))
            with col_r:
                st.markdown(f"**{_fmt(p.total)}**")
            with col_a:
                if st.button("Ver PDF", key=f"hpdf_{p.id}", use_container_width=True):
                    with app.app_context():
                        c = Consultorio.query.get(p.consultorio_id) or _get_consultorio()
                        o = Odontologo.query.get(p.odontologo_id) or _get_odontologo(p.consultorio_id)
                        p2 = Presupuesto.query.get(p.id)
                        pdf_bytes = _generar_pdf(p2, c, o)
                        st.download_button(
                            label="Descargar", data=pdf_bytes,
                            file_name=f"presupuesto_{p.numero}.pdf",
                            mime="application/pdf", key=f"dl_h_{p.id}",
                        )

# ═════════════════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════════════════
def main():
    _init_state()

    if st.session_state.auth is None:
        _render_login()
        return

    auth = st.session_state.auth

    # ── Sidebar ──
    with st.sidebar:
        st.markdown(f"**{auth['nombre']}** &middot; nivel {auth['nivel']}")
        st.divider()

        if st.button("\u2695 Admin DB", type="primary" if st.session_state.mode == "admin" else "secondary",
                     use_container_width=True, key="nav_admin"):
            st.session_state.mode = "admin"
            st.rerun()

        if st.button("\u2630 Presupuesto", type="primary" if st.session_state.mode == "presupuesto" else "secondary",
                     use_container_width=True, key="nav_presup"):
            st.session_state.mode = "presupuesto"
            st.rerun()

        if st.session_state.mode == "presupuesto":
            if st.button("\u2630 Historial", type="primary" if st.session_state.page == "historial" else "secondary",
                         use_container_width=True, key="nav_hist"):
                st.session_state.page = "historial"
                st.rerun()
            if st.button("+ Nuevo", type="primary" if st.session_state.page != "historial" else "secondary",
                         use_container_width=True, key="nav_nuevo"):
                st.session_state.page = "nuevo"
                st.rerun()

        st.divider()
        if st.button("\u2716 Cerrar sesion", use_container_width=True):
            for k in ("auth", "table", "edit_id", "edit_table", "show_new_form",
                      "mode", "items", "page"):
                st.session_state[k] = None
            st.rerun()

    # ── Header ──
    st.markdown(
        f'<div class="app-title">\u2695 ODONTO Admin '
        f'<small>{auth["nombre"]} &middot; nivel {auth["nivel"]}</small></div>',
        unsafe_allow_html=True,
    )

    # ── Dispatch ──
    if st.session_state.mode == "admin":
        st.markdown('<p class="app-sub">Panel de administracion &mdash; 17 tablas &middot; CRUD completo</p>',
                    unsafe_allow_html=True)
        _render_table_selector(st.session_state.table)
        if st.session_state.table:
            entry = next((t for t in TABLE_REGISTRY if t["label"] == st.session_state.table), None)
            if entry:
                _render_crud(entry)

    elif st.session_state.mode == "presupuesto":
        st.markdown('<p class="app-sub">Formulario profesional de presupuesto odontologico &mdash; guarda y genera PDF</p>',
                    unsafe_allow_html=True)
        if st.session_state.page == "historial":
            _render_historial()
        else:
            _render_presupuesto()

    # ── Footer ──
    st.markdown(
        f'<div class="app-footer">ODONTO Admin &mdash; {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    with app.app_context():
        main()
