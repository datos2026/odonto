"""Test saving a Presupuesto with no patient data."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from flask import Flask
from sqlalchemy import func
from models import Presupuesto, PresupuestoItem, Consultorio, Odontologo, db

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(
    os.path.dirname(__file__), "..", "backend", "instance", "odonto.sqlite3")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["TESTING"] = True
db.init_app(app)

def _decimal(v):
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

with app.app_context():
    db.create_all()
    
    # Check consultorio and odontologo
    consultorio = Consultorio.query.filter_by(activo=True).first()
    print(f"Consultorio activo: {consultorio} (id={consultorio.id if consultorio else 'NONE'})")
    
    odontologo = Odontologo.query.filter_by(activo=True).first()
    print(f"Odontologo activo: {odontologo} (id={odontologo.id if odontologo else 'NONE'})")
    
    if not odontologo:
        # Check if ANY odontologo exists
        odontologo = Odontologo.query.first()
        print(f"Any odontologo: {odontologo} (id={odontologo.id if odontologo else 'NONE'})")
    
    # Set IDs
    cid = consultorio.id if consultorio else 1
    oid = odontologo.id if odontologo else 1
    
    print(f"Would use: consultorio_id={cid}, odontologo_id={oid}")
    
    # Check if these IDs actually exist
    c_exists = Consultorio.query.get(cid) is not None
    o_exists = Odontologo.query.get(oid) is not None
    print(f"Consultorio {cid} exists: {c_exists}")
    print(f"Odontologo {oid} exists: {o_exists}")
    
    if not o_exists:
        print("ERROR: No odontologo found! This would cause FK violation.")
        print("Creating a test odontologo...")
        if consultorio:
            o = Odontologo(
                referencia="TEST",
                consultorio_id=consultorio.id,
                nombre_usuario="test",
                nombre="Odontologo Test",
                password_hash="x",
                activo=True,
            )
            db.session.add(o)
            db.session.commit()
            print(f"Created odontologo id={o.id}")
            oid = o.id
    
    # Try to save a Presupuesto with NO patient data
    try:
        ultimo = db.session.query(func.max(Presupuesto.numero)).scalar() or 0
        print(f"Ultimo numero: {ultimo}")
        
        p = Presupuesto(
            consultorio_id=cid,
            odontologo_id=oid,
            patient_id=None,
            numero=ultimo + 1,
            validez="30 dias",
            total=_decimal(0),
            notas="Test sin paciente",
            paciente_apellido="",
            paciente_nombre="",
            paciente_documento="",
            paciente_telefono="",
            paciente_direccion="",
        )
        db.session.add(p)
        db.session.flush()
        
        pi = PresupuestoItem(
            presupuesto_id=p.id,
            codigo="999999",
            descripcion="Test item",
            precio=_decimal(1000),
            detalle="Sin paciente",
            orden=0,
        )
        db.session.add(pi)
        db.session.commit()
        print(f"SUCCESS! Saved Presupuesto #{p.numero} with id={p.id}")
        
        # Clean up test record
        db.session.delete(pi)
        db.session.delete(p)
        db.session.commit()
        print("Test record cleaned up.")
        
    except Exception as e:
        db.session.rollback()
        print(f"ERROR: {type(e).__name__}: {e}")
    
    print("DONE")
