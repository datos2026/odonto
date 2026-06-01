import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from app import app, db
from models import Consultorio, Odontologo
from werkzeug.security import generate_password_hash

with app.app_context():
    try:
        from sqlalchemy import text
        conn = db.engine.connect()

        result = conn.execute(text("PRAGMA table_info(consultorio)"))
        columns = [row[1] for row in result.fetchall()]
        if "logo" not in columns:
            conn.execute(text("ALTER TABLE consultorio ADD COLUMN logo VARCHAR(256) DEFAULT ''"))
            conn.commit()
            print("Added logo column to consultorio")
        else:
            print("logo column already exists in consultorio")
    except Exception as e:
        print(f"Logo migration error: {e}")

    db.create_all()

    existing_consultorio = Consultorio.query.first()
    if not existing_consultorio:
        consultorio = Consultorio(
            referencia="0001",
            nombre="Consultorio Principal",
            direccion="",
            localidad="",
            codigo_postal="",
            provincia="",
            sucursal="",
            telefono="",
            email="",
            cuil_cuit="",
            instagram="",
            x_twitter="",
            facebook="",
            tiktok="",
            password_hash=generate_password_hash("admin123"),
            activo=True,
            logo="",
        )
        db.session.add(consultorio)
        db.session.commit()
        print(f"Created default consultorio: ref={consultorio.referencia}, password=admin123")

        odontologo = Odontologo(
            referencia="0001-01",
            consultorio_id=consultorio.id,
            nombre_usuario="admin",
            nombre="Administrador",
            direccion="",
            localidad="",
            codigo_postal="",
            provincia="",
            telefono="",
            email="",
            cuil_cuit="",
            instagram="",
            x_twitter="",
            facebook="",
            tiktok="",
            password_hash=generate_password_hash("admin123"),
            nivel=2,
            activo=True,
        )
        db.session.add(odontologo)
        db.session.commit()
        print(f"Created default odontologo: ref={odontologo.referencia}, user=admin, password=admin123")
    else:
        print(f"Consultorio exists: {existing_consultorio.referencia} - {existing_consultorio.nombre}")
        odontologo = Odontologo.query.first()
        if odontologo:
            print(f"Odontologo exists: {odontologo.referencia} - {odontologo.nombre_usuario}")

    try:
        from sqlalchemy import text
        conn = db.engine.connect()

        consultorio_id = Consultorio.query.first().id
        odontologo_id = Odontologo.query.first().id

        tables_to_update = ["patient", "appointment", "payment", "treatment", "contact"]
        for table in tables_to_update:
            try:
                result = conn.execute(text(f"PRAGMA table_info({table})"))
                columns = [row[1] for row in result.fetchall()]
                if "consultorio_id" not in columns:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN consultorio_id INTEGER DEFAULT {consultorio_id}"))
                    print(f"Added consultorio_id to {table}")
                if "odontologo_id" not in columns:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN odontologo_id INTEGER DEFAULT {odontologo_id}"))
                    print(f"Added odontologo_id to {table}")

                conn.execute(text(f"UPDATE {table} SET consultorio_id = {consultorio_id} WHERE consultorio_id IS NULL"))
                conn.execute(text(f"UPDATE {table} SET odontologo_id = {odontologo_id} WHERE odontologo_id IS NULL"))
                conn.commit()
                print(f"Updated existing records in {table}")
            except Exception as e:
                print(f"Error updating {table}: {e}")
                conn.rollback()

        print("Migration complete!")
    except Exception as e:
        print(f"Migration error: {e}")

    try:
        from sqlalchemy import text
        conn = db.engine.connect()
        result = conn.execute(text("PRAGMA table_info(multimedia)"))
        columns = [row[1] for row in result.fetchall()]
        if not columns:
            conn.execute(text("""
                CREATE TABLE multimedia (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    consultorio_id INTEGER NOT NULL,
                    odontologo_id INTEGER NOT NULL,
                    patient_id INTEGER NOT NULL,
                    type VARCHAR(10) NOT NULL DEFAULT 'photo',
                    url VARCHAR(256) NOT NULL,
                    note VARCHAR(200) DEFAULT '',
                    date DATE NOT NULL
                )
            """))
            conn.commit()
            print("Created multimedia table")
        else:
            print("multimedia table already exists")
    except Exception as e:
        print(f"Multimedia table error: {e}")

    try:
        from sqlalchemy import text
        conn = db.engine.connect()
        result = conn.execute(text("PRAGMA table_info(configuracion)"))
        columns = [row[1] for row in result.fetchall()]
        if not columns:
            conn.execute(text("""
                CREATE TABLE configuracion (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    consultorio_id INTEGER NOT NULL,
                    odontologo_id INTEGER NOT NULL,
                    titulo_pantalla VARCHAR(120) DEFAULT '',
                    subtitulo_pantalla VARCHAR(200) DEFAULT '',
                    pie_reporte VARCHAR(200) DEFAULT '',
                    telefono_reporte VARCHAR(40) DEFAULT '',
                    email_reporte VARCHAR(120) DEFAULT '',
                    web_reporte VARCHAR(120) DEFAULT '',
                    datos_impositivos TEXT DEFAULT '',
                    nota_adicional TEXT DEFAULT '',
                    active BOOLEAN DEFAULT 1
                )
            """))
            conn.commit()
            print("Created configuracion table")
        else:
            print("configuracion table already exists")
    except Exception as e:
        print(f"Configuracion table error: {e}")
