from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class AuthToken(db.Model):
    __tablename__ = "auth_token"
    id = db.Column(db.Integer, primary_key=True)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")

    def __repr__(self):
        return f"<AuthToken odontologo={self.odontologo_id} exp={self.expires_at.isoformat()}>"


class Consultorio(db.Model):
    __tablename__ = "consultorio"
    id = db.Column(db.Integer, primary_key=True)
    referencia = db.Column(db.String(20), unique=True, nullable=False, index=True)
    nombre = db.Column(db.String(120), nullable=False)
    direccion = db.Column(db.String(120), nullable=False, default="")
    localidad = db.Column(db.String(80), nullable=False, default="")
    codigo_postal = db.Column(db.String(20), nullable=False, default="")
    provincia = db.Column(db.String(80), nullable=False, default="")
    sucursal = db.Column(db.String(80), nullable=False, default="")
    telefono = db.Column(db.String(40), nullable=False, default="")
    email = db.Column(db.String(120), nullable=False, default="")
    cuil_cuit = db.Column(db.String(20), nullable=False, default="")
    instagram = db.Column(db.String(120), nullable=False, default="")
    x_twitter = db.Column(db.String(120), nullable=False, default="")
    facebook = db.Column(db.String(120), nullable=False, default="")
    tiktok = db.Column(db.String(120), nullable=False, default="")
    password_hash = db.Column(db.String(256), nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    logo = db.Column(db.String(256), nullable=False, default="")

    odontologos = db.relationship("Odontologo", back_populates="consultorio", lazy="select")

    def __repr__(self):
        return f"<Consultorio {self.referencia} - {self.nombre}>"


class Odontologo(db.Model):
    __tablename__ = "odontologo"
    id = db.Column(db.Integer, primary_key=True)
    referencia = db.Column(db.String(20), unique=True, nullable=False, index=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    nombre_usuario = db.Column(db.String(60), unique=True, nullable=False, index=True)
    nombre = db.Column(db.String(120), nullable=False)
    direccion = db.Column(db.String(120), nullable=False, default="")
    localidad = db.Column(db.String(80), nullable=False, default="")
    codigo_postal = db.Column(db.String(20), nullable=False, default="")
    provincia = db.Column(db.String(80), nullable=False, default="")
    telefono = db.Column(db.String(40), nullable=False, default="")
    email = db.Column(db.String(120), nullable=False, default="")
    cuil_cuit = db.Column(db.String(20), nullable=False, default="")
    instagram = db.Column(db.String(120), nullable=False, default="")
    x_twitter = db.Column(db.String(120), nullable=False, default="")
    facebook = db.Column(db.String(120), nullable=False, default="")
    tiktok = db.Column(db.String(120), nullable=False, default="")
    password_hash = db.Column(db.String(256), nullable=False)
    nivel = db.Column(db.Integer, nullable=False, default=1)
    activo = db.Column(db.Boolean, nullable=False, default=True)

    consultorio = db.relationship("Consultorio", back_populates="odontologos")

    def __repr__(self):
        return f"<Odontologo {self.nombre_usuario} - {self.nombre}>"


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(60), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    nivel = db.Column(db.Integer, nullable=False, default=1)

    def __repr__(self):
        return f"<User {self.nombre} nivel={self.nivel}>"


class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    legacy_number = db.Column(db.Integer, nullable=False, default=0, index=True)
    last_name = db.Column(db.String(60), nullable=False, default="")
    first_name = db.Column(db.String(60), nullable=False, default="")
    address = db.Column(db.String(120), nullable=False, default="")
    phone = db.Column(db.String(40), nullable=False, default="")
    city = db.Column(db.String(80), nullable=False, default="")
    postal_code = db.Column(db.String(20), nullable=False, default="")
    document_number = db.Column(db.String(30), nullable=False, default="")
    document_type = db.Column(db.String(10), nullable=False, default="")
    sex = db.Column(db.String(1), nullable=False, default="")
    birth_date = db.Column(db.Date)
    health_insurance = db.Column(db.String(60), nullable=False, default="")
    insurance_number = db.Column(db.String(40), nullable=False, default="")
    holder = db.Column(db.String(1), nullable=False, default="")
    family_group = db.Column(db.String(1), nullable=False, default="")
    mutual_id = db.Column(db.Integer, db.ForeignKey("mutual.id"), nullable=True)
    is_historical = db.Column(db.Boolean, nullable=False, default=False, index=True)
    mailing_list = db.Column(db.Boolean, nullable=False, default=False)
    admission_date = db.Column(db.Date)
    notes = db.Column(db.Text, nullable=False, default="")
    fecha_modificacion = db.Column(db.DateTime, nullable=True)
    modificado = db.Column(db.String(2), nullable=False, default="NO")
    borrado = db.Column(db.String(2), nullable=False, default="NO")

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    mutual = db.relationship("Mutual")
    appointments = db.relationship("Appointment", back_populates="patient", lazy="select")
    payments = db.relationship("Payment", back_populates="patient", lazy="select", cascade="all, delete-orphan")
    treatments = db.relationship("Treatment", back_populates="patient", lazy="select", cascade="all, delete-orphan")

    def __str__(self):
        return f"{self.last_name}, {self.first_name} ({self.legacy_number})"


class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    time = db.Column(db.Numeric(5, 2), nullable=False)
    description = db.Column(db.String(120), nullable=False, default="")
    fecha_modificacion = db.Column(db.DateTime, nullable=True)
    modificado = db.Column(db.String(2), nullable=False, default="NO")
    borrado = db.Column(db.String(2), nullable=False, default="NO")

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    patient = db.relationship("Patient", back_populates="appointments")


class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    payment_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    debt_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    note = db.Column(db.String(120), nullable=False, default="")
    payment_type = db.Column(db.String(10), nullable=False, default="")
    legacy_receipt_number = db.Column(db.Integer)
    fecha_modificacion = db.Column(db.DateTime, nullable=True)
    modificado = db.Column(db.String(2), nullable=False, default="NO")
    borrado = db.Column(db.String(2), nullable=False, default="NO")

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    patient = db.relationship("Patient", back_populates="payments")


class Tooth(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.Integer, unique=True, nullable=False)
    column = db.Column(db.Integer, nullable=False, default=0)
    row = db.Column(db.Integer, nullable=False, default=0)


class Treatment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False, index=True)
    tooth_id = db.Column(db.Integer, db.ForeignKey("tooth.id"))
    surface = db.Column(db.String(10), nullable=False, default="")
    code = db.Column(db.Integer)
    treatment = db.Column(db.String(40), nullable=False, default="")
    previous = db.Column(db.Boolean, nullable=False, default=False)
    date = db.Column(db.Date, index=True)
    row = db.Column(db.Integer, nullable=False, default=0)
    column = db.Column(db.Integer, nullable=False, default=0)
    note = db.Column(db.String(120), nullable=False, default="")
    fecha_modificacion = db.Column(db.DateTime, nullable=True)
    modificado = db.Column(db.String(2), nullable=False, default="NO")
    borrado = db.Column(db.String(2), nullable=False, default="NO")

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    patient = db.relationship("Patient", back_populates="treatments")
    tooth = db.relationship("Tooth")


class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    legacy_key = db.Column(db.String(20), nullable=False, default="", index=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(120), nullable=False, default="")
    city = db.Column(db.String(80), nullable=False, default="")
    province = db.Column(db.String(80), nullable=False, default="")
    postal_code = db.Column(db.String(20), nullable=False, default="")
    phone = db.Column(db.String(40), nullable=False, default="")
    date = db.Column(db.Date)

    consultorio = db.relationship("Consultorio")


class TreatmentCatalog(db.Model):
    __tablename__ = "treatment_catalog"
    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(60), nullable=False, default="")
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(20), nullable=False, default="")
    color = db.Column(db.String(40), nullable=False, default="")
    symbol = db.Column(db.String(40), nullable=False, default="")

    def __repr__(self):
        return f"<TreatmentCatalog {self.code} - {self.name}>"


