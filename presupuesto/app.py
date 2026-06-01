"""ODONTO Presupuesto — Formulario profesional de presupuesto odontologico
Genera PDF, guarda en DB, consulta historial.
Ejecutar: streamlit run presupuesto/app.py
"""

import os, sys, io, tempfile
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

_BE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if _BE not in sys.path:
    sys.path.insert(0, _BE)

import streamlit as st
import pandas as pd
from flask import Flask as _Flask
from sqlalchemy import func
from fpdf import FPDF

from models import (
    Consultorio, Odontologo, Patient, Arancel, TreatmentCatalog,
    Presupuesto, PresupuestoItem, db,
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

# ── Page config ─────────────────────────────────────────────────
st.set_page_config(
    page_title="ODONTO Presupuesto",
    page_icon="\u2695",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═════════════════════════════════════════════════════════════════
# CSS — estilo profesional tipo formulario impreso
# ═════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    :root {
        --ink: #1a1a2e;
        --ink-secondary: #555;
        --ink-tertiary: #888;
        --surface: #fff;
        --surface-alt: #f5f6f8;
        --border: rgba(0,0,0,0.08);
        --brand: #1a5c7a;
        --brand-light: #e8f2f6;
        --success: #1a7a4a;
        --danger: #b33a3a;
    }
    .stApp { background: var(--surface-alt); }
    .stApp > header { display: none !important; }
    .main > .block-container { max-width: 1000px; padding: 1.5rem 2rem; }

    .doc-header { display: flex; align-items: center; gap: 1.2rem;
                  margin-bottom: 1.2rem; padding-bottom: 0.8rem;
                  border-bottom: 2px solid var(--brand); }
    .doc-header .logo-area { width: 64px; height: 64px; background: var(--brand-light);
                             border-radius: 8px; display: flex; align-items: center;
                             justify-content: center; font-size: 2rem; color: var(--brand);
                             flex-shrink: 0; }
    .doc-header .title-area h1 { margin: 0; font-size: 1.5rem; font-weight: 700; color: var(--ink); }
    .doc-header .title-area .sub { font-size: 0.78rem; color: var(--ink-tertiary); }
    .doc-header .badge { margin-left: auto; text-align: right; }
    .doc-header .badge .num { font-size: 1.2rem; font-weight: 700; color: var(--brand); }
    .doc-header .badge .date { font-size: 0.78rem; color: var(--ink-tertiary); }

    .section-title { font-size: 0.85rem; font-weight: 600; color: var(--ink-secondary);
                     text-transform: uppercase; letter-spacing: 0.04em;
                     margin: 1rem 0 0.4rem 0; padding-bottom: 0.25rem;
                     border-bottom: 1px solid var(--border); }

    .card { background: var(--surface); border: 1px solid var(--border);
            border-radius: 8px; padding: 1rem 1.2rem; margin-bottom: 0.75rem; }

    table.item-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
    table.item-table th { background: var(--brand); color: #fff; font-weight: 600;
                          padding: 0.35rem 0.5rem; text-align: left;
                          font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.03em; }
    table.item-table td { padding: 0.3rem 0.5rem; border-bottom: 1px solid var(--border); }
    table.item-table tr:nth-child(even) td { background: var(--surface-alt); }
    table.item-table .code-cell { font-family: 'Consolas', monospace; font-size: 0.78rem; }
    table.item-table .price-cell { text-align: right; font-family: 'Consolas', monospace; }
    table.item-table .del-cell { text-align: center; width: 2rem; }
    table.item-table .del-cell button { background: none; border: none; color: var(--danger);
                                        cursor: pointer; font-size: 1rem; padding: 0; }
    table.item-table .del-cell button:hover { color: #8a2222; }

    .total-row { font-size: 1.1rem; font-weight: 700; color: var(--ink);
                 text-align: right; padding: 0.5rem 0; border-top: 2px solid var(--brand); }

    .footer-data { font-size: 0.75rem; color: var(--ink-tertiary); line-height: 1.5; }
    .footer-data strong { color: var(--ink-secondary); }

    .stButton > button { border-radius: 6px; font-size: 0.82rem; }
    .stTextInput > div, .stNumberInput > div, .stDateInput > div {
        border: 1px solid var(--border) !important; border-radius: 6px !important; }

    div[data-testid="stForm"] { border: none; padding: 0; background: none; }

    .hist-card { background: var(--surface); border: 1px solid var(--border);
                 border-radius: 8px; padding: 0.8rem 1rem; margin-bottom: 0.5rem;
                 display: flex; justify-content: space-between; align-items: center; }
    .hist-card .h-left { font-size: 0.85rem; }
    .hist-card .h-left .h-num { font-weight: 700; color: var(--brand); }
    .hist-card .h-left .h-name { color: var(--ink); }
    .hist-card .h-left .h-date { color: var(--ink-tertiary); font-size: 0.75rem; }
    .hist-card .h-right { font-weight: 700; color: var(--ink); }

    .stAlert { border-radius: 6px; font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════
# HELPERS
# ═════════════════════════════════════════════════════════════════
def _decimal(v) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def _fmt(v) -> str:
    """Formatea numero con separador de miles argentino."""
    if v is None:
        return "$0,00"
    d = _decimal(v)
    return f"${d:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def _today() -> str:
    return datetime.now().strftime("%d/%m/%Y %H:%M")

def _init_state():
    ks = ["page", "items", "edit_codigo", "edit_desc", "edit_precio",
          "edit_detalle", "paciente_id", "pac_apellido", "pac_nombre",
          "pac_documento", "pac_telefono", "pac_direccion",
          "saved_id", "search_msg"]
    for k in ks:
        if k not in st.session_state:
            st.session_state[k] = None
    if st.session_state.items is None:
        st.session_state.items = []
    if st.session_state.page is None:
        st.session_state.page = "nuevo"

def _reset_form():
    st.session_state.items = []
    st.session_state.paciente_id = None
    st.session_state.pac_apellido = ""
    st.session_state.pac_nombre = ""
    st.session_state.pac_documento = ""
    st.session_state.pac_telefono = ""
    st.session_state.pac_direccion = ""
    st.session_state.saved_id = None
    st.session_state.search_msg = None

# ═════════════════════════════════════════════════════════════════
# CONSULTORIO / ODONTOLOGO — tomar primero activo
# ═════════════════════════════════════════════════════════════════
def _get_consultorio():
    return Consultorio.query.filter_by(activo=True).first()

def _get_odontologo(consultorio_id: int):
    return Odontologo.query.filter_by(consultorio_id=consultorio_id, activo=True).first()

# ═════════════════════════════════════════════════════════════════
# BUSQUEDAS
# ═════════════════════════════════════════════════════════════════
def _buscar_paciente(numero: int):
    return Patient.query.filter_by(legacy_number=numero).first()

def _buscar_arancel(codigo: str):
    return Arancel.query.filter_by(codigo=codigo).first()

def _buscar_catalogo(codigo: str):
    return TreatmentCatalog.query.filter_by(code=codigo).first()

# ═════════════════════════════════════════════════════════════════
# PDF GENERATION
# ═════════════════════════════════════════════════════════════════
def _generar_pdf(presupuesto: Presupuesto, consultorio: Consultorio, odontologo: Odontologo) -> bytes:
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.add_page()

    MARGIN_L = 18
    MARGIN_R = 18
    PAGE_W = 210
    CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R
    col1_w = 120
    col2_w = CONTENT_W - col1_w

    # ── COLORS ──
    BRAND = (26, 92, 122)
    GRAY = (100, 100, 100)
    LIGHT_GRAY = (230, 230, 230)
    WHITE = (255, 255, 255)

    # ── HEADER ──
    # Barra superior
    pdf.set_fill_color(*BRAND)
    pdf.rect(0, 0, PAGE_W, 6, style="F")

    # Logo placeholder + nombre consultorio
    pdf.set_y(12)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*BRAND)
    if consultorio and consultorio.nombre:
        pdf.cell(col1_w, 6, consultorio.nombre.upper(), new_x="LMARGIN", new_y="TOP")
    else:
        pdf.cell(col1_w, 6, "CONSULTORIO ODONTOLOGICO", new_x="LMARGIN", new_y="TOP")

    # Número y fecha
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(col2_w, 6, f"Presupuesto N° {presupuesto.numero}  |  {presupuesto.fecha_creacion.strftime('%d/%m/%Y %H:%M')}",
             new_x="LMARGIN", new_y="NEXT", align="R")

    # Línea separadora
    pdf.set_draw_color(*BRAND)
    pdf.set_line_width(0.4)
    pdf.line(MARGIN_L, pdf.get_y(), PAGE_W - MARGIN_R, pdf.get_y())
    pdf.ln(3)

    # ── TITLE ──
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 8, "PRESUPUESTO ODONTOLOGICO", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(2)

    # ── DATOS DE LA PERSONA ──
    pdf.set_fill_color(*BRAND)
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(CONTENT_W, 5, "DATOS", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    nombre = f"{presupuesto.paciente_apellido.upper()}, {presupuesto.paciente_nombre.upper()}".strip(", ")
    if not nombre:
        nombre = "(no indicado)"
    paciente_lines = [
        f"Apellido y Nombre: {nombre}",
        f"Documento: {presupuesto.paciente_documento or '(no indicado)'}          Telefono: {presupuesto.paciente_telefono or '(no indicado)'}",
    ]
    if presupuesto.paciente_direccion:
        paciente_lines.append(f"Domicilio: {presupuesto.paciente_direccion}")

    for line in paciente_lines:
        pdf.cell(0, 4.5, line, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # ── TABLA DE ITEMS ──
    pdf.set_fill_color(*BRAND)
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 8)
    # Header row
    col_w = [16, 70, 24, CONTENT_W - 16 - 70 - 24]
    headers = ["CODIGO", "DESCRIPCION", "PRECIO", "DETALLE"]
    x_start = MARGIN_L
    pdf.set_x(x_start)
    for i, h in enumerate(headers):
        pdf.cell(col_w[i], 5, h, border=1, fill=True, align="C" if i in (0, 2) else "L")
    pdf.ln()

    # Items
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 8)
    fill = False
    for item in presupuesto.items:
        pdf.set_fill_color(245, 246, 248)
        pdf.set_x(x_start)
        pdf.cell(col_w[0], 5.5, item.codigo, border=1, align="C", fill=fill)
        pdf.cell(col_w[1], 5.5, item.descripcion[:60], border=1, fill=fill)
        pdf.cell(col_w[2], 5.5, _fmt(item.precio), border=1, align="R", fill=fill)
        pdf.cell(col_w[3], 5.5, item.detalle[:40], border=1, fill=fill)
        pdf.ln()
        fill = not fill

    # ── TOTAL ──
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*BRAND)
    pdf.cell(CONTENT_W, 7, f"TOTAL: {_fmt(presupuesto.total)}",
             new_x="LMARGIN", new_y="NEXT", align="R")
    pdf.ln(2)

    # Validez
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 4, f"Validez del presupuesto: {presupuesto.validez}", new_x="LMARGIN", new_y="NEXT")

    # Notas
    if presupuesto.notas.strip():
        pdf.ln(2)
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*GRAY)
        pdf.cell(0, 4, f"Notas: {presupuesto.notas}", new_x="LMARGIN", new_y="NEXT")

    # ── FOOTER — datos del consultorio y odontologo ──
    pdf.ln(4)
    pdf.set_draw_color(*BRAND)
    pdf.set_line_width(0.3)
    pdf.line(MARGIN_L, pdf.get_y(), PAGE_W - MARGIN_R, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4, "DATOS DEL CONSULTORIO", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GRAY)

    # Consultorio details
    if consultorio:
        cons_lines = []
        if consultorio.direccion:
            cons_lines.append(f"Dir: {consultorio.direccion}, {consultorio.localidad}, {consultorio.provincia}")
        if consultorio.telefono:
            cons_lines.append(f"Tel: {consultorio.telefono}")
        if consultorio.email:
            cons_lines.append(f"Email: {consultorio.email}")
        if consultorio.cuil_cuit:
            cons_lines.append(f"CUIT: {consultorio.cuil_cuit}")
        for line in cons_lines:
            pdf.cell(0, 3.5, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4, "PROFESIONAL", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GRAY)
    if odontologo:
        od_lines = []
        od_lines.append(f"Odontologo: {odontologo.nombre}")
        if odontologo.cuil_cuit:
            od_lines.append(f"CUIT: {odontologo.cuil_cuit}")
        if odontologo.telefono:
            od_lines.append(f"Tel: {odontologo.telefono}")
        if odontologo.email:
            od_lines.append(f"Email: {odontologo.email}")
        for line in od_lines:
            pdf.cell(0, 3.5, line, new_x="LMARGIN", new_y="NEXT")

    # Firma
    pdf.ln(6)
    pdf.set_draw_color(*LIGHT_GRAY)
    pdf.line(MARGIN_L, pdf.get_y(), MARGIN_L + 50, pdf.get_y())
    pdf.ln(1)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 3, "Firma del profesional", new_x="LMARGIN", new_y="NEXT")

    # Pie de pagina
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 6)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 3, "Documento generado electronicamente.", new_x="LMARGIN", new_y="NEXT", align="C")

    return bytes(pdf.output())

