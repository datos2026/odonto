# Transformacion ODONTO

## Contexto

Este proyecto nace como transformacion del modulo odontologico de una aplicacion Clipper 5 ubicada en:

`D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\PRGGRAL\ODONTO`

La nueva aplicacion se esta construyendo en:

`D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\ODONTO`

Objetivo acordado:

- Backend Python con Flask, porque el destino previsto es PythonAnywhere.
- Frontend React responsive.
- Migracion inicial desde archivos DBF/DBT/NTX del sistema Clipper.
- Modernizacion funcional, no conversion linea por linea.

## Estado Actual

La aplicacion ya tiene una base funcional con:

- Backend Flask.
- Base SQLite local mediante SQLAlchemy.
- Importador DBF.
- Frontend React/Vite responsive.
- Modulos iniciales:
  - Pacientes
  - Turnos
  - Pagos
  - Trabajos odontologicos
  - Odontograma visual basico

## Estructura del Proyecto

```text
ODONTO/
  backend/
    app.py
    models.py
    requirements.txt
    tools/
      import_dbf.py
    instance/
      odonto.sqlite3
  frontend/
    index.html
    package.json
    src/
      main.jsx
      styles.css
  docs/
    clipper-analysis.md
  README.md
  Transformacion.md
```

## Backend Flask

Archivo principal:

`backend/app.py`

Modelos:

`backend/models.py`

Dependencias:

`backend/requirements.txt`

Incluye:

- `Flask`
- `Flask-Cors`
- `Flask-SQLAlchemy`
- `dbfread`
- `python-dotenv`

### Entidades Implementadas

Modelos SQLAlchemy:

- `Patient`
- `Appointment`
- `Payment`
- `Tooth`
- `Treatment`
- `Contact`

### Endpoints Implementados

#### Salud

```text
GET /api/health
```

#### Pacientes

```text
GET    /api/patients/
POST   /api/patients/
GET    /api/patients/<id>/
PUT    /api/patients/<id>/
DELETE /api/patients/<id>/
GET    /api/patients/<id>/summary/
```

Notas:

- `DELETE` no borra fisicamente; marca el paciente como historico.
- `GET /api/patients/` soporta:
  - `search`
  - `historical=0|1`
  - `page`
  - `page_size`

#### Turnos

```text
GET    /api/appointments/
POST   /api/appointments/
GET    /api/appointments/<id>/
PUT    /api/appointments/<id>/
DELETE /api/appointments/<id>/
```

Filtros:

```text
/api/appointments/?date=YYYY-MM-DD
/api/appointments/?patient=<id>
```

#### Pagos

```text
GET    /api/payments/
POST   /api/payments/
GET    /api/payments/<id>/
PUT    /api/payments/<id>/
DELETE /api/payments/<id>/
```

Filtros:

```text
/api/payments/?patient=<id>
```

Nota funcional:

- En el frontend, Pagos se muestra como cuenta corriente del paciente.
- Se calcula deuda, pagado y saldo.
- La ventanita izquierda muestra todos los movimientos del paciente, con saldo acumulado.

#### Trabajos Odontologicos

```text
GET    /api/treatments/
POST   /api/treatments/
GET    /api/treatments/<id>/
PUT    /api/treatments/<id>/
DELETE /api/treatments/<id>/
```

Filtros:

```text
/api/treatments/?patient=<id>
```

#### Dientes

```text
GET /api/teeth/
```

#### Contactos

```text
GET /api/contacts/
```

## Importacion DBF

Script:

`backend/tools/import_dbf.py`

Origen por defecto:

`D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\PRGGRAL\ODONTO`

Tablas importadas:

- `PACIENTE.DBF`
- `TURNO.DBF`
- `PAGOS.DBF`
- `TRABAJO.DBF`
- `DIENTE.DBF`
- `AGENDA0.DBF`

Resultado observado luego de importar:

```text
patients     8
appointments 48
payments     12
treatments   14
teeth        52
contacts     4
```

La tabla `DIENTE.DBF` contiene 52 registros:

- 32 dientes permanentes.
- 20 dientes temporarios.

Dato validado durante la conversacion:

- Adulto completo: 32 dientes incluyendo muelas de juicio.
- Adulto sin muelas de juicio: 28.
- Denticion temporaria infantil: 20.

## Frontend React

Archivo principal:

`frontend/src/main.jsx`

Estilos:

`frontend/src/styles.css`

Framework:

- React
- Vite
- lucide-react para iconos

