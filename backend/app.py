import io
import json
import logging
import os
import secrets
import shutil
import uuid
import zipfile
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from urllib.request import Request, urlopen
from urllib.error import URLError

from flask import Flask, Response, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from sqlalchemy import String, func, or_
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from fpdf import FPDF

from models import (
    Appointment,
    Arancel,
    AuthToken,
    ChangeLog,
    ClinicalSymbol,
    Configuracion,
    Consultorio,
    Contact,
    Multimedia,
    Mutual,
    Odontologo,
    Patient,
    Payment,
    Presupuesto,
    PresupuestoItem,
    ReminderLog,
    Tooth,
    Treatment,
    TreatmentCatalog,
    User,
    db,
)

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    pass


def create_app():
    app = Flask(__name__)
    app.config.from_prefixed_env("ODONTO")
    app.config.setdefault("SQLALCHEMY_DATABASE_URI",
                           os.environ.get("DATABASE_URL",
                                          "sqlite:///" + os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance", "odonto.sqlite3")))
    app.config.setdefault("SQLALCHEMY_TRACK_MODIFICATIONS", False)

    db.init_app(app)
    CORS(app)

    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "logos")
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

    MEDIA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "media")
    os.makedirs(MEDIA_FOLDER, exist_ok=True)
    app.config["MEDIA_FOLDER"] = MEDIA_FOLDER

    _INSTANCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance")
    os.makedirs(_INSTANCE_DIR, exist_ok=True)

    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "svg", "webp"}
    ALLOWED_MEDIA = {"png", "jpg", "jpeg", "gif", "webp", "mp4", "mov", "avi", "webm"}

    def allowed_file(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

    def _next_referencia(model):
        last = model.query.order_by(model.id.desc()).first()
        if last and last.referencia and last.referencia.isdigit():
            return str(int(last.referencia) + 1).zfill(4)
        return "0001"

    def _next_odontologo_referencia(consultorio_id):
        last = Odontologo.query.filter_by(consultorio_id=consultorio_id).order_by(Odontologo.id.desc()).first()
        consultorio = Consultorio.query.get(consultorio_id)
        prefix = consultorio.referencia if consultorio else "0000"
        if last and last.referencia:
            parts = last.referencia.split("-")
            if len(parts) == 2 and parts[0] == prefix and parts[1].isdigit():
                return f"{prefix}-{str(int(parts[1]) + 1).zfill(2)}"
        return f"{prefix}-01"

    def build_user_session(odontologo, consultorio):
        return {
            "id": odontologo.id,
            "nombre": odontologo.nombre,
            "nombre_usuario": odontologo.nombre_usuario,
            "nivel": odontologo.nivel,
            "consultorio_id": consultorio.id,
            "consultorio_referencia": consultorio.referencia,
            "consultorio_nombre": consultorio.nombre,
            "consultorio_logo": consultorio.logo,
            "odontologo_id": odontologo.id,
            "odontologo_referencia": odontologo.referencia,
        }

    def require_auth(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            token = request.headers.get("Authorization", "").replace("Bearer ", "")
            if not token:
                return jsonify({"error": "unauthorized", "message": "Token de autenticacion requerido"}), 401
            session = AuthToken.query.filter_by(token=token).first()
            if not session:
                return jsonify({"error": "unauthorized", "message": "Token invalido o expirado"}), 401
            if session.expires_at < datetime.utcnow():
                db.session.delete(session)
                db.session.commit()
                return jsonify({"error": "unauthorized", "message": "Token expirado"}), 401
            odontologo = Odontologo.query.get(session.odontologo_id)
            consultorio = Consultorio.query.get(session.consultorio_id)
            if not odontologo or not consultorio or not odontologo.activo or not consultorio.activo:
                return jsonify({"error": "unauthorized", "message": "Token expirado"}), 401
            request.user = build_user_session(odontologo, consultorio)
            return f(*args, **kwargs)

        return decorated

    def scope_query(query, model):
        user = request.user
        if user.get("nivel", 1) >= 2:
            return query.filter(model.consultorio_id == user["consultorio_id"])
        return query.filter(
            model.consultorio_id == user["consultorio_id"],
            model.odontologo_id == user["odontologo_id"],
        )

    @app.errorhandler(ValidationError)
    def handle_validation_error(e):
        return jsonify({"error": "validation_error", "message": str(e)}), 400

    @app.errorhandler(404)
    def handle_not_found(e):
        return jsonify({"error": "not_found", "message": "Recurso no encontrado"}), 404

    @app.errorhandler(409)
    def handle_conflict(e):
        return jsonify({"error": "conflict", "message": str(e.description)}), 409

    @app.errorhandler(500)
    def handle_internal_error(e):
        db.session.rollback()
        logger.exception("Error interno del servidor")
        return jsonify({"error": "internal_error", "message": "Error interno del servidor"}), 500

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(e):
        db.session.rollback()
        original = e.orig
        msg = str(original) if original else "Violacion de restriccion de base de datos"
        if "UNIQUE" in msg.upper() or "unique" in msg.lower():
            return jsonify({"error": "conflict", "message": "Ya existe un registro con esos datos"}), 409
        return jsonify({"error": "database_error", "message": msg}), 400

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/auth/register-clinic/")
    def register_clinic():
        data = request.get_json() or {}
        nombre = (data.get("nombre") or "").strip()
        password = (data.get("password") or "").strip()
        if not nombre:
            return jsonify({"error": "validation_error", "message": "El nombre del consultorio es obligatorio"}), 400
        if len(password) < 4:
            return jsonify({"error": "validation_error", "message": "La clave debe tener al menos 4 caracteres"}), 400
        referencia = _next_referencia(Consultorio)
        consultorio = Consultorio(
            referencia=referencia,
            nombre=nombre,
            direccion=(data.get("direccion") or "").strip(),
            localidad=(data.get("localidad") or "").strip(),
            codigo_postal=(data.get("codigo_postal") or "").strip(),
            provincia=(data.get("provincia") or "").strip(),
            sucursal=(data.get("sucursal") or "").strip(),
            telefono=(data.get("telefono") or "").strip(),
            email=(data.get("email") or "").strip(),
            cuil_cuit=(data.get("cuil_cuit") or "").strip(),
            instagram=(data.get("instagram") or "").strip(),
            x_twitter=(data.get("x_twitter") or "").strip(),
            facebook=(data.get("facebook") or "").strip(),
            tiktok=(data.get("tiktok") or "").strip(),
            password_hash=generate_password_hash(password),
            activo=True,
        )
        db.session.add(consultorio)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Ya existe un consultorio con esos datos")
        return jsonify({
            "message": "Consultorio registrado exitosamente",
            "referencia": consultorio.referencia,
            "id": consultorio.id,
            "nombre": consultorio.nombre,
            "logo": consultorio.logo,
        }), 201

    @app.post("/api/auth/register-dentist/")
    def register_dentist():
        data = request.get_json() or {}
        nombre_usuario = (data.get("nombre_usuario") or "").strip()
        nombre = (data.get("nombre") or "").strip()
        password = (data.get("password") or "").strip()
        consultorio_referencia = (data.get("consultorio_referencia") or "").strip()
        if not nombre_usuario:
            return jsonify({"error": "validation_error", "message": "El nombre de usuario es obligatorio"}), 400
        if not nombre:
            return jsonify({"error": "validation_error", "message": "El nombre del odontologo es obligatorio"}), 400
        if len(password) < 4:
            return jsonify({"error": "validation_error", "message": "La clave debe tener al menos 4 caracteres"}), 400
        if not consultorio_referencia:
            return jsonify({"error": "validation_error", "message": "El numero de consultorio es obligatorio"}), 400
        consultorio = Consultorio.query.filter_by(referencia=consultorio_referencia).first()
        if not consultorio:
            return jsonify({"error": "validation_error", "message": "Consultorio no encontrado"}), 404
        if Odontologo.query.filter_by(nombre_usuario=nombre_usuario).first():
            return jsonify({"error": "conflict", "message": "El nombre de usuario ya existe"}), 409
        referencia = _next_odontologo_referencia(consultorio.id)
        odontologo = Odontologo(
            referencia=referencia,
            consultorio_id=consultorio.id,
            nombre_usuario=nombre_usuario,
            nombre=nombre,
            direccion=(data.get("direccion") or "").strip(),
            localidad=(data.get("localidad") or "").strip(),
            codigo_postal=(data.get("codigo_postal") or "").strip(),
            provincia=(data.get("provincia") or "").strip(),
            telefono=(data.get("telefono") or "").strip(),
            email=(data.get("email") or "").strip(),
            cuil_cuit=(data.get("cuil_cuit") or "").strip(),
            instagram=(data.get("instagram") or "").strip(),
            x_twitter=(data.get("x_twitter") or "").strip(),
            facebook=(data.get("facebook") or "").strip(),
            tiktok=(data.get("tiktok") or "").strip(),
            password_hash=generate_password_hash(password),
            nivel=data.get("nivel", 1),
            activo=True,
        )
        db.session.add(odontologo)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Ya existe un odontologo con esos datos")
        return jsonify({
            "message": "Odontologo registrado exitosamente",
            "referencia": odontologo.referencia,
            "id": odontologo.id,
            "nombre_usuario": odontologo.nombre_usuario,
            "nombre": odontologo.nombre,
        }), 201

    @app.post("/api/auth/verify-clinic/")
    def verify_clinic():
        data = request.get_json() or {}
        referencia = (data.get("referencia") or "").strip()
        password = data.get("password") or ""
        if not referencia:
            return jsonify({"error": "validation_error", "message": "El numero de consultorio es obligatorio"}), 400
        consultorio = Consultorio.query.filter_by(referencia=referencia).first()
        if not consultorio:
            return jsonify({"error": "unauthorized", "message": "Consultorio no encontrado"}), 401
        if password and not check_password_hash(consultorio.password_hash, password):
            return jsonify({"error": "unauthorized", "message": "Clave de consultorio incorrecta"}), 401
        return jsonify({
            "id": consultorio.id,
            "referencia": consultorio.referencia,
            "nombre": consultorio.nombre,
            "localidad": consultorio.localidad,
            "provincia": consultorio.provincia,
            "logo": consultorio.logo,
        })

    @app.post("/api/auth/login/")
    def auth_login():
        data = request.get_json() or {}
        nombre_usuario = (data.get("nombre_usuario") or "").strip()
        password = data.get("password") or ""
        consultorio_referencia = (data.get("consultorio_referencia") or "").strip()
        if not nombre_usuario or not password or not consultorio_referencia:
            return jsonify({"error": "validation_error", "message": "Usuario, clave y numero de consultorio son obligatorios"}), 400
        consultorio = Consultorio.query.filter_by(referencia=consultorio_referencia).first()
        if not consultorio:
            return jsonify({"error": "unauthorized", "message": "Consultorio no encontrado"}), 401
        odontologo = Odontologo.query.filter_by(nombre_usuario=nombre_usuario, consultorio_id=consultorio.id).first()
        if not odontologo or not check_password_hash(odontologo.password_hash, password):
            return jsonify({"error": "unauthorized", "message": "Usuario o clave incorrectos"}), 401
        AuthToken.query.filter(
            AuthToken.odontologo_id == odontologo.id,
            AuthToken.expires_at < datetime.utcnow(),
        ).delete()
        token = secrets.token_hex(32)
        session = AuthToken(
            token=token,
            consultorio_id=consultorio.id,
            odontologo_id=odontologo.id,
            expires_at=datetime.utcnow() + timedelta(hours=12),
        )
        db.session.add(session)
        db.session.commit()
        return jsonify({"token": token, "user": build_user_session(odontologo, consultorio)})

    @app.get("/api/auth/me/")
    @require_auth
    def auth_me():
        return jsonify({"user": request.user})

    @app.post("/api/auth/logout/")
    @require_auth
    def auth_logout():
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        AuthToken.query.filter_by(token=token).delete()
        db.session.commit()
        return jsonify({"message": "Sesion cerrada"})

    @app.get("/api/consultorios/")
    @require_auth
    def list_consultorios():
        items = Consultorio.query.filter_by(activo=True).order_by(Consultorio.nombre).all()
        return jsonify({
            "results": [
                {
                    "id": c.id,
                    "referencia": c.referencia,
                    "nombre": c.nombre,
                    "direccion": c.direccion,
                    "localidad": c.localidad,
                    "provincia": c.provincia,
                    "telefono": c.telefono,
                    "email": c.email,
                    "logo": c.logo,
                }
                for c in items
            ]
        })

    @app.get("/api/consultorios/<int:consultorio_id>/")
    @require_auth
    def get_consultorio(consultorio_id):
        c = Consultorio.query.get_or_404(consultorio_id)
        return jsonify({
            "id": c.id,
            "referencia": c.referencia,
            "nombre": c.nombre,
            "direccion": c.direccion,
            "localidad": c.localidad,
            "codigo_postal": c.codigo_postal,
            "provincia": c.provincia,
            "sucursal": c.sucursal,
            "telefono": c.telefono,
            "email": c.email,
            "cuil_cuit": c.cuil_cuit,
            "instagram": c.instagram,
            "x_twitter": c.x_twitter,
            "facebook": c.facebook,
            "tiktok": c.tiktok,
            "logo": c.logo,
        })

    @app.get("/api/odontologos/")
    @require_auth
    def list_odontologos():
        query = Odontologo.query
        if request.user["nivel"] < 2:
            query = query.filter(Odontologo.id == request.user["odontologo_id"])
        else:
            query = query.filter(Odontologo.consultorio_id == request.user["consultorio_id"])
        items = query.order_by(Odontologo.nombre).all()
        return jsonify({
            "results": [
                {
                    "id": o.id,
                    "referencia": o.referencia,
                    "nombre_usuario": o.nombre_usuario,
                    "nombre": o.nombre,
                    "consultorio_id": o.consultorio_id,
                    "telefono": o.telefono,
                    "email": o.email,
                    "nivel": o.nivel,
                    "activo": o.activo,
                }
                for o in items
            ]
        })

    @app.get("/api/aranceles/")
    @require_auth
    def arancel_list():
        items = Arancel.query.order_by(Arancel.codigo).all()
        return jsonify({
            "results": [
                {"id": a.id, "codigo": a.codigo, "descripcion": a.descripcion, "importe": str(a.importe), "fecha": date_value(a.fecha)}
                for a in items
            ]
        })

    @app.post("/api/aranceles/")
    @require_auth
    def create_arancel():
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        data = request.get_json() or {}
        if not data.get("codigo") or not data.get("descripcion"):
            return jsonify({"error": "validation_error", "message": "Codigo y descripcion son obligatorios"}), 400
        arancel = Arancel(
            codigo=(data["codigo"] or "").strip(),
            descripcion=(data["descripcion"] or "").strip(),
            importe=parse_decimal(data.get("importe", 0)),
            fecha=parse_date(data.get("fecha")) or date.today(),
        )
        db.session.add(arancel)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Ya existe un arancel con ese codigo")
        return jsonify({"id": arancel.id, "codigo": arancel.codigo, "descripcion": arancel.descripcion, "importe": str(arancel.importe), "fecha": date_value(arancel.fecha)}), 201

    @app.put("/api/aranceles/<int:arancel_id>/")
    @require_auth
    def update_arancel(arancel_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        a = Arancel.query.get_or_404(arancel_id)
        data = request.get_json() or {}
        if "codigo" in data:
            a.codigo = (data["codigo"] or "").strip()
        if "descripcion" in data:
            a.descripcion = (data["descripcion"] or "").strip()
        if "importe" in data:
            a.importe = parse_decimal(data["importe"])
        if "fecha" in data:
            a.fecha = parse_date(data["fecha"]) or a.fecha
        db.session.commit()
        return jsonify({"id": a.id, "codigo": a.codigo, "descripcion": a.descripcion, "importe": str(a.importe), "fecha": date_value(a.fecha)})

    @app.delete("/api/aranceles/<int:arancel_id>/")
    @require_auth
    def delete_arancel(arancel_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        a = Arancel.query.get_or_404(arancel_id)
        db.session.delete(a)
        db.session.commit()
        return "", 204

    @app.get("/api/treatment-catalog/")
    @require_auth
    def treatment_catalog_list():
        items = TreatmentCatalog.query.order_by(TreatmentCatalog.area, TreatmentCatalog.code).all()
        return jsonify({
            "results": [
                {"id": c.id, "area": c.area, "name": c.name, "code": c.code, "color": c.color, "symbol": c.symbol}
                for c in items
            ]
        })

    @app.post("/api/treatment-catalog/")
    @require_auth
    def create_catalog_item():
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        data = request.get_json() or {}
        if not data.get("name"):
            return jsonify({"error": "validation_error", "message": "El nombre es obligatorio"}), 400
        item = TreatmentCatalog(
            area=(data.get("area") or "").strip(),
            name=(data["name"] or "").strip(),
            code=(data.get("code") or "").strip(),
            color=(data.get("color") or "").strip(),
            symbol=(data.get("symbol") or "").strip(),
        )
        db.session.add(item)
        db.session.commit()
        return jsonify({"id": item.id, "area": item.area, "name": item.name, "code": item.code, "color": item.color, "symbol": item.symbol}), 201

    @app.put("/api/treatment-catalog/<int:item_id>/")
    @require_auth
    def update_catalog_item(item_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        item = TreatmentCatalog.query.get_or_404(item_id)
        data = request.get_json() or {}
        for field in ["area", "name", "code", "color", "symbol"]:
            if field in data:
                setattr(item, field, (data[field] or "").strip())
        db.session.commit()
        return jsonify({"id": item.id, "area": item.area, "name": item.name, "code": item.code, "color": item.color, "symbol": item.symbol})

    @app.delete("/api/treatment-catalog/<int:item_id>/")
    @require_auth
    def delete_catalog_item(item_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        item = TreatmentCatalog.query.get_or_404(item_id)
        db.session.delete(item)
        db.session.commit()
        return "", 204

    @app.get("/api/clinical-symbols/")
    @require_auth
    def clinical_symbol_list():
        items = ClinicalSymbol.query.order_by(ClinicalSymbol.id).all()
        return jsonify({
            "results": [
                {"id": s.id, "situation": s.situation, "color": s.color, "symbol": s.symbol}
                for s in items
            ]
        })

    @app.post("/api/clinical-symbols/")
    @require_auth
    def create_symbol():
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        data = request.get_json() or {}
        if not data.get("situation"):
            return jsonify({"error": "validation_error", "message": "La situacion es obligatoria"}), 400
        symbol = ClinicalSymbol(
            situation=(data["situation"] or "").strip(),
            color=(data.get("color") or "").strip(),
            symbol=(data.get("symbol") or "").strip(),
        )
        db.session.add(symbol)
        db.session.commit()
        return jsonify({"id": symbol.id, "situation": symbol.situation, "color": symbol.color, "symbol": symbol.symbol}), 201

    @app.put("/api/clinical-symbols/<int:symbol_id>/")
    @require_auth
    def update_symbol(symbol_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        s = ClinicalSymbol.query.get_or_404(symbol_id)
        data = request.get_json() or {}
        for field in ["situation", "color", "symbol"]:
            if field in data:
                setattr(s, field, (data[field] or "").strip())
        db.session.commit()
        return jsonify({"id": s.id, "situation": s.situation, "color": s.color, "symbol": s.symbol})

    @app.delete("/api/clinical-symbols/<int:symbol_id>/")
    @require_auth
    def delete_symbol(symbol_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        s = ClinicalSymbol.query.get_or_404(symbol_id)
        db.session.delete(s)
        db.session.commit()
        return "", 204

    @app.post("/api/teeth/")
    @require_auth
    def create_tooth():
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        data = request.get_json() or {}
        if "number" not in data:
            return jsonify({"error": "validation_error", "message": "El numero de pieza es obligatorio"}), 400
        tooth = Tooth(
            number=int(data["number"]),
            column=int(data.get("column", 0)),
            row=int(data.get("row", 0)),
        )
        db.session.add(tooth)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Ya existe una pieza con ese numero")
        return jsonify({"id": tooth.id, "number": tooth.number, "column": tooth.column, "row": tooth.row}), 201

    @app.put("/api/teeth/<int:tooth_id>/")
    @require_auth
    def update_tooth(tooth_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        tooth = Tooth.query.get_or_404(tooth_id)
        data = request.get_json() or {}
        if "number" in data:
            tooth.number = int(data["number"])
        if "column" in data:
            tooth.column = int(data["column"])
        if "row" in data:
            tooth.row = int(data["row"])
        db.session.commit()
        return jsonify({"id": tooth.id, "number": tooth.number, "column": tooth.column, "row": tooth.row})

    @app.delete("/api/teeth/<int:tooth_id>/")
    @require_auth
    def delete_tooth(tooth_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        tooth = Tooth.query.get_or_404(tooth_id)
        db.session.delete(tooth)
        db.session.commit()
        return "", 204

    @app.post("/api/odontologos/")
    @require_auth
    def create_odontologo():
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        data = request.get_json() or {}
        if not data.get("nombre_usuario") or not data.get("nombre"):
            return jsonify({"error": "validation_error", "message": "Nombre de usuario y nombre son obligatorios"}), 400
        if Odontologo.query.filter_by(nombre_usuario=data["nombre_usuario"]).first():
            return jsonify({"error": "conflict", "message": "El nombre de usuario ya existe"}), 409
        referencia = _next_odontologo_referencia(request.user["consultorio_id"])
        odontologo = Odontologo(
            referencia=referencia,
            consultorio_id=request.user["consultorio_id"],
            nombre_usuario=(data["nombre_usuario"] or "").strip(),
            nombre=(data["nombre"] or "").strip(),
            direccion=(data.get("direccion") or "").strip(),
            localidad=(data.get("localidad") or "").strip(),
            codigo_postal=(data.get("codigo_postal") or "").strip(),
            provincia=(data.get("provincia") or "").strip(),
            telefono=(data.get("telefono") or "").strip(),
            email=(data.get("email") or "").strip(),
            cuil_cuit=(data.get("cuil_cuit") or "").strip(),
            instagram=(data.get("instagram") or "").strip(),
            x_twitter=(data.get("x_twitter") or "").strip(),
            facebook=(data.get("facebook") or "").strip(),
            tiktok=(data.get("tiktok") or "").strip(),
            password_hash=generate_password_hash(data.get("password", "1234")),
            nivel=int(data.get("nivel", 1)),
            activo=data.get("activo", True),
        )
        db.session.add(odontologo)
        db.session.commit()
        return jsonify({"id": odontologo.id, "referencia": odontologo.referencia, "nombre_usuario": odontologo.nombre_usuario, "nombre": odontologo.nombre, "nivel": odontologo.nivel, "activo": odontologo.activo}), 201

    @app.put("/api/odontologos/<int:odontologo_id>/")
    @require_auth
    def update_odontologo(odontologo_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        o = Odontologo.query.get_or_404(odontologo_id)
        if o.consultorio_id != request.user["consultorio_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        data = request.get_json() or {}
        for field in ["nombre", "direccion", "localidad", "codigo_postal", "provincia", "telefono", "email", "cuil_cuit", "instagram", "x_twitter", "facebook", "tiktok"]:
            if field in data:
                setattr(o, field, (data[field] or "").strip())
        if "nombre_usuario" in data:
            existing = Odontologo.query.filter_by(nombre_usuario=data["nombre_usuario"]).first()
            if existing and existing.id != o.id:
                return jsonify({"error": "conflict", "message": "El nombre de usuario ya existe"}), 409
            o.nombre_usuario = (data["nombre_usuario"] or "").strip()
        if "password" in data and data["password"]:
            o.password_hash = generate_password_hash(data["password"])
        if "nivel" in data:
            o.nivel = int(data["nivel"])
        if "activo" in data:
            o.activo = bool(data["activo"])
        db.session.commit()
        return jsonify({"id": o.id, "referencia": o.referencia, "nombre_usuario": o.nombre_usuario, "nombre": o.nombre, "nivel": o.nivel, "activo": o.activo})

    @app.delete("/api/odontologos/<int:odontologo_id>/")
    @require_auth
    def delete_odontologo(odontologo_id):
        if request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "Se requiere nivel administrador"}), 403
        o = Odontologo.query.get_or_404(odontologo_id)
        if o.consultorio_id != request.user["consultorio_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        db.session.delete(o)
        db.session.commit()
        return "", 204

    @app.get("/api/configuracion/")
    @require_auth
    def list_configuracion():
        query = Configuracion.query.filter_by(consultorio_id=request.user["consultorio_id"])
        if request.user["nivel"] < 2:
            query = query.filter_by(odontologo_id=request.user["odontologo_id"])
        items = query.order_by(Configuracion.id).all()
        return jsonify({
            "results": [
                {
                    "id": c.id,
                    "consultorio_id": c.consultorio_id,
                    "odontologo_id": c.odontologo_id,
                    "titulo_pantalla": c.titulo_pantalla,
                    "subtitulo_pantalla": c.subtitulo_pantalla,
                    "pie_reporte": c.pie_reporte,
                    "telefono_reporte": c.telefono_reporte,
                    "email_reporte": c.email_reporte,
                    "web_reporte": c.web_reporte,
                    "datos_impositivos": c.datos_impositivos,
                    "nota_adicional": c.nota_adicional,
                    "activo": c.activo,
                    "recordatorio_activo": c.recordatorio_activo,
                    "recordatorio_canal": c.recordatorio_canal,
                    "recordatorio_webhook_url": c.recordatorio_webhook_url,
                    "recordatorio_webhook_secret": c.recordatorio_webhook_secret,
                    "recordatorio_anticipacion_hs": c.recordatorio_anticipacion_hs,
                    "recordatorio_permitir_domingos": c.recordatorio_permitir_domingos,
                    "recordatorio_mensaje_sms": c.recordatorio_mensaje_sms,
                    "recordatorio_mensaje_email": c.recordatorio_mensaje_email,
                }
            ]
        })

    
    @app.post("/api/configuracion/")
    @require_auth
    def create_configuracion():
        data = request.get_json() or {}
        config = Configuracion(
            consultorio_id=request.user["consultorio_id"],
            odontologo_id=request.user["odontologo_id"],
            titulo_pantalla=(data.get("titulo_pantalla") or "").strip(),
            subtitulo_pantalla=(data.get("subtitulo_pantalla") or "").strip(),
            pie_reporte=(data.get("pie_reporte") or "").strip(),
            telefono_reporte=(data.get("telefono_reporte") or "").strip(),
            email_reporte=(data.get("email_reporte") or "").strip(),
            web_reporte=(data.get("web_reporte") or "").strip(),
            datos_impositivos=(data.get("datos_impositivos") or "").strip(),
            nota_adicional=(data.get("nota_adicional") or "").strip(),
            activo=data.get("activo", True),
            recordatorio_activo=data.get("recordatorio_activo", False),
            recordatorio_canal=data.get("recordatorio_canal", "sms"),
            recordatorio_webhook_url=(data.get("recordatorio_webhook_url") or "").strip(),
            recordatorio_webhook_secret=(data.get("recordatorio_webhook_secret") or "").strip(),
            recordatorio_anticipacion_hs=data.get("recordatorio_anticipacion_hs", 24),
            recordatorio_permitir_domingos=data.get("recordatorio_permitir_domingos", False),
            recordatorio_mensaje_sms=(data.get("recordatorio_mensaje_sms") or "").strip(),
            recordatorio_mensaje_email=(data.get("recordatorio_mensaje_email") or "").strip(),
        )
        db.session.add(config)
        db.session.commit()
        return jsonify({
            "id": config.id,
            "consultorio_id": config.consultorio_id,
            "odontologo_id": config.odontologo_id,
            "titulo_pantalla": config.titulo_pantalla,
            "subtitulo_pantalla": config.subtitulo_pantalla,
            "pie_reporte": config.pie_reporte,
            "telefono_reporte": config.telefono_reporte,
            "email_reporte": config.email_reporte,
            "web_reporte": config.web_reporte,
                    "datos_impositivos": config.datos_impositivos,
                    "nota_adicional": config.nota_adicional,
                    "activo": config.activo,
                    "recordatorio_activo": config.recordatorio_activo,
                    "recordatorio_canal": config.recordatorio_canal,
                    "recordatorio_webhook_url": config.recordatorio_webhook_url,
                    "recordatorio_webhook_secret": config.recordatorio_webhook_secret,
                    "recordatorio_anticipacion_hs": config.recordatorio_anticipacion_hs,
                    "recordatorio_permitir_domingos": config.recordatorio_permitir_domingos,
                    "recordatorio_mensaje_sms": config.recordatorio_mensaje_sms,
                    "recordatorio_mensaje_email": config.recordatorio_mensaje_email,
                }), 201

    @app.get("/api/configuracion/<int:config_id>/")
    @require_auth
    def get_configuracion(config_id):
        c = Configuracion.query.get_or_404(config_id)
        if c.consultorio_id != request.user["consultorio_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        return jsonify({
            "id": c.id,
            "consultorio_id": c.consultorio_id,
            "odontologo_id": c.odontologo_id,
            "titulo_pantalla": c.titulo_pantalla,
            "subtitulo_pantalla": c.subtitulo_pantalla,
            "pie_reporte": c.pie_reporte,
            "telefono_reporte": c.telefono_reporte,
            "email_reporte": c.email_reporte,
            "web_reporte": c.web_reporte,
            "datos_impositivos": c.datos_impositivos,
            "nota_adicional": c.nota_adicional,
            "activo": c.activo,
        })

    @app.put("/api/configuracion/<int:config_id>/")
    @require_auth
    def update_configuracion(config_id):
        c = Configuracion.query.get_or_404(config_id)
        if c.consultorio_id != request.user["consultorio_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        if request.user["nivel"] < 2 and c.odontologo_id != request.user["odontologo_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        data = request.get_json() or {}
        text_fields = ["titulo_pantalla", "subtitulo_pantalla", "pie_reporte", "telefono_reporte", "email_reporte", "web_reporte", "datos_impositivos", "nota_adicional",
                       "recordatorio_webhook_url", "recordatorio_webhook_secret", "recordatorio_mensaje_sms", "recordatorio_mensaje_email"]
        for field in text_fields:
            if field in data:
                setattr(c, field, (data[field] or "").strip())
        bool_fields_map = {"activo": "activo", "recordatorio_activo": "recordatorio_activo", "recordatorio_permitir_domingos": "recordatorio_permitir_domingos"}
        for field, attr in bool_fields_map.items():
            if field in data:
                setattr(c, attr, bool(data[field]))
        if "recordatorio_canal" in data:
            c.recordatorio_canal = data["recordatorio_canal"]
        if "recordatorio_anticipacion_hs" in data:
            c.recordatorio_anticipacion_hs = int(data["recordatorio_anticipacion_hs"])
        db.session.commit()
        return jsonify({
            "id": c.id,
            "consultorio_id": c.consultorio_id,
            "odontologo_id": c.odontologo_id,
            "titulo_pantalla": c.titulo_pantalla,
            "subtitulo_pantalla": c.subtitulo_pantalla,
            "pie_reporte": c.pie_reporte,
            "telefono_reporte": c.telefono_reporte,
            "email_reporte": c.email_reporte,
            "web_reporte": c.web_reporte,
            "datos_impositivos": c.datos_impositivos,
            "nota_adicional": c.nota_adicional,
            "activo": c.activo,
            "recordatorio_activo": c.recordatorio_activo,
            "recordatorio_canal": c.recordatorio_canal,
            "recordatorio_webhook_url": c.recordatorio_webhook_url,
            "recordatorio_webhook_secret": c.recordatorio_webhook_secret,
            "recordatorio_anticipacion_hs": c.recordatorio_anticipacion_hs,
            "recordatorio_permitir_domingos": c.recordatorio_permitir_domingos,
            "recordatorio_mensaje_sms": c.recordatorio_mensaje_sms,
            "recordatorio_mensaje_email": c.recordatorio_mensaje_email,
        })

    @app.delete("/api/configuracion/<int:config_id>/")
    @require_auth
    def delete_configuracion(config_id):
        c = Configuracion.query.get_or_404(config_id)
        if c.consultorio_id != request.user["consultorio_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        if request.user["nivel"] < 2 and c.odontologo_id != request.user["odontologo_id"]:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        db.session.delete(c)
        db.session.commit()
        return "", 204

    @app.put("/api/consultorios/<int:consultorio_id>/")
    @require_auth
    def update_consultorio(consultorio_id):
        c = Consultorio.query.get_or_404(consultorio_id)
        if request.user["consultorio_id"] != c.id and request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        data = request.get_json() or {}
        for field in ["nombre", "direccion", "localidad", "codigo_postal", "provincia", "sucursal", "telefono", "email", "cuil_cuit", "instagram", "x_twitter", "facebook", "tiktok", "logo"]:
            if field in data:
                setattr(c, field, (data[field] or "").strip())
        if "password" in data and data["password"]:
            c.password_hash = generate_password_hash(data["password"])
        db.session.commit()
        return jsonify({"message": "Consultorio actualizado", "referencia": c.referencia})

    @app.post("/api/consultorios/<int:consultorio_id>/logo/")
    @require_auth
    def upload_consultorio_logo(consultorio_id):
        c = Consultorio.query.get_or_404(consultorio_id)
        if request.user["consultorio_id"] != c.id and request.user["nivel"] < 2:
            return jsonify({"error": "unauthorized", "message": "No tiene permisos"}), 403
        if "logo" not in request.files:
            return jsonify({"error": "validation_error", "message": "No se envio ningun archivo"}), 400
        file = request.files["logo"]
        if file.filename == "":
            return jsonify({"error": "validation_error", "message": "El archivo no tiene nombre"}), 400
        if not allowed_file(file.filename):
            return jsonify({"error": "validation_error", "message": "Formato de imagen no permitido"}), 400
        ext = file.filename.rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
        file.save(filepath)
        c.logo = f"/api/logos/{unique_name}"
        db.session.commit()
        return jsonify({"message": "Logo actualizado", "logo": c.logo})

    @app.get("/api/logos/<filename>")
    def serve_logo(filename):
        filename = secure_filename(filename)
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        if not Consultorio.query.first():
            consultorio = Consultorio(
                referencia="0001",
                nombre="Consultorio Principal",
                password_hash=generate_password_hash("admin123"),
                logo="",
            )
            db.session.add(consultorio)
            db.session.commit()
            odontologo = Odontologo(
                referencia="0001-01",
                consultorio_id=consultorio.id,
                nombre_usuario="admin",
                nombre="Administrador",
                password_hash=generate_password_hash("admin123"),
                nivel=2,
            )
            db.session.add(odontologo)
            db.session.commit()
            print("Consultorio y admin por defecto creados. Ref consultorio: 0001, usuario: admin, clave: admin123")
        print("Base inicializada")

    @app.cli.command("create-user")
    def cli_create_user():
        nombre = input("Nombre de usuario: ").strip()
        password = input("Clave: ").strip()
        nivel = input("Nivel (1=operador, 2=admin): ").strip()
        if not nombre or not password:
            print("Nombre y clave son obligatorios")
            return
        nivel = int(nivel) if nivel.isdigit() else 1
        if User.query.filter_by(nombre=nombre).first():
            print(f"El usuario '{nombre}' ya existe")
            return
        user = User(nombre=nombre, password_hash=generate_password_hash(password), nivel=nivel)
        db.session.add(user)
        db.session.commit()
        print(f"Usuario '{nombre}' creado con nivel {nivel}")

    @app.get("/api/patients/")
    @require_auth
    def list_patients():
        query = Patient.query.join(Odontologo)
        search = request.args.get("search", "").strip()
        historical = request.args.get("historical")
        show_deleted = request.args.get("deleted")
        query = scope_query(query, Patient)
        if show_deleted != "1":
            query = query.filter(Patient.borrado != "SI")
        if search:
            like = f"%{search}%"
            query = query.filter(
                or_(
                    Patient.last_name.ilike(like),
                    Patient.first_name.ilike(like),
                    Patient.document_number.ilike(like),
                    Patient.legacy_number.cast(String).ilike(like),
                )
            )
        if historical in {"0", "1"}:
            query = query.filter(Patient.is_historical.is_(historical == "1"))
        return paginated(query.order_by(Patient.last_name, Patient.first_name), patient_json)

    @app.post("/api/patients/")
    @require_auth
    def create_patient():
        data = request.get_json() or {}
        validate_patient(data)
        patient = Patient()
        patient.consultorio_id = request.user["consultorio_id"]
        patient.odontologo_id = request.user["odontologo_id"]
        apply_patient(patient, data)
        db.session.add(patient)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Ya existe un paciente con ese numero de legado o documento")
        return jsonify(patient_json(patient)), 201

    @app.get("/api/patients/<int:patient_id>/")
    @require_auth
    def get_patient(patient_id):
        patient = scope_query(Patient.query, Patient).get_or_404(patient_id)
        return jsonify(patient_json(patient))

    @app.put("/api/patients/<int:patient_id>/")
    @require_auth
    def update_patient(patient_id):
        patient = scope_query(Patient.query, Patient).get_or_404(patient_id)
        data = request.get_json() or {}
        validate_patient(data, existing=patient)
        save_change_log(patient, "modified")
        apply_patient(patient, data)
        patient.fecha_modificacion = datetime.utcnow()
        patient.modificado = "SI"
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Ya existe un paciente con ese numero de legado o documento")
        return jsonify(patient_json(patient))

    @app.delete("/api/patients/<int:patient_id>/")
    @require_auth
    def archive_patient(patient_id):
        patient = scope_query(Patient.query, Patient).get_or_404(patient_id)
        save_change_log(patient, "deleted")
        patient.borrado = "SI"
        patient.fecha_modificacion = datetime.utcnow()
        patient.modificado = "SI"
        db.session.commit()
        return jsonify(patient_json(patient))

    @app.get("/api/patients/<int:patient_id>/summary/")
    @require_auth
    def patient_summary(patient_id):
        patient = scope_query(Patient.query, Patient).get_or_404(patient_id)
        return {
            "patient": patient_json(patient),
            "appointments": [appointment_json(item) for item in patient.appointments[:10]],
            "payments": [payment_json(item) for item in patient.payments[:10]],
            "treatments": [treatment_json(item) for item in patient.treatments[:20]],
        }

    @app.get("/api/appointments/")
    @require_auth
    def list_appointments():
        query = Appointment.query.join(Patient)
        query = scope_query(query, Appointment)
        query = query.filter(Appointment.borrado != "SI")
        if request.args.get("date"):
            try:
                query = query.filter(Appointment.date == parse_date(request.args["date"]))
            except ValueError:
                raise ValidationError("Formato de fecha invalido. Use YYYY-MM-DD")
        if request.args.get("patient"):
            query = query.filter(Appointment.patient_id == request.args["patient"])
        return paginated(query.order_by(Appointment.date, Appointment.time), appointment_json)

    @app.post("/api/appointments/")
    @require_auth
    def create_appointment():
        data = request.get_json() or {}
        validate_appointment(data)
        appointment = Appointment()
        appointment.consultorio_id = request.user["consultorio_id"]
        appointment.odontologo_id = request.user["odontologo_id"]
        apply_appointment(appointment, data)
        db.session.add(appointment)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Error al crear el turno")
        return jsonify(appointment_json(appointment)), 201

    @app.get("/api/appointments/<int:appointment_id>/")
    @require_auth
    def get_appointment(appointment_id):
        appointment = scope_query(Appointment.query, Appointment).get_or_404(appointment_id)
        return jsonify(appointment_json(appointment))

    @app.put("/api/appointments/<int:appointment_id>/")
    @require_auth
    def update_appointment(appointment_id):
        appointment = scope_query(Appointment.query, Appointment).get_or_404(appointment_id)
        data = request.get_json() or {}
        validate_appointment(data, existing=appointment)
        save_change_log(appointment, "modified")
        apply_appointment(appointment, data)
        appointment.fecha_modificacion = datetime.utcnow()
        appointment.modificado = "SI"
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Error al actualizar el turno")
        return jsonify(appointment_json(appointment))

    @app.delete("/api/appointments/<int:appointment_id>/")
    @require_auth
    def delete_appointment(appointment_id):
        appointment = scope_query(Appointment.query, Appointment).get_or_404(appointment_id)
        save_change_log(appointment, "deleted")
        appointment.borrado = "SI"
        appointment.fecha_modificacion = datetime.utcnow()
        appointment.modificado = "SI"
        db.session.commit()
        return "", 204

    @app.get("/api/payments/")
    @require_auth
    def list_payments():
        query = Payment.query.join(Patient)
        query = scope_query(query, Payment)
        query = query.filter(Payment.borrado != "SI")
        if request.args.get("patient"):
            query = query.filter(Payment.patient_id == request.args["patient"])
        return paginated(query.order_by(Payment.date.desc(), Payment.id.desc()), payment_json)

    @app.post("/api/payments/")
    @require_auth
    def create_payment():
        data = request.get_json() or {}
        validate_payment(data)
        payment = Payment()
        payment.consultorio_id = request.user["consultorio_id"]
        payment.odontologo_id = request.user["odontologo_id"]
        apply_payment(payment, data)
        db.session.add(payment)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Error al crear el pago")
        return jsonify(payment_json(payment)), 201

    @app.get("/api/payments/<int:payment_id>/")
    @require_auth
    def get_payment(payment_id):
        payment = scope_query(Payment.query, Payment).get_or_404(payment_id)
        return jsonify(payment_json(payment))

    @app.put("/api/payments/<int:payment_id>/")
    @require_auth
    def update_payment(payment_id):
        payment = scope_query(Payment.query, Payment).get_or_404(payment_id)
        data = request.get_json() or {}
        validate_payment(data, existing=payment)
        save_change_log(payment, "modified")
        apply_payment(payment, data)
        payment.fecha_modificacion = datetime.utcnow()
        payment.modificado = "SI"
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Error al actualizar el pago")
        return jsonify(payment_json(payment))

    @app.delete("/api/payments/<int:payment_id>/")
    @require_auth
    def delete_payment(payment_id):
        payment = scope_query(Payment.query, Payment).get_or_404(payment_id)
        save_change_log(payment, "deleted")
        payment.borrado = "SI"
        payment.fecha_modificacion = datetime.utcnow()
        payment.modificado = "SI"
        db.session.commit()
        return "", 204

    @app.get("/api/treatments/")
    @require_auth
    def list_treatments():
        query = Treatment.query.join(Patient)
        query = scope_query(query, Treatment)
        query = query.filter(Treatment.borrado != "SI")
        if request.args.get("patient"):
            query = query.filter(Treatment.patient_id == request.args["patient"])
        return paginated(query.order_by(Treatment.date.desc(), Treatment.id.desc()), treatment_json)

    @app.post("/api/treatments/")
    @require_auth
    def create_treatment():
        data = request.get_json() or {}
        validate_treatment(data)
        treatment = Treatment()
        treatment.consultorio_id = request.user["consultorio_id"]
        treatment.odontologo_id = request.user["odontologo_id"]
        apply_treatment(treatment, data)
        db.session.add(treatment)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Error al crear el trabajo")
        return jsonify(treatment_json(treatment)), 201

    @app.put("/api/treatments/<int:treatment_id>/")
    @require_auth
    def update_treatment(treatment_id):
        treatment = scope_query(Treatment.query, Treatment).get_or_404(treatment_id)
        data = request.get_json() or {}
        validate_treatment(data, existing=treatment)
        save_change_log(treatment, "modified")
        apply_treatment(treatment, data)
        treatment.fecha_modificacion = datetime.utcnow()
        treatment.modificado = "SI"
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ValidationError("Error al actualizar el trabajo")
        return jsonify(treatment_json(treatment))

    @app.delete("/api/treatments/<int:treatment_id>/")
    @require_auth
    def delete_treatment(treatment_id):
        treatment = scope_query(Treatment.query, Treatment).get_or_404(treatment_id)
        save_change_log(treatment, "deleted")
        treatment.borrado = "SI"
        treatment.fecha_modificacion = datetime.utcnow()
        treatment.modificado = "SI"
        db.session.commit()
        return "", 204

    def allowed_media(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_MEDIA

    @app.post("/api/multimedia/")
    @require_auth
    def create_multimedia():
        if "file" not in request.files:
            return jsonify({"error": "validation_error", "message": "No se envio ningun archivo"}), 400
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "validation_error", "message": "El archivo no tiene nombre"}), 400
        if not allowed_media(file.filename):
            return jsonify({"error": "validation_error", "message": "Formato no permitido"}), 400
        patient_id = request.form.get("patient_id")
        if not patient_id:
            return jsonify({"error": "validation_error", "message": "Paciente obligatorio"}), 400
        patient = scope_query(Patient.query, Patient).get(patient_id)
        if not patient:
            return jsonify({"error": "not_found", "message": "Paciente no encontrado"}), 404
        ext = file.filename.rsplit(".", 1)[1].lower()
        media_type = request.form.get("type", "photo")
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(app.config["MEDIA_FOLDER"], unique_name)
        file.save(filepath)
        mm = Multimedia(
            consultorio_id=request.user["consultorio_id"],
            odontologo_id=request.user["odontologo_id"],
            patient_id=int(patient_id),
            type=media_type,
            url=f"/api/media/{unique_name}",
            note=(request.form.get("note") or "").strip(),
            date=date.today(),
        )
        db.session.add(mm)
        db.session.commit()
        return jsonify({
            "id": mm.id,
            "type": mm.type,
            "url": mm.url,
            "note": mm.note,
            "date": date_value(mm.date),
        }), 201

    @app.get("/api/multimedia/")
    @require_auth
    def list_multimedia():
        query = Multimedia.query
        query = scope_query(query, Multimedia)
        if request.args.get("patient"):
            query = query.filter(Multimedia.patient_id == request.args["patient"])
        return paginated(query.order_by(Multimedia.date.desc(), Multimedia.id.desc()), multimedia_json)

    @app.delete("/api/multimedia/<int:media_id>/")
    @require_auth
    def delete_multimedia(media_id):
        mm = scope_query(Multimedia.query, Multimedia).get_or_404(media_id)
        filepath = os.path.join(app.config["MEDIA_FOLDER"], os.path.basename(mm.url))
        if os.path.exists(filepath):
            os.remove(filepath)
        db.session.delete(mm)
        db.session.commit()
        return "", 204

    @app.get("/api/media/<filename>")
    def serve_media(filename):
        filename = secure_filename(filename)
        return send_from_directory(app.config["MEDIA_FOLDER"], filename)

    # ── Servir frontend React (produccion) ──
    FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist")
    if os.path.isdir(FRONTEND_DIR):
        @app.get("/assets/<path:filename>")
        def serve_frontend_assets(filename):
            return send_from_directory(os.path.join(FRONTEND_DIR, "assets"), filename)

        @app.get("/")
        @app.get("/<path:filename>")
        def serve_frontend(filename=""):
            if not filename:
                return send_from_directory(FRONTEND_DIR, "index.html")
            filepath = os.path.join(FRONTEND_DIR, filename)
            if os.path.isfile(filepath):
                return send_from_directory(FRONTEND_DIR, filename)
            return send_from_directory(FRONTEND_DIR, "index.html")

    # ── Presupuesto API ────────────────────────────────────────────
    @app.get("/api/presupuestos/")
    @require_auth
    def list_presupuestos():
        query = Presupuesto.query
        query = scope_query(query, Presupuesto)
        search = request.args.get("search", "").strip()
        if search:
            like = f"%{search}%"
            query = query.filter(
                or_(
                    Presupuesto.paciente_apellido.ilike(like),
                    Presupuesto.paciente_nombre.ilike(like),
                    Presupuesto.paciente_documento.ilike(like),
                    Presupuesto.numero.cast(String).ilike(like),
                )
            )
        return paginated(
            query.order_by(Presupuesto.fecha_creacion.desc()),
            presupuesto_json,
        )

    @app.post("/api/presupuestos/")
    @require_auth
    def create_presupuesto():
        data = request.get_json() or {}
        ultimo = db.session.query(func.max(Presupuesto.numero)).scalar() or 0
        p = Presupuesto(
            consultorio_id=request.user["consultorio_id"],
            odontologo_id=request.user["odontologo_id"],
            patient_id=data.get("patient_id"),
            numero=ultimo + 1,
            validez=data.get("validez", "30 dias"),
            total=Decimal(str(data.get("total", 0))),
            notas=(data.get("notas") or "").strip(),
            paciente_apellido=(data.get("paciente_apellido") or "").strip(),
            paciente_nombre=(data.get("paciente_nombre") or "").strip(),
            paciente_documento=(data.get("paciente_documento") or "").strip(),
            paciente_telefono=(data.get("paciente_telefono") or "").strip(),
            paciente_direccion=(data.get("paciente_direccion") or "").strip(),
        )
        db.session.add(p)
        db.session.flush()
        for idx, item in enumerate(data.get("items", [])):
            db.session.add(PresupuestoItem(
                presupuesto_id=p.id,
                codigo=item.get("codigo", "999999"),
                descripcion=(item.get("descripcion") or "").strip(),
                precio=Decimal(str(item.get("precio", 0))),
                detalle=(item.get("detalle") or "").strip(),
                orden=idx,
            ))
        db.session.commit()
        return jsonify(presupuesto_json(p)), 201

    @app.get("/api/presupuestos/<int:presupuesto_id>/")
    @require_auth
    def get_presupuesto(presupuesto_id):
        p = scope_query(Presupuesto.query, Presupuesto).get_or_404(presupuesto_id)
        return jsonify(presupuesto_json(p))

    @app.delete("/api/presupuestos/<int:presupuesto_id>/")
    @require_auth
    def delete_presupuesto(presupuesto_id):
        p = scope_query(Presupuesto.query, Presupuesto).get_or_404(presupuesto_id)
        db.session.delete(p)
        db.session.commit()
        return "", 204

    @app.get("/api/presupuestos/<int:presupuesto_id>/pdf/")
    @require_auth
    def presupuesto_pdf(presupuesto_id):
        p = scope_query(Presupuesto.query, Presupuesto).get_or_404(presupuesto_id)
        consultorio = Consultorio.query.get(p.consultorio_id)
        odontologo = Odontologo.query.get(p.odontologo_id)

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
        pdf.cell(CW - 120, 6,
                 f"Presupuesto N° {p.numero}  |  {p.fecha_creacion.strftime('%d/%m/%Y %H:%M')}",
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
        for line in [
            f"Apellido y Nombre: {nombre}",
            f"Documento: {p.paciente_documento or '(no indicado)'}          Telefono: {p.paciente_telefono or '(no indicado)'}",
        ]:
            pdf.cell(0, 4.5, line, new_x="LMARGIN", new_y="NEXT")
        if p.paciente_direccion:
            pdf.cell(0, 4.5, f"Domicilio: {p.paciente_direccion}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

        pdf.set_fill_color(*BRAND)
        pdf.set_text_color(*WHITE)
        pdf.set_font("Helvetica", "B", 8)
        col_w = [16, 70, 24, CW - 16 - 70 - 24]
        pdf.set_x(ML)
        for i, h in enumerate(["CODIGO", "DESCRIPCION", "PRECIO", "DETALLE"]):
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
            pdf.cell(col_w[2], 5.5,
                     f"${Decimal(str(item.precio)):,.2f}".replace(",","X").replace(".",",").replace("X","."),
                     border=1, align="R", fill=fill)
            pdf.cell(col_w[3], 5.5, item.detalle[:40], border=1, fill=fill)
            pdf.ln()
            fill = not fill

        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(*BRAND)
        pdf.cell(CW, 7,
                 f"TOTAL: ${Decimal(str(p.total)):,.2f}".replace(",","X").replace(".",",").replace("X","."),
                 new_x="LMARGIN", new_y="NEXT", align="R")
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

        buf = io.BytesIO(bytes(pdf.output()))
        return send_file(buf, mimetype="application/pdf",
                         as_attachment=True,
                         download_name=f"presupuesto_{p.numero}.pdf")

    @app.get("/api/backup/data/")
    @require_auth
    def backup_data():
        user = request.user
        cid = user["consultorio_id"]
        oid = user["odontologo_id"]
        nivel = user.get("nivel", 1)

        def scope(model):
            q = model.query
            if nivel >= 2:
                return q.filter_by(consultorio_id=cid).all()
            return q.filter_by(consultorio_id=cid, odontologo_id=oid).all()

        data = {
            "backup_date": datetime.utcnow().isoformat(),
            "generated_by": "ODONTO Backup System",
            "consultorio": {
                "id": cid,
                "nombre": user.get("consultorio_nombre"),
                "referencia": user.get("consultorio_referencia"),
            },
            "odontologo": {
                "id": oid,
                "nombre": user.get("nombre"),
                "referencia": user.get("odontologo_referencia"),
            },
            "patients": [patient_json(p) for p in scope(Patient)],
            "appointments": [appointment_json(a) for a in scope(Appointment)],
            "payments": [payment_json(p) for p in scope(Payment)],
            "treatments": [treatment_json(t) for t in scope(Treatment)],
            "multimedia": [multimedia_json(m) for m in scope(Multimedia)],
            "configuracion": [
                {
                    "id": c.id,
                    "titulo_pantalla": c.titulo_pantalla,
                    "subtitulo_pantalla": c.subtitulo_pantalla,
                    "pie_reporte": c.pie_reporte,
                    "telefono_reporte": c.telefono_reporte,
                    "email_reporte": c.email_reporte,
                    "web_reporte": c.web_reporte,
                    "datos_impositivos": c.datos_impositivos,
                    "nota_adicional": c.nota_adicional,
                    "activo": c.activo,
                }
                for c in scope(Configuracion)
            ],
            "odontologos": [
                {"id": o.id, "nombre": o.nombre, "nombre_usuario": o.nombre_usuario, "nivel": o.nivel, "activo": o.activo}
                for o in (Odontologo.query.filter_by(consultorio_id=cid).all() if nivel >= 2 else [Odontologo.query.get(oid)])
            ],
        }

        payload = json.dumps(data, indent=2, ensure_ascii=False)
        return Response(
            payload,
            mimetype="application/json",
            headers={"Content-Disposition": "attachment; filename=backup_odonto_datos.json"},
        )

    @app.get("/api/backup/media/")
    @require_auth
    def backup_media():
        user = request.user
        cid = user["consultorio_id"]
        oid = user["odontologo_id"]
        nivel = user.get("nivel", 1)

        if nivel >= 2:
            items = Multimedia.query.filter_by(consultorio_id=cid).all()
        else:
            items = Multimedia.query.filter_by(consultorio_id=cid, odontologo_id=oid).all()

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for mm in items:
                if not mm.url:
                    continue
                basename = os.path.basename(mm.url)
                filepath = os.path.join(app.config["MEDIA_FOLDER"], basename)
                if os.path.exists(filepath):
                    zf.write(filepath, f"media/{basename}")
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype="application/zip",
            as_attachment=True,
            download_name="backup_odonto_multimedia.zip",
        )

    def _restore_backup_data(data, cid, oid, nivel, media_folder=None):
        results = {
            "patients_created": 0, "patients_skipped": 0,
            "appointments_created": 0,
            "payments_created": 0,
            "treatments_created": 0,
            "multimedia_created": 0, "multimedia_skipped": 0,
            "configuracion_created": 0,
        }
        patient_map = {}

        for pdata in data.get("patients", []):
            legacy = pdata.get("legacy_number")
            doc = (pdata.get("document_number") or "").strip()
            existing = Patient.query.filter(
                Patient.consultorio_id == cid,
                Patient.odontologo_id == oid,
                Patient.legacy_number == legacy,
            ).first()
            if existing:
                patient_map[pdata.get("id")] = existing.id
                results["patients_skipped"] += 1
                continue
            patient = Patient(
                consultorio_id=cid,
                odontologo_id=oid,
                legacy_number=int(pdata.get("legacy_number", 0)),
                last_name=(pdata.get("last_name") or "").strip(),
                first_name=(pdata.get("first_name") or "").strip(),
                address=(pdata.get("address") or "").strip(),
                phone=(pdata.get("phone") or "").strip(),
                city=(pdata.get("city") or "").strip(),
                postal_code=(pdata.get("postal_code") or "").strip(),
                document_number=doc,
                document_type=(pdata.get("document_type") or "").strip(),
                sex=(pdata.get("sex") or "").strip(),
                birth_date=parse_date(pdata.get("birth_date")),
                health_insurance=(pdata.get("health_insurance") or "").strip(),
                insurance_number=(pdata.get("insurance_number") or "").strip(),
                holder=(pdata.get("holder") or "").strip(),
                family_group=(pdata.get("family_group") or "").strip(),
                is_historical=bool(pdata.get("is_historical", False)),
                mailing_list=bool(pdata.get("mailing_list", False)),
                admission_date=parse_date(pdata.get("admission_date")),
                notes=(pdata.get("notes") or "").strip(),
            )
            db.session.add(patient)
            db.session.flush()
            patient_map[pdata.get("id")] = patient.id
            results["patients_created"] += 1

        for adata in data.get("appointments", []):
            old_pid = adata.get("patient")
            new_pid = patient_map.get(old_pid)
            if not new_pid:
                results["appointments_created"] += 0
                continue
            appointment = Appointment(
                consultorio_id=cid,
                odontologo_id=oid,
                patient_id=new_pid,
                date=parse_date(adata.get("date")),
                time=parse_decimal(adata.get("time")),
                description=(adata.get("description") or "").strip(),
            )
            db.session.add(appointment)
            results["appointments_created"] += 1

        for pdata in data.get("payments", []):
            old_pid = pdata.get("patient")
            new_pid = patient_map.get(old_pid)
            if not new_pid:
                continue
            payment = Payment(
                consultorio_id=cid,
                odontologo_id=oid,
                patient_id=new_pid,
                date=parse_date(pdata.get("date")),
                payment_amount=parse_decimal(pdata.get("payment_amount")),
                debt_amount=parse_decimal(pdata.get("debt_amount")),
                note=(pdata.get("note") or "").strip(),
                payment_type=(pdata.get("payment_type") or "").strip(),
                legacy_receipt_number=pdata.get("legacy_receipt_number"),
            )
            db.session.add(payment)
            results["payments_created"] += 1

        for tdata in data.get("treatments", []):
            old_pid = tdata.get("patient")
            new_pid = patient_map.get(old_pid)
            if not new_pid:
                continue
            treatment = Treatment(
                consultorio_id=cid,
                odontologo_id=oid,
                patient_id=new_pid,
                tooth_id=tdata.get("tooth"),
                surface=(tdata.get("surface") or "").strip(),
                code=tdata.get("code"),
                treatment=(tdata.get("treatment") or "").strip(),
                previous=bool(tdata.get("previous", False)),
                date=parse_date(tdata.get("date")),
                row=int(tdata.get("row", 0)),
                column=int(tdata.get("column", 0)),
                note=(tdata.get("note") or "").strip(),
            )
            db.session.add(treatment)
            results["treatments_created"] += 1

        for mdata in data.get("multimedia", []):
            old_pid = mdata.get("patient")
            new_pid = patient_map.get(old_pid)
            if not new_pid:
                results["multimedia_skipped"] += 1
                continue
            url = mdata.get("url", "")
            if media_folder and url:
                basename = os.path.basename(url)
                src_path = os.path.join(media_folder, basename)
                if os.path.exists(src_path):
                    dest_name = f"{uuid.uuid4().hex}_{basename}"
                    dest_path = os.path.join(app.config["MEDIA_FOLDER"], dest_name)
                    shutil.copy2(src_path, dest_path)
                    url = f"/api/media/{dest_name}"
            mm = Multimedia(
                consultorio_id=cid,
                odontologo_id=oid,
                patient_id=new_pid,
                type=mdata.get("type", "photo"),
                url=url,
                note=(mdata.get("note") or "").strip(),
                date=parse_date(mdata.get("date")) or date.today(),
            )
            db.session.add(mm)
            results["multimedia_created"] += 1

        for cdata in data.get("configuracion", []):
            existing = Configuracion.query.filter_by(consultorio_id=cid, odontologo_id=oid).first()
            if existing:
                results["configuracion_created"] += 0
                continue
            config = Configuracion(
                consultorio_id=cid,
                odontologo_id=oid,
                titulo_pantalla=(cdata.get("titulo_pantalla") or "").strip(),
                subtitulo_pantalla=(cdata.get("subtitulo_pantalla") or "").strip(),
                pie_reporte=(cdata.get("pie_reporte") or "").strip(),
                telefono_reporte=(cdata.get("telefono_reporte") or "").strip(),
                email_reporte=(cdata.get("email_reporte") or "").strip(),
                web_reporte=(cdata.get("web_reporte") or "").strip(),
                datos_impositivos=(cdata.get("datos_impositivos") or "").strip(),
                nota_adicional=(cdata.get("nota_adicional") or "").strip(),
            )
            db.session.add(config)
            results["configuracion_created"] += 1

        db.session.commit()
        return results

    @app.post("/api/backup/restore/")
    @require_auth
    def backup_restore():
        user = request.user
        cid = user["consultorio_id"]
        oid = user["odontologo_id"]
        nivel = user.get("nivel", 1)

        if "file" not in request.files:
            return jsonify({"error": "validation_error", "message": "No se envio ningun archivo"}), 400
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "validation_error", "message": "El archivo no tiene nombre"}), 400

        filename = file.filename.lower()
        temp_dir = None

        try:
            if filename.endswith(".json"):
                raw = file.read().decode("utf-8")
                data = json.loads(raw)
                results = _restore_backup_data(data, cid, oid, nivel)
                return jsonify({"message": "Restauracion completada", "results": results})

            elif filename.endswith(".zip"):
                temp_dir = os.path.join(app.config["MEDIA_FOLDER"], f"__restore_{uuid.uuid4().hex}")
                os.makedirs(temp_dir, exist_ok=True)
                zip_path = os.path.join(temp_dir, "upload.zip")
                file.save(zip_path)

                data = None
                with zipfile.ZipFile(zip_path, "r") as zf:
                    if "backup_data.json" in zf.namelist():
                        data = json.loads(zf.read("backup_data.json").decode("utf-8"))
                    zf.extractall(temp_dir)

                if not data:
                    shutil.rmtree(temp_dir, ignore_errors=True)
                    return jsonify({"error": "validation_error", "message": "El ZIP no contiene backup_data.json"}), 400

                results = _restore_backup_data(data, cid, oid, nivel, media_folder=temp_dir)
                shutil.rmtree(temp_dir, ignore_errors=True)
                return jsonify({"message": "Restauracion completada", "results": results})

            else:
                return jsonify({"error": "validation_error", "message": "Formato no soportado. Use .json o .zip"}), 400

        except json.JSONDecodeError:
            if temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)
            return jsonify({"error": "validation_error", "message": "El archivo JSON no es valido"}), 400
        except Exception as e:
            if temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)
            logger.exception("Error durante la restauracion")
            return jsonify({"error": "internal_error", "message": f"Error durante la restauracion: {str(e)}"}), 500

    @app.get("/api/backup/full/")
    @require_auth
    def backup_full():
        user = request.user
        cid = user["consultorio_id"]
        oid = user["odontologo_id"]
        nivel = user.get("nivel", 1)

        def scope(model):
            q = model.query
            if nivel >= 2:
                return q.filter_by(consultorio_id=cid).all()
            return q.filter_by(consultorio_id=cid, odontologo_id=oid).all()

        data = {
            "backup_date": datetime.utcnow().isoformat(),
            "generated_by": "ODONTO Backup System",
            "consultorio": {
                "id": cid,
                "nombre": user.get("consultorio_nombre"),
                "referencia": user.get("consultorio_referencia"),
            },
            "odontologo": {
                "id": oid,
                "nombre": user.get("nombre"),
                "referencia": user.get("odontologo_referencia"),
            },
            "patients": [patient_json(p) for p in scope(Patient)],
            "appointments": [appointment_json(a) for a in scope(Appointment)],
            "payments": [payment_json(p) for p in scope(Payment)],
            "treatments": [treatment_json(t) for t in scope(Treatment)],
            "multimedia": [multimedia_json(m) for m in scope(Multimedia)],
            "configuracion": [
                {
                    "id": c.id,
                    "titulo_pantalla": c.titulo_pantalla,
                    "subtitulo_pantalla": c.subtitulo_pantalla,
                    "pie_reporte": c.pie_reporte,
                    "telefono_reporte": c.telefono_reporte,
                    "email_reporte": c.email_reporte,
                    "web_reporte": c.web_reporte,
                    "datos_impositivos": c.datos_impositivos,
                    "nota_adicional": c.nota_adicional,
                    "activo": c.activo,
                }
                for c in scope(Configuracion)
            ],
            "odontologos": [
                {"id": o.id, "nombre": o.nombre, "nombre_usuario": o.nombre_usuario, "nivel": o.nivel, "activo": o.activo}
                for o in (Odontologo.query.filter_by(consultorio_id=cid).all() if nivel >= 2 else [Odontologo.query.get(oid)])
            ],
        }

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("backup_data.json", json.dumps(data, indent=2, ensure_ascii=False))
            if nivel >= 2:
                items = Multimedia.query.filter_by(consultorio_id=cid).all()
            else:
                items = Multimedia.query.filter_by(consultorio_id=cid, odontologo_id=oid).all()
            for mm in items:
                if not mm.url:
                    continue
                basename = os.path.basename(mm.url)
                filepath = os.path.join(app.config["MEDIA_FOLDER"], basename)
                if os.path.exists(filepath):
                    zf.write(filepath, f"media/{basename}")
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype="application/zip",
            as_attachment=True,
            download_name="backup_odonto_completo.zip",
        )

    @app.post("/api/webhook/reminder/callback/")
    def reminder_callback():
        data = request.get_json() or {}
        reminder_id = data.get("reminder_id")
        estado = data.get("estado", "")
        secret = data.get("secret", "")

        log = ReminderLog.query.get(reminder_id) if reminder_id else None
        if not log:
            return jsonify({"error": "not_found"}), 404

        cfg = Configuracion.query.filter_by(consultorio_id=log.consultorio_id, odontologo_id=log.odontologo_id).first()
        if cfg and cfg.recordatorio_webhook_secret and cfg.recordatorio_webhook_secret != secret:
            return jsonify({"error": "invalid_secret"}), 403

        if estado in ("confirmed", "cancelled"):
            log.estado = estado
            log.responded_at = datetime.utcnow()
            log.webhook_response = json.dumps(data)
            db.session.commit()

        return jsonify({"ok": True})

    @app.get("/api/webhook/reminder/log/")
    @require_auth
    def list_reminder_logs():
        query = ReminderLog.query.filter_by(consultorio_id=request.user["consultorio_id"])
        if request.user["nivel"] < 2:
            query = query.filter_by(odontologo_id=request.user["odontologo_id"])
        logs = query.order_by(ReminderLog.created_at.desc()).limit(50).all()
        return jsonify({
            "results": [
                {
                    "id": r.id,
                    "appointment_id": r.appointment_id,
                    "patient_id": r.patient_id,
                    "canal": r.canal,
                    "destinatario": r.destinatario,
                    "estado": r.estado,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "responded_at": r.responded_at.isoformat() if r.responded_at else None,
                }
                for r in logs
            ]
        })

    @app.post("/api/webhook/reminder/test/")
    @require_auth
    def test_reminder_webhook():
        cfg = Configuracion.query.filter_by(consultorio_id=request.user["consultorio_id"], odontologo_id=request.user["odontologo_id"]).first()
        if not cfg or not cfg.recordatorio_webhook_url:
            return jsonify({"error": "no_config", "message": "Configure la URL del webhook primero"}), 400

        payload = json.dumps({
            "test": True,
            "canal": cfg.recordatorio_canal,
            "mensaje": "Este es un mensaje de prueba desde ODONTO",
            "consultorio": request.user.get("consultorio_nombre", ""),
            "odontologo": request.user.get("odontologo_referencia", ""),
        }).encode("utf-8")

        try:
            req = Request(cfg.recordatorio_webhook_url, data=payload, headers={"Content-Type": "application/json"})
            if cfg.recordatorio_webhook_secret:
                req.add_header("X-Webhook-Secret", cfg.recordatorio_webhook_secret)
            resp = urlopen(req, timeout=10)
            response_body = resp.read().decode("utf-8")
            return jsonify({"ok": True, "status": resp.status, "response": response_body})
        except URLError as e:
            return jsonify({"ok": False, "error": str(e.reason)}), 502
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 502

    @app.get("/api/reminders/process/")
    def process_reminders():
        now = datetime.utcnow()
        processed = 0
        configs = Configuracion.query.filter_by(recordatorio_activo=True).all()

        for cfg in configs:
            anticipacion = cfg.recordatorio_anticipacion_hs
            target_from = now + timedelta(hours=anticipacion - 1)
            target_to = now + timedelta(hours=anticipacion + 1)
            target_date_from = target_from.date()
            target_date_to = target_to.date()

            appointments = Appointment.query.filter(
                Appointment.consultorio_id == cfg.consultorio_id,
                Appointment.odontologo_id == cfg.odontologo_id,
                Appointment.date.between(target_date_from, target_date_to),
            ).all()

            for apt in appointments:
                apt_dt = datetime.combine(apt.date, datetime.min.time()) + timedelta(hours=float(apt.time // 100), minutes=float(apt.time % 100))
                diff = (apt_dt - now).total_seconds() / 3600
                if abs(diff - anticipacion) > 2:
                    continue

                existing = ReminderLog.query.filter_by(appointment_id=apt.id, estado="pending").first()
                if existing:
                    continue

                patient = Patient.query.get(apt.patient_id)
                if not patient:
                    continue

                canal = cfg.recordatorio_canal
                destinatario = patient.phone if canal == "sms" else cfg.email_reporte
                if not destinatario:
                    continue

                fecha_str = apt.date.strftime("%d/%m/%Y")
                hora_int = int(float(apt.time))
                hora_str = f"{hora_int // 100:02d}:{hora_int % 100:02d}"

                template = cfg.recordatorio_mensaje_sms if canal == "sms" else cfg.recordatorio_mensaje_email
                if not template:
                    template = "Recordatorio: turno el {fecha} a las {hora} en {consultorio}. Confirme o cancele."
                paciente_nombre = f"{patient.last_name}, {patient.first_name}"
                consultorio_nombre = cfg.consultorio.nombre if cfg.consultorio else ""
                mensaje = template.replace("{fecha}", fecha_str).replace("{hora}", hora_str).replace("{paciente}", paciente_nombre).replace("{consultorio}", consultorio_nombre)

                log = ReminderLog(
                    consultorio_id=cfg.consultorio_id,
                    odontologo_id=cfg.odontologo_id,
                    appointment_id=apt.id,
                    patient_id=apt.patient_id,
                    canal=canal,
                    destinatario=destinatario,
                    estado="pending",
                    webhook_request=json.dumps({"mensaje": mensaje, "fecha": fecha_str, "hora": hora_str}),
                )
                db.session.add(log)
                db.session.flush()

                payload = json.dumps({
                    "reminder_id": log.id,
                    "canal": canal,
                    "destinatario": destinatario,
                    "mensaje": mensaje,
                    "paciente": paciente_nombre,
                    "fecha": fecha_str,
                    "hora": hora_str,
                    "consultorio": consultorio_nombre,
                    "odontologo": cfg.odontologo.nombre if cfg.odontologo else "",
                    "callback_url": f"{request.host_url}api/webhook/reminder/callback/",
                    "secret": cfg.recordatorio_webhook_secret or "",
                }).encode("utf-8")

                try:
                    req = Request(cfg.recordatorio_webhook_url, data=payload, headers={"Content-Type": "application/json"})
                    if cfg.recordatorio_webhook_secret:
                        req.add_header("X-Webhook-Secret", cfg.recordatorio_webhook_secret)
                    resp = urlopen(req, timeout=10)
                    log.webhook_response = resp.read().decode("utf-8")
                    log.estado = "sent"
                except URLError:
                    log.webhook_response = "Error de conexion al webhook"
                except Exception as e:
                    log.webhook_response = str(e)
                db.session.commit()
                processed += 1

        return jsonify({"processed": processed})

    @app.get("/api/mutuales/")
    @require_auth
    def list_mutuales():
        query = Mutual.query.filter_by(consultorio_id=request.user["consultorio_id"])
        if request.user["nivel"] < 2:
            query = query.filter_by(odontologo_id=request.user["odontologo_id"])
        items = query.order_by(Mutual.numero_id).all()
        return jsonify({
            "results": [
                {
                    "id": m.id,
                    "consultorio_id": m.consultorio_id,
                    "odontologo_id": m.odontologo_id,
                    "numero_id": m.numero_id,
                    "numero_mutual": m.numero_mutual,
                    "nombre": m.nombre,
                    "tipo": m.tipo,
                    "direccion": m.direccion,
                    "telefono": m.telefono,
                    "correo": m.correo,
                    "activo": m.activo,
                }
                for m in items
            ]
        })

    @app.post("/api/mutuales/")
    @require_auth
    def create_mutual():
        data = request.get_json() or {}
        nombre = (data.get("nombre") or "").strip()
        if not nombre:
            return jsonify({"error": "validation_error", "message": "El nombre es obligatorio"}), 400

        max_num = db.session.query(db.func.max(Mutual.numero_id)).filter(
            Mutual.consultorio_id == request.user["consultorio_id"],
            Mutual.odontologo_id == request.user["odontologo_id"],
        ).scalar() or 0

        mutual = Mutual(
            consultorio_id=request.user["consultorio_id"],
            odontologo_id=request.user["odontologo_id"],
            numero_id=max_num + 1,
            numero_mutual=(data.get("numero_mutual") or "").strip(),
            nombre=nombre,
            tipo=(data.get("tipo") or "").strip(),
            direccion=(data.get("direccion") or "").strip(),
            telefono=(data.get("telefono") or "").strip(),
            correo=(data.get("correo") or "").strip(),
            activo=data.get("activo", True),
        )
        db.session.add(mutual)
        db.session.commit()
        return jsonify({
            "id": mutual.id,
            "consultorio_id": mutual.consultorio_id,
            "odontologo_id": mutual.odontologo_id,
            "numero_id": mutual.numero_id,
            "numero_mutual": mutual.numero_mutual,
            "nombre": mutual.nombre,
            "tipo": mutual.tipo,
            "direccion": mutual.direccion,
            "telefono": mutual.telefono,
            "correo": mutual.correo,
            "activo": mutual.activo,
        }), 201

    @app.put("/api/mutuales/<int:mutual_id>/")
    @require_auth
    def update_mutual(mutual_id):
        m = scope_query(Mutual.query, Mutual).get_or_404(mutual_id)
        data = request.get_json() or {}
        text_fields = ["nombre", "numero_mutual", "tipo", "direccion", "telefono", "correo"]
        for field in text_fields:
            if field in data:
                setattr(m, field, (data[field] or "").strip())
        if "activo" in data:
            m.activo = bool(data["activo"])
        db.session.commit()
        return jsonify({
            "id": m.id,
            "consultorio_id": m.consultorio_id,
            "odontologo_id": m.odontologo_id,
            "numero_id": m.numero_id,
            "numero_mutual": m.numero_mutual,
            "nombre": m.nombre,
            "tipo": m.tipo,
            "direccion": m.direccion,
            "telefono": m.telefono,
            "correo": m.correo,
            "activo": m.activo,
        })

    @app.delete("/api/mutuales/<int:mutual_id>/")
    @require_auth
    def delete_mutual(mutual_id):
        m = scope_query(Mutual.query, Mutual).get_or_404(mutual_id)
        Patient.query.filter_by(mutual_id=mutual_id).update({"mutual_id": None})
        db.session.delete(m)
        db.session.commit()
        return "", 204

    with app.app_context():
        db.create_all()

    return app


def paginated(query, serializer):
    try:
        page = max(int(request.args.get("page", 1)), 1)
        page_size = min(max(int(request.args.get("page_size", 25)), 1), 100)
    except (ValueError, TypeError):
        raise ValidationError("Parametros de paginacion invalidos")
    total = query.count()
    rows = query.limit(page_size).offset((page - 1) * page_size).all()
    return {"count": total, "results": [serializer(row) for row in rows]}


def date_value(value):
    return value.isoformat() if value else None


def decimal_value(value):
    return str(value) if value is not None else "0.00"


def balance(patient):
    debt = sum(item.debt_amount for item in patient.payments)
    paid = sum(item.payment_amount for item in patient.payments)
    return decimal_value(debt - paid)


def patient_json(patient):
    return {
        "id": patient.id,
        "consultorio_id": patient.consultorio_id,
        "odontologo_id": patient.odontologo_id,
        "legacy_number": patient.legacy_number,
        "last_name": patient.last_name,
        "first_name": patient.first_name,
        "address": patient.address,
        "phone": patient.phone,
        "city": patient.city,
        "postal_code": patient.postal_code,
        "document_number": patient.document_number,
        "document_type": patient.document_type,
        "sex": patient.sex,
        "birth_date": date_value(patient.birth_date),
        "health_insurance": patient.health_insurance,
        "insurance_number": patient.insurance_number,
        "holder": patient.holder,
        "family_group": patient.family_group,
        "mutual_id": patient.mutual_id,
        "mutual_name": patient.mutual.nombre if patient.mutual else "",
        "is_historical": patient.is_historical,
        "mailing_list": patient.mailing_list,
        "admission_date": date_value(patient.admission_date),
        "notes": patient.notes,
        "balance": balance(patient),
    }


def record_state_json(model_instance):
    serializers = {
        Patient: patient_json,
        Appointment: appointment_json,
        Payment: payment_json,
        Treatment: treatment_json,
    }
    serializer = serializers.get(type(model_instance))
    if not serializer:
        return "{}"
    data = serializer(model_instance)
    data.pop("balance", None)
    data.pop("patient_name", None)
    data.pop("mutual_name", None)
    return json.dumps(data, default=str, ensure_ascii=False)


def save_change_log(model_instance, action, user=None):
    if user is None:
        user = getattr(request, "user", {})
    cid = getattr(model_instance, "consultorio_id", None) or user.get("consultorio_id")
    oid = getattr(model_instance, "odontologo_id", None) or user.get("odontologo_id")
    if not cid or not oid:
        return
    log = ChangeLog(
        consultorio_id=cid,
        odontologo_id=oid,
        table_name=model_instance.__tablename__,
        record_id=model_instance.id,
        action=action,
        previous_state=record_state_json(model_instance),
        created_at=datetime.utcnow(),
    )
    db.session.add(log)


def validate_patient(data, existing=None):
    last_name = (data.get("last_name") or "").strip()
    first_name = (data.get("first_name") or "").strip()

    if not last_name:
        raise ValidationError("El apellido es obligatorio")
    if not first_name:
        raise ValidationError("El nombre es obligatorio")

    if len(last_name) > 60:
        raise ValidationError("El apellido no puede tener mas de 60 caracteres")
    if len(first_name) > 60:
        raise ValidationError("El nombre no puede tener mas de 60 caracteres")

    if "birth_date" in data and data["birth_date"]:
        try:
            parsed = parse_date(data["birth_date"])
            if parsed and parsed > date.today():
                raise ValidationError("La fecha de nacimiento no puede ser futura")
        except ValueError:
            raise ValidationError("Formato de fecha de nacimiento invalido. Use YYYY-MM-DD")

    if "admission_date" in data and data["admission_date"]:
        try:
            parse_date(data["admission_date"])
        except ValueError:
            raise ValidationError("Formato de fecha de admision invalido. Use YYYY-MM-DD")

    if "sex" in data and data["sex"]:
        sex = data["sex"].upper()
        if sex not in ("M", "F", "O"):
            raise ValidationError("El sexo debe ser M, F u O")


def apply_patient(patient, data):
    fields = [
        "legacy_number",
        "last_name",
        "first_name",
        "address",
        "phone",
        "city",
        "postal_code",
        "document_number",
        "document_type",
        "sex",
        "health_insurance",
        "insurance_number",
        "holder",
        "family_group",
        "is_historical",
        "mailing_list",
        "notes",
        "mutual_id",
    ]
    for field in fields:
        if field in data:
            setattr(patient, field, data[field])

    if "birth_date" in data:
        patient.birth_date = parse_date(data["birth_date"]) if data["birth_date"] else None
    if "admission_date" in data:
        patient.admission_date = parse_date(data["admission_date"]) if data["admission_date"] else None

    patient.legacy_number = int(patient.legacy_number or 0)
    patient.last_name = (patient.last_name or "").strip()
    patient.first_name = (patient.first_name or "").strip()


def parse_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def parse_decimal(value, default="0.00"):
    if value in (None, ""):
        return Decimal(default)
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return Decimal(default)


def validate_appointment(data, existing=None):
    patient_id = data.get("patient") or data.get("patient_id")
    if patient_id is None and (existing is None or existing.patient_id is None):
        raise ValidationError("El paciente es obligatorio")
    if patient_id is not None:
        try:
            pid = int(patient_id)
            if pid <= 0:
                raise ValidationError("El ID del paciente debe ser positivo")
        except (ValueError, TypeError):
            raise ValidationError("El ID del paciente debe ser un numero valido")
        if not Patient.query.get(pid):
            raise ValidationError("El paciente especificado no existe")

    if "date" in data:
        if not data["date"]:
            raise ValidationError("La fecha del turno es obligatoria")
        try:
            parsed = parse_date(data["date"])
            if parsed and parsed < date.today():
                pass
        except ValueError:
            raise ValidationError("Formato de fecha invalido. Use YYYY-MM-DD")

        if parsed and parsed.weekday() == 6:
            cid = getattr(request, "user", {}).get("consultorio_id") if existing is None else existing.consultorio_id
            oid = getattr(request, "user", {}).get("odontologo_id") if existing is None else existing.odontologo_id
            if cid and oid:
                cfg = Configuracion.query.filter_by(consultorio_id=cid, odontologo_id=oid).first()
                if not cfg or not cfg.recordatorio_permitir_domingos:
                    raise ValidationError("No se permiten turnos los dias domingos")

    if "time" in data and data["time"] is not None:
        try:
            time_val = Decimal(str(data["time"]))
            if time_val < 0:
                raise ValidationError("La hora del turno no puede ser negativa")
            if time_val >= 2400:
                raise ValidationError("La hora del turno debe ser menor a 2400")
        except (InvalidOperation, ValueError, TypeError):
            raise ValidationError("La hora del turno debe ser un numero valido")


def apply_appointment(appointment, data):
    patient_id = data.get("patient")
    if patient_id is None:
        patient_id = data.get("patient_id")
    if patient_id:
        appointment.patient_id = int(patient_id)

    if "date" in data:
        appointment.date = parse_date(data["date"]) if data["date"] else appointment.date
    if "time" in data:
        appointment.time = parse_decimal(data["time"])
    if "description" in data:
        appointment.description = (data["description"] or "").strip()


def validate_payment(data, existing=None):
    patient_id = data.get("patient") or data.get("patient_id")
    if patient_id is None and (existing is None or existing.patient_id is None):
        raise ValidationError("El paciente es obligatorio")
    if patient_id is not None:
        try:
            pid = int(patient_id)
            if pid <= 0:
                raise ValidationError("El ID del paciente debe ser positivo")
        except (ValueError, TypeError):
            raise ValidationError("El ID del paciente debe ser un numero valido")
        if not Patient.query.get(pid):
            raise ValidationError("El paciente especificado no existe")

    if "date" in data:
        if not data["date"]:
            raise ValidationError("La fecha del pago es obligatoria")
        try:
            parse_date(data["date"])
        except ValueError:
            raise ValidationError("Formato de fecha invalido. Use YYYY-MM-DD")

    if "payment_amount" in data and data["payment_amount"] is not None:
        try:
            amount = Decimal(str(data["payment_amount"]))
            if amount < 0:
                raise ValidationError("El monto pagado no puede ser negativo")
        except (InvalidOperation, ValueError, TypeError):
            raise ValidationError("El monto pagado debe ser un numero valido")

    if "debt_amount" in data and data["debt_amount"] is not None:
        try:
            amount = Decimal(str(data["debt_amount"]))
            if amount < 0:
                raise ValidationError("El monto de la deuda no puede ser negativo")
        except (InvalidOperation, ValueError, TypeError):
            raise ValidationError("El monto de la deuda debe ser un numero valido")

    if "payment_type" in data and data["payment_type"]:
        ptype = data["payment_type"].strip().upper()
        valid_types = ("EFECTIVO", "TARJETA", "TRANSFERENCIA", "CHEQUE", "OTRO", "")
        if ptype not in valid_types:
            raise ValidationError(f"Tipo de pago invalido. Valores permitidos: {', '.join(t for t in valid_types if t)}")


def apply_payment(payment, data):
    patient_id = data.get("patient")
    if patient_id is None:
        patient_id = data.get("patient_id")
    if patient_id:
        payment.patient_id = int(patient_id)

    if "date" in data:
        payment.date = parse_date(data["date"]) if data["date"] else payment.date
    if "payment_amount" in data:
        payment.payment_amount = parse_decimal(data["payment_amount"])
    if "debt_amount" in data:
        payment.debt_amount = parse_decimal(data["debt_amount"])
    if "note" in data:
        payment.note = (data["note"] or "").strip()
    if "payment_type" in data:
        payment.payment_type = (data["payment_type"] or "").strip()
    if "legacy_receipt_number" in data:
        value = data["legacy_receipt_number"]
        payment.legacy_receipt_number = int(value) if value not in (None, "") else None


def validate_treatment(data, existing=None):
    patient_id = data.get("patient") or data.get("patient_id")
    if patient_id is None and (existing is None or existing.patient_id is None):
        raise ValidationError("El paciente es obligatorio")
    if patient_id is not None:
        try:
            pid = int(patient_id)
            if pid <= 0:
                raise ValidationError("El ID del paciente debe ser positivo")
        except (ValueError, TypeError):
            raise ValidationError("El ID del paciente debe ser un numero valido")
        if not Patient.query.get(pid):
            raise ValidationError("El paciente especificado no existe")

    tooth_id = data.get("tooth") or data.get("tooth_id")
    if tooth_id and tooth_id not in ("", None):
        try:
            tid = int(tooth_id)
            if tid <= 0:
                raise ValidationError("El ID del diente debe ser positivo")
        except (ValueError, TypeError):
            raise ValidationError("El ID del diente debe ser un numero valido")
        if not Tooth.query.get(tid):
            raise ValidationError("La pieza dental especificada no existe")

    if "date" in data and data["date"]:
        try:
            parse_date(data["date"])
        except ValueError:
            raise ValidationError("Formato de fecha invalido. Use YYYY-MM-DD")

    if "code" in data and data["code"] is not None and data["code"] != "":
        try:
            code = int(data["code"])
            if code < 0:
                raise ValidationError("El codigo de tratamiento no puede ser negativo")
        except (ValueError, TypeError):
            raise ValidationError("El codigo de tratamiento debe ser un numero valido")


def apply_treatment(treatment, data):
    patient_id = data.get("patient")
    if patient_id is None:
        patient_id = data.get("patient_id")
    if patient_id:
        treatment.patient_id = int(patient_id)

    tooth_id = data.get("tooth")
    if tooth_id is None:
        tooth_id = data.get("tooth_id")
    if tooth_id in ("", None):
        treatment.tooth_id = None
    elif tooth_id:
        treatment.tooth_id = int(tooth_id)

    if "surface" in data:
        treatment.surface = (data["surface"] or "").strip()
    if "code" in data:
        value = data["code"]
        treatment.code = int(value) if value not in (None, "") else None
    if "treatment" in data:
        treatment.treatment = (data["treatment"] or "").strip()
    if "previous" in data:
        treatment.previous = bool(data["previous"])
    if "date" in data:
        treatment.date = parse_date(data["date"]) if data["date"] else treatment.date
    if "row" in data:
        treatment.row = int(data["row"] or 0)
    if "column" in data:
        treatment.column = int(data["column"] or 0)
    if "note" in data:
        treatment.note = (data["note"] or "").strip()


def appointment_json(appointment):
    return {
        "id": appointment.id,
        "patient": appointment.patient_id,
        "patient_name": str(appointment.patient),
        "date": date_value(appointment.date),
        "time": decimal_value(appointment.time),
        "description": appointment.description,
    }


def payment_json(payment):
    return {
        "id": payment.id,
        "patient": payment.patient_id,
        "patient_name": str(payment.patient),
        "date": date_value(payment.date),
        "payment_amount": decimal_value(payment.payment_amount),
        "debt_amount": decimal_value(payment.debt_amount),
        "note": payment.note,
        "payment_type": payment.payment_type,
        "legacy_receipt_number": payment.legacy_receipt_number,
    }


def tooth_json(tooth):
    return {"id": tooth.id, "number": tooth.number, "column": tooth.column, "row": tooth.row}


def treatment_json(treatment):
    return {
        "id": treatment.id,
        "patient": treatment.patient_id,
        "patient_name": str(treatment.patient),
        "tooth": treatment.tooth_id,
        "tooth_number": treatment.tooth.number if treatment.tooth else None,
        "surface": treatment.surface,
        "code": treatment.code,
        "treatment": treatment.treatment,
        "previous": treatment.previous,
        "date": date_value(treatment.date),
        "row": treatment.row,
        "column": treatment.column,
        "note": treatment.note,
    }


def contact_json(contact):
    return {
        "id": contact.id,
        "legacy_key": contact.legacy_key,
        "name": contact.name,
        "address": contact.address,
        "city": contact.city,
        "province": contact.province,
        "postal_code": contact.postal_code,
        "phone": contact.phone,
        "date": date_value(contact.date),
    }


def multimedia_json(mm):
    return {
        "id": mm.id,
        "patient": mm.patient_id,
        "type": mm.type,
        "url": mm.url,
        "note": mm.note,
        "date": date_value(mm.date),
    }


def presupuesto_json(p):
    return {
        "id": p.id,
        "consultorio_id": p.consultorio_id,
        "odontologo_id": p.odontologo_id,
        "patient_id": p.patient_id,
        "numero": p.numero,
        "fecha_creacion": date_value(p.fecha_creacion),
        "validez": p.validez,
        "total": str(p.total),
        "notas": p.notas,
        "paciente_apellido": p.paciente_apellido,
        "paciente_nombre": p.paciente_nombre,
        "paciente_documento": p.paciente_documento,
        "paciente_telefono": p.paciente_telefono,
        "paciente_direccion": p.paciente_direccion,
        "items": [presupuesto_item_json(i) for i in p.items],
    }


def presupuesto_item_json(i):
    return {
        "id": i.id,
        "presupuesto_id": i.presupuesto_id,
        "codigo": i.codigo,
        "descripcion": i.descripcion,
        "precio": str(i.precio),
        "detalle": i.detalle,
        "orden": i.orden,
    }


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