# ═════════════════════════════════════════════════════════════════
# PAGINA: NUEVO PRESUPUESTO
# ═════════════════════════════════════════════════════════════════
def _page_nuevo():
    consultorio = _get_consultorio()
    odontologo = _get_odontologo(consultorio.id if consultorio else None)

    # ── Header ──
    c_name = consultorio.nombre if consultorio else "CONSULTORIO"
    st.markdown(
        f'<div class="doc-header">'
        f'  <div class="logo-area">\u2695</div>'
        f'  <div class="title-area">'
        f'    <h1>{c_name}</h1>'
        f'    <div class="sub">Presupuesto Odontologico &mdash; Formulario profesional</div>'
        f'  </div>'
        f'  <div class="badge">'
        f'    <div class="num">{_today()}</div>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Mensaje de guardado exitoso
    if st.session_state.saved_id:
        st.success(f"Presupuesto guardado correctamente (N° {st.session_state.saved_id})")
        if st.button("\u2716 Cerrar", key="close_saved"):
            _reset_form()
            st.rerun()

    # ── DATOS DE LA PERSONA (completamente opcional) ──
    st.markdown('<div class="section-title">Datos <span style="font-weight:400;color:#888;">(opcional — quien solicita el presupuesto)</span></div>',
                unsafe_allow_html=True)

    col_a, col_nm, col_d = st.columns(3)
    with col_a:
        st.session_state.pac_apellido = st.text_input(
            "Apellido", value=st.session_state.pac_apellido or "",
            key="inp_apellido")
    with col_nm:
        st.session_state.pac_nombre = st.text_input(
            "Nombre", value=st.session_state.pac_nombre or "",
            key="inp_nombre")
    with col_d:
        st.session_state.pac_documento = st.text_input(
            "Documento", value=st.session_state.pac_documento or "",
            key="inp_doc")

    col_t, col_dr = st.columns(2)
    with col_t:
        st.session_state.pac_telefono = st.text_input(
            "Telefono", value=st.session_state.pac_telefono or "",
            key="inp_tel")
    with col_dr:
        st.session_state.pac_direccion = st.text_input(
            "Direccion", value=st.session_state.pac_direccion or "",
            key="inp_dir")

    if st.session_state.search_msg:
        if st.session_state.search_msg.startswith("OK"):
            st.success(st.session_state.search_msg)
        else:
            st.warning(st.session_state.search_msg)
        st.session_state.search_msg = None

    st.caption("Si la persona ya es paciente, complete los campos manualmente o use la busqueda por numero.")
    with st.expander("Buscar paciente existente para auto-completar"):
        col_n, col_b = st.columns([3, 1])
        with col_n:
            nro_pac = st.number_input("N° Paciente (legacy)", min_value=0, step=1, key="nro_pac",
                                      help="Ingrese numero de paciente y presione Buscar para auto-completar datos")
        with col_b:
            st.write("&nbsp;")
            if st.button("Buscar", key="btn_buscar_pac", use_container_width=True):
                pac = _buscar_paciente(int(nro_pac))
                if pac:
                    st.session_state.paciente_id = pac.id
                    st.session_state.pac_apellido = pac.last_name
                    st.session_state.pac_nombre = pac.first_name
                    st.session_state.pac_documento = pac.document_number
                    st.session_state.pac_telefono = pac.phone
                    st.session_state.pac_direccion = pac.address
                    st.session_state.search_msg = f"OK Datos completados desde paciente: {pac.last_name}, {pac.first_name}"
                else:
                    st.session_state.search_msg = f"ERROR No se encontro paciente con numero {int(nro_pac)}"
                st.rerun()

    # Nota
    notas = st.text_area("Notas / observaciones", key="notas", placeholder="Notas adicionales...")

    # ── ITEMS ──
    st.markdown('<div class="section-title">Items del presupuesto</div>', unsafe_allow_html=True)

    # Tabla de items actuales
    if st.session_state.items:
        items_df = pd.DataFrame(st.session_state.items)
        display_cols = ["codigo", "descripcion", "precio", "detalle"]
        ren = {"codigo": "Cod.", "descripcion": "Descripcion", "precio": "Precio", "detalle": "Detalle"}
        df_show = items_df[display_cols].rename(columns=ren)
        df_show["Precio"] = df_show["Precio"].apply(lambda x: _fmt(x))
        st.dataframe(df_show, use_container_width=True, hide_index=True)

        # Botones eliminar por posicion
        st.markdown("**Eliminar item:**")
        del_cols = st.columns(min(len(st.session_state.items), 6))
        for i, item in enumerate(st.session_state.items):
            if i < len(del_cols):
                with del_cols[i]:
                    lbl = f"{item['codigo']}"
                    if st.button(f"X {lbl}", key=f"del_item_{i}", use_container_width=True):
                        st.session_state.items.pop(i)
                        st.rerun()

        st.markdown(f'<div class="total-row">Total: {_fmt(sum(Decimal(str(i["precio"])) for i in st.session_state.items))}</div>',
                    unsafe_allow_html=True)
    else:
        st.info("No hay items cargados. Agregue items usando el formulario de abajo.")
        st.markdown(
            f'<div class="total-row">Total: {_fmt(0)}</div>',
            unsafe_allow_html=True,
        )

    # ── AGREGAR ITEM ──
    st.markdown("### Agregar item")
    with st.container(border=True):
        col_c, col_bc = st.columns([3, 1])
        with col_c:
            codigo = st.text_input("Codigo de trabajo", key="codigo_item",
                                   placeholder="Ej: 01.01 — o 999999 para generico",
                                   help="Ingrese codigo del arancel y presione Buscar codigo")
        with col_bc:
            st.write("&nbsp;")
            if st.button("Buscar codigo", key="btn_buscar_code", use_container_width=True):
                arancel = _buscar_arancel(codigo.strip())
                catalogo = _buscar_catalogo(codigo.strip())
                if arancel:
                    st.session_state.edit_desc = arancel.descripcion
                    st.session_state.edit_precio = float(arancel.importe)
                elif catalogo:
                    st.session_state.edit_desc = catalogo.name
                    st.session_state.edit_precio = 0.0
                else:
                    st.session_state.edit_desc = codigo.strip()
                    st.session_state.edit_precio = 0.0
                st.rerun()

        col_d, col_p, col_det = st.columns([3, 1, 3])
        with col_d:
            desc = st.text_input("Descripcion", key="desc_item",
                                 value=st.session_state.edit_desc or "")
        with col_p:
            precio = st.number_input("Precio $", key="precio_item",
                                     value=float(st.session_state.edit_precio or 0.0),
                                     format="%.2f", step=100.0)
        with col_det:
            detalle = st.text_input("Detalle / observacion", key="detalle_item",
                                    value=st.session_state.edit_detalle or "",
                                    placeholder="Ej: por pieza, por sesion...")

        if st.button("+ Agregar item", type="primary", key="btn_add_item", use_container_width=True):
            cod = codigo.strip() or "999999"
            if not desc.strip():
                st.warning("La descripcion no puede estar vacia")
            else:
                st.session_state.items.append({
                    "codigo": cod,
                    "descripcion": desc.strip(),
                    "precio": float(precio),
                    "detalle": detalle.strip(),
                })
                st.session_state.edit_codigo = None
                st.session_state.edit_desc = None
                st.session_state.edit_precio = None
                st.session_state.edit_detalle = None
                st.rerun()

    # ── ACCIONES ──
    st.markdown('<div class="section-title">Acciones</div>', unsafe_allow_html=True)
    col_s, col_pdf, col_lim, _ = st.columns([1.5, 1.5, 1.5, 4])
    with col_s:
        if st.button("Guardar Presupuesto", type="primary", key="btn_guardar",
                     use_container_width=True):
            if not st.session_state.items:
                st.warning("Agregue al menos un item al presupuesto")
            else:
                try:
                    with app.app_context():
                        ultimo = db.session.query(func.max(Presupuesto.numero)).scalar() or 0
                        cid = consultorio.id if consultorio else 1
                        oid = odontologo.id if odontologo else 1
                        pid = st.session_state.paciente_id
                        total = sum(Decimal(str(i["precio"])) for i in st.session_state.items)
                        p = Presupuesto(
                            consultorio_id=cid,
                            odontologo_id=oid,
                            patient_id=pid,
                            numero=ultimo + 1,
                            validez="30 dias",
                            total=_decimal(total),
                            notas=notas.strip(),
                            paciente_apellido=(st.session_state.pac_apellido or "").strip(),
                            paciente_nombre=(st.session_state.pac_nombre or "").strip(),
                            paciente_documento=(st.session_state.pac_documento or "").strip(),
                            paciente_telefono=(st.session_state.pac_telefono or "").strip(),
                            paciente_direccion=(st.session_state.pac_direccion or "").strip(),
                        )
                        db.session.add(p)
                        db.session.flush()
                        for idx, item in enumerate(st.session_state.items):
                            pi = PresupuestoItem(
                                presupuesto_id=p.id,
                                codigo=item["codigo"],
                                descripcion=item["descripcion"],
                                precio=_decimal(item["precio"]),
                                detalle=item.get("detalle", ""),
                                orden=idx,
                            )
                            db.session.add(pi)
                        db.session.commit()
                        st.session_state.saved_id = p.numero
                        st.session_state.items = []
                        st.rerun()
                except Exception as e:
                    db.session.rollback()
                    st.error(f"Error al guardar: {e}")

    with col_pdf:
        if st.button("Ver PDF", key="btn_pdf", use_container_width=True):
            if not st.session_state.items:
                st.warning("Agregue al menos un item")
            else:
                try:
                    # Crear objeto Presupuesto temporal para PDF
                    with app.app_context():
                        ultimo = db.session.query(func.max(Presupuesto.numero)).scalar() or 0
                        cid = consultorio.id if consultorio else 1
                        oid = odontologo.id if odontologo else 1
                        pid = st.session_state.paciente_id
                        total = sum(Decimal(str(i["precio"])) for i in st.session_state.items)
                        temp = Presupuesto(
                            id=0, consultorio_id=cid, odontologo_id=oid,
                            patient_id=pid, numero=ultimo + 1,
                            total=_decimal(total),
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
                            pi = PresupuestoItem(
                                id=idx, presupuesto_id=0,
                                codigo=item["codigo"],
                                descripcion=item["descripcion"],
                                precio=_decimal(item["precio"]),
                                detalle=item.get("detalle", ""),
                                orden=idx,
                            )
                            temp.items.append(pi)
                        pdf_bytes = _generar_pdf(temp, consultorio, odontologo)
                        st.download_button(
                            label="Descargar PDF",
                            data=pdf_bytes,
                            file_name=f"presupuesto_{temp.numero}.pdf",
                            mime="application/pdf",
                            key="dl_pdf",
                        )
                except Exception as e:
                    st.error(f"Error al generar PDF: {e}")

    with col_lim:
        if st.button("Limpiar formulario", key="btn_limpiar", use_container_width=True):
            _reset_form()
            st.session_state.edit_codigo = None
            st.session_state.edit_desc = None
            st.session_state.edit_precio = None
            st.session_state.edit_detalle = None
            st.rerun()

    # ── FOOTER: Consultorio + Odontologo ──
    st.markdown('<div class="section-title">Datos del consultorio y profesional</div>',
                unsafe_allow_html=True)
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

    # Timestamp
    st.markdown(
        f'<div style="text-align:center;color:#888;font-size:0.72rem;margin-top:0.8rem;">'
        f'Documento generado: {_today()}</div>',
        unsafe_allow_html=True,
    )

# ═════════════════════════════════════════════════════════════════
# PAGINA: HISTORIAL
# ═════════════════════════════════════════════════════════════════
def _page_historial():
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
                st.markdown(
                    f"**N° {p.numero}** &mdash; {p.paciente_apellido}, {p.paciente_nombre}"
                )
                st.caption(p.fecha_creacion.strftime("%d/%m/%Y %H:%M"))
            with col_r:
                st.markdown(f"**{_fmt(p.total)}**")
            with col_a:
                if st.button("Ver PDF", key=f"hist_pdf_{p.id}", use_container_width=True):
                    with app.app_context():
                        c = Consultorio.query.get(p.consultorio_id) or _get_consultorio()
                        o = Odontologo.query.get(p.odontologo_id) or _get_odontologo(
                            p.consultorio_id)
                        # Recargar items
                        p2 = Presupuesto.query.get(p.id)
                        pdf_bytes = _generar_pdf(p2, c, o)
                        st.download_button(
                            label="Descargar",
                            data=pdf_bytes,
                            file_name=f"presupuesto_{p.numero}.pdf",
                            mime="application/pdf",
                            key=f"dl_hist_{p.id}",
                        )

# ═════════════════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════════════════
def main():
    _init_state()

    # ── Barra lateral de navegacion ──
    with st.sidebar:
        st.markdown("### \u2695 Presupuesto")
        pages = {
            "nuevo": "+ Nuevo presupuesto",
            "historial": "Historial",
        }
        for key, label in pages.items():
            if st.button(label, type="primary" if st.session_state.page == key else "secondary",
                         use_container_width=True, key=f"nav_{key}"):
                st.session_state.page = key
                st.rerun()

        if st.button("Limpiar formulario", use_container_width=True):
            _reset_form()
            st.rerun()

    # ── Dispatch ──
    if st.session_state.page == "nuevo":
        _page_nuevo()
    elif st.session_state.page == "historial":
        _page_historial()

    # ── Footer global ──
    st.markdown(
        f'<div style="text-align:center;color:#888;font-size:0.72rem;'
        f'margin-top:1.5rem;border-top:1px solid rgba(0,0,0,0.07);padding-top:0.75rem;">'
        f"ODONTO Presupuesto &mdash; {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    with app.app_context():
        main()
