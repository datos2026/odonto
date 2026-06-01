import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
from app import app, db
from models import Arancel

ARANCELES_DATA = [
    ("01.01", "Examen-Diagnóstico-Fichado y Plan de Tratamiento.", 41214.00),
    ("01.02", "Consulta nocturna. Domingos y Feriados.", 44759.00),
    ("01.03", "Vista a Domicilio.", 60710.00),
    ("01.04", "Consultas de Urgencias. Prestación que no constituye paso intermedio y/o final de tratamiento.", 44759.00),
    ("02.05", "Composite Simple.", 80840.00),
    ("02.06", "Composite Compuesto.", 133805.00),
    ("02.07", "Composite globalizado por cavidad.", 133805.00),
    ("02.08", "Reconstrucción de ángulo dientes anteriores.", 143259.00),
    ("03.01", "Tratamiento unirradicular.", 149229.00),
    ("03.02", "Tratamiento multirradicular (dos conductos).", 210894.00),
    ("03.03", "Tratamiento multirradicular (tres conductos).", 254025.00),
    ("03.04", "Tratamiento multirradicular (cuatro conductos).", 295954.00),
    ("03.05", "Biopulpectomía parcial.", 101249.00),
    ("03.06", "Necropulpectomía parcial (momificación).", 106259.00),
    ("03.07", "Desobturación.", 118980.00),
    ("04.01.01", "Incrustaciones metálicas cavidad simples.", 340374.00),
    ("04.01.02", "Incrustaciones metálicas cavidad compuesta.", 429790.00),
    ("04.01.03", "Incrustaciones de porcelana.", 467258.00),
    ("04.01.04", "Colada entera.", 646655.00),
    ("04.01.05", "Corona Colada con frente. VEENER.", 635278.00),
    ("04.01.06", "Corona revestido en acrílico.", 635278.00),
    ("04.01.07", "Corona espiga.", 421740.00),
    ("04.01.08", "Perno muñón simple.", 280466.00),
    ("04.01.09", "Perno muñón seccionado o pasante.", 437900.00),
    ("04.01.10", "Tramo de puente colado.", 176687.00),
    ("04.01.11", "Corona de acrílico.", 416215.00),
    ("04.01.12", "Elemento provisorio por unidad.", 112605.00),
    ("04.01.13", "Corona porcelana sobre metal.", 868286.00),
    ("04.01.14", "Tramo de puente porcelana sobre metal.", 676338.00),
    ("04.01.15", "Extracción corona y/o perno.", 115970.00),
    ("04.02.01", "De acrílico: Hasta cuatro dientes.", 602428.00),
    ("04.02.02", "De acrílico: de cinco o más dientes.", 660287.00),
    ("04.02.03", "Colados de12+ Cromo Cobalto: Hasta cuatro dientes.", 948362.00),
    ("04.02.04", "Colados de Cromo Cobalto: De cinco o más dientes.", 1106353.00),
    ("04.02.05", "Prótesis Parcial Inmediata.", 625752.00),
    ("04.03.01", "Prótesis Completa Superior.", 873511.00),
    ("04.03.02", "Prótesis Completa Inferior.", 873511.00),
    ("04.03.03", "Prótesis Completa Inmediata.", 873511.00),
    ("04.03.04", "Base colada para prótesis completa.", 380314.00),
    ("04.04.01", "Compostura Simple.", 128270.00),
    ("04.04.02", "Compostura con agregado de un diente.", 135626.00),
    ("04.04.03", "Compostura con agregado de un retenedor.", 109023.00),
    ("04.04.04", "Compostura con agregado de un diente y un retenedor.", 180243.00),
    ("04.04.05", "Dientes subsiguientes cada uno.", 80840.00),
    ("04.04.06", "Retenedor subsiguientes cada uno.", 54484.00),
    ("04.04.07", "Soldado de retención en ap. de Cromo Cobalto c/agregado de un diente.", 252742.00),
    ("04.04.08", "Retención subsiguiente.", 87252.00),
    ("04.04.09", "Carilla de acrílico.", 122033.00),
    ("04.04.10", "Rebasado de prótesis cada uno.", 178530.00),
    ("04.04.11", "Cubeta individual.", 75332.00),
    ("04.04.12", "Levante de articulación, en acrílico traslucido y retenedores forjados en acero.", 487359.00),
    ("05.00", "Ficha de prevención.", 41214.00),
    ("05.01", "Tartrectomía y cepillado mecánico.", 60710.00),
    ("05.02", "Consulta preventiva periódica. Cepillado previo y aplicación de flúor.", 62074.00),
    ("05.03", "Aplicación cariostáticos por hemiarcada.", 58975.00),
    ("05.04", "Enseñanza de Técnicas de higiene bucal. Detección y control de placas bacteriana.", 60873.00),
    ("05.05", "Sellantes de puntos y fisuras. Por pieza dental.", 55048.00),
    ("06.01", "Consulta estudio.", 145928.00),
    ("06.02", "Tratamiento de la dentición primaria o mixta.", 2536598.00),
    ("06.03", "Tratamiento de la dentición permanente.", 4227300.00),
    ("06.04", "Corrección de malposiciones simples con espacio.", 1206321.00),
    ("06.05", "Consulta periódica de contención.", 101249.00),
    ("06.06", "Consulta periódica de control.", 101249.00),
    ("07.01", "Motivación.", 88903.00),
    ("07.02", "Mantenedor de espacio fijo.", 254025.00),
    ("07.03", "Mantenedor de espacio removible.", 202914.00),
    ("07.04", "Tratamiento de dientes primarios con formocresol.", 101249.00),
    ("07.05", "Corona metálica de acero y similares.", 189782.00),
    ("07.06.01", "Reducción de luxación con inmovilización dentaria", 254025.00),
    ("07.06.02", "Luxación total. Reimplante e inmovilización dentaria.", 311399.00),
    ("07.06.03", "Fractura amelodentaria. Protección pulpar con coronas provisorias.", 190226.00),
    ("08.01", "Consulta estudio- Diagnóstico- Pronóstico.", 88903.00),
    ("08.02", "Tratamiento de gingivitis marginal crónica.", 122721.00),
    ("08.03", "Tratamiento de Periodontitis destructiva leve o moderada. Bolsas de hasta 5 mm. Por sector. (Seis sectores).", 92717.00),
    ("08.04", "Tratamiento de Periodontitis severa. Bolsas de 6 mm o más. Por sector (Seis sectores)", 122033.00),
    ("08.05", "Desgaste Selectivo o armonización oclusal.", 188792.00),
    ("08.06", "Placas oclusales de acrílico miorrelajantes.", 494043.00),
    ("08.07", "Aparato de estabilización oclusal en R. C.", 494043.00),
    ("08.08", "A.T.M. y Bruxismo, Terapia Farmacológica y Fisioterapia.", 88903.00),
    ("08.09", "Ferulización temporaria.", 80840.00),
    ("09.01.01", "Periapical. Técnicas de cono corto o cono largo.", 23518.00),
    ("09.01.02", "Bite- wing", 23518.00),
    ("09.01.03", "Oclusal 6 x 8 cm.", 32119.00),
    ("09.01.04", "Media seriada de 7 películas.", 88865.00),
    ("09.01.05", "Seriada de 14 películas.", 135626.00),
    ("09.02.01", "Extrabucales. Primera exposición.", 48397.00),
    ("09.02.02", "Extrabucales. Por exposición subsiguiente.", 40750.00),
    ("09.02.03", "Articulación témporo- mandibular. (6 tomas).", 94427.00),
    ("09.02.04", "Pantomografía.", 94427.00),
    ("09.02.05", "Telerradiografía cefalométrica.", 94427.00),
    ("09.02.06", "Sialografía.", 144471.00),
    ("10.01", "Extracción simple.", 81069.00),
    ("10.02", "Plástica de comunicación buco- sinusal.", 102936.00),
    ("10.03", "Biopsia por punción o aspiración.", 91900.00),
    ("10.04", "Alveolectomía estabilizadora y/o correctiva. 6 zonas. Por zona.", 54484.00),
    ("10.05", "Reimplante dentario inmediato al traumatismo.", 115463.00),
    ("10.06", "Incisión y drenaje de abscesos por vía intrabucal.", 50410.00),
    ("10.07", "Biopsia por escisión.", 127032.00),
    ("10.08", "Alargamiento quirúrgico de la corona clínica.", 67660.00),
    ("10.09", "Extracción de dientes o restos radiculares con retención mucosa.", 162431.00),
    ("10.10", "Germectomía.", 337989.00),
    ("10.11", "Liberación de dientes retenidos.", 149229.00),
    ("10.12", "Apicectomía.", 172338.00),
    ("10.13", "Tratamiento de osteomielitis.", 206206.00),
    ("10.14", "Extracción de cuerpo extraño.", 165354.00),
    ("10.15", "Eliminación de hiperplasias paraprotéticas con o sin profundización de surcos.", 177206.00),
    ("10.16", "Frenectomía.", 177206.00),
    ("10.17", "Radectomía.", 177206.00),
    ("10.18", "Extracción por alveolectomía externa (complicación de extracción).", 119507.00),
    ("10.19", "Extracción de dientes en retención ósea.", 309638.00),
    ("10.20", "Sutura de encías como tratamiento de lesión traumática.", 67660.00),
]

FECHA_ARANCELES = datetime(2026, 3, 1).date()

with app.app_context():
    db.create_all()

    existing = Arancel.query.count()
    if existing > 0:
        print(f"Deleting {existing} existing arancel records...")
        Arancel.query.delete()
        db.session.commit()

    for codigo, descripcion, importe in ARANCELES_DATA:
        arancel = Arancel(
            codigo=codigo,
            descripcion=descripcion,
            importe=importe,
            fecha=FECHA_ARANCELES,
        )
        db.session.add(arancel)

    db.session.commit()
    print(f"Successfully seeded {len(ARANCELES_DATA)} arancel records.")