class ClinicalSymbol(db.Model):
    __tablename__ = "clinical_symbol"
    id = db.Column(db.Integer, primary_key=True)
    situation = db.Column(db.String(120), nullable=False)
    color = db.Column(db.String(40), nullable=False, default="")
    symbol = db.Column(db.String(120), nullable=False, default="")

    def __repr__(self):
        return f"<ClinicalSymbol {self.situation}>"


class Arancel(db.Model):
    __tablename__ = "arancel"
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), nullable=False, unique=True)
    descripcion = db.Column(db.String(200), nullable=False)
    importe = db.Column(db.Numeric(12, 2), nullable=False)
    fecha = db.Column(db.Date, nullable=False)

    def __repr__(self):
        return f"<Arancel {self.codigo} - ${self.importe}>"


class Configuracion(db.Model):
    __tablename__ = "configuracion"
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    titulo_pantalla = db.Column(db.String(120), nullable=False, default="")
    subtitulo_pantalla = db.Column(db.String(200), nullable=False, default="")
    pie_reporte = db.Column(db.String(200), nullable=False, default="")
    telefono_reporte = db.Column(db.String(40), nullable=False, default="")
    email_reporte = db.Column(db.String(120), nullable=False, default="")
    web_reporte = db.Column(db.String(120), nullable=False, default="")
    datos_impositivos = db.Column(db.Text, nullable=False, default="")
    nota_adicional = db.Column(db.Text, nullable=False, default="")
    activo = db.Column(db.Boolean, nullable=False, default=True)

    # Recordatorio de turnos
    recordatorio_activo = db.Column(db.Boolean, nullable=False, default=False)
    recordatorio_canal = db.Column(db.String(10), nullable=False, default="sms")
    recordatorio_webhook_url = db.Column(db.String(500), nullable=False, default="")
    recordatorio_webhook_secret = db.Column(db.String(200), nullable=False, default="")
    recordatorio_anticipacion_hs = db.Column(db.Integer, nullable=False, default=24)
    recordatorio_permitir_domingos = db.Column(db.Boolean, nullable=False, default=False)
    recordatorio_mensaje_sms = db.Column(db.Text, nullable=False, default="")
    recordatorio_mensaje_email = db.Column(db.Text, nullable=False, default="")

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")

    def __repr__(self):
        return f"<Configuracion consultorio={self.consultorio_id} odontologo={self.odontologo_id}>"


