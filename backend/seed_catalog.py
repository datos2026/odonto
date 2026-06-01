import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from models import db, TreatmentCatalog, ClinicalSymbol

treatment_data = [
    ("Consulta", "Examen, diagnostico, fichado y plan de tratamiento", "01.01", "Azul / negro", "HC, DX, PLAN"),
    ("Consulta", "Consulta de urgencia", "01.04", "Rojo", "URG"),
    ("Prevencion", "Tartrectomia / limpieza / cepillado mecanico", "05.01", "Azul", "LIM, TART"),
    ("Prevencion", "Consulta preventiva + fluor", "05.02", "Verde / azul", "FLUOR, F"),
    ("Prevencion", "Cariostaticos por hemiarcada", "05.03", "Verde", "CARIO"),
    ("Prevencion", "Enseñanza de higiene / control de placa", "05.04", "Verde", "HIG, PLACA"),
    ("Prevencion", "Sellante de puntos y fisuras", "05.05", "Azul si esta realizado, rojo si esta indicado", "S"),
    ("Operatoria", "Caries detectada", "", "Rojo", "Mancha sobre cara afectada"),
    ("Operatoria", "Obturacion con amalgama simple", "02.01", "Azul", "AM"),
    ("Operatoria", "Obturacion con amalgama compuesta/compleja", "02.02", "Azul", "AM-C"),
    ("Operatoria", "Obturacion con amalgama globalizada", "02.03", "Azul", "AM-G"),
    ("Operatoria", "Amalgama con refuerzo en conducto", "02.04", "Azul", "AM-RC"),
    ("Operatoria", "Composite simple", "02.05", "Naranja / azul", "RES"),
    ("Operatoria", "Composite compuesto", "02.06", "Naranja / azul", "RES-C"),
    ("Operatoria", "Composite globalizado", "02.07", "Naranja / azul", "RES-G"),
    ("Operatoria", "Reconstruccion de angulo anterior", "02.08", "Naranja / azul", "RA"),
    ("Operatoria", "Restauracion en mal estado", "", "Rojo", "ME"),
    ("Operatoria", "Fractura dentaria", "", "Rojo", "Linea zigzag"),
    ("Endodoncia", "Tratamiento de conducto unirradicular", "03.01", "Azul realizado / rojo indicado", "ENDO-1"),
    ("Endodoncia", "Tratamiento multirradicular, 2 conductos", "03.02", "Azul / rojo", "ENDO-2"),
    ("Endodoncia", "Tratamiento multirradicular, 3 conductos", "03.03", "Azul / rojo", "ENDO-3"),
    ("Endodoncia", "Tratamiento multirradicular, 4 conductos", "03.04", "Azul / rojo", "ENDO-4"),
    ("Endodoncia", "Biopulpectomia parcial", "03.05", "Azul / rojo", "BP"),
    ("Endodoncia", "Necropulpectomia parcial / momificacion", "03.06", "Azul / rojo", "NP"),
    ("Endodoncia", "Desobturacion de conducto", "03.07", "Rojo / azul al finalizar", "DES-OBT"),
    ("Protesis fija", "Incrustacion metalica simple", "04.01.01", "Azul", "INCR-M"),
    ("Protesis fija", "Incrustacion metalica compuesta", "04.01.02", "Azul", "INCR-MC"),
    ("Protesis fija", "Incrustacion de porcelana", "04.01.03", "Azul", "INCR-P"),
    ("Protesis fija", "Corona colada entera", "04.01.04", "Azul", "CC"),
    ("Protesis fija", "Corona colada con frente / veneer", "04.01.05", "Azul", "CCV"),
    ("Protesis fija", "Corona revestida en acrilico", "04.01.06", "Azul", "CRA"),
    ("Protesis fija", "Corona espiga", "04.01.07", "Azul", "CE"),
    ("Protesis fija", "Perno muñon simple", "04.01.08", "Azul", "PM"),
    ("Protesis fija", "Perno muñon seccionado o pasante", "04.01.09", "Azul", "PMS"),
    ("Protesis fija", "Tramo de puente colado", "04.01.10", "Azul", "PUENTE"),
    ("Protesis fija", "Corona de acrilico", "04.01.11", "Azul / verde si provisoria", "CA"),
    ("Protesis fija", "Elemento provisorio", "04.01.12", "Verde", "PROV"),
    ("Protesis fija", "Corona porcelana sobre metal", "04.01.13", "Azul", "CMP"),
    ("Protesis fija", "Tramo de puente porcelana sobre metal", "04.01.14", "Azul", "PMP"),
    ("Protesis fija", "Extraccion de corona y/o perno", "04.01.15", "Rojo / azul al realizar", "RET-COR"),
    ("Protesis removible", "Protesis acrilica hasta 4 dientes", "04.02.01", "Azul", "PPR-A"),
    ("Protesis removible", "Protesis acrilica 5 o mas dientes", "04.02.02", "Azul", "PPR-A5"),
    ("Protesis removible", "Cromo cobalto hasta 4 dientes", "04.02.03", "Azul", "PPR-CC"),
    ("Protesis removible", "Cromo cobalto 5 o mas dientes", "04.02.04", "Azul", "PPR-CC5"),
    ("Protesis removible", "Protesis parcial inmediata", "04.02.05", "Azul / verde", "PPI"),
    ("Protesis completa", "Protesis completa superior", "04.03.01", "Azul", "PCS"),
    ("Protesis completa", "Protesis completa inferior", "04.03.02", "Azul", "PCI"),
    ("Protesis completa", "Protesis completa inmediata", "04.03.03", "Azul / verde", "PCI-INM"),
    ("Protesis completa", "Base colada para protesis completa", "04.03.04", "Azul", "BASE"),
    ("Composturas", "Compostura simple de protesis", "04.04.01", "Azul", "COMP"),
    ("Composturas", "Compostura con agregado de un diente", "04.04.02", "Azul", "COMP-D"),
    ("Composturas", "Compostura con agregado de retenedor", "04.04.03", "Azul", "COMP-R"),
    ("Composturas", "Compostura con diente y retenedor", "04.04.04", "Azul", "COMP-DR"),
    ("Composturas", "Dientes subsiguientes", "04.04.05", "Azul", "+D"),
    ("Composturas", "Retenedor subsiguiente", "04.04.06", "Azul", "+R"),
    ("Composturas", "Soldado de retencion en cromo cobalto", "04.04.07", "Azul", "SOLD"),
    ("Composturas", "Retencion subsiguiente", "04.04.08", "Azul", "RET"),
    ("Composturas", "Carilla de acrilico", "04.04.09", "Azul", "CAR-A"),
    ("Composturas", "Rebasado de protesis", "04.04.10", "Azul", "REB"),
    ("Composturas", "Cubeta individual", "04.04.11", "Gris / azul", "CUB"),
    ("Composturas", "Levante de articulacion", "04.04.12", "Azul", "LEV-ART"),
    ("Ortodoncia", "Consulta de estudio", "06.01", "Azul", "ORT-EST"),
    ("Ortodoncia", "Tratamiento denticion primaria o mixta", "06.02", "Azul", "ORT-MIX"),
    ("Ortodoncia", "Tratamiento denticion permanente", "06.03", "Azul", "ORT-PERM"),
    ("Ortodoncia", "Correccion de malposiciones simples", "06.04", "Azul", "ORT-COR"),
    ("Ortodoncia", "Control / contencion", "06.05", "Azul", "CONT"),
    ("Odontopediatria", "Motivacion", "07.01", "Verde", "MOT"),
    ("Odontopediatria", "Mantenedor de espacio fijo", "07.02", "Azul", "MEF"),
    ("Odontopediatria", "Mantenedor de espacio removible", "07.03", "Azul", "MER"),
    ("Odontopediatria", "Formocresol en dientes primarios", "07.04", "Azul / rojo", "FORM"),
    ("Odontopediatria", "Corona metalica de acero", "07.05", "Azul", "CMAc"),
    ("Odontopediatria", "Reduccion de luxacion con inmovilizacion", "07.06.01", "Rojo / azul", "LUX-INM"),
    ("Odontopediatria", "Reimplante e inmovilizacion", "07.06.02", "Rojo / azul", "REIMP"),
    ("Odontopediatria", "Fractura amelodentinaria / proteccion pulpar", "07.06.03", "Rojo / azul", "FRA-PROT"),
    ("Periodoncia", "Estudio, diagnostico y pronostico periodontal", "08.01", "Azul", "PER-DX"),
    ("Periodoncia", "Gingivitis marginal cronica", "08.02", "Rojo activa / azul controlada", "GING"),
    ("Periodoncia", "Periodontitis leve o moderada", "08.03", "Rojo", "PER-LM"),
    ("Periodoncia", "Periodontitis severa", "08.04", "Rojo", "PER-S"),
    ("Periodoncia", "Desgaste selectivo / armonizacion oclusal", "08.05", "Azul", "DS"),
    ("Periodoncia", "Placa oclusal miorrelajante", "08.06", "Azul", "PL-MIO"),
    ("Periodoncia", "Estabilizacion oclusal", "08.07", "Azul", "EST-OCL"),
    ("Periodoncia", "ATM / bruxismo", "08.08", "Azul / rojo segun estado", "ATM / BRUX"),
    ("Periodoncia", "Ferulizacion temporaria por pieza", "08.09", "Azul / verde", "FER"),
    ("Radiologia", "Periapical", "09.01.01", "Gris / azul", "RX-PA"),
    ("Radiologia", "Bite-wing", "09.01.02", "Gris / azul", "RX-BW"),
    ("Radiologia", "Oclusal", "09.01.03", "Gris / azul", "RX-OCL"),
    ("Radiologia", "Seriada de 7 peliculas", "09.01.04", "Gris / azul", "RX-S7"),
    ("Radiologia", "Seriada de 14 peliculas", "09.01.05", "Gris / azul", "RX-S14"),
    ("Radiologia", "Pantomografia / panoramica", "09.02.04", "Gris / azul", "PAN"),
    ("Radiologia", "Telerradiografia cefalometrica", "09.02.05", "Gris / azul", "TELE"),
    ("Cirugia", "Extraccion simple", "10.01", "Rojo indicada / azul realizada", "X"),
    ("Cirugia", "Comunicacion bucosinusal", "10.02", "Rojo", "CBS"),
    ("Cirugia", "Biopsia por puncion o aspiracion", "10.03", "Rojo / azul", "BIO-P"),
    ("Cirugia", "Alveolectomia correctiva", "10.04", "Azul", "ALV"),
    ("Cirugia", "Reimplante dentario inmediato", "10.05", "Rojo / azul", "REIMP"),
    ("Cirugia", "Incision y drenaje de absceso", "10.06", "Rojo / azul", "DREN"),
    ("Cirugia", "Biopsia por escision", "10.07", "Rojo / azul", "BIO-E"),
    ("Cirugia", "Alargamiento quirurgico de corona clinica", "10.08", "Azul", "AL-COR"),
    ("Cirugia", "Extraccion de resto radicular con retencion mucosa", "10.09", "Rojo / azul", "RR / X"),
    ("Cirugia", "Germectomia", "10.10", "Azul", "GERM"),
    ("Cirugia", "Liberacion de diente retenido", "10.11", "Azul", "LIB-RET"),
    ("Cirugia", "Apicectomia", "10.12", "Azul", "API"),
    ("Cirugia", "Tratamiento de osteomielitis", "10.13", "Rojo / azul", "OST"),
    ("Cirugia", "Extraccion de cuerpo extraño", "10.14", "Rojo / azul", "CE"),
    ("Cirugia", "Hiperplasia paraprotetica", "10.15", "Rojo / azul", "HIP"),
    ("Cirugia", "Frenectomia", "10.16", "Azul", "FREN"),
    ("Cirugia", "Radectomia", "10.17", "Azul", "RAD"),
    ("Cirugia", "Extraccion por alveolectomia externa", "10.18", "Rojo / azul", "X-ALV"),
    ("Cirugia", "Extraccion de diente retenido oseo", "10.19", "Rojo / azul", "X-RET"),
    ("Cirugia", "Sutura por lesion traumatica", "10.20", "Azul", "SUT"),
    ("Implantes", "Implante dental", "", "Azul realizado / rojo indicado", "IMP"),
]

