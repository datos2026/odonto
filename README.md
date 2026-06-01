# ODONTO Modernizacion

Proyecto de migracion del modulo odontologico Clipper 5 a una aplicacion web moderna.

## Objetivo inicial

- Backend Python con Flask.
- Frontend React responsive con Vite.
- Migracion controlada desde DBF/DBT del sistema Clipper.
- Deploy preparado para PythonAnywhere.

## Estructura

- `backend/`: API Flask, modelos y scripts de importacion.
- `frontend/`: interfaz React.
- `docs/`: notas de analisis del sistema Clipper y plan de migracion.

## Primeros pasos

Backend Flask:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python tools\import_dbf.py
flask --app app run --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

## Datos Clipper

Los DBF fuente estan en:

`..\PRGGRAL\ODONTO`

El script `backend/tools/import_dbf.py` importa las tablas principales a la base Flask/SQLAlchemy.

## Responsive

El frontend debe ser responsive en todas las pantallas. Criterio base:

- Sin anchos fijos que rompan en celular.
- Tablas convertidas a listas o grillas compactas en viewport chico.
- Navegacion usable en escritorio y movil.