class Mutual(db.Model):
    __tablename__ = "mutual"
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    numero_id = db.Column(db.Integer, nullable=False, default=0, index=True)
    numero_mutual = db.Column(db.String(40), nullable=False, default="")
    nombre = db.Column(db.String(120), nullable=False, default="")
    tipo = db.Column(db.String(40), nullable=False, default="")
    direccion = db.Column(db.String(120), nullable=False, default="")
    telefono = db.Column(db.String(40), nullable=False, default="")
    correo = db.Column(db.String(120), nullable=False, default="")
    activo = db.Column(db.Boolean, nullable=False, default=True)

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")

    def __repr__(self):
        return f"<Mutual {self.nombre}>"


class ChangeLog(db.Model):
    __tablename__ = "change_log"
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    table_name = db.Column(db.String(40), nullable=False, index=True)
    record_id = db.Column(db.Integer, nullable=False, index=True)
    action = db.Column(db.String(10), nullable=False)
    previous_state = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")

    def __repr__(self):
        return f"<ChangeLog {self.table_name}#{self.record_id} {self.action}>"


class ReminderLog(db.Model):
    __tablename__ = "reminder_log"
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointment.id"), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    canal = db.Column(db.String(10), nullable=False, default="sms")
    destinatario = db.Column(db.String(200), nullable=False, default="")
    estado = db.Column(db.String(20), nullable=False, default="pending")
    webhook_request = db.Column(db.Text, nullable=True)
    webhook_response = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    responded_at = db.Column(db.DateTime, nullable=True)

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    appointment = db.relationship("Appointment")
    patient = db.relationship("Patient")

    def __repr__(self):
        return f"<ReminderLog {self.id} estado={self.estado}>"


class Multimedia(db.Model):
    __tablename__ = "multimedia"
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False, index=True)
    type = db.Column(db.String(10), nullable=False, default="photo")
    url = db.Column(db.String(256), nullable=False)
    note = db.Column(db.String(200), nullable=False, default="")
    date = db.Column(db.Date, nullable=False)

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    patient = db.relationship("Patient")

    def __repr__(self):
        return f"<Multimedia {self.type} - {self.url}>"


class Presupuesto(db.Model):
    __tablename__ = "presupuesto"
    id = db.Column(db.Integer, primary_key=True)
    consultorio_id = db.Column(db.Integer, db.ForeignKey("consultorio.id"), nullable=False, index=True)
    odontologo_id = db.Column(db.Integer, db.ForeignKey("odontologo.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=True, index=True)
    numero = db.Column(db.Integer, nullable=False, index=True)
    fecha_creacion = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    validez = db.Column(db.String(60), nullable=False, default="30 días")
    total = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    notas = db.Column(db.Text, nullable=False, default="")

    # Datos del paciente (para lookup o manual)
    paciente_apellido = db.Column(db.String(60), nullable=False, default="")
    paciente_nombre = db.Column(db.String(60), nullable=False, default="")
    paciente_documento = db.Column(db.String(30), nullable=False, default="")
    paciente_telefono = db.Column(db.String(40), nullable=False, default="")
    paciente_direccion = db.Column(db.String(120), nullable=False, default="")

    consultorio = db.relationship("Consultorio")
    odontologo = db.relationship("Odontologo")
    patient = db.relationship("Patient")
    items = db.relationship("PresupuestoItem", back_populates="presupuesto",
                            lazy="select", cascade="all, delete-orphan",
                            order_by="PresupuestoItem.orden")

    def __repr__(self):
        return f"<Presupuesto #{self.numero} - {self.paciente_apellido}>"


class PresupuestoItem(db.Model):
    __tablename__ = "presupuesto_item"
    id = db.Column(db.Integer, primary_key=True)
    presupuesto_id = db.Column(db.Integer, db.ForeignKey("presupuesto.id"), nullable=False, index=True)
    codigo = db.Column(db.String(20), nullable=False, default="999999")
    descripcion = db.Column(db.String(200), nullable=False)
    precio = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    detalle = db.Column(db.String(300), nullable=False, default="")
    orden = db.Column(db.Integer, nullable=False, default=0)

    presupuesto = db.relationship("Presupuesto", back_populates="items")

    def __repr__(self):
        return f"<PresupuestoItem {self.codigo} - ${self.precio}>"
