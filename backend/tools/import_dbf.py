import argparse
import sys
from decimal import Decimal
from pathlib import Path

from dbfread import DBF

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from app import create_app  # noqa: E402
from models import Appointment, Contact, Patient, Payment, Tooth, Treatment, db  # noqa: E402


def text(value):
    return str(value or "").strip()


def number(value, default=0):
    if value in (None, ""):
        return default
    return int(value)


def money(value):
    if value in (None, ""):
        return Decimal("0.00")
    return Decimal(str(value))


def table(path, name):
    return DBF(path / f"{name}.DBF", load=True, encoding="cp850", char_decode_errors="ignore")


def upsert_patient(row):
    legacy_number = number(row.get("NUMERO"))
    if not legacy_number:
        return

    patient = Patient.query.filter_by(legacy_number=legacy_number).first() or Patient(legacy_number=legacy_number)
    patient.last_name = text(row.get("APELLIDO"))
    patient.first_name = text(row.get("NOMBRE"))
    patient.address = text(row.get("DOMICILIO"))
    patient.phone = text(row.get("TELEFONO"))
    patient.city = text(row.get("LOCALIDAD"))
    patient.postal_code = text(row.get("COD_POSTAL"))
    patient.document_number = text(row.get("DOCUMENTO"))
    patient.document_type = text(row.get("TIPO"))
    patient.sex = text(row.get("SEXO"))
    patient.birth_date = row.get("FEC_NAC")
    patient.health_insurance = text(row.get("OBRA_SOC"))
    patient.insurance_number = text(row.get("NUMERO_OS"))
    patient.holder = text(row.get("TITULAR"))
    patient.family_group = text(row.get("GRUPO_FAM"))
    patient.is_historical = number(row.get("HISTORICO")) == 1
    patient.mailing_list = text(row.get("LISTA")) == "*"
    patient.admission_date = row.get("FEC_ING")
    patient.notes = text(row.get("OBSERVACIO"))
    db.session.add(patient)


def import_patients(source):
    for row in table(source, "PACIENTE"):
        upsert_patient(row)
    db.session.commit()


def import_teeth(source):
    for row in table(source, "DIENTE"):
        tooth_number = number(row.get("DIENTE"))
        tooth = Tooth.query.filter_by(number=tooth_number).first() or Tooth(number=tooth_number)
        tooth.column = number(row.get("COLUMNA"))
        tooth.row = number(row.get("FILA"))
        db.session.add(tooth)
    db.session.commit()


def patient_by_legacy(legacy_number):
    return Patient.query.filter_by(legacy_number=number(legacy_number)).first()


def import_appointments(source):
    Appointment.query.delete()
    for row in table(source, "TURNO"):
        patient = patient_by_legacy(row.get("NUMERO"))
        if patient:
            db.session.add(
                Appointment(
                    patient=patient,
                    date=row.get("FECHA"),
                    time=money(row.get("HORA")),
                    description=text(row.get("TRABAJO")),
                )
            )
    db.session.commit()


def import_payments(source):
    Payment.query.delete()
    for row in table(source, "PAGOS"):
        patient = patient_by_legacy(row.get("NUMERO"))
        if patient:
            db.session.add(
                Payment(
                    patient=patient,
                    date=row.get("FECHA"),
                    payment_amount=money(row.get("PAGO")),
                    debt_amount=money(row.get("DEUDA")),
                    note=text(row.get("OBSERVACIO")),
                    payment_type=text(row.get("EF")),
                    legacy_receipt_number=number(row.get("NRO"), None),
                )
            )
    db.session.commit()


def import_treatments(source):
    Treatment.query.delete()
    for row in table(source, "TRABAJO"):
        patient = patient_by_legacy(row.get("NUMERO"))
        if not patient:
            continue
        tooth = Tooth.query.filter_by(number=number(row.get("DIENTE"))).first()
        db.session.add(
            Treatment(
                patient=patient,
                tooth=tooth,
                surface=text(row.get("CARA")),
                code=number(row.get("CODIGO"), None),
                treatment=text(row.get("TRABAJO")),
                previous=number(row.get("ANTERIOR")) == 1,
                date=row.get("FECHA"),
                row=number(row.get("FILA")),
                column=number(row.get("COLUMNA")),
                note=text(row.get("OBSERVACIO")),
            )
        )
    db.session.commit()


def import_contacts(source):
    Contact.query.delete()
    for row in table(source, "AGENDA0"):
        name = text(row.get("NOMBRE"))
        if name:
            db.session.add(
                Contact(
                    legacy_key=text(row.get("CLAVE")),
                    name=name,
                    address=text(row.get("DOMICILIO")),
                    city=text(row.get("LOCALIDAD")),
                    province=text(row.get("PROVINCIA")),
                    postal_code=text(row.get("CODPOSTAL")),
                    phone=text(row.get("TELEFONO")),
                    date=row.get("FECHA"),
                )
            )
    db.session.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        default=str(ROOT.parent.parent / "PRGGRAL" / "ODONTO"),
        help="Carpeta con los DBF originales de ODONTO",
    )
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        db.create_all()
        source = Path(args.source)
        import_patients(source)
        import_teeth(source)
        import_appointments(source)
        import_payments(source)
        import_treatments(source)
        import_contacts(source)

        print("Importacion finalizada")
        print("patients", Patient.query.count())
        print("appointments", Appointment.query.count())
        print("payments", Payment.query.count())
        print("treatments", Treatment.query.count())
        print("teeth", Tooth.query.count())
        print("contacts", Contact.query.count())


if __name__ == "__main__":
    main()