### Requisito de Diseno

El frontend debe ser responsive.

Reglas aplicadas:

- No usar tablas rigidas que rompan en celular.
- Usar grillas que pasen a una columna en mobile.
- Mantener los paneles como cuadros independientes.
- Navegacion lateral en desktop y superior compacta en mobile.

### Modulos Implementados

#### Pacientes

Funcionalidad:

- Listado.
- Busqueda.
- Filtro Activos / Historicos.
- Alta.
- Edicion.
- Baja logica a Historico.
- Resumen con:
  - saldo
  - pagos recientes
  - trabajos
  - turnos

#### Turnos

Funcionalidad:

- Listado de agenda.
- Filtro por fecha.
- Boton Hoy.
- Alta.
- Edicion.
- Eliminacion.
- Asociacion con paciente.

#### Pagos

Funcionalidad:

- Selector de paciente.
- Cuenta corriente completa del paciente.
- Alta de movimiento.
- Edicion de movimiento.
- Eliminacion de movimiento.
- Totales:
  - deuda
  - pagado
  - saldo
- La lista izquierda muestra todos los movimientos del paciente, no solo uno.
- Cada renglon muestra:
  - fecha
  - deuda
  - pago
  - recibo
  - observacion
  - saldo acumulado

#### Trabajos

Funcionalidad:

- Selector de paciente.
- Historial general de trabajos del paciente.
- Alta de trabajo.
- Edicion de trabajo.
- Eliminacion de trabajo.
- Campos:
  - paciente
  - diente
  - cara
  - codigo
  - fecha
  - trabajo
  - trabajo anterior
  - observacion

#### Odontograma

Implementado dentro de Trabajos.

Funcionalidad:

- Muestra dentadura superior e inferior permanente.
- Muestra tambien temporarios porque existen en `DIENTE.DBF`.
- Cada diente es clickeable.
- Si el diente tiene trabajos, muestra un circulo con la cantidad.
- Al hacer clic en un diente, se selecciona en el formulario.
- Se abre/actualiza un cuadro independiente llamado `Detalle del diente`.
- El cuadro `Detalle del diente` muestra:
  - el diente seleccionado
  - todos los trabajos de ese diente
  - mensaje si no tiene trabajos
- Al hacer clic en un detalle:
  - se carga el trabajo en el formulario
  - se muestra un panel ampliado con:
    - fecha
    - diente
    - cara
    - codigo
    - si es anterior
    - descripcion
    - observacion

### Correcciones Importantes Realizadas

1. Inicialmente el backend se habia armado en Django, pero el usuario aclaro que en PythonAnywhere usa Flask.
   - Se elimino Django.
   - Se dejo Flask + SQLAlchemy.

2. La opcion Trabajos quedo en blanco tras agregar detalle de diente.
   - Causa: estados `selectedToothId` y `selectedToothDetailId` habian quedado accidentalmente dentro de `PaymentsView`.
   - Correccion: se movieron a `TreatmentsView`.

3. En Pagos, la lista izquierda mostraba un movimiento como si fuera unico.
   - Correccion: se cambio a cuenta corriente completa con todos los movimientos del paciente y saldo acumulado.

## Comandos de Ejecucion Local

### Backend

```powershell
cd D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\ODONTO\backend
.\.venv\Scripts\Activate.ps1
flask --app app run --host 127.0.0.1 --port 8000
```

API:

```text
http://127.0.0.1:8000/api/health
```

### Importar DBF

```powershell
cd D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\ODONTO\backend
.\.venv\Scripts\Activate.ps1
python tools\import_dbf.py
```

### Frontend

```powershell
cd D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\ODONTO\frontend
npm run dev
```

Aplicacion:

```text
http://127.0.0.1:5173
```

### Build Frontend

```powershell
cd D:\Pen_Negro\Casa_Milly\Roberto\CLIPPER5\ODONTO\frontend
npm run build
```

## Verificaciones Realizadas

Se verifico varias veces:

```powershell
npm run build
```

Tambien se probaron endpoints con `Invoke-WebRequest` y pruebas via `app.test_client()` de Flask.

CRUD probado:

- Pacientes: crear, editar, enviar a historico.
- Turnos: crear, editar, borrar.
- Pagos: crear, editar, borrar.
- Trabajos: crear, editar, borrar.

## Archivos Clave del Legado

Modulo Clipper original:

```text
PRGGRAL\ODONTO\MENU.PRG
PRGGRAL\ODONTO\PACIENTE.PRG
PRGGRAL\ODONTO\TURNO.PRG
PRGGRAL\ODONTO\PAGO.PRG
PRGGRAL\ODONTO\TRABAJO.PRG
PRGGRAL\ODONTO\DIENTE.DBF
PRGGRAL\ODONTO\PACIENTE.DBF
PRGGRAL\ODONTO\PAGOS.DBF
PRGGRAL\ODONTO\TRABAJO.DBF
PRGGRAL\ODONTO\TURNO.DBF
```

## Decisiones Tecnicas

- No se intenta ejecutar ni traducir Clipper.
- Los DBF son fuente inicial de datos.
- Los NTX no se migran como archivos; se reemplazan por indices y ordenamientos SQL.
- `PACK`, `SET FILTER`, `SET RELATION`, `SET PRINTER` se reemplazan por logica web/API/reportes.
- Baja de pacientes es logica por `is_historical`, no borrado fisico.
- SQLite se usa para desarrollo local. Para PythonAnywhere podria mantenerse SQLite en una version chica, pero para produccion conviene evaluar MySQL segun plan.

## Pendientes Principales

### Funcionales

1. Validaciones de formularios mas estrictas:
   - numero de paciente unico
   - fechas obligatorias donde corresponda
   - importes no negativos
   - formato de hora de turnos

2. Mejorar busqueda de pacientes en modulos:
   - actualmente se usa selector.
   - conviene agregar busqueda/autocomplete para muchos pacientes.

3. Reportes:
   - listado de pacientes
   - deudores
   - cuenta corriente imprimible
   - agenda diaria/semanal
   - ficha clinica imprimible

4. Pagos:
   - definir reglas contables exactas.
   - confirmar si `DEUDA - PAGO` es siempre el saldo esperado.
   - agregar tipo de pago normalizado.

5. Turnos:
   - vista calendario mensual/semanal.
   - evitar superposicion de horarios.
   - mejorar formato de hora.

6. Trabajos:
   - mejorar odontograma visual.
   - permitir marcar cara del diente de forma visual.
   - distinguir trabajos anteriores de actuales.
   - definir catalogo de codigos/trabajos si existe en el legado.

7. Agenda/contactos:
   - existe modelo `Contact` e importacion desde `AGENDA0.DBF`, pero aun no hay pantalla.

8. Estadisticas:
   - pendiente migrar logica desde `ESTADI.PRG`.

### Tecnicos

1. Preparar deploy PythonAnywhere:
   - `wsgi.py`
   - variables de entorno
   - configuracion de static files
   - carpeta `frontend/dist`
   - estrategia de base de datos

2. Separar React en componentes:
   - `PatientsView`
   - `AppointmentsView`
   - `PaymentsView`
   - `TreatmentsView`
   - `Odontogram`
   Actualmente todo esta en `main.jsx`, funcional pero ya grande.

3. Agregar tests:
   - tests Flask para endpoints
   - pruebas de importacion DBF
   - pruebas basicas de UI si se agrega Playwright

4. Manejo de errores:
   - mostrar errores especificos del backend
   - validaciones de API con mensajes claros

5. Autenticacion:
   - aun no hay usuarios/login.
   - definir si se usara login simple Flask, Flask-Login o autenticacion por sesiones/token.

6. Migraciones:
   - considerar Flask-Migrate/Alembic si el modelo sigue creciendo.

## Riesgos / Notas

- Los DBF heredados tienen pocos registros de muestra; se debe probar con base real completa antes de cerrar modelo.
- Algunas observaciones pueden venir de DBT/memo con encoding antiguo.
- Hay campos y logicas en Clipper que pueden estar incompletas en el modelo actual.
- El odontograma actual es funcional pero esquematico; no es aun una representacion dental avanzada.
- La app aun no esta lista para produccion; es un MVP funcional local.

## Proximo Paso Recomendado

El siguiente paso recomendado es preparar la app para PythonAnywhere:

1. Crear `backend/wsgi.py`.
2. Documentar configuracion de PythonAnywhere.
3. Definir si se usara SQLite o MySQL.
4. Configurar build de React.
5. Servir `frontend/dist` como static files o desde Flask.
6. Probar una carga limpia desde cero:
   - crear venv
   - instalar requirements
   - importar DBF
   - levantar Flask
   - servir frontend

Luego continuar con:

- Reportes imprimibles.
- Pantalla Agenda/contactos.
- Mejoras del odontograma.
- Autenticacion.
