"""
Nombre: main.py
Fecha: 27/05/2026
Utilidad: Router central que distribuye tráfico a múltiples aplicaciones
          (Odontología, Mantenimiento) basado en rutas URL.
Descripción: Punto de entrada WSGI para PythonAnywhere. Monta ODONTO en /odonto,
             Mantenimiento en /mante, Dashboard en /dashboard.
Uso local:  python otros/main.py  (abrir http://localhost:5000)
Uso PA:     WSGI apunta a main.py:application
"""

import sys
import os
from flask import Flask, render_template_string, send_from_directory
from werkzeug.middleware.dispatcher import DispatcherMiddleware

# ── Paths absolutos ─────────────────────────────────────
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_DIR = os.path.abspath(os.path.join(_THIS_DIR, ".."))   # ODONTO/
_BACKEND_DIR = os.path.join(_PROJECT_DIR, "backend")
_FRONTEND_DIR = os.path.join(_PROJECT_DIR, "frontend", "dist")

if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)
if _PROJECT_DIR not in sys.path:
    sys.path.insert(0, _PROJECT_DIR)

# ── Router principal ────────────────────────────────────
router = Flask(__name__)

@router.route('/')
def index():
    return render_template_string(HOME_PAGE)

@router.route('/mante')
@router.route('/mante/')
@router.route('/mante/<path:subpath>')
def mante(subpath=''):
    return render_template_string(MANTE_PAGE, subpath=subpath)

@router.route('/dashboard')
def dashboard():
    return render_template_string(DASHBOARD_PAGE)

# El build de frontend usa rutas absolutas /assets/... y /logo.png
# Las servimos desde el router para que funcionen en el navegador
# aunque ODONTO esté montado bajo /odonto
@router.route('/assets/<path:filename>')
def odonto_assets(filename):
    return send_from_directory(os.path.join(_FRONTEND_DIR, "assets"), filename)

@router.route('/logo.png')
def odonto_logo():
    return send_from_directory(_PROJECT_DIR, "logo.png")

# ── Aplicaciones ────────────────────────────────────────
try:
    from backend.app import create_app
    odonto_app = create_app()
    print("  [OK] ODONTO app cargada")
except Exception as e:
    print(f"  [ERROR] No se pudo cargar ODONTO: {e}")
    odonto_app = Flask("odonto_err")

    @odonto_app.route('/')
    @odonto_app.route('/<path:subpath>')
    def odonto_error(subpath=''):
        return f"<h1>Error cargando ODONTO</h1><pre>{e}</pre>"

# ── Middleware de dispatch ──────────────────────────────
application = DispatcherMiddleware(router, {
    '/odonto': odonto_app,
})

# ── Templates HTML ──────────────────────────────────────
HOME_PAGE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Centro de Aplicaciones</title>
    <style>
        * { margin:0; padding:0; box-sizing:border-box; }
        body { font-family:'Segoe UI',sans-serif; background:#f0f2f5; color:#1a1a2e;
               display:flex; justify-content:center; align-items:center; min-height:100vh; }
        .container { max-width:700px; width:100%; padding:2rem; }
        h1 { text-align:center; color:#0f3460; margin-bottom:0.5rem; font-size:2rem; }
        .sub { text-align:center; color:#666; margin-bottom:2rem; }
        .card { background:#fff; border-radius:12px; padding:1.5rem; margin-bottom:1rem;
                box-shadow:0 2px 8px rgba(0,0,0,0.08); display:flex; align-items:center;
                gap:1.2rem; transition:transform 0.15s, box-shadow 0.15s; cursor:pointer; }
        .card:hover { transform:translateY(-2px); box-shadow:0 4px 16px rgba(0,0,0,0.12); }
        .card .icon { font-size:2.5rem; }
        .card .info h2 { font-size:1.2rem; color:#0f3460; }
        .card .info p { font-size:0.9rem; color:#666; margin-top:0.2rem; }
        .card .arrow { margin-left:auto; font-size:1.5rem; color:#ccc; }
        a { text-decoration:none; color:inherit; display:block; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Centro de Aplicaciones</h1>
        <p class="sub">Seleccione la aplicación que desea utilizar</p>
        <a href="/odonto">
            <div class="card">
                <div class="icon">🦷</div>
                <div class="info">
                    <h2>Odontología — ODONTO</h2>
                    <p>Gestión de pacientes, turnos, presupuestos, odontograma</p>
                </div>
                <div class="arrow">→</div>
            </div>
        </a>
        <a href="/mante">
            <div class="card">
                <div class="icon">🔧</div>
                <div class="info">
                    <h2>Mantenimiento</h2>
                    <p>Control de equipos y programación de mantenimientos</p>
                </div>
                <div class="arrow">→</div>
            </div>
        </a>
        <a href="/dashboard">
            <div class="card">
                <div class="icon">📊</div>
                <div class="info">
                    <h2>Dashboard General</h2>
                    <p>Estadísticas consolidadas de todas las aplicaciones</p>
                </div>
                <div class="arrow">→</div>
            </div>
        </a>
    </div>
</body>
</html>"""

MANTE_PAGE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mantenimiento</title>
    <style>
        body { font-family:'Segoe UI',sans-serif; max-width:800px; margin:50px auto; padding:20px; }
        h1 { color:#c47a2a; }
    </style>
</head>
<body>
    <h1>🔧 Sistema de Mantenimiento</h1>
    <p>Subruta solicitada: {{ subpath }}</p>
    <p><em>Módulo en construcción</em></p>
    <br>
    <a href="/">← Volver al inicio</a>
</body>
</html>"""

DASHBOARD_PAGE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard</title>
    <style>
        body { font-family:'Segoe UI',sans-serif; max-width:800px; margin:50px auto; padding:20px; }
        h1 { color:#287067; }
    </style>
</head>
<body>
    <h1>📊 Dashboard General</h1>
    <p>Estadísticas consolidadas de todas las aplicaciones.</p>
    <p><em>Módulo en construcción</em></p>
    <br>
    <a href="/">← Volver al inicio</a>
</body>
</html>"""

# ── Entry point local ──────────────────────────────────
if __name__ == '__main__':
    from werkzeug.serving import run_simple
    print("=" * 55)
    print("  Router de Aplicaciones - ODONTO")
    print("=" * 55)
    print(f"  Home:      http://127.0.0.1:5000/")
    print(f"  Odontología: http://127.0.0.1:5000/odonto/")
    print(f"  Mante:     http://127.0.0.1:5000/mante")
    print(f"  Dashboard: http://127.0.0.1:5000/dashboard")
    print("=" * 55)
    run_simple('127.0.0.1', 5000, application, use_debugger=True, use_reloader=True)