symbol_data = [
    ("Pieza sana", "Negro / gris", "Sin marca"),
    ("Caries", "Rojo", "Area pintada sobre la cara afectada"),
    ("Extraccion indicada", "Rojo", "X sobre la pieza"),
    ("Pieza ausente", "Azul / gris", "Linea oblicua o pieza marcada como ausente"),
    ("Remanente radicular", "Rojo", "RR"),
    ("Restauracion en buen estado", "Azul / naranja segun material", "Cara pintada"),
    ("Restauracion en mal estado", "Rojo", "ME"),
    ("Restauracion temporal", "Verde", "Cara pintada verde"),
    ("Amalgama", "Azul", "AM"),
    ("Resina / composite", "Naranja o azul", "RES"),
    ("Sellante", "Azul si esta realizado, rojo si esta indicado", "S"),
    ("Fractura", "Rojo", "Linea zigzag"),
    ("Corona temporal", "Verde", "CT"),
    ("Corona definitiva", "Azul", "CC, CMP, CPP, CM"),
    ("Puente fijo", "Azul", "PP, PMP, PMA"),
    ("Implante", "Azul", "IMP"),
    ("Movilidad dentaria", "Rojo / azul segun criterio clinico", "M1, M2, M3"),
    ("Microdoncia", "Azul", "MIC"),
    ("Macrodoncia", "Azul", "MAC"),
    ("Aparato removible en buen estado", "Azul", "Linea/contorno del aparato"),
    ("Aparato removible en mal estado", "Rojo", "Linea/contorno rojo"),
]


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        if TreatmentCatalog.query.first() is None:
            for area, name, code, color, symbol in treatment_data:
                catalog = TreatmentCatalog(area=area, name=name, code=code, color=color, symbol=symbol)
                db.session.add(catalog)
            db.session.commit()
            print(f"Seeded {len(treatment_data)} treatment catalog entries.")
        else:
            print("Treatment catalog already seeded.")

        if ClinicalSymbol.query.first() is None:
            for situation, color, symbol in symbol_data:
                sym = ClinicalSymbol(situation=situation, color=color, symbol=symbol)
                db.session.add(sym)
            db.session.commit()
            print(f"Seeded {len(symbol_data)} clinical symbol entries.")
        else:
            print("Clinical symbols already seeded.")


if __name__ == "__main__":
    seed()
