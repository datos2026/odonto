import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BarChart3,
  CalendarDays,
  Camera,
  ClipboardList,
  Cloud,
  Contact,
  Download,
  FileText,
  HelpCircle,
  LogIn,
  LogOut,
  Mail,
  MapPin,
  Mic,
  MicOff,
  Plus,
  RefreshCw,
  RotateCcw,
  Save,
  Search,
  Settings,
  Stethoscope,
  Table as TableIcon,
  Trash2,
  Upload,
  User,
  WalletCards,
  FileSpreadsheet,
  X,
} from "lucide-react";
import "./styles.css";

const API_URL = import.meta.env.VITE_API_URL || "/api";

function getToken() {
  return localStorage.getItem("odonto_token");
}

function setToken(token) {
  localStorage.setItem("odonto_token", token);
}

function clearToken() {
  localStorage.removeItem("odonto_token");
}

function apiFetch(url, options = {}) {
  const token = getToken();
  const headers = { "Content-Type": "application/json", ...options.headers };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  return fetch(url, { ...options, headers }).then(async (res) => {
    if (res.status === 401) {
      clearToken();
      window.dispatchEvent(new CustomEvent("odonto-auth-expired"));
      throw new Error("Sesion expirada");
    }
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  });
}

function formatDateTime(date) {
  const day = String(date.getDate()).padStart(2, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const year = date.getFullYear();
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  const seconds = String(date.getSeconds()).padStart(2, "0");
  return `${day}/${month}/${year} ${hours}:${minutes}:${seconds}`;
}

function ClockDisplay() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);
  return <span className="clock-display">{formatDateTime(now)}</span>;
}

const weatherCodes = {
  0: "Despejado", 1: "Mayormente despejado", 2: "Parcialmente nublado",
  3: "Nublado", 45: "Niebla", 48: "Niebla escarchada",
  51: "Llovizna ligera", 53: "Llovizna moderada", 55: "Llovizna densa",
  61: "Lluvia ligera", 63: "Lluvia moderada", 65: "Lluvia intensa",
  71: "Nieve ligera", 73: "Nieve moderada", 75: "Nieve intensa",
  80: "Chubascos ligeros", 81: "Chubascos moderados", 82: "Chubascos intensos",
  95: "Tormenta", 96: "Tormenta con granizo", 99: "Tormenta con granizo intensa"
};

function LoginShell({ children }) {
  const [now, setNow] = useState(new Date());
  const [location, setLocation] = useState(null);
  const [weather, setWeather] = useState(null);
  const [showHelp, setShowHelp] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    fetch("https://ipapi.co/json/")
      .then(r => r.ok ? r.json() : Promise.reject())
      .then(d => {
        if (!d.city) return;
        setLocation(d);
        return fetch(`https://api.open-meteo.com/v1/forecast?latitude=${d.latitude}&longitude=${d.longitude}&current_weather=true&timezone=auto`);
      })
      .then(r => r && r.ok ? r.json() : null)
      .then(d => d && d.current_weather && setWeather(d.current_weather))
      .catch(() => {});
  }, []);

  return (
    <div className="login-shell">
      <div className="login-corner login-top-left">
        {weather && (
          <div className="login-weather">
            <Cloud size={14} />
            <span>{weather.temperature}°C {weatherCodes[weather.weathercode] || ""}</span>
          </div>
        )}
      </div>
      <div className="login-corner login-top-right">
        <div className="login-location-clock">
          <MapPin size={14} />
          <span>{location ? `${location.city}, ${location.country_name}` : ""}</span>
          <span className="login-sep">|</span>
          <span>{formatDateTime(now)}</span>
        </div>
      </div>
      <div className="login-corner login-bottom-left">
        <button className="login-help-btn" onClick={() => setShowHelp(true)}>
          <HelpCircle size={16} />
          <span>Ayuda</span>
        </button>
      </div>
      <div className="login-corner login-bottom-right">
        <div className="login-contact">
          <Mail size={14} />
          <span>contacto@odontodigital-ar.com</span>
        </div>
      </div>
      {children}
      {showHelp && <HelpModal onClose={() => setShowHelp(false)} />}
    </div>
  );
}

function HelpModal({ onClose }) {
  return (
    <div className="help-overlay" onClick={onClose}>
      <div className="help-modal" onClick={e => e.stopPropagation()}>
        <div className="help-header">
          <h2>Manual de Usuario - ODONTO</h2>
          <button className="help-close" onClick={onClose}><X size={20} /></button>
        </div>
        <div className="help-body">
          <h3>Bienvenido a ODONTO</h3>
          <p><strong>ODONTO</strong> es un sistema de gestión odontológica diseñado para consultorios y odontólogos. Permite administrar pacientes, turnos, pagos, tratamientos, odontogramas, multimedia y más, en un entorno multi-consultorio con datos aislados por usuario.</p>

          <h3>1. Ingreso al Sistema</h3>
          <p>El acceso se realiza en <strong>2 pasos</strong>:</p>
          <p><strong>Paso 1 — Consultorio:</strong> Ingrese el número de consultorio (ej: "0001") y la clave del consultorio. Si no tiene consultorio, haga clic en "Registrar nuevo Consultorio".</p>
          <p><strong>Paso 2 — Odontólogo:</strong> Seleccione su nombre de usuario y clave. Si no tiene usuario, haga clic en "Registrar nuevo Odontólogo".</p>

          <h3>2. Pacientes</h3>
          <p>Gestión completa de pacientes: alta, edición, eliminación (soft delete), búsqueda. El número de paciente se genera automáticamente. Cada paciente puede tener: datos personales, mutual, grupo familiar, historial de tratamientos y multimedia asociada.</p>

          <h3>3. Turnos</h3>
          <p>Administre los turnos de sus pacientes con fecha, hora y descripción. Los recordatorios automáticos pueden enviarse por SMS o Email vía webhook (configurable en Setup).</p>

          <h3>4. Pagos</h3>
          <p>Registre pagos y deudas de pacientes. Incluye tipo de pago, importe, número de recibo y nota. Visualización del estado de cuenta por paciente.</p>

          <h3>5. Trabajos y Odontograma</h3>
          <p>Registre tratamientos por paciente con odontograma visual. Seleccione diente, cara (Vestibular, Distal, Lingual, Mesial, Oclusal, Incisal), código del catálogo de tratamientos y observaciones. El carousel multimedia muestra fotos y videos del paciente seleccionado.</p>

          <h3>6. Tablas (CRUD)</h3>
          <p>Acceso a todas las tablas del sistema con protección por nivel de acceso. Tablas básicas (nivel 1): Pacientes, Turnos, Pagos, Trabajos, Contactos, Configuración, Mutuales. Tablas admin (nivel 2): Piezas, Catálogo, Símbolos, Aranceles, Consultorios, Odontólogos. Incluye bloqueo por contraseña.</p>

          <h3>7. Reportes</h3>
          <p>Generación de informes imprimibles con datos del consultorio.</p>

          <h3>8. Estadística</h3>
          <p>Dashboard con 6 indicadores: Pacientes activos, Trabajos del mes, Cobros del mes, Deuda pendiente, Turnos hoy, Piezas con trabajo.</p>

          <h3>9. Multimedia</h3>
          <p>Capture fotos y videos con la cámara en tiempo real, o suba archivos desde el dispositivo. Galería con miniaturas, preview y eliminación. Integrado con el carousel en la vista de Trabajos.</p>

          <h3>10. Presupuesto</h3>
          <p>Armado de presupuestos por paciente con items, importes y nota. Cálculo automático del total.</p>

          <h3>11. Respaldo</h3>
          <p>Descargue y restaure sus datos y multimedia desde el navegador. Seleccione entre: solo datos (.json), solo multimedia (.zip) o completo (.zip). La restauración preserva relaciones entre pacientes, turnos, pagos y trabajos.</p>

          <h3>12. Mutuales</h3>
          <p>Administre obras sociales y mutuales. Asigne mutual y grupo familiar a cada paciente.</p>

          <h3>13. Setup y Comandos de Voz</h3>
          <p>Active los <strong>comandos de voz</strong> para navegar por la aplicación usando el micrófono. Comandos disponibles: "Ir a pacientes", "Ir a turnos", "Ir a pagos", "Ir a trabajos", "Ir a tablas", "Ir a reportes", "Ir a estadística", "Ir a multimedia", "Ir a presupuesto", "Ir a setup", "Ir a respaldo", "Buscar [nombre]", "Nuevo paciente", "Nuevo turno". También permite configurar recordatorios automáticos de turnos (webhook SMS/Email).</p>

          <h3>14. Soporte Multi-Consultorio</h3>
          <p>Cada consultorio tiene sus propios datos aislados. Los odontólogos pertenecen a un consultorio y solo ven sus propios pacientes, turnos, pagos y trabajos. El login en 2 pasos garantiza la seguridad del acceso.</p>

          <h3>15. Atajos y Tips</h3>
          <p>El número de paciente se genera automáticamente al crear uno nuevo. Use los comandos de voz para navegar rápidamente. La cámara en tiempo real permite capturar fotos y grabar videos directamente desde Multimedia. Los backups completos incluyen datos y archivos multimedia en un solo archivo .zip.</p>

          <h3>Contacto</h3>
          <p>Para soporte técnico: <strong>contacto@odontodigital-ar.com</strong></p>
        </div>
      </div>
    </div>
  );
}

const emptyPatient = {
  legacy_number: "",
  last_name: "",
  first_name: "",
  address: "",
  phone: "",
  city: "",
  postal_code: "",
  document_number: "",
  document_type: "DNI",
  sex: "",
  birth_date: "",
  health_insurance: "",
  insurance_number: "",
  holder: "",
  family_group: "",
  mutual_id: "",
  admission_date: "",
  notes: "",
  is_historical: false,
  mailing_list: false,
};

const emptyAppointment = {
  patient: "",
  date: new Date().toISOString().slice(0, 10),
  time: "10.00",
  description: "",
};

const emptyPayment = {
  patient: "",
  date: new Date().toISOString().slice(0, 10),
  payment_amount: "0.00",
  debt_amount: "0.00",
  note: "",
  payment_type: "",
  legacy_receipt_number: "",
};

const emptyTreatment = {
  patient: "",
  tooth: "",
  surface: "",
  code: "",
  treatment: "",
  previous: false,
  date: new Date().toISOString().slice(0, 10),
  row: 0,
  column: 0,
  note: "",
};

function LoginView({ onLogin }) {
  const [step, setStep] = useState("clinic");
  const [clinicData, setClinicData] = useState(null);

  function onClinicVerified(data) {
    setClinicData(data);
    setStep("user");
  }

  function onBackToClinic() {
    setClinicData(null);
    setStep("clinic");
  }

  if (step === "clinic") {
    return <ClinicStep onVerified={onClinicVerified} />;
  }

  return <UserStep clinic={clinicData} onBack={onBackToClinic} onLogin={onLogin} />;
}

function ClinicStep({ onVerified }) {
  const [mode, setMode] = useState("login");
  const [referencia, setReferencia] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function handleLogin(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    fetch(`${API_URL}/auth/verify-clinic/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ referencia, password }),
    })
      .then(async (res) => {
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.message || "Error de autenticacion");
        }
        return res.json();
      })
      .then((data) => onVerified(data))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  if (mode === "register") {
    return <RegisterClinicView onBack={() => setMode("login")} onRegistered={(ref) => { setReferencia(ref); setMode("login"); }} />;
  }

  return (
    <LoginShell>
      <div className="login-card">
        <div className="login-brand">
          <Stethoscope size={48} strokeWidth={1.5} />
          <h1>ODONTO</h1>
        </div>
        <form onSubmit={handleLogin}>
          <label className="login-field">
            <User size={18} />
            <input
              type="text"
              placeholder="Numero de Consultorio"
              value={referencia}
              onChange={(e) => setReferencia(e.target.value)}
              autoFocus
              required
            />
          </label>
          <label className="login-field">
            <LogIn size={18} />
            <input
              type="password"
              placeholder="Clave del Consultorio"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          {error && <p className="login-error">{error}</p>}
          <button className="login-button" type="submit" disabled={loading}>
            {loading ? "Verificando..." : "Ingresar al Consultorio"}
          </button>
        </form>
        <div className="login-footer">
          <button className="login-link" onClick={() => setMode("register")}>
            Registrar nuevo Consultorio
          </button>
        </div>
      </div>
    </LoginShell>
  );
}

function UserStep({ clinic, onBack, onLogin }) {
  const [mode, setMode] = useState("login");
  const [nombreUsuario, setNombreUsuario] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function handleLogin(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    fetch(`${API_URL}/auth/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nombre_usuario: nombreUsuario, password, consultorio_referencia: clinic.referencia }),
    })
      .then(async (res) => {
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.message || "Error de autenticacion");
        }
        return res.json();
      })
      .then((data) => {
        setToken(data.token);
        onLogin(data.user);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  if (mode === "register") {
    return <RegisterDentistView clinicRef={clinic.referencia} onBack={() => setMode("login")} onRegistered={() => setMode("login")} />;
  }

  return (
    <LoginShell>
      <div className="login-card">
        <div className="login-brand">
          {clinic.logo ? (
            <img className="login-logo" src={`${API_URL.replace(/\/api$/, "")}${clinic.logo}`} alt={clinic.nombre} />
          ) : (
            <Stethoscope size={48} strokeWidth={1.5} />
          )}
          <h1>{clinic.nombre}</h1>
          <span>Consultorio #{clinic.referencia} - {clinic.localidad}{clinic.provincia ? `, ${clinic.provincia}` : ""}</span>
        </div>
        <form onSubmit={handleLogin}>
          <label className="login-field">
            <User size={18} />
            <input
              type="text"
              placeholder="Nombre de Usuario"
              value={nombreUsuario}
              onChange={(e) => setNombreUsuario(e.target.value)}
              autoFocus
              required
            />
          </label>
          <label className="login-field">
            <LogIn size={18} />
            <input
              type="password"
              placeholder="Clave"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          {error && <p className="login-error">{error}</p>}
          <button className="login-button" type="submit" disabled={loading}>
            {loading ? "Ingresando..." : "Ingresar"}
          </button>
        </form>
        <div className="login-footer">
          <button className="login-link" onClick={() => setMode("register")}>
            Registrar nuevo Odontologo
          </button>
          <button className="login-link" onClick={onBack}>
            Cambiar de Consultorio
          </button>
        </div>
      </div>
    </LoginShell>
  );
}

function RegisterClinicView({ onBack, onRegistered }) {
  const [form, setForm] = useState({
    nombre: "",
    direccion: "",
    localidad: "",
    codigo_postal: "",
    provincia: "",
    sucursal: "",
    telefono: "",
    email: "",
    cuil_cuit: "",
    instagram: "",
    x_twitter: "",
    facebook: "",
    tiktok: "",
    password: "",
    password_confirm: "",
  });
  const [logoFile, setLogoFile] = useState(null);
  const [logoPreview, setLogoPreview] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function handleLogoChange(event) {
    const file = event.target.files[0];
    if (file) {
      setLogoFile(file);
      setLogoPreview(URL.createObjectURL(file));
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (form.password !== form.password_confirm) {
      setError("Las claves no coinciden");
      return;
    }
    if (form.password.length < 4) {
      setError("La clave debe tener al menos 4 caracteres");
      return;
    }
    setLoading(true);
    fetch(`${API_URL}/auth/register-clinic/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(form),
    })
      .then(async (res) => {
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.message || "Error al registrar consultorio");
        }
        return res.json();
      })
      .then(async (data) => {
        if (logoFile) {
          const formData = new FormData();
          formData.append("logo", logoFile);
          await fetch(`${API_URL}/consultorios/${data.id}/logo/`, {
            method: "POST",
            body: formData,
          });
        }
        return data;
      })
      .then((data) => {
        setSuccess("Consultorio registrado exitosamente. Referencia: " + data.referencia);
        setTimeout(() => onRegistered(data.referencia), 1500);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  return (
    <LoginShell>
      <div className="login-card register-card">
        <div className="login-brand">
          <Stethoscope size={48} strokeWidth={1.5} />
          <h1>Registrar Consultorio</h1>
        </div>
        <form onSubmit={handleSubmit} className="register-form">
          <label className="login-field">
            <span>Nombre del Consultorio *</span>
            <input type="text" value={form.nombre} onChange={(e) => updateField("nombre", e.target.value)} required />
          </label>
          <label className="login-field">
            <span>Logo del Consultorio</span>
            <input type="file" accept="image/*" onChange={handleLogoChange} />
            {logoPreview && <img className="logo-preview" src={logoPreview} alt="Preview" />}
          </label>
          <label className="login-field">
            <span>Direccion</span>
            <input type="text" value={form.direccion} onChange={(e) => updateField("direccion", e.target.value)} />
          </label>
          <div className="register-row">
            <label className="login-field">
              <span>Localidad</span>
              <input type="text" value={form.localidad} onChange={(e) => updateField("localidad", e.target.value)} />
            </label>
            <label className="login-field">
              <span>Cod. Postal</span>
              <input type="text" value={form.codigo_postal} onChange={(e) => updateField("codigo_postal", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Provincia</span>
              <input type="text" value={form.provincia} onChange={(e) => updateField("provincia", e.target.value)} />
            </label>
            <label className="login-field">
              <span>Sucursal</span>
              <input type="text" value={form.sucursal} onChange={(e) => updateField("sucursal", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Telefono</span>
              <input type="text" value={form.telefono} onChange={(e) => updateField("telefono", e.target.value)} />
            </label>
            <label className="login-field">
              <span>E-mail</span>
              <input type="email" value={form.email} onChange={(e) => updateField("email", e.target.value)} />
            </label>
          </div>
          <label className="login-field">
            <span>Cuil/Cuit</span>
            <input type="text" value={form.cuil_cuit} onChange={(e) => updateField("cuil_cuit", e.target.value)} />
          </label>
          <div className="register-row">
            <label className="login-field">
              <span>Instagram</span>
              <input type="text" value={form.instagram} onChange={(e) => updateField("instagram", e.target.value)} />
            </label>
            <label className="login-field">
              <span>X (Twitter)</span>
              <input type="text" value={form.x_twitter} onChange={(e) => updateField("x_twitter", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Facebook</span>
              <input type="text" value={form.facebook} onChange={(e) => updateField("facebook", e.target.value)} />
            </label>
            <label className="login-field">
              <span>TikTok</span>
              <input type="text" value={form.tiktok} onChange={(e) => updateField("tiktok", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Clave *</span>
              <input type="password" value={form.password} onChange={(e) => updateField("password", e.target.value)} required />
            </label>
            <label className="login-field">
              <span>Confirmar Clave *</span>
              <input type="password" value={form.password_confirm} onChange={(e) => updateField("password_confirm", e.target.value)} required />
            </label>
          </div>
          {error && <p className="login-error">{error}</p>}
          {success && <p className="login-success">{success}</p>}
          <button className="login-button" type="submit" disabled={loading}>
            {loading ? "Registrando..." : "Registrar Consultorio"}
          </button>
          <button className="login-link" type="button" onClick={onBack}>
            Volver al login
          </button>
        </form>
      </div>
    </LoginShell>
  );
}

function RegisterDentistView({ clinicRef, onBack, onRegistered }) {
  const [form, setForm] = useState({
    nombre_usuario: "",
    nombre: "",
    direccion: "",
    localidad: "",
    codigo_postal: "",
    provincia: "",
    telefono: "",
    email: "",
    cuil_cuit: "",
    instagram: "",
    x_twitter: "",
    facebook: "",
    tiktok: "",
    password: "",
    password_confirm: "",
  });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (form.password !== form.password_confirm) {
      setError("Las claves no coinciden");
      return;
    }
    if (form.password.length < 4) {
      setError("La clave debe tener al menos 4 caracteres");
      return;
    }
    setLoading(true);
    fetch(`${API_URL}/auth/register-dentist/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...form, consultorio_referencia: clinicRef }),
    })
      .then(async (res) => {
        if (!res.ok) {
          const data = await res.json().catch(() => ({}));
          throw new Error(data.message || "Error al registrar odontologo");
        }
        return res.json();
      })
      .then((data) => {
        setSuccess("Odontologo registrado exitosamente. Usuario: " + data.nombre_usuario + ", Referencia: " + data.referencia);
        setTimeout(onRegistered, 2000);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  return (
    <LoginShell>
      <div className="login-card register-card">
        <div className="login-brand">
          <Stethoscope size={48} strokeWidth={1.5} />
          <h1>Registrar Odontologo</h1>
          <span>Consultorio #{clinicRef}</span>
        </div>
        <form onSubmit={handleSubmit} className="register-form">
          <label className="login-field">
            <span>Numero de Consultorio</span>
            <input type="text" value={clinicRef} disabled />
          </label>
          <div className="register-row">
            <label className="login-field">
              <span>Nombre de Usuario *</span>
              <input type="text" value={form.nombre_usuario} onChange={(e) => updateField("nombre_usuario", e.target.value)} required />
            </label>
            <label className="login-field">
              <span>Nombre Completo *</span>
              <input type="text" value={form.nombre} onChange={(e) => updateField("nombre", e.target.value)} required />
            </label>
          </div>
          <label className="login-field">
            <span>Direccion</span>
            <input type="text" value={form.direccion} onChange={(e) => updateField("direccion", e.target.value)} />
          </label>
          <div className="register-row">
            <label className="login-field">
              <span>Localidad</span>
              <input type="text" value={form.localidad} onChange={(e) => updateField("localidad", e.target.value)} />
            </label>
            <label className="login-field">
              <span>Cod. Postal</span>
              <input type="text" value={form.codigo_postal} onChange={(e) => updateField("codigo_postal", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Provincia</span>
              <input type="text" value={form.provincia} onChange={(e) => updateField("provincia", e.target.value)} />
            </label>
            <label className="login-field">
              <span>Telefono</span>
              <input type="text" value={form.telefono} onChange={(e) => updateField("telefono", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>E-mail</span>
              <input type="email" value={form.email} onChange={(e) => updateField("email", e.target.value)} />
            </label>
            <label className="login-field">
              <span>Cuil/Cuit</span>
              <input type="text" value={form.cuil_cuit} onChange={(e) => updateField("cuil_cuit", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Instagram</span>
              <input type="text" value={form.instagram} onChange={(e) => updateField("instagram", e.target.value)} />
            </label>
            <label className="login-field">
              <span>X (Twitter)</span>
              <input type="text" value={form.x_twitter} onChange={(e) => updateField("x_twitter", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Facebook</span>
              <input type="text" value={form.facebook} onChange={(e) => updateField("facebook", e.target.value)} />
            </label>
            <label className="login-field">
              <span>TikTok</span>
              <input type="text" value={form.tiktok} onChange={(e) => updateField("tiktok", e.target.value)} />
            </label>
          </div>
          <div className="register-row">
            <label className="login-field">
              <span>Clave *</span>
              <input type="password" value={form.password} onChange={(e) => updateField("password", e.target.value)} required />
            </label>
            <label className="login-field">
              <span>Confirmar Clave *</span>
              <input type="password" value={form.password_confirm} onChange={(e) => updateField("password_confirm", e.target.value)} required />
            </label>
          </div>
          {error && <p className="login-error">{error}</p>}
          {success && <p className="login-success">{success}</p>}
          <button className="login-button" type="submit" disabled={loading}>
            {loading ? "Registrando..." : "Registrar Odontologo"}
          </button>
          <button className="login-link" type="button" onClick={onBack}>
            Volver
          </button>
        </form>
      </div>
    </LoginShell>
  );
}

function useIsMobile() {
  const [isMobile, setIsMobile] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.matchMedia("(max-width: 860px)").matches || window.matchMedia("(pointer: coarse)").matches;
  });

  useEffect(() => {
    const mql = window.matchMedia("(max-width: 860px)");
    function handler(e) {
      setIsMobile(e.matches || window.matchMedia("(pointer: coarse)").matches);
    }
    mql.addEventListener("change", handler);
    return () => mql.removeEventListener("change", handler);
  }, []);

  return isMobile;
}

function App() {
  const isMobile = useIsMobile();
  const [user, setUser] = useState(null);
  const [view, setView] = useState("patients");
  const [patients, setPatients] = useState([]);
  const [patientQuery, setPatientQuery] = useState("");
  const [historical, setHistorical] = useState("0");
  const [loadingPatients, setLoadingPatients] = useState(true);
  const [voiceEnabled, setVoiceEnabled] = useState(() => {
    try { return localStorage.getItem("odonto_voice") === "1"; } catch { return false; }
  });

  useEffect(() => {
    const token = getToken();
    if (token) {
      fetch(`${API_URL}/auth/me/`, {
        headers: { "Authorization": `Bearer ${token}` },
      })
        .then((res) => {
          if (!res.ok) throw new Error();
          return res.json();
        })
        .then((data) => setUser(data.user))
        .catch(() => clearToken());
    }
  }, []);

  useEffect(() => {
    try { localStorage.setItem("odonto_voice", voiceEnabled ? "1" : "0"); } catch {}
  }, [voiceEnabled]);

  useEffect(() => {
    const handleNavigate = (e) => setView(e.detail.view);
    const handleSearch = (e) => setPatientQuery(e.detail.query);
    const handleAuthExpired = () => setUser(null);
    window.addEventListener("odonto-navigate", handleNavigate);
    window.addEventListener("odonto-search", handleSearch);
    window.addEventListener("odonto-auth-expired", handleAuthExpired);
    return () => {
      window.removeEventListener("odonto-navigate", handleNavigate);
      window.removeEventListener("odonto-search", handleSearch);
      window.removeEventListener("odonto-auth-expired", handleAuthExpired);
    };
  }, []);

  function toggleVoice() {
    setVoiceEnabled((prev) => !prev);
  }

  useEffect(() => {
    if (!user) return;
    const timeout = setTimeout(loadPatients, 250);
    return () => clearTimeout(timeout);
  }, [patientQuery, historical, user]);

  function loadPatients() {
    setLoadingPatients(true);
    const params = new URLSearchParams({ page_size: "100", historical });
    if (patientQuery.trim()) params.set("search", patientQuery.trim());
    apiFetch(`${API_URL}/patients/?${params}`)
      .then((data) => setPatients(data.results || []))
      .catch(() => setPatients([]))
      .finally(() => setLoadingPatients(false));
  }

  function handleLogout() {
    const token = getToken();
    if (token) {
      fetch(`${API_URL}/auth/logout/`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` },
      }).catch(() => {});
    }
    clearToken();
    setUser(null);
  }

  if (!user) {
    return <LoginView onLogin={setUser} />;
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Stethoscope size={22} />
          <div>
            <strong>ODONTO</strong>
          </div>
        </div>
        <nav>
          <button className={view === "patients" ? "active" : ""} onClick={() => setView("patients")}>
            <Contact size={16} /> <span>Pacientes</span>
          </button>
          <button className={view === "appointments" ? "active" : ""} onClick={() => setView("appointments")}>
            <CalendarDays size={16} /> <span>Turnos</span>
          </button>
          <button className={view === "payments" ? "active" : ""} onClick={() => setView("payments")}>
            <WalletCards size={16} /> <span>Pagos</span>
          </button>
          <button className={view === "treatments" ? "active" : ""} onClick={() => setView("treatments")}>
            <ClipboardList size={16} /> <span>Trabajos</span>
          </button>
          <button className={view === "tables" ? "active" : ""} onClick={() => setView("tables")}>
            <TableIcon size={16} /> <span>Tablas</span>
          </button>
          <button className={view === "reports" ? "active" : ""} onClick={() => setView("reports")}>
            <FileText size={16} /> <span>Reportes</span>
          </button>
          <button className={view === "stats" ? "active" : ""} onClick={() => setView("stats")}>
            <BarChart3 size={16} /> <span>Estadistica</span>
          </button>
          <button className={view === "multimedia" ? "active" : ""} onClick={() => setView("multimedia")}>
            <Camera size={16} /> <span>Multimedia</span>
          </button>
          <button className={view === "budget" ? "active" : ""} onClick={() => setView("budget")}>
            <FileSpreadsheet size={16} /> <span>Presupuesto</span>
          </button>
          {!isMobile && (
            <button className={view === "backup" ? "active" : ""} onClick={() => setView("backup")}>
              <Download size={16} /> <span>Respaldo</span>
            </button>
          )}
          <button className={view === "setup" ? "active" : ""} onClick={() => setView("setup")}>
            <Settings size={16} /> <span>Setup</span>
          </button>
          <button className="nav-logout" onClick={handleLogout}>
            <LogOut size={16} /> <span>Salir</span>
          </button>
        </nav>
        <div className="sidebar-footer">
          <span className="sidebar-user">{user.nombre}</span>
        </div>
      </aside>

      <div className="app-content">
        <header className="app-topbar">
          <div className="app-topbar-left">
            <img className="app-topbar-logo" src="/logo.png" alt="ODONTO" />
            <span className="app-topbar-name">{user.nombre}</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "var(--space-2)" }}>
            {voiceEnabled && (
              <span className="voice-indicator" title="Comandos de voz activos">
                <Mic size={14} />
              </span>
            )}
            <ClockDisplay />
          </div>
        </header>

      {view === "patients" && (
        <PatientsView
          patients={patients}
          query={patientQuery}
          setQuery={setPatientQuery}
          historical={historical}
          setHistorical={setHistorical}
          loading={loadingPatients}
          loadPatients={loadPatients}
        />
      )}

      {view === "appointments" && (
        <AppointmentsView patients={patients} loadPatients={loadPatients} />
      )}

      {view === "payments" && (
        <PaymentsView patients={patients} loadPatients={loadPatients} />
      )}

      {view === "treatments" && (
        <TreatmentsView patients={patients} loadPatients={loadPatients} />
      )}

      {view === "tables" && (
        <TablesView />
      )}

      {view === "reports" && (
        <ReportsView />
      )}

      {view === "stats" && (
        <StatsView />
      )}

      {view === "multimedia" && (
        <MultimediaView patients={patients} loadPatients={loadPatients} />
      )}

      {view === "budget" && (
        <BudgetView patients={patients} loadPatients={loadPatients} />
      )}

      {view === "backup" && (
        <BackupView user={user} isMobile={isMobile} />
      )}

      {view === "setup" && (
        <SetupView voiceEnabled={voiceEnabled} onToggleVoice={toggleVoice} user={user} />
      )}
      </div>
    </main>
  );
}

function PatientsView({ patients, query, setQuery, historical, setHistorical, loading, loadPatients }) {
  const [summary, setSummary] = useState(null);
  const [form, setForm] = useState(emptyPatient);
  const [selectedId, setSelectedId] = useState(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [mutuales, setMutuales] = useState([]);

  useEffect(() => {
    apiFetch(`${API_URL}/mutuales/`)
      .then((data) => setMutuales(data.results || []))
      .catch(() => {});
  }, []);

  const selectedPatient = useMemo(
    () => patients.find((patient) => patient.id === selectedId) || null,
    [patients, selectedId],
  );

  function selectPatient(patient) {
    setSelectedId(patient.id);
    setForm(normalizePatient(patient));
    setMessage("");
    apiFetch(`${API_URL}/patients/${patient.id}/summary/`)
      .then(setSummary)
      .catch(() => setSummary(null));
  }

  function newPatient() {
    setSelectedId(null);
    setSummary(null);
    setForm({ ...emptyPatient, legacy_number: nextLegacyNumber(patients) });
    setMessage("");
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function savePatient(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    const payload = serializePatient(form);
    const url = selectedId ? `${API_URL}/patients/${selectedId}/` : `${API_URL}/patients/`;
    const method = selectedId ? "PUT" : "POST";

    apiFetch(url, {
      method,
      body: JSON.stringify(payload),
    })
      .then((patient) => {
        setMessage("Paciente guardado");
        setSelectedId(patient.id);
        setForm(normalizePatient(patient));
        loadPatients();
        selectPatient(patient);
      })
      .catch(() => setMessage("No se pudo guardar el paciente"))
      .finally(() => setSaving(false));
  }

  function archivePatient() {
    if (!selectedId) return;
    setSaving(true);
    apiFetch(`${API_URL}/patients/${selectedId}/`, { method: "DELETE" })
      .then((patient) => {
        setMessage("Paciente enviado a historico");
        setForm(normalizePatient(patient));
        setSelectedId(null);
        setSummary(null);
        loadPatients();
      })
      .catch(() => setMessage("No se pudo enviar a historico"))
      .finally(() => setSaving(false));
  }

  return (
    <section className="workspace">
      <header className="topbar">
        <div>
          <h1>Pacientes</h1>
          <p>Alta, edicion, busqueda y baja logica sobre la base migrada desde Clipper.</p>
        </div>
        <button className="primary-action" onClick={newPatient}>
          <Plus size={18} /> Nuevo
        </button>
      </header>

      <section className="toolbar">
        <label className="search">
          <Search size={18} />
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Buscar por nombre, documento o numero" />
        </label>
        <div className="segmented">
          <button className={historical === "0" ? "selected" : ""} onClick={() => setHistorical("0")}>Activos</button>
          <button className={historical === "1" ? "selected" : ""} onClick={() => setHistorical("1")}>Historicos</button>
        </div>
      </section>

      <section className="metrics">
        <article><span>Pacientes visibles</span><strong>{patients.length}</strong></article>
        <article><span>Seleccionado</span><strong>{selectedPatient ? selectedPatient.legacy_number : "-"}</strong></article>
        <article><span>Estado</span><strong>{loading ? "Leyendo" : "Listo"}</strong></article>
      </section>

      <section className="patient-layout">
        <PatientList patients={patients} selectedId={selectedId} onSelect={selectPatient} onRefresh={loadPatients} />

        <form className="panel patient-form" onSubmit={savePatient}>
          <div className="panel-title">
            <h2>{selectedId ? "Ficha del paciente" : "Nuevo paciente"}</h2>
            <div className="title-actions">
              {selectedId && !form.is_historical && (
                <button className="danger-button" type="button" onClick={archivePatient} title="Enviar a historico">
                  <Trash2 size={17} />
                </button>
              )}
              <button className="save-button" disabled={saving} type="submit">
                <Save size={17} /> Guardar
              </button>
            </div>
          </div>

          <PatientFormFields form={form} updateField={updateField} mutuales={mutuales} />
          {message && <p className="form-message">{message}</p>}
        </form>

        <PatientSummary summary={summary} selectedPatient={selectedPatient} />
      </section>
    </section>
  );
}

function PatientList({ patients, selectedId, onSelect, onRefresh }) {
  return (
    <div className="panel patient-list-panel">
      <div className="panel-title">
        <h2>Listado</h2>
        <button className="icon-button" onClick={onRefresh} title="Actualizar"><RotateCcw size={17} /></button>
      </div>
      <div className="patient-list">
        {patients.map((patient) => (
          <button
            className={`patient-item ${patient.id === selectedId ? "active" : ""}`}
            key={patient.id}
            onClick={() => onSelect(patient)}
          >
            <span>{String(patient.legacy_number).padStart(6, "0")}</span>
            <strong>{patient.last_name || "Sin apellido"}, {patient.first_name || "Sin nombre"}</strong>
            <small>{patient.phone || patient.document_number || "Sin datos de contacto"}</small>
          </button>
        ))}
        {!patients.length && <p className="empty">Sin pacientes para mostrar.</p>}
      </div>
    </div>
  );
}

function PatientFormFields({ form, updateField, mutuales }) {
  return (
    <div className="form-grid">
      <Field label="Numero" value={form.legacy_number} onChange={(value) => updateField("legacy_number", value)} type="number" disabled />
      <Field label="Apellido" value={form.last_name} onChange={(value) => updateField("last_name", value)} required />
      <Field label="Nombre" value={form.first_name} onChange={(value) => updateField("first_name", value)} />
      <Field label="Telefono" value={form.phone} onChange={(value) => updateField("phone", value)} />
      <Field label="Documento" value={form.document_number} onChange={(value) => updateField("document_number", value)} />
      <Field label="Tipo" value={form.document_type} onChange={(value) => updateField("document_type", value)} />
      <Field label="Fecha nac." value={form.birth_date} onChange={(value) => updateField("birth_date", value)} type="date" />
      <Field label="Ingreso" value={form.admission_date} onChange={(value) => updateField("admission_date", value)} type="date" />
      <Field label="Domicilio" value={form.address} onChange={(value) => updateField("address", value)} wide />
      <Field label="Localidad" value={form.city} onChange={(value) => updateField("city", value)} />
      <Field label="Cod. postal" value={form.postal_code} onChange={(value) => updateField("postal_code", value)} />
      <label className="text-field">
        <span>Mutual</span>
        <select value={form.mutual_id || ""} onChange={(e) => updateField("mutual_id", e.target.value ? Number(e.target.value) : null)}>
          <option value="">Sin mutual</option>
          {mutuales.filter((m) => m.activo).map((m) => (
            <option key={m.id} value={m.id}>{m.nombre}</option>
          ))}
        </select>
      </label>
      <label className="text-field">
        <span>Grupo fam.</span>
        <select value={form.family_group} onChange={(e) => updateField("family_group", e.target.value)}>
          <option value="">No</option>
          <option value="S">Si</option>
        </select>
      </label>
      <Field label="Obra social" value={form.health_insurance} onChange={(value) => updateField("health_insurance", value)} />
      <Field label="Nro. O.S." value={form.insurance_number} onChange={(value) => updateField("insurance_number", value)} />
      <Field label="Sexo" value={form.sex} onChange={(value) => updateField("sex", value)} />
      <label className="check-field">
        <input type="checkbox" checked={form.mailing_list} onChange={(event) => updateField("mailing_list", event.target.checked)} />
        Lista
      </label>
      <label className="check-field">
        <input type="checkbox" checked={form.is_historical} onChange={(event) => updateField("is_historical", event.target.checked)} />
        Historico
      </label>
      <label className="text-field wide-field">
        <span>Observaciones</span>
        <textarea value={form.notes} onChange={(event) => updateField("notes", event.target.value)} rows={4} />
      </label>
    </div>
  );
}

function AppointmentsView({ patients, loadPatients }) {
  const [appointments, setAppointments] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [form, setForm] = useState(emptyAppointment);
  const [dateFilter, setDateFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    loadPatients();
  }, []);

  useEffect(() => {
    loadAppointments();
  }, [dateFilter]);

  function loadAppointments() {
    setLoading(true);
    const params = new URLSearchParams({ page_size: "100" });
    if (dateFilter) params.set("date", dateFilter);
    apiFetch(`${API_URL}/appointments/?${params}`)
      .then((data) => setAppointments(data.results || []))
      .catch(() => setAppointments([]))
      .finally(() => setLoading(false));
  }

  function newAppointment() {
    setSelectedId(null);
    setForm({ ...emptyAppointment, date: dateFilter || emptyAppointment.date, patient: patients[0]?.id || "" });
    setMessage("");
  }

  function selectAppointment(appointment) {
    setSelectedId(appointment.id);
    setForm({
      patient: appointment.patient,
      date: appointment.date || "",
      time: appointment.time || "",
      description: appointment.description || "",
    });
    setMessage("");
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function saveAppointment(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    const url = selectedId ? `${API_URL}/appointments/${selectedId}/` : `${API_URL}/appointments/`;
    const method = selectedId ? "PUT" : "POST";

    apiFetch(url, {
      method,
      body: JSON.stringify({ ...form, patient: Number(form.patient) }),
    })
      .then((appointment) => {
        setSelectedId(appointment.id);
        setForm({
          patient: appointment.patient,
          date: appointment.date || "",
          time: appointment.time || "",
          description: appointment.description || "",
        });
        setMessage("Turno guardado");
        loadAppointments();
      })
      .catch(() => setMessage("No se pudo guardar el turno"))
      .finally(() => setSaving(false));
  }

  function deleteAppointment() {
    if (!selectedId) return;
    setSaving(true);
    apiFetch(`${API_URL}/appointments/${selectedId}/`, { method: "DELETE" })
      .then(() => {
        setMessage("Turno eliminado");
        setSelectedId(null);
        setForm(emptyAppointment);
        loadAppointments();
      })
      .catch(() => setMessage("No se pudo eliminar el turno"))
      .finally(() => setSaving(false));
  }

  return (
    <section className="workspace">
      <header className="topbar">
        <div>
          <h1>Turnos</h1>
          <p>Agenda de consultas con alta, edicion y eliminacion de turnos.</p>
        </div>
        <button className="primary-action" onClick={newAppointment}>
          <Plus size={18} /> Nuevo turno
        </button>
      </header>

      <section className="toolbar">
        <Field label="Filtrar fecha" type="date" value={dateFilter} onChange={setDateFilter} />
        <div className="segmented">
          <button className={!dateFilter ? "selected" : ""} onClick={() => setDateFilter("")}>Todos</button>
          <button className={dateFilter === today() ? "selected" : ""} onClick={() => setDateFilter(today())}>Hoy</button>
        </div>
      </section>

      <section className="metrics">
        <article><span>Turnos visibles</span><strong>{appointments.length}</strong></article>
        <article><span>Pacientes activos</span><strong>{patients.length}</strong></article>
        <article><span>Estado</span><strong>{loading ? "Leyendo" : "Listo"}</strong></article>
      </section>

      <section className="appointments-layout">
        <div className="panel appointment-list-panel">
          <div className="panel-title">
            <h2>Agenda</h2>
            <button className="icon-button" onClick={loadAppointments} title="Actualizar"><RotateCcw size={17} /></button>
          </div>
          <div className="appointment-list">
            {appointments.map((appointment) => (
              <button
                key={appointment.id}
                className={`appointment-item ${appointment.id === selectedId ? "active" : ""}`}
                onClick={() => selectAppointment(appointment)}
              >
                <time>{appointment.date} - {appointment.time}</time>
                <strong>{appointment.patient_name}</strong>
                <span>{appointment.description || "Sin descripcion"}</span>
              </button>
            ))}
            {!appointments.length && <p className="empty">Sin turnos para mostrar.</p>}
          </div>
        </div>

        <form className="panel appointment-form" onSubmit={saveAppointment}>
          <div className="panel-title">
            <h2>{selectedId ? "Editar turno" : "Nuevo turno"}</h2>
            <div className="title-actions">
              {selectedId && (
                <button className="danger-button" type="button" onClick={deleteAppointment} title="Eliminar turno">
                  <Trash2 size={17} />
                </button>
              )}
              <button className="save-button" disabled={saving} type="submit">
                <Save size={17} /> Guardar
              </button>
            </div>
          </div>
          <div className="form-grid appointment-grid">
            <label className="text-field wide-field">
              <span>Paciente</span>
              <select value={form.patient} required onChange={(event) => updateField("patient", event.target.value)}>
                <option value="">Seleccionar paciente</option>
                {patients.map((patient) => (
                  <option key={patient.id} value={patient.id}>
                    {String(patient.legacy_number).padStart(6, "0")} - {patient.last_name}, {patient.first_name}
                  </option>
                ))}
              </select>
            </label>
            <Field label="Fecha" type="date" value={form.date} onChange={(value) => updateField("date", value)} required />
            <Field label="Hora" value={form.time} onChange={(value) => updateField("time", value)} required />
            <label className="text-field wide-field">
              <span>Trabajo / motivo</span>
              <textarea value={form.description} onChange={(event) => updateField("description", event.target.value)} rows={4} />
            </label>
          </div>
          {message && <p className="form-message">{message}</p>}
        </form>
      </section>
    </section>
  );
}

function PaymentsView({ patients, loadPatients }) {
  const [payments, setPayments] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [form, setForm] = useState(emptyPayment);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  const selectedPatient = useMemo(
    () => patients.find((patient) => patient.id === Number(selectedPatientId)) || null,
    [patients, selectedPatientId],
  );

  const totals = useMemo(() => {
    return payments.reduce(
      (acc, item) => {
        acc.debt += Number(item.debt_amount) || 0;
        acc.paid += Number(item.payment_amount) || 0;
        return acc;
      },
      { debt: 0, paid: 0 },
    );
  }, [payments]);

  const accountRows = useMemo(() => {
    let runningBalance = 0;
    return [...payments]
      .sort((a, b) => {
        const dateOrder = String(a.date || "").localeCompare(String(b.date || ""));
        return dateOrder || a.id - b.id;
      })
      .map((item) => {
        runningBalance += (Number(item.debt_amount) || 0) - (Number(item.payment_amount) || 0);
        return { ...item, runningBalance };
      });
  }, [payments]);

  useEffect(() => {
    loadPatients();
  }, []);

  useEffect(() => {
    if (!selectedPatientId && patients.length) {
      setSelectedPatientId(String(patients[0].id));
      setForm((current) => ({ ...current, patient: patients[0].id }));
    }
  }, [patients, selectedPatientId]);

  useEffect(() => {
    loadPayments();
  }, [selectedPatientId]);

  function loadPayments() {
    setLoading(true);
    const params = new URLSearchParams({ page_size: "100" });
    if (selectedPatientId) params.set("patient", selectedPatientId);
    apiFetch(`${API_URL}/payments/?${params}`)
      .then((data) => setPayments(data.results || []))
      .catch(() => setPayments([]))
      .finally(() => setLoading(false));
  }

  function selectPatient(value) {
    setSelectedPatientId(value);
    setSelectedId(null);
    setForm({ ...emptyPayment, patient: value });
    setMessage("");
  }

  function newPayment() {
    setSelectedId(null);
    setForm({ ...emptyPayment, patient: selectedPatientId || patients[0]?.id || "" });
    setMessage("");
  }

  function selectPayment(payment) {
    setSelectedId(payment.id);
    setForm({
      patient: payment.patient,
      date: payment.date || "",
      payment_amount: payment.payment_amount || "0.00",
      debt_amount: payment.debt_amount || "0.00",
      note: payment.note || "",
      payment_type: payment.payment_type || "",
      legacy_receipt_number: payment.legacy_receipt_number || "",
    });
    setSelectedPatientId(String(payment.patient));
    setMessage("");
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function savePayment(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    const url = selectedId ? `${API_URL}/payments/${selectedId}/` : `${API_URL}/payments/`;
    const method = selectedId ? "PUT" : "POST";
    const payload = {
      ...form,
      patient: Number(form.patient),
      legacy_receipt_number: form.legacy_receipt_number || null,
    };

    apiFetch(url, {
      method,
      body: JSON.stringify(payload),
    })
      .then((payment) => {
        setSelectedId(payment.id);
        setSelectedPatientId(String(payment.patient));
        setForm({
          patient: payment.patient,
          date: payment.date || "",
          payment_amount: payment.payment_amount || "0.00",
          debt_amount: payment.debt_amount || "0.00",
          note: payment.note || "",
          payment_type: payment.payment_type || "",
          legacy_receipt_number: payment.legacy_receipt_number || "",
        });
        setMessage("Movimiento guardado");
        loadPayments();
        loadPatients();
      })
      .catch(() => setMessage("No se pudo guardar el movimiento"))
      .finally(() => setSaving(false));
  }

  function deletePayment() {
    if (!selectedId) return;
    setSaving(true);
    apiFetch(`${API_URL}/payments/${selectedId}/`, { method: "DELETE" })
      .then(() => {
        setMessage("Movimiento eliminado");
        setSelectedId(null);
        setForm({ ...emptyPayment, patient: selectedPatientId });
        loadPayments();
        loadPatients();
      })
      .catch(() => setMessage("No se pudo eliminar el movimiento"))
      .finally(() => setSaving(false));
  }

  return (
    <section className="workspace">
      <header className="topbar">
        <div>
          <h1>Pagos</h1>
          <p>Movimientos de deuda y pagos por paciente, con saldo calculado.</p>
        </div>
        <button className="primary-action" onClick={newPayment}>
          <Plus size={18} /> Nuevo movimiento
        </button>
      </header>

      <section className="toolbar">
        <label className="text-field patient-select">
          <span>Paciente</span>
          <select value={selectedPatientId} onChange={(event) => selectPatient(event.target.value)}>
            <option value="">Seleccionar paciente</option>
            {patients.map((patient) => (
              <option key={patient.id} value={patient.id}>
                {String(patient.legacy_number).padStart(6, "0")} - {patient.last_name}, {patient.first_name}
              </option>
            ))}
          </select>
        </label>
        <button className="icon-button" onClick={loadPayments} title="Actualizar"><RotateCcw size={17} /></button>
      </section>

      <section className="metrics">
        <article><span>Deuda</span><strong>${formatMoney(totals.debt)}</strong></article>
        <article><span>Pagado</span><strong>${formatMoney(totals.paid)}</strong></article>
        <article><span>Saldo</span><strong>${formatMoney(totals.debt - totals.paid)}</strong></article>
      </section>

      <section className="payments-layout">
        <div className="panel payment-list-panel">
          <div className="panel-title">
            <div>
              <h2>Cuenta corriente</h2>
              <span className="panel-subtitle">{selectedPatient ? `${selectedPatient.last_name}, ${selectedPatient.first_name}` : "Sin paciente seleccionado"}</span>
            </div>
          </div>
          <div className="payment-list">
            {accountRows.map((payment) => (
              <button
                key={payment.id}
                className={`payment-item ${payment.id === selectedId ? "active" : ""}`}
                onClick={() => selectPayment(payment)}
              >
                <div className="account-row-main">
                  <time>{payment.date}</time>
                  <strong>Saldo ${formatMoney(payment.runningBalance)}</strong>
                </div>
                <div className="account-row-values">
                  <span>Deuda ${payment.debt_amount}</span>
                  <span>Pago ${payment.payment_amount}</span>
                  <span>Rec. {payment.legacy_receipt_number || "-"}</span>
                </div>
                <small>{payment.note || payment.payment_type || "Sin observacion"}</small>
              </button>
            ))}
            {!accountRows.length && <p className="empty">{loading ? "Leyendo movimientos." : "Sin movimientos para mostrar."}</p>}
          </div>
        </div>

        <form className="panel payment-form" onSubmit={savePayment}>
          <div className="panel-title">
            <h2>{selectedId ? "Editar movimiento" : "Nuevo movimiento"}</h2>
            <div className="title-actions">
              {selectedId && (
                <button className="danger-button" type="button" onClick={deletePayment} title="Eliminar movimiento">
                  <Trash2 size={17} />
                </button>
              )}
              <button className="save-button" disabled={saving} type="submit">
                <Save size={17} /> Guardar
              </button>
            </div>
          </div>
          <div className="form-grid">
            <label className="text-field wide-field">
              <span>Paciente</span>
              <select value={form.patient} required onChange={(event) => updateField("patient", event.target.value)}>
                <option value="">Seleccionar paciente</option>
                {patients.map((patient) => (
                  <option key={patient.id} value={patient.id}>
                    {String(patient.legacy_number).padStart(6, "0")} - {patient.last_name}, {patient.first_name}
                  </option>
                ))}
              </select>
            </label>
            <Field label="Fecha" type="date" value={form.date} onChange={(value) => updateField("date", value)} required />
            <Field label="Recibo" type="number" value={form.legacy_receipt_number} onChange={(value) => updateField("legacy_receipt_number", value)} />
            <Field label="Pago" type="number" value={form.payment_amount} onChange={(value) => updateField("payment_amount", value)} />
            <Field label="Deuda" type="number" value={form.debt_amount} onChange={(value) => updateField("debt_amount", value)} />
            <Field label="Tipo" value={form.payment_type} onChange={(value) => updateField("payment_type", value)} />
            <label className="text-field wide-field">
              <span>Observacion</span>
              <textarea value={form.note} onChange={(event) => updateField("note", event.target.value)} rows={4} />
            </label>
          </div>
          {message && <p className="form-message">{message}</p>}
        </form>
      </section>
    </section>
  );
}

function TreatmentsView({ patients, loadPatients }) {
  const [treatments, setTreatments] = useState([]);
  const [teeth, setTeeth] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [media, setMedia] = useState([]);
  const [carouselIdx, setCarouselIdx] = useState(0);
  const [selectedId, setSelectedId] = useState(null);
  const [selectedToothId, setSelectedToothId] = useState("");
  const [selectedToothDetailId, setSelectedToothDetailId] = useState(null);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [form, setForm] = useState(emptyTreatment);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  const SURFACES = ["Vestibular", "Distal", "Lingual", "Mesial", "Oclusal", "Incisal"];

  const selectedPatient = useMemo(
    () => patients.find((patient) => patient.id === Number(selectedPatientId)) || null,
    [patients, selectedPatientId],
  );

  const selectedTooth = useMemo(
    () => teeth.find((tooth) => tooth.id === Number(selectedToothId)) || null,
    [teeth, selectedToothId],
  );

  const selectedToothTreatments = useMemo(
    () => treatments.filter((item) => String(item.tooth) === String(selectedToothId)),
    [treatments, selectedToothId],
  );

  const selectedToothDetail = useMemo(
    () => selectedToothTreatments.find((item) => item.id === selectedToothDetailId) || null,
    [selectedToothTreatments, selectedToothDetailId],
  );

  useEffect(() => {
    loadPatients();
    apiFetch(`${API_URL}/teeth/?page_size=100`)
      .then((data) => setTeeth(data.results || []))
      .catch(() => setTeeth([]));
    apiFetch(`${API_URL}/treatment-catalog/`)
      .then((data) => setCatalog(data.results || []))
      .catch(() => setCatalog([]));
  }, []);

  useEffect(() => {
    loadTreatments();
    loadMedia();
  }, [selectedPatientId]);

  function loadTreatments() {
    setLoading(true);
    const params = new URLSearchParams({ page_size: "100" });
    if (selectedPatientId) params.set("patient", selectedPatientId);
    apiFetch(`${API_URL}/treatments/?${params}`)
      .then((data) => setTreatments(data.results || []))
      .catch(() => setTreatments([]))
      .finally(() => setLoading(false));
  }

  function loadMedia() {
    if (!selectedPatientId) { setMedia([]); return; }
    apiFetch(`${API_URL}/multimedia/?patient=${selectedPatientId}&page_size=200`)
      .then((data) => {
        const sorted = (data.results || []).sort((a, b) => String(b.date || "").localeCompare(String(a.date || "")) || b.id - a.id);
        setMedia(sorted);
        setCarouselIdx(0);
      })
      .catch(() => setMedia([]));
  }

  function selectPatient(value) {
    setSelectedPatientId(value);
    setSelectedId(null);
    setSelectedToothId("");
    setSelectedToothDetailId(null);
    setForm({ ...emptyTreatment, patient: value });
    setMessage("");
  }

  function newTreatment() {
    setSelectedId(null);
    setForm({ ...emptyTreatment, patient: selectedPatientId || patients[0]?.id || "", tooth: selectedToothId || "" });
    setMessage("");
  }

  function selectTreatment(treatment) {
    setSelectedId(treatment.id);
    setSelectedPatientId(String(treatment.patient));
    setSelectedToothId(treatment.tooth ? String(treatment.tooth) : "");
    setSelectedToothDetailId(treatment.id);
    setForm({
      patient: treatment.patient,
      tooth: treatment.tooth || "",
      surface: treatment.surface || "",
      code: treatment.code || "",
      treatment: treatment.treatment || "",
      previous: Boolean(treatment.previous),
      date: treatment.date || "",
      row: treatment.row || 0,
      column: treatment.column || 0,
      note: treatment.note || "",
    });
    setMessage("");
  }

  function updateField(field, value) {
    if (field === "tooth") {
      setSelectedToothId(value);
      setSelectedToothDetailId(null);
    }
    setForm((current) => ({ ...current, [field]: value }));
  }

  function selectTooth(toothId, surface) {
    setSelectedToothId(toothId);
    setSelectedToothDetailId(null);
    updateField("tooth", toothId);
    if (surface) {
      updateField("surface", surface);
    }
  }

  function saveTreatment(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    const url = selectedId ? `${API_URL}/treatments/${selectedId}/` : `${API_URL}/treatments/`;
    const method = selectedId ? "PUT" : "POST";
    const tooth = teeth.find((item) => item.id === Number(form.tooth));
    const payload = {
      ...form,
      patient: Number(form.patient),
      tooth: form.tooth ? Number(form.tooth) : null,
      code: form.code || null,
      row: tooth ? tooth.row : Number(form.row || 0),
      column: tooth ? tooth.column : Number(form.column || 0),
    };

    apiFetch(url, {
      method,
      body: JSON.stringify(payload),
    })
      .then((treatment) => {
        setSelectedId(treatment.id);
        setSelectedPatientId(String(treatment.patient));
        setSelectedToothId(treatment.tooth ? String(treatment.tooth) : "");
        setSelectedToothDetailId(treatment.id);
        setForm({
          patient: treatment.patient,
          tooth: treatment.tooth || "",
          surface: treatment.surface || "",
          code: treatment.code || "",
          treatment: treatment.treatment || "",
          previous: Boolean(treatment.previous),
          date: treatment.date || "",
          row: treatment.row || 0,
          column: treatment.column || 0,
          note: treatment.note || "",
        });
        setMessage("Trabajo guardado");
        loadTreatments();
      })
      .catch(() => setMessage("No se pudo guardar el trabajo"))
      .finally(() => setSaving(false));
  }

  function deleteTreatment() {
    if (!selectedId) return;
    setSaving(true);
    apiFetch(`${API_URL}/treatments/${selectedId}/`, { method: "DELETE" })
      .then(() => {
        setMessage("Trabajo eliminado");
        setSelectedId(null);
        setSelectedToothDetailId(null);
        setForm({ ...emptyTreatment, patient: selectedPatientId });
        loadTreatments();
      })
      .catch(() => setMessage("No se pudo eliminar el trabajo"))
      .finally(() => setSaving(false));
  }

  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Trabajos</h1>
          <p>Historial odontologico por paciente, diente, cara, codigo y observacion.</p>
        </div>
        <button className="primary-action" onClick={newTreatment}>
          <Plus size={16} /> Nuevo trabajo
        </button>
      </header>

      <section className="toolbar">
        <label className="text-field patient-select">
          <span>Paciente</span>
          <select value={selectedPatientId} onChange={(event) => selectPatient(event.target.value)}>
            <option value="">Seleccionar paciente</option>
            {patients.map((patient) => (
              <option key={patient.id} value={patient.id}>
                {String(patient.legacy_number).padStart(6, "0")} - {patient.last_name}, {patient.first_name}
              </option>
            ))}
          </select>
        </label>
        <button className="icon-button" onClick={loadTreatments} title="Actualizar"><RotateCcw size={15} /></button>
      </section>

      <section className="metrics-compact">
        <article><span>Trabajos</span><strong>{treatments.length}</strong></article>
        <article><span>Paciente</span><strong>{selectedPatient ? selectedPatient.legacy_number : "-"}</strong></article>
        <article><span>Estado</span><strong>{loading ? "Leyendo" : "Listo"}</strong></article>
      </section>

      {media.length > 0 && (
        <div className="panel" style={{ overflow: "hidden" }}>
          <div className="panel-title">
            <h2>Archivos del paciente ({media.length})</h2>
            <div style={{ display: "flex", gap: "var(--space-2)", alignItems: "center" }}>
              <button className="icon-button" onClick={() => setCarouselIdx((i) => Math.max(0, i - 1))} disabled={carouselIdx === 0}><RotateCcw size={14} /></button>
              <span style={{ fontSize: "12px", color: "var(--fg-tertiary)" }}>{carouselIdx + 1} / {media.length}</span>
              <button className="icon-button" onClick={() => setCarouselIdx((i) => Math.min(media.length - 1, i + 1))} disabled={carouselIdx >= media.length - 1}><RotateCcw size={14} style={{ transform: "rotate(180deg)" }} /></button>
            </div>
          </div>
          <div style={{ display: "flex", gap: "var(--space-2)", padding: "var(--space-3)", overflowX: "auto" }}>
            {media.map((m, idx) => (
              <div
                key={m.id}
                onClick={() => setCarouselIdx(idx)}
                style={{
                  flexShrink: 0,
                  width: "80px",
                  height: "60px",
                  borderRadius: "var(--radius-sm)",
                  overflow: "hidden",
                  border: idx === carouselIdx ? "2px solid var(--brand)" : "1px solid var(--border-default)",
                  cursor: "pointer",
                  opacity: idx === carouselIdx ? 1 : 0.6,
                  transition: "opacity 0.15s, border 0.15s",
                }}
              >
                {m.type === "photo" ? (
                  <img src={`${API_URL.replace(/\/api$/, "")}${m.url}`} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                ) : (
                  <div style={{ width: "100%", height: "100%", background: "var(--bg-inset)", display: "grid", placeItems: "center", fontSize: "10px", color: "var(--fg-tertiary)" }}>VIDEO</div>
                )}
              </div>
            ))}
          </div>
          {media[carouselIdx] && (
            <div style={{ padding: "0 var(--space-3) var(--space-3)", textAlign: "center" }}>
              {media[carouselIdx].type === "photo" ? (
                <img src={`${API_URL.replace(/\/api$/, "")}${media[carouselIdx].url}`} alt={media[carouselIdx].note || ""} style={{ maxWidth: "100%", maxHeight: "240px", borderRadius: "var(--radius-md)", objectFit: "contain" }} />
              ) : (
                <video src={`${API_URL.replace(/\/api$/, "")}${media[carouselIdx].url}`} controls style={{ maxWidth: "100%", maxHeight: "240px", borderRadius: "var(--radius-md)" }} />
              )}
              <p style={{ fontSize: "12px", color: "var(--fg-tertiary)", marginTop: "var(--space-2)" }}>
                {media[carouselIdx].date || ""} {media[carouselIdx].note ? `- ${media[carouselIdx].note}` : ""}
              </p>
            </div>
          )}
        </div>
      )}

      <section className="treatments-layout">
        <Odontogram
          teeth={teeth}
          treatments={treatments}
          selectedToothId={selectedToothId}
          onSelectTooth={selectTooth}
        />

        <ToothDetails
          tooth={selectedTooth}
          treatments={selectedToothTreatments}
          selectedDetail={selectedToothDetail}
          selectedDetailId={selectedToothDetailId}
          onSelectDetail={(treatment) => {
            setSelectedToothDetailId(treatment.id);
            selectTreatment(treatment);
          }}
        />

        <div className="panel treatment-list-panel">
          <div className="panel-title">
            <h2>{selectedPatient ? selectedPatient.last_name : "Historial"}</h2>
          </div>
          <div className="treatment-list">
            {treatments.map((treatment) => (
              <button
                key={treatment.id}
                className={`treatment-item ${treatment.id === selectedId ? "active" : ""}`}
                onClick={() => selectTreatment(treatment)}
              >
                <time>{treatment.date || "Sin fecha"}</time>
                <strong>Diente {treatment.tooth_number || "-"} {treatment.surface ? `cara ${treatment.surface}` : ""}</strong>
                <span>{treatment.treatment || treatment.note || "Sin descripcion"}</span>
              </button>
            ))}
            {!treatments.length && <p className="empty">{loading ? "Leyendo trabajos." : "Sin trabajos para mostrar."}</p>}
          </div>
        </div>

        <form className="panel treatment-form" onSubmit={saveTreatment}>
          <div className="panel-title">
            <h2>{selectedId ? "Editar trabajo" : "Nuevo trabajo"}</h2>
            <div className="title-actions">
              {selectedId && (
                <button className="danger-button" type="button" onClick={deleteTreatment} title="Eliminar trabajo">
                  <Trash2 size={15} />
                </button>
              )}
              <button className="save-button" disabled={saving} type="submit">
                <Save size={15} /> Guardar
              </button>
            </div>
          </div>
          <div className="form-grid">
            <label className="text-field wide-field">
              <span>Paciente</span>
              <select value={form.patient} required onChange={(event) => updateField("patient", event.target.value)}>
                <option value="">Seleccionar paciente</option>
                {patients.map((patient) => (
                  <option key={patient.id} value={patient.id}>
                    {String(patient.legacy_number).padStart(6, "0")} - {patient.last_name}, {patient.first_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-field">
              <span>Diente</span>
              <select value={form.tooth} onChange={(event) => updateField("tooth", event.target.value)}>
                <option value="">Sin diente</option>
                {teeth.map((tooth) => (
                  <option key={tooth.id} value={tooth.id}>{tooth.number}</option>
                ))}
              </select>
            </label>
            <label className="text-field">
              <span>Cara</span>
              <select value={form.surface} onChange={(event) => updateField("surface", event.target.value)}>
                <option value="">Sin cara</option>
                {SURFACES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </label>
            <label className="text-field">
              <span>Codigo</span>
              <select value={form.code} onChange={(event) => updateField("code", event.target.value)}>
                <option value="">Sin codigo</option>
                {catalog.map((c) => (
                  <option key={c.id} value={c.code}>{c.code} - {c.name}</option>
                ))}
              </select>
            </label>
            <Field label="Fecha" type="date" value={form.date} onChange={(value) => updateField("date", value)} />
            <Field label="Trabajo" value={form.treatment} onChange={(value) => updateField("treatment", value)} />
            <label className="check-field">
              <input type="checkbox" checked={form.previous} onChange={(event) => updateField("previous", event.target.checked)} />
              Trabajo anterior
            </label>
            <label className="text-field">
              <span>Observacion</span>
              <textarea value={form.note} onChange={(event) => updateField("note", event.target.value)} rows={2} />
            </label>
          </div>
          {message && <p className="form-message">{message}</p>}
        </form>
      </section>
    </section>
  );
}

function Odontogram({ teeth, treatments, selectedToothId, onSelectTooth }) {
  const treatmentCounts = useMemo(() => {
    return treatments.reduce((acc, item) => {
      if (item.tooth) acc[item.tooth] = (acc[item.tooth] || 0) + 1;
      return acc;
    }, {});
  }, [treatments]);

  const toothByNumber = useMemo(() => {
    return teeth.reduce((acc, tooth) => {
      acc[tooth.number] = tooth;
      return acc;
    }, {});
  }, [teeth]);

  const upper = [18, 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27, 28];
  const lower = [48, 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37, 38];
  const primaryUpper = [55, 54, 53, 52, 51, 61, 62, 63, 64, 65];
  const primaryLower = [85, 84, 83, 82, 81, 71, 72, 73, 74, 75];

  return (
    <div className="panel odontogram-panel">
      <div className="panel-title">
        <div>
          <h2>Odontograma</h2>
          <span className="panel-subtitle">Clic en diente para ver/cargar trabajos</span>
        </div>
      </div>
      <div className="odontogram">
        <DentalRow title="Sup. perm." numbers={upper} toothByNumber={toothByNumber} treatments={treatments} treatmentCounts={treatmentCounts} selectedToothId={selectedToothId} onSelectTooth={onSelectTooth} />
        <DentalRow title="Inf. perm." numbers={lower} toothByNumber={toothByNumber} treatments={treatments} treatmentCounts={treatmentCounts} selectedToothId={selectedToothId} onSelectTooth={onSelectTooth} />
        <DentalRow title="Sup. temp." numbers={primaryUpper} toothByNumber={toothByNumber} treatments={treatments} treatmentCounts={treatmentCounts} selectedToothId={selectedToothId} onSelectTooth={onSelectTooth} compact />
        <DentalRow title="Inf. temp." numbers={primaryLower} toothByNumber={toothByNumber} treatments={treatments} treatmentCounts={treatmentCounts} selectedToothId={selectedToothId} onSelectTooth={onSelectTooth} compact />
      </div>
    </div>
  );
}

function ToothDetails({ tooth, treatments, selectedDetail, selectedDetailId, onSelectDetail }) {
  return (
    <div className="panel tooth-details-panel">
      <div className="panel-title">
        <div>
          <h2>Detalle del diente</h2>
          <span className="panel-subtitle">{tooth ? `Diente ${tooth.number}` : "Selecciona un diente del odontograma"}</span>
        </div>
      </div>
      {!tooth && <p className="empty">Al hacer clic en un diente se muestran aca sus trabajos.</p>}
      {tooth && (
        <div className="tooth-details">
          <div className="tooth-detail-list">
            {treatments.map((treatment) => (
              <button
                key={treatment.id}
                type="button"
                className={`tooth-detail-item ${treatment.id === selectedDetailId ? "active" : ""}`}
                onClick={() => onSelectDetail(treatment)}
              >
                <time>{treatment.date || "Sin fecha"}</time>
                <strong>{treatment.treatment || "Trabajo sin descripcion"}</strong>
                <span>{treatment.surface ? `Cara ${treatment.surface}` : "Sin cara"} {treatment.code ? `- Codigo ${treatment.code}` : ""}</span>
              </button>
            ))}
            {!treatments.length && <p className="empty">Este diente no tiene trabajos cargados.</p>}
          </div>
          {selectedDetail && (
            <div className="tooth-detail-expanded">
              <h3>Datos del trabajo</h3>
              <dl>
                <div><dt>Fecha</dt><dd>{selectedDetail.date || "-"}</dd></div>
                <div><dt>Diente</dt><dd>{selectedDetail.tooth_number || "-"}</dd></div>
                <div><dt>Cara</dt><dd>{selectedDetail.surface || "-"}</dd></div>
                <div><dt>Codigo</dt><dd>{selectedDetail.code || "-"}</dd></div>
                <div><dt>Anterior</dt><dd>{selectedDetail.previous ? "Si" : "No"}</dd></div>
                <div><dt>Trabajo</dt><dd>{selectedDetail.treatment || "-"}</dd></div>
                <div><dt>Observacion</dt><dd>{selectedDetail.note || "-"}</dd></div>
              </dl>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function AnatomicalTooth({ toothNumber, tooth, treatmentSurfaces, selectedToothId, onSelectTooth, compact = false }) {
  const isMolar = [16, 17, 18, 26, 27, 28, 36, 37, 38, 46, 47, 48].includes(toothNumber);
  const isPremolar = [14, 15, 24, 25, 34, 35, 44, 45].includes(toothNumber);
  const isCanine = [13, 23, 33, 43].includes(toothNumber);

  const size = compact ? 40 : 50;
  const count = treatmentSurfaces ? Object.keys(treatmentSurfaces).length : 0;
  const selected = tooth && String(selectedToothId) === String(tooth.id);

  const handleSurfaceClick = (surface) => {
    if (tooth) onSelectTooth(String(tooth.id), surface);
  };

  const getSurfaceFill = (surface) => {
    if (treatmentSurfaces && treatmentSurfaces[surface]) return "#287067";
    if (selected) return "#e6f5f2";
    return "#fff";
  };

  const treatmentList = treatmentSurfaces ? Object.keys(treatmentSurfaces).join(", ") : "";

  const svgContent = () => {
    if (isMolar) {
      return (
        <>
          <polygon points="15,15 85,15 95,35 95,65 85,85 15,85 5,65 5,35" fill={getSurfaceFill("Oclusal")} stroke="#24424a" strokeWidth="2" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Oclusal"); }} className="tooth-surface" />
          <polygon points="15,15 50,35 5,35" fill={getSurfaceFill("Vestibular")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Vestibular"); }} className="tooth-surface" />
          <polygon points="85,15 95,35 50,35" fill={getSurfaceFill("Distal")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Distal"); }} className="tooth-surface" />
          <polygon points="95,65 85,85 50,65" fill={getSurfaceFill("Lingual")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Lingual"); }} className="tooth-surface" />
          <polygon points="15,85 5,65 50,65" fill={getSurfaceFill("Mesial")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Mesial"); }} className="tooth-surface" />
        </>
      );
    }
    if (isPremolar) {
      return (
        <>
          <ellipse cx="50" cy="50" rx="35" ry="40" fill={getSurfaceFill("Oclusal")} stroke="#24424a" strokeWidth="2" />
          <polygon points="15,25 50,40 15,50" fill={getSurfaceFill("Vestibular")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Vestibular"); }} className="tooth-surface" />
          <polygon points="85,25 50,40 85,50" fill={getSurfaceFill("Distal")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Distal"); }} className="tooth-surface" />
          <polygon points="85,75 50,60 85,50" fill={getSurfaceFill("Lingual")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Lingual"); }} className="tooth-surface" />
          <polygon points="15,75 50,60 15,50" fill={getSurfaceFill("Mesial")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Mesial"); }} className="tooth-surface" />
        </>
      );
    }
    if (isCanine) {
      return (
        <>
          <path d="M50,10 L80,30 L85,55 L70,85 L50,95 L30,85 L15,55 L20,30 Z" fill={getSurfaceFill("Incisal")} stroke="#24424a" strokeWidth="2" />
          <polygon points="20,30 50,45 15,55" fill={getSurfaceFill("Vestibular")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Vestibular"); }} className="tooth-surface" />
          <polygon points="80,30 50,45 85,55" fill={getSurfaceFill("Distal")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Distal"); }} className="tooth-surface" />
          <polygon points="70,85 50,65 85,55" fill={getSurfaceFill("Lingual")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Lingual"); }} className="tooth-surface" />
          <polygon points="30,85 50,65 15,55" fill={getSurfaceFill("Mesial")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Mesial"); }} className="tooth-surface" />
        </>
      );
    }
    return (
      <>
        <rect x="20" y="15" width="60" height="70" rx="8" fill={getSurfaceFill("Incisal")} stroke="#24424a" strokeWidth="2" />
        <polygon points="20,30 50,42 20,50" fill={getSurfaceFill("Vestibular")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Vestibular"); }} className="tooth-surface" />
        <polygon points="80,30 50,42 80,50" fill={getSurfaceFill("Distal")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Distal"); }} className="tooth-surface" />
        <polygon points="80,70 50,58 80,50" fill={getSurfaceFill("Lingual")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Lingual"); }} className="tooth-surface" />
        <polygon points="20,70 50,58 20,50" fill={getSurfaceFill("Mesial")} stroke="#24424a" strokeWidth="1.5" onClick={(e) => { e.stopPropagation(); handleSurfaceClick("Mesial"); }} className="tooth-surface" />
      </>
    );
  };

  return (
    <div className="tooth-wrapper" onClick={() => tooth && onSelectTooth(String(tooth.id))}>
      <svg width={size} height={size} viewBox="0 0 100 100" className={`anatomical-tooth ${selected ? "selected" : ""}`}>
        {svgContent()}
        {count > 0 && <g className="tooth-badge" title={treatmentList}><circle cx="88" cy="12" r="7" fill="#287067" stroke="#fff" strokeWidth="1" /><text x="88" y="16" textAnchor="middle" fontSize="9" fill="#fff">{count}</text></g>}
      </svg>
      <span className="tooth-label">{toothNumber}</span>
    </div>
  );
}

function DentalRow({ title, numbers, toothByNumber, treatments, treatmentCounts, selectedToothId, onSelectTooth, compact = false }) {
  return (
    <section className={`dental-row ${compact ? "compact" : ""}`}>
      <span>{title}</span>
      <div className="teeth-strip">
        {numbers.map((number) => {
          const tooth = toothByNumber[number];
          const toothTreatments = treatments ? treatments.filter((item) => String(item.tooth) === String(tooth?.id)) : [];
          const treatmentSurfaces = toothTreatments.reduce((acc, item) => {
            if (item.surface) acc[item.surface] = true;
            return acc;
          }, {});
          return (
            <AnatomicalTooth
              key={number}
              toothNumber={number}
              tooth={tooth}
              treatmentSurfaces={treatmentSurfaces}
              selectedToothId={selectedToothId}
              onSelectTooth={onSelectTooth}
              compact={compact}
            />
          );
        })}
      </div>
    </section>
  );
}

function Field({ label, value, onChange, type = "text", wide = false, required = false, disabled = false }) {
  return (
    <label className={`text-field ${wide ? "wide-field" : ""}`}>
      <span>{label}</span>
      <input type={type} value={value || ""} required={required} disabled={disabled} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function PatientSummary({ summary, selectedPatient }) {
  return (
    <div className="panel summary-panel">
      <div className="panel-title">
        <h2>Resumen</h2>
      </div>
      {!selectedPatient && <p className="empty">Selecciona un paciente para ver movimientos y trabajos.</p>}
      {selectedPatient && (
        <div className="summary-body">
          <div className="balance-box">
            <span>Saldo</span>
            <strong>${selectedPatient.balance}</strong>
          </div>
          <MiniList title="Ultimos pagos" items={summary?.payments || []} render={(item) => `${item.date || ""} Pago ${item.payment_amount} Deuda ${item.debt_amount}`} />
          <MiniList title="Trabajos" items={summary?.treatments || []} render={(item) => `${item.date || ""} ${item.treatment || item.note || "Trabajo"}`} />
          <MiniList title="Turnos" items={summary?.appointments || []} render={(item) => `${item.date || ""} ${item.time || ""} ${item.description || "Turno"}`} />
        </div>
      )}
    </div>
  );
}

function MiniList({ title, items, render }) {
  return (
    <section className="mini-list">
      <h3>{title}</h3>
      {items.map((item) => <p key={item.id}>{render(item)}</p>)}
      {!items.length && <small>Sin registros.</small>}
    </section>
  );
}

function BudgetView({ patients, loadPatients }) {
  const [tab, setTab] = useState("new");
  const [savedBudgets, setSavedBudgets] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  // Persona fields
  const [person, setPerson] = useState({ apellido: "", nombre: "", documento: "", telefono: "", direccion: "" });
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [notas, setNotas] = useState("");

  // Items
  const [items, setItems] = useState([]);
  const [itemForm, setItemForm] = useState({ codigo: "", descripcion: "", precio: "", detalle: "" });

  useEffect(() => { loadPatients(); }, []);

  function updatePerson(field, value) {
    setPerson((prev) => ({ ...prev, [field]: value }));
  }

  function selectPatient(e) {
    const id = e.target.value;
    setSelectedPatientId(id);
    if (id) {
      const p = patients.find((x) => String(x.id) === id);
      if (p) {
        setPerson({ apellido: p.last_name || "", nombre: p.first_name || "", documento: p.document_number || "", telefono: p.phone || "", direccion: p.address || "" });
      }
    }
  }

  function updateItemForm(field, value) {
    setItemForm((prev) => ({ ...prev, [field]: value }));
  }

  async function lookupCode() {
    if (!itemForm.codigo.trim()) return;
    try {
      const token = getToken();
      const res = await fetch(`${API_URL}/aranceles/?search=${encodeURIComponent(itemForm.codigo.trim())}&page_size=1`, { headers: { Authorization: `Bearer ${token}` } });
      const data = await res.json();
      if (data.results?.length) {
        const a = data.results[0];
        setItemForm((prev) => ({ ...prev, descripcion: a.descripcion || "", precio: String(a.importe || "") }));
      } else {
        setItemForm((prev) => ({ ...prev, descripcion: itemForm.codigo.trim() }));
      }
    } catch (e) {
      console.error(e);
    }
  }

  function addItem() {
    if (!itemForm.descripcion.trim()) return;
    setItems((prev) => [...prev, { ...itemForm, id: Date.now(), precio: parseFloat(itemForm.precio) || 0 }]);
    setItemForm({ codigo: "", descripcion: "", precio: "", detalle: "" });
  }

  function removeItem(id) {
    setItems((prev) => prev.filter((i) => i.id !== id));
  }

  const total = items.reduce((sum, i) => sum + (parseFloat(i.precio) || 0), 0);

  function formatMoney(n) {
    return "$" + Number(n).toLocaleString("es-AR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  // ── API ──
  function getToken() {
    try { return JSON.parse(sessionStorage.getItem("odonto_user") || "{}").token || ""; } catch { return ""; }
  }

  async function loadBudgets() {
    setLoading(true);
    try {
      const token = getToken();
      const res = await fetch(`${API_URL}/presupuestos/?page_size=50`, { headers: { Authorization: `Bearer ${token}` } });
      const data = await res.json();
      setSavedBudgets(data.results || []);
    } catch (e) { console.error(e); }
    setLoading(false);
  }

  useEffect(() => { if (tab === "history") loadBudgets(); }, [tab]);

  async function saveBudget() {
    if (!items.length) { setMessage("Agregue al menos un item"); return; }
    setLoading(true);
    try {
      const token = getToken();
      const payload = {
        paciente_apellido: person.apellido,
        paciente_nombre: person.nombre,
        paciente_documento: person.documento,
        paciente_telefono: person.telefono,
        paciente_direccion: person.direccion,
        patient_id: selectedPatientId ? parseInt(selectedPatientId) : null,
        notas,
        total,
        items: items.map((i) => ({ codigo: i.codigo || "999999", descripcion: i.descripcion, precio: parseFloat(i.precio) || 0, detalle: i.detalle || "" })),
      };
      const res = await fetch(`${API_URL}/presupuestos/`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify(payload),
      });
      if (!res.ok) { const err = await res.json(); setMessage(err.message || "Error al guardar"); setLoading(false); return; }
      const saved = await res.json();
      setMessage(`Presupuesto N° ${saved.numero} guardado`);
      setItems([]);
      setSelectedPatientId("");
      setPerson({ apellido: "", nombre: "", documento: "", telefono: "", direccion: "" });
      setNotas("");
    } catch (e) { setMessage("Error: " + e.message); }
    setLoading(false);
  }

  async function deleteBudget(id) {
    if (!confirm("Eliminar presupuesto?")) return;
    try {
      const token = getToken();
      await fetch(`${API_URL}/presupuestos/${id}/`, { method: "DELETE", headers: { Authorization: `Bearer ${token}` } });
      loadBudgets();
    } catch (e) { console.error(e); }
  }

  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Presupuesto</h1>
          <p>Armado de presupuestos odontologicos — para pacientes y no pacientes</p>
        </div>
      </header>
      <div className="toolbar">
        <button className={tab === "new" ? "primary-action" : "secondary-action"} onClick={() => setTab("new")} style={{ marginRight: 8 }}>
          <Plus size={16} /> Nuevo
        </button>
        <button className={tab === "history" ? "primary-action" : "secondary-action"} onClick={() => setTab("history")}>
          <FileText size={16} /> Historial
        </button>
      </div>

      {tab === "new" && (
        <>
          {/* Persona */}
          <div className="panel" style={{ marginTop: 12 }}>
            <div className="panel-title"><h2>Datos de la persona</h2></div>
            <div className="form-grid" style={{ gridTemplateColumns: "1fr 1fr 1fr" }}>
              <label className="text-field"><span>Apellido</span>
                <input value={person.apellido} onChange={(e) => updatePerson("apellido", e.target.value)} placeholder="Apellido" />
              </label>
              <label className="text-field"><span>Nombre</span>
                <input value={person.nombre} onChange={(e) => updatePerson("nombre", e.target.value)} placeholder="Nombre" />
              </label>
              <label className="text-field"><span>Documento</span>
                <input value={person.documento} onChange={(e) => updatePerson("documento", e.target.value)} placeholder="Documento" />
              </label>
            </div>
            <div className="form-grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
              <label className="text-field"><span>Telefono</span>
                <input value={person.telefono} onChange={(e) => updatePerson("telefono", e.target.value)} placeholder="Telefono" />
              </label>
              <label className="text-field"><span>Direccion</span>
                <input value={person.direccion} onChange={(e) => updatePerson("direccion", e.target.value)} placeholder="Direccion" />
              </label>
            </div>
            <details style={{ marginTop: 8, fontSize: "0.85rem", color: "#888" }}>
              <summary style={{ cursor: "pointer" }}>Buscar paciente existente para auto-completar</summary>
              <div className="form-grid" style={{ gridTemplateColumns: "1fr", marginTop: 8 }}>
                <label className="text-field"><span>Paciente</span>
                  <select value={selectedPatientId} onChange={selectPatient}>
                    <option value="">Seleccionar paciente</option>
                    {patients.map((p) => (
                      <option key={p.id} value={p.id}>{String(p.legacy_number).padStart(6, "0")} - {p.last_name}, {p.first_name}</option>
                    ))}
                  </select>
                </label>
              </div>
            </details>
          </div>

          {/* Items */}
          <div className="panel">
            <div className="panel-title"><h2>Items</h2></div>
            <div className="form-grid" style={{ gridTemplateColumns: "1fr 2fr 1fr 2fr auto" }}>
              <label className="text-field"><span>Codigo</span>
                <input value={itemForm.codigo} onChange={(e) => updateItemForm("codigo", e.target.value)} placeholder="01.01" />
              </label>
              <label className="text-field"><span>Descripcion</span>
                <input value={itemForm.descripcion} onChange={(e) => updateItemForm("descripcion", e.target.value)} placeholder="Descripcion del trabajo" />
              </label>
              <label className="text-field"><span>Precio $</span>
                <input type="number" value={itemForm.precio} onChange={(e) => updateItemForm("precio", e.target.value)} placeholder="0.00" />
              </label>
              <label className="text-field"><span>Detalle</span>
                <input value={itemForm.detalle} onChange={(e) => updateItemForm("detalle", e.target.value)} placeholder="Observacion" />
              </label>
              <div style={{ display: "flex", flexDirection: "column", gap: 4, alignSelf: "end" }}>
                <button className="secondary-action" onClick={lookupCode} style={{ fontSize: "0.75rem", padding: "2px 8px" }}>Buscar</button>
                <button className="primary-action" onClick={addItem} style={{ fontSize: "0.75rem", padding: "2px 8px" }}><Plus size={14} /> Agregar</button>
              </div>
            </div>

            {items.length > 0 && (
              <div className="tablas-scroll" style={{ marginTop: 12 }}>
                <table className="tablas-table">
                  <thead><tr><th>Cod</th><th>Descripcion</th><th>Precio</th><th>Detalle</th><th></th></tr></thead>
                  <tbody>
                    {items.map((item, idx) => (
                      <tr key={item.id}>
                        <td className="mono">{item.codigo || "999999"}</td>
                        <td>{item.descripcion}</td>
                        <td className="mono">{formatMoney(item.precio)}</td>
                        <td>{item.detalle || "-"}</td>
                        <td><button className="tablas-btn tablas-btn-danger" onClick={() => removeItem(item.id)}><Trash2 size={14} /></button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div style={{ textAlign: "right", fontWeight: 700, color: "var(--brand)", fontSize: 16, marginTop: 8 }}>
              Total: {formatMoney(total)}
            </div>
          </div>

          {/* Notas */}
          <div className="form-grid" style={{ gridTemplateColumns: "1fr" }}>
            <label className="text-field"><span>Notas</span>
              <textarea value={notas} onChange={(e) => setNotas(e.target.value)} placeholder="Notas adicionales..." rows={2} style={{ resize: "vertical" }} />
            </label>
          </div>

          {/* Actions */}
          <div className="toolbar" style={{ marginTop: 12 }}>
            <button className="primary-action" onClick={saveBudget} disabled={loading}>
              {loading ? "Guardando..." : "Guardar Presupuesto"}
            </button>
            <button className="secondary-action" onClick={() => { setItems([]); setPerson({ apellido: "", nombre: "", documento: "", telefono: "", direccion: "" }); setSelectedPatientId(""); setNotas(""); }}>
              Limpiar
            </button>
          </div>

          {message && <p className="form-message" style={{ marginTop: 8 }}>{message}</p>}
        </>
      )}

      {tab === "history" && (
        <div className="panel" style={{ marginTop: 12 }}>
          <div className="panel-title">
            <h2>Presupuestos guardados</h2>
            <button className="secondary-action" onClick={loadBudgets}><RefreshCw size={14} /> Recargar</button>
          </div>
          {loading ? <p className="empty">Cargando...</p> : savedBudgets.length === 0 ? (
            <p className="empty">No hay presupuestos guardados</p>
          ) : (
            <div className="tablas-scroll">
              <table className="tablas-table">
                <thead><tr><th>N°</th><th>Apellido</th><th>Nombre</th><th>Fecha</th><th>Total</th><th></th></tr></thead>
                <tbody>
                  {savedBudgets.map((b) => (
                    <tr key={b.id}>
                      <td className="mono">{b.numero}</td>
                      <td>{b.paciente_apellido || "-"}</td>
                      <td>{b.paciente_nombre || "-"}</td>
                      <td className="mono">{b.fecha_creacion ? new Date(b.fecha_creacion).toLocaleDateString("es-AR") : "-"}</td>
                      <td className="mono">{formatMoney(b.total)}</td>
                      <td>
                        <button className="tablas-btn" onClick={() => window.open(`${API_URL}/presupuestos/${b.id}/pdf/`, "_blank")} title="PDF">
                          <FileText size={14} />
                        </button>
                        <button className="tablas-btn tablas-btn-danger" onClick={() => deleteBudget(b.id)} title="Eliminar">
                          <Trash2 size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

function BackupView({ user, isMobile }) {
  const [loading, setLoading] = useState("");
  const [message, setMessage] = useState({ type: "", text: "" });
  const [restoreLoading, setRestoreLoading] = useState("");
  const [restoreResult, setRestoreResult] = useState(null);

  function showMsg(type, text) {
    setMessage({ type, text });
    setTimeout(() => setMessage({ type: "", text: "" }), 5000);
  }

  async function handleRestoreFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setRestoreLoading(file.name);
    setRestoreResult(null);
    try {
      const token = getToken();
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API_URL}/backup/restore/`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "Error al restaurar");
      setRestoreResult({ type: "ok", results: data.results, text: data.message });
    } catch (err) {
      setRestoreResult({ type: "error", text: err.message });
    } finally {
      setRestoreLoading("");
      event.target.value = "";
    }
  }

  async function downloadFile(url, filename) {
    setLoading(filename);
    try {
      const token = getToken();
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      if (!res.ok) throw new Error("Error al descargar");
      const blob = await res.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(link.href);
      showMsg("ok", `${filename} descargado correctamente`);
    } catch (err) {
      showMsg("error", "Error: " + err.message);
    } finally {
      setLoading("");
    }
  }

  const API_BASE = API_URL.replace(/\/api$/, "");

  if (isMobile) {
    return (
      <section className="workspace workspace-compact">
        <header className="topbar">
          <div>
            <h1>Respaldo</h1>
            <p>Descargue sus datos y archivos multimedia a su maquina local</p>
          </div>
        </header>
        <div className="panel" style={{ padding: "var(--space-4)", textAlign: "center" }}>
          <p style={{ color: "var(--fg-tertiary)", fontSize: "0.9rem" }}>
            La opcion de respaldo solo esta disponible en computadoras de escritorio. Conectese desde una PC para acceder a esta funcion.
          </p>
        </div>
      </section>
    );
  }

  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Respaldo</h1>
          <p>Descargue sus datos y archivos multimedia a su maquina local</p>
        </div>
      </header>

      <section className="metrics-compact">
        <article><span>Consultorio</span><strong>{user.consultorio_nombre || "-"}</strong></article>
        <article><span>Odontologo</span><strong>{user.nombre || "-"}</strong></article>
        <article><span>Referencia</span><strong>{user.odontologo_referencia || "-"}</strong></article>
      </section>

      <div className="backup-grid">
        <div className="panel backup-card">
          <Download size={32} strokeWidth={1.2} style={{ color: "var(--brand)", marginBottom: "var(--space-3)" }} />
          <h2>Datos (JSON)</h2>
          <p>Respaldar pacientes, turnos, pagos, trabajos, configuracion y mas.</p>
          <button
            className="primary-action backup-btn"
            onClick={() => downloadFile(`${API_URL}/backup/data/`, "backup_odonto_datos.json")}
            disabled={loading === "backup_odonto_datos.json"}
          >
            {loading === "backup_odonto_datos.json" ? "Descargando..." : "Descargar Datos"}
          </button>
        </div>

        <div className="panel backup-card">
          <Download size={32} strokeWidth={1.2} style={{ color: "var(--brand)", marginBottom: "var(--space-3)" }} />
          <h2>Multimedia (ZIP)</h2>
          <p>Respaldar todas las fotos y videos de sus pacientes.</p>
          <button
            className="primary-action backup-btn"
            onClick={() => downloadFile(`${API_URL}/backup/media/`, "backup_odonto_multimedia.zip")}
            disabled={loading === "backup_odonto_multimedia.zip"}
          >
            {loading === "backup_odonto_multimedia.zip" ? "Descargando..." : "Descargar Multimedia"}
          </button>
        </div>

        <div className="panel backup-card backup-card-full">
          <Download size={32} strokeWidth={1.2} style={{ color: "var(--brand)", marginBottom: "var(--space-3)" }} />
          <h2>Respaldo Completo (ZIP)</h2>
          <p>Todo en un solo archivo: datos JSON + archivos multimedia.</p>
          <button
            className="primary-action backup-btn"
            onClick={() => downloadFile(`${API_URL}/backup/full/`, "backup_odonto_completo.zip")}
            disabled={loading === "backup_odonto_completo.zip"}
          >
            {loading === "backup_odonto_completo.zip" ? "Descargando..." : "Descargar Completo"}
          </button>
        </div>
      </div>

      {message.text && (
        <p className={`form-message ${message.type === "ok" ? "login-success" : "login-error"}`}>
          {message.text}
        </p>
      )}

      <div className="panel backup-info">
        <h2>Informacion</h2>
        <ul>
          <li>Los archivos se descargan directamente a su computadora via el navegador.</li>
          <li>El respaldo de datos incluye: pacientes, turnos, pagos, trabajos, configuracion y odontologos.</li>
          <li>El respaldo multimedia incluye todas las fotos y videos subidos.</li>
          <li>Se respeta el ambito multi-tenant: solo sus datos (no los de otros odontologos del consultorio a menos que sea nivel 2).</li>
          <li>Recomendacion: realice respaldos periodicamente y guardelos en un lugar seguro.</li>
        </ul>
      </div>

      <div className="restore-section">
        <h2>Restaurar desde backup</h2>
        <p className="restore-desc">Seleccione un archivo de respaldo (.json o .zip) para restaurar sus datos y/o archivos multimedia.</p>

        <div className="panel restore-card">
          <Upload size={28} strokeWidth={1.2} style={{ color: "var(--brand)" }} />
          <div className="restore-info">
            <strong>Seleccione archivo de respaldo</strong>
            <span>Acepta archivos .json (datos) o .zip (completo) generados por el sistema de respaldo.</span>
          </div>
          <label className={`restore-file-label ${restoreLoading ? "disabled" : ""}`}>
            <input
              type="file"
              accept=".json,.zip"
              onChange={handleRestoreFile}
              disabled={!!restoreLoading}
              style={{ display: "none" }}
            />
            <span className="primary-action">
              {restoreLoading ? "Restaurando..." : "Seleccionar archivo"}
            </span>
          </label>
        </div>

        {restoreResult && (
          <div className={`panel restore-result ${restoreResult.type}`}>
            <h3>{restoreResult.type === "ok" ? "Restauracion exitosa" : "Error"}</h3>
            {restoreResult.type === "ok" && restoreResult.results ? (
              <div className="restore-stats">
                <div className="restore-stat">
                  <span>Pacientes creados</span>
                  <strong>{restoreResult.results.patients_created}</strong>
                </div>
                <div className="restore-stat">
                  <span>Pacientes omitidos</span>
                  <strong>{restoreResult.results.patients_skipped}</strong>
                </div>
                <div className="restore-stat">
                  <span>Turnos</span>
                  <strong>{restoreResult.results.appointments_created}</strong>
                </div>
                <div className="restore-stat">
                  <span>Pagos</span>
                  <strong>{restoreResult.results.payments_created}</strong>
                </div>
                <div className="restore-stat">
                  <span>Trabajos</span>
                  <strong>{restoreResult.results.treatments_created}</strong>
                </div>
                <div className="restore-stat">
                  <span>Multimedia</span>
                  <strong>{restoreResult.results.multimedia_created}</strong>
                </div>
                <div className="restore-stat">
                  <span>Configuracion</span>
                  <strong>{restoreResult.results.configuracion_created}</strong>
                </div>
              </div>
            ) : (
              <p>{restoreResult.text}</p>
            )}
            <button className="restore-close-btn" onClick={() => setRestoreResult(null)}>
              Cerrar
            </button>
          </div>
        )}
      </div>
    </section>
  );
}

function MultimediaView({ patients, loadPatients }) {
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [media, setMedia] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [type, setType] = useState("photo");
  const [note, setNote] = useState("");
  const fileRef = React.useRef();

  const [cameraActive, setCameraActive] = useState(false);
  const [recording, setRecording] = useState(false);
  const videoRef = React.useRef();
  const streamRef = React.useRef();
  const mediaRecorderRef = React.useRef();
  const chunksRef = React.useRef([]);

  useEffect(() => { loadPatients(); }, []);

  useEffect(() => {
    return () => stopCamera();
  }, []);

  function selectPatient(value) {
    setSelectedPatientId(value);
    setMedia([]);
    setMessage("");
    stopCamera();
  }

  function stopCamera() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
    setRecording(false);
  }

  async function startCamera() {
    if (!selectedPatientId) { setMessage("Seleccione un paciente primero"); return; }
    try {
      const constraints = type === "video"
        ? { video: { facingMode: "environment" }, audio: true }
        : { video: { facingMode: "environment" } };
      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;
      videoRef.current.srcObject = stream;
      setCameraActive(true);
      setMessage("");
    } catch (err) {
      setMessage("No se pudo acceder a la camara: " + err.message);
    }
  }

  function capturePhoto() {
    if (!videoRef.current) return;
    const canvas = document.createElement("canvas");
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    canvas.getContext("2d").drawImage(videoRef.current, 0, 0);
    canvas.toBlob((blob) => {
      const file = new File([blob], `photo_${Date.now()}.jpg`, { type: "image/jpeg" });
      uploadFile(file, "photo");
    }, "image/jpeg", 0.85);
  }

  function startRecording() {
    if (!streamRef.current) return;
    chunksRef.current = [];
    const recorder = new MediaRecorder(streamRef.current, { mimeType: "video/webm" });
    recorder.ondataavailable = (e) => { if (e.data.size > 0) chunksRef.current.push(e.data); };
    recorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: "video/webm" });
      const file = new File([blob], `video_${Date.now()}.webm`, { type: "video/webm" });
      uploadFile(file, "video");
    };
    recorder.start();
    mediaRecorderRef.current = recorder;
    setRecording(true);
  }

  function stopRecording() {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
      setRecording(false);
    }
  }

  function uploadFile(file, mediaType) {
    setLoading(true);
    setMessage("");
    const formData = new FormData();
    formData.append("file", file);
    formData.append("patient_id", selectedPatientId);
    formData.append("type", mediaType);
    formData.append("note", note);
    apiFetch(`${API_URL}/multimedia/`, { method: "POST", body: formData, headers: {} })
      .then(() => {
        setMessage("Archivo guardado");
        setNote("");
        loadMedia();
      })
      .catch((err) => setMessage("Error: " + err.message))
      .finally(() => setLoading(false));
  }

  function handleFileSelect(event) {
    const file = event.target.files[0];
    if (!file || !selectedPatientId) return;
    uploadFile(file, type);
  }

  function loadMedia() {
    if (!selectedPatientId) return;
    setLoading(true);
    apiFetch(`${API_URL}/multimedia/?patient=${selectedPatientId}&page_size=100`)
      .then((data) => setMedia(data.results || []))
      .catch(() => setMedia([]))
      .finally(() => setLoading(false));
  }

  function deleteMedia(id) {
    apiFetch(`${API_URL}/multimedia/${id}/`, { method: "DELETE" })
      .then(() => { setMessage("Eliminado"); loadMedia(); })
      .catch(() => setMessage("Error al eliminar"));
  }

  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Multimedia</h1>
          <p>Fotos y videos del paciente</p>
        </div>
      </header>
      <div className="toolbar">
        <label className="text-field patient-select">
          <span>Paciente</span>
          <select value={selectedPatientId} onChange={(e) => selectPatient(e.target.value)}>
            <option value="">Seleccionar paciente</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>{String(p.legacy_number).padStart(6, "0")} - {p.last_name}, {p.first_name}</option>
            ))}
          </select>
        </label>
      </div>
      {selectedPatientId && (
        <>
          <div className="panel" style={{ padding: "var(--space-3)" }}>
            <div style={{ display: "flex", gap: "var(--space-2)", alignItems: "end", flexWrap: "wrap" }}>
              <label className="text-field" style={{ minWidth: "100px" }}>
                <span>Tipo</span>
                <select value={type} onChange={(e) => { setType(e.target.value); stopCamera(); }}>
                  <option value="photo">Foto</option>
                  <option value="video">Video</option>
                </select>
              </label>
              <label className="text-field" style={{ flex: 1, minWidth: "150px" }}>
                <span>Nota</span>
                <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Descripcion" />
              </label>
              <button className="primary-action" onClick={() => fileRef.current?.click()} disabled={loading || cameraActive}>
                <Plus size={14} /> Archivo
              </button>
              <button className="primary-action" onClick={cameraActive ? stopCamera : startCamera} disabled={loading}>
                <Camera size={14} /> {cameraActive ? "Cerrar camara" : "Camara"}
              </button>
              <input ref={fileRef} type="file" accept={type === "photo" ? "image/*" : "video/*"} onChange={handleFileSelect} style={{ display: "none" }} />
            </div>
          </div>

          {cameraActive && (
            <div className="panel" style={{ padding: "var(--space-3)", textAlign: "center" }}>
              <video ref={videoRef} autoPlay playsInline muted style={{ width: "100%", maxWidth: "480px", borderRadius: "var(--radius-md)", background: "#000" }} />
              <div style={{ display: "flex", gap: "var(--space-2)", justifyContent: "center", marginTop: "var(--space-3)" }}>
                {type === "photo" ? (
                  <button className="primary-action" onClick={capturePhoto} disabled={loading}>
                    <Camera size={16} /> Capturar Foto
                  </button>
                ) : (
                  <button className={recording ? "danger-button" : "primary-action"} onClick={recording ? stopRecording : startRecording} disabled={loading} style={recording ? { width: "auto", padding: "0 16px" } : {}}>
                    {recording ? "Detener" : "Grabar Video"}
                  </button>
                )}
              </div>
            </div>
          )}

          <div className="panel">
            <div className="panel-title"><h2>Galeria ({media.length})</h2></div>
            <div style={{ padding: "var(--space-3)", display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(120px, 1fr))", gap: "var(--space-2)" }}>
              {media.map((m) => (
                <div key={m.id} style={{ position: "relative", borderRadius: "var(--radius-sm)", overflow: "hidden", border: "1px solid var(--border-default)" }}>
                  {m.type === "photo" ? (
                    <img src={`${API_URL.replace(/\/api$/, "")}${m.url}`} alt={m.note || ""} style={{ width: "100%", height: "90px", objectFit: "cover", display: "block" }} />
                  ) : (
                    <video src={`${API_URL.replace(/\/api$/, "")}${m.url}`} style={{ width: "100%", height: "90px", objectFit: "cover", display: "block" }} controls preload="metadata" />
                  )}
                  <div style={{ padding: "3px 5px", fontSize: "10.5px", color: "var(--fg-tertiary)", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{m.note || m.date || ""}</span>
                    <button className="tablas-btn tablas-btn-danger" style={{ minWidth: "auto", padding: "1px 3px", minHeight: "20px" }} onClick={() => deleteMedia(m.id)}><Trash2 size={11} /></button>
                  </div>
                </div>
              ))}
              {!media.length && <p className="empty" style={{ gridColumn: "1/-1" }}>{loading ? "Cargando..." : "Sin archivos"}</p>}
            </div>
          </div>
        </>
      )}
      {message && <p className="form-message">{message}</p>}
    </section>
  );
}

function StatsView() {
  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Estadistica</h1>
          <p>Dashboard de indicadores del consultorio</p>
        </div>
      </header>
      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Pacientes activos</span>
          <span className="stat-value">-</span>
          <span className="stat-sub">Total de pacientes en ficha</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Trabajos del mes</span>
          <span className="stat-value">-</span>
          <span className="stat-sub">Procedimientos realizados</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Cobros del mes</span>
          <span className="stat-value">$-</span>
          <span className="stat-sub">Total recaudado</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Deuda pendiente</span>
          <span className="stat-value">$-</span>
          <span className="stat-sub">Saldo total de pacientes</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Turnos hoy</span>
          <span className="stat-value">-</span>
          <span className="stat-sub">Agenda del dia</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Piezas con trabajo</span>
          <span className="stat-value">-</span>
          <span className="stat-sub">Dientes con procedimientos</span>
        </div>
      </div>
    </section>
  );
}

function ReportsView() {
  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Reportes</h1>
          <p>Impresion de informes y reportes del sistema</p>
        </div>
      </header>
      <div className="panel" style={{ padding: "var(--space-8)", textAlign: "center" }}>
        <FileText size={48} strokeWidth={1.2} style={{ color: "var(--fg-muted)", marginBottom: "var(--space-4)" }} />
        <h2 style={{ color: "var(--fg-secondary)", fontWeight: 500, marginBottom: "var(--space-2)" }}>Zona de reportes</h2>
        <p style={{ color: "var(--fg-tertiary)", fontSize: "13px" }}>Aqui se agregaran los informes imprimibles del sistema.</p>
      </div>
    </section>
  );
}

function TablesView() {
  const [table, setTable] = useState("patients");
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState({});
  const [message, setMessage] = useState("");
  const [isEditing, setIsEditing] = useState(false);
  const [crudUnlocked, setCrudUnlocked] = useState(false);
  const [crudPassword, setCrudPassword] = useState("");
  const [crudError, setCrudError] = useState("");
  const [userNivel, setUserNivel] = useState(1);

  useEffect(() => {
    apiFetch(`${API_URL}/auth/me/`)
      .then((data) => setUserNivel(data.user.nivel || 1))
      .catch(() => {});
  }, []);

  const tables = [
    { key: "patients", label: "Pacientes", endpoint: "patients", minLevel: 1 },
    { key: "appointments", label: "Turnos", endpoint: "appointments", minLevel: 1 },
    { key: "payments", label: "Pagos", endpoint: "payments", minLevel: 1 },
    { key: "treatments", label: "Trabajos", endpoint: "treatments", minLevel: 1 },
    { key: "contacts", label: "Contactos", endpoint: "contacts", minLevel: 1 },
    { key: "teeth", label: "Piezas", endpoint: "teeth", minLevel: 2 },
    { key: "catalog", label: "Catalogo", endpoint: "treatment-catalog", minLevel: 2 },
    { key: "symbols", label: "Simbolos", endpoint: "clinical-symbols", minLevel: 2 },
    { key: "aranceles", label: "Aranceles", endpoint: "aranceles", minLevel: 2 },
    { key: "mutuales", label: "Mutuales", endpoint: "mutuales", minLevel: 1 },
    { key: "configuracion", label: "Configuracion", endpoint: "configuracion", minLevel: 1 },
    { key: "consultorios", label: "Consultorios", endpoint: "consultorios", minLevel: 2 },
    { key: "odontologos", label: "Odontologos", endpoint: "odontologos", minLevel: 2 },
  ];

  useEffect(() => {
    if (crudUnlocked) loadTable(table);
  }, [table, crudUnlocked]);

  function handleCrudUnlock(e) {
    e.preventDefault();
    setCrudError("");
    apiFetch(`${API_URL}/auth/me/`)
      .then((data) => {
        if (data.user.nivel >= 2) {
          setCrudUnlocked(true);
          setUserNivel(2);
        } else {
          apiFetch(`${API_URL}/auth/login/`, {
            method: "POST",
            body: JSON.stringify({
              nombre_usuario: data.user.nombre_usuario,
              password: crudPassword,
              consultorio_referencia: data.user.consultorio_referencia,
            }),
          })
            .then((loginData) => {
              if (loginData.user.nivel >= 2) {
                setCrudUnlocked(true);
                setUserNivel(2);
                setCrudPassword("");
              } else {
                setCrudError("Nivel insuficiente");
              }
            })
            .catch(() => setCrudError("Clave incorrecta"));
        }
      })
      .catch(() => {});
  }

  function loadTable(key) {
    setLoading(true);
    setSelected(null);
    setForm({});
    setIsEditing(false);
    setMessage("");
    const t = tables.find((t) => t.key === key);
    if (!t) return;
    apiFetch(`${API_URL}/${t.endpoint}/?page_size=200`)
      .then((data) => setItems(data.results || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }

  function selectItem(item) {
    setSelected(item);
    setForm({ ...item });
    setIsEditing(false);
    setMessage("");
  }

  function newItem() {
    setSelected(null);
    setForm({});
    setIsEditing(true);
    setMessage("");
  }

  function startEdit() {
    setIsEditing(true);
    setMessage("");
  }

  function cancelEdit() {
    if (selected) {
      setForm({ ...selected });
    } else {
      setForm({});
    }
    setIsEditing(false);
    setMessage("");
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function saveItem() {
    setLoading(true);
    setMessage("");
    const t = tables.find((t) => t.key === table);
    if (!t) return;
    const url = selected ? `${API_URL}/${t.endpoint}/${selected.id}/` : `${API_URL}/${t.endpoint}/`;
    const method = selected ? "PUT" : "POST";
    const payload = { ...form };
    if (table === "aranceles") {
      if (payload.importe) payload.importe = parseFloat(payload.importe);
      if (payload.codigo) payload.codigo = String(payload.codigo).trim();
    }
    if (table === "teeth") {
      if (payload.number) payload.number = parseInt(payload.number);
      if (payload.column) payload.column = parseInt(payload.column);
      if (payload.row) payload.row = parseInt(payload.row);
    }
    apiFetch(url, { method, body: JSON.stringify(payload) })
      .then(() => {
        setMessage(selected ? "Registro actualizado" : "Registro creado");
        setIsEditing(false);
        loadTable(table);
      })
      .catch((err) => setMessage("Error: " + err.message))
      .finally(() => setLoading(false));
  }

  function deleteItem() {
    if (!selected) return;
    setLoading(true);
    const t = tables.find((t) => t.key === table);
    if (!t) return;
    apiFetch(`${API_URL}/${t.endpoint}/${selected.id}/`, { method: "DELETE" })
      .then(() => {
        setMessage("Registro eliminado");
        setSelected(null);
        setForm({});
        setIsEditing(false);
        loadTable(table);
      })
      .catch((err) => setMessage("Error: " + err.message))
      .finally(() => setLoading(false));
  }

  function getColumns() {
    if (!items.length) return [];
    const skip = ["id"];
    return Object.keys(items[0]).filter((k) => !skip.includes(k) && typeof items[0][k] !== "object");
  }

  function formatDate(val) {
    if (!val) return "-";
    if (typeof val === "string" && val.includes("T")) return val.split("T")[0];
    return val;
  }

  function getLabelForField(field) {
    const labels = {
      titulo_pantalla: "Titulo pantalla",
      subtitulo_pantalla: "Subtitulo pantalla",
      pie_reporte: "Pie reporte",
      telefono_reporte: "Telefono reporte",
      email_reporte: "Email reporte",
      web_reporte: "Web reporte",
      datos_impositivos: "Datos impositivos",
      nota_adicional: "Nota adicional",
      consultorio_id: "Consultorio",
      odontologo_id: "Odontologo",
      nombre_usuario: "Usuario",
      nombre: "Nombre",
      nivel: "Nivel",
      activo: "Activo",
      legacy_number: "Numero",
      last_name: "Apellido",
      first_name: "Nombre",
      health_insurance: "Obra social",
      payment_amount: "Pago",
      debt_amount: "Deuda",
      payment_type: "Tipo pago",
      tooth: "Diente",
      surface: "Cara",
      code: "Codigo",
      treatment: "Trabajo",
      previous: "Anterior",
      note: "Observacion",
      fecha: "Fecha",
      importe: "Importe",
      descripcion: "Descripcion",
      area: "Area",
      color: "Color",
      symbol: "Simbolo",
      situation: "Situacion",
      number: "Numero",
      column: "Columna",
      row: "Fila",
      password_hash: "Clave",
      password: "Clave",
      logo: "Logo",
      referencia: "Referencia",
      direccion: "Direccion",
      localidad: "Localidad",
      codigo_postal: "Cod. Postal",
      provincia: "Provincia",
      telefono: "Telefono",
      email: "Email",
      cuil_cuit: "Cuil/Cuit",
      instagram: "Instagram",
      x_twitter: "X (Twitter)",
      facebook: "Facebook",
      tiktok: "TikTok",
      date: "Fecha",
      time: "Hora",
      description: "Descripcion",
      legacy_key: "Clave",
      address: "Domicilio",
      city: "Localidad",
      postal_code: "Cod. Postal",
      phone: "Telefono",
      document_number: "Documento",
      document_type: "Tipo Doc.",
      sex: "Sexo",
      birth_date: "Fecha Nac.",
      insurance_number: "Nro. O.S.",
      holder: "Titular",
      family_group: "Grupo Fam.",
      is_historical: "Historico",
      mailing_list: "Lista",
      admission_date: "Ingreso",
      notes: "Observaciones",
      balance: "Saldo",
      patient: "Paciente",
      patient_name: "Paciente",
      tooth_number: "Diente",
      legacy_receipt_number: "Recibo",
      numero_id: "Nro. ID",
      numero_mutual: "Nro. Mutual",
      tipo: "Tipo",
      correo: "Correo",
      mutual_id: "Mutual",
      mutual_name: "Mutual",
      fecha_modificacion: "Fecha Mod.",
      modificado: "Modificado",
      borrado: "Borrado",
    };
    return labels[field] || field;
  }

  if (!crudUnlocked) {
    return (
      <section className="workspace workspace-compact">
        <header className="topbar">
          <div>
            <h1>Tablas</h1>
            <p>Administracion de tablas del sistema</p>
          </div>
        </header>
        <div className="crud-lock-overlay">
          <div className="crud-lock-card">
            <TableIcon size={48} strokeWidth={1.2} style={{ color: "var(--fg-muted)", marginBottom: "var(--space-4)" }} />
            <h2 style={{ color: "var(--fg-secondary)", fontWeight: 500, marginBottom: "var(--space-2)" }}>Acceso protegido</h2>
            <p style={{ color: "var(--fg-tertiary)", fontSize: "13px", marginBottom: "var(--space-4)" }}>
              {userNivel >= 2
                ? "Ingrese su clave para acceder a la administracion de tablas"
                : "Se requiere clave de administrador (nivel 2)"}
            </p>
            <form onSubmit={handleCrudUnlock} className="crud-lock-form">
              <label className="text-field">
                <span>Clave de acceso</span>
                <input
                  type="password"
                  value={crudPassword}
                  onChange={(e) => setCrudPassword(e.target.value)}
                  placeholder="Ingrese la clave"
                  autoFocus
                  required
                />
              </label>
              {crudError && <p className="login-error">{crudError}</p>}
              <button className="tablas-btn tablas-btn-primary" type="submit">
                <LogIn size={14} /> Desbloquear
              </button>
            </form>
          </div>
        </div>
      </section>
    );
  }

  const columns = getColumns();
  const editableFields = columns.filter((c) => c !== "balance" && c !== "password_hash");
  const currentTable = tables.find((t) => t.key === table);

  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Tablas</h1>
          <p>Administracion de tablas del sistema</p>
        </div>
        <button className="tablas-btn tablas-btn-secondary" onClick={() => { setCrudUnlocked(false); setSelected(null); setForm({}); }}>
          <LogOut size={14} /> Bloquear
        </button>
      </header>

      <div className="tablas-layout">
        <nav className="tablas-nav">
          {tables.map((t) => (
            <button
              key={t.key}
              className={table === t.key ? "active" : ""}
              onClick={() => setTable(t.key)}
              title={t.minLevel > userNivel ? "Requiere nivel " + t.minLevel : ""}
            >
              {t.label}
              {t.minLevel > userNivel && <span className="lock-badge">🔒</span>}
            </button>
          ))}
        </nav>

        <div className="tablas-panel">
          <div className="panel-title">
            <h2>{currentTable?.label || ""}</h2>
            <div className="title-actions">
              <button className="tablas-btn tablas-btn-primary" onClick={newItem}>
                <Plus size={14} /> Nuevo
              </button>
            </div>
          </div>

          <div className="tablas-scroll">
            {items.length ? (
              <table className="tablas-table">
                <thead>
                  <tr>
                    <th>#</th>
                    {columns.slice(0, 7).map((c) => (
                      <th key={c}>{getLabelForField(c)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr
                      key={item.id}
                      className={selected && selected.id === item.id ? "active" : ""}
                      onClick={() => selectItem(item)}
                      style={{ cursor: "pointer" }}
                    >
                      <td className="mono">{item.id}</td>
                      {columns.slice(0, 7).map((c) => (
                        <td key={c} className={typeof item[c] === "number" && c !== "id" ? "mono" : ""}>
                          {c === "activo" ? (item[c] ? "Si" : "No") : formatDate(item[c])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="empty">{loading ? "Cargando..." : "Sin registros"}</p>
            )}
          </div>

          {selected && (
            <>
              <div className="tablas-actions">
                {!isEditing && (
                  <>
                    <button className="tablas-btn tablas-btn-secondary" onClick={startEdit}>
                      Editar
                    </button>
                    <button className="tablas-btn tablas-btn-danger" onClick={deleteItem} disabled={loading}>
                      <Trash2 size={14} /> Eliminar
                    </button>
                  </>
                )}
                {isEditing && (
                  <>
                    <button className="tablas-btn tablas-btn-primary" onClick={saveItem} disabled={loading}>
                      <Save size={14} /> Guardar
                    </button>
                    <button className="tablas-btn tablas-btn-secondary" onClick={cancelEdit}>
                      Cancelar
                    </button>
                  </>
                )}
              </div>
              <div className="tablas-form">
                {editableFields.slice(0, 10).map((field) => {
                  const isBool = typeof form[field] === "boolean" || field === "activo" || field === "previous" || field === "is_historical" || field === "mailing_list";
                  const isDate = field.includes("date") || field === "fecha";
                  const isNumber = typeof form[field] === "number" || field === "importe" || field === "number" || field === "column" || field === "row" || field === "nivel" || field === "legacy_number" || field === "payment_amount" || field === "debt_amount" || field === "legacy_receipt_number";
                  const isTextarea = field === "datos_impositivos" || field === "nota_adicional" || field === "notes" || field === "description" || field === "treatment";
                  return (
                    <label key={field} className={isBool ? "check-field" : "text-field"}>
                      <span>{getLabelForField(field)}</span>
                      {isBool ? (
                        <input
                          type="checkbox"
                          checked={!!form[field]}
                          onChange={(e) => updateField(field, e.target.checked)}
                          disabled={!isEditing}
                        />
                      ) : isTextarea ? (
                        <textarea
                          value={form[field] ?? ""}
                          onChange={(e) => updateField(field, e.target.value)}
                          disabled={!isEditing}
                          rows={3}
                        />
                      ) : (
                        <input
                          type={isDate ? "date" : isNumber ? "number" : "text"}
                          value={form[field] ?? ""}
                          onChange={(e) => updateField(field, e.target.value)}
                          disabled={!isEditing}
                        />
                      )}
                    </label>
                  );
                })}
              </div>
            </>
          )}

          {message && <p className="form-message">{message}</p>}
        </div>
      </div>
    </section>
  );
}

function useVoiceCommands({ onNavigate, onSearch }) {
  const [listening, setListening] = useState(false);
  const [lastCommand, setLastCommand] = useState("");
  const recognitionRef = React.useRef(null);

  const viewMap = {
    pacientes: "patients",
    turnos: "appointments",
    pagos: "payments",
    trabajos: "treatments",
    tablas: "tables",
    reportes: "reports",
    estadistica: "stats",
    multimedia: "multimedia",
    presupuesto: "budget",
    respaldo: "backup",
    setup: "setup",
  };

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.lang = "es-ES";
    recognition.continuous = true;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const result = event.results[event.results.length - 1];
      if (result.isFinal) {
        const text = result[0].transcript.trim().toLowerCase();
        setLastCommand(text);

        for (const [keyword, viewKey] of Object.entries(viewMap)) {
          if (text.includes(keyword)) {
            onNavigate(viewKey);
            return;
          }
        }

        if (text.startsWith("buscar") || text.startsWith("buscar ")) {
          const query = text.replace(/^buscar\s*/, "").trim();
          if (query && onSearch) {
            onNavigate("patients");
            setTimeout(() => onSearch(query), 300);
          }
        }

        if (text.includes("nuevo paciente") || text.includes("crear paciente")) {
          onNavigate("patients");
        }

        if (text.includes("nuevo turno") || text.includes("crear turno")) {
          onNavigate("appointments");
        }
      }
    };

    recognition.onerror = () => {
      setListening(false);
    };

    recognition.onend = () => {
      setListening(false);
    };

    recognitionRef.current = recognition;

    return () => {
      recognition.abort();
    };
  }, [onNavigate, onSearch]);

  function startListening() {
    const r = recognitionRef.current;
    if (!r) return;
    try {
      r.start();
      setListening(true);
    } catch {}
  }

  function stopListening() {
    const r = recognitionRef.current;
    if (!r) return;
    try {
      r.stop();
      setListening(false);
    } catch {}
  }

  return { listening, lastCommand, startListening, stopListening };
}

function SetupView({ voiceEnabled, onToggleVoice, user }) {
  const [voiceSupported, setVoiceSupported] = useState(true);
  const voice = useVoiceCommands({
    onNavigate: (view) => {
      window.dispatchEvent(new CustomEvent("odonto-navigate", { detail: { view } }));
    },
    onSearch: (query) => {
      window.dispatchEvent(new CustomEvent("odonto-search", { detail: { query } }));
    },
  });

  const [reminderCfg, setReminderCfg] = useState(null);
  const [reminderSaving, setReminderSaving] = useState(false);
  const [reminderMsg, setReminderMsg] = useState("");
  const [testWebhookStatus, setTestWebhookStatus] = useState(null);
  const [reminderLogs, setReminderLogs] = useState([]);

  function showReminderMsg(text) {
    setReminderMsg(text);
    setTimeout(() => setReminderMsg(""), 4000);
  }

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    setVoiceSupported(!!SpeechRecognition);
  }, []);

  useEffect(() => {
    if (voiceEnabled && !voice.listening) {
      voice.startListening();
    }
    if (!voiceEnabled && voice.listening) {
      voice.stopListening();
    }
  }, [voiceEnabled]);

  async function loadReminderConfig() {
    try {
      const token = getToken();
      const res = await fetch(`${API_URL}/configuracion/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Error al cargar configuracion");
      if (data.results && data.results.length > 0) {
        setReminderCfg(data.results[0]);
      }
    } catch (err) {
      console.error("Error loading config:", err);
    }
  }

  useEffect(() => {
    loadReminderConfig();
  }, []);

  async function saveReminderConfig() {
    if (!reminderCfg) return;
    setReminderSaving(true);
    try {
      const token = getToken();
      const res = await fetch(`${API_URL}/configuracion/${reminderCfg.id}/`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          recordatorio_activo: reminderCfg.recordatorio_activo,
          recordatorio_canal: reminderCfg.recordatorio_canal,
          recordatorio_webhook_url: reminderCfg.recordatorio_webhook_url,
          recordatorio_webhook_secret: reminderCfg.recordatorio_webhook_secret,
          recordatorio_anticipacion_hs: reminderCfg.recordatorio_anticipacion_hs,
          recordatorio_permitir_domingos: reminderCfg.recordatorio_permitir_domingos,
          recordatorio_mensaje_sms: reminderCfg.recordatorio_mensaje_sms,
          recordatorio_mensaje_email: reminderCfg.recordatorio_mensaje_email,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "Error al guardar");
      setReminderCfg(data);
      showReminderMsg("Configuracion guardada");
    } catch (err) {
      showReminderMsg("Error: " + err.message);
    } finally {
      setReminderSaving(false);
    }
  }

  async function testWebhook() {
    setTestWebhookStatus(null);
    try {
      const token = getToken();
      const res = await fetch(`${API_URL}/webhook/reminder/test/`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "Error al probar");
      setTestWebhookStatus({ ok: true, response: data.response || "OK" });
    } catch (err) {
      setTestWebhookStatus({ ok: false, error: err.message });
    }
  }

  async function loadReminderLogs() {
    try {
      const token = getToken();
      const res = await fetch(`${API_URL}/webhook/reminder/log/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (res.ok) setReminderLogs(data.results || []);
    } catch {}
  }

  useEffect(() => {
    if (reminderCfg?.recordatorio_activo) loadReminderLogs();
  }, [reminderCfg?.recordatorio_activo]);

  function updReminder(field, value) {
    setReminderCfg((prev) => (prev ? { ...prev, [field]: value } : prev));
  }

  return (
    <section className="workspace workspace-compact">
      <header className="topbar">
        <div>
          <h1>Setup</h1>
          <p>Configuracion de opciones de la aplicacion</p>
        </div>
      </header>

      <div className="setup-grid">
        <div className="panel setup-card">
          <div className="panel-title">
            <div>
              <h2>Comandos de voz</h2>
              <span className="panel-subtitle">Controla la aplicacion con tu voz</span>
            </div>
          </div>
          {!voiceSupported && (
            <p className="empty" style={{ padding: "var(--space-3)" }}>
              Tu navegador no soporta reconocimiento de voz. Usa Chrome o Edge.
            </p>
          )}
          {voiceSupported && (
            <div className="setup-voice-body">
              <div className="setup-toggle">
                <span>Activar comandos de voz</span>
                <button
                  className={`toggle-switch ${voiceEnabled ? "on" : "off"}`}
                  onClick={onToggleVoice}
                >
                  <span className="toggle-knob" />
                </button>
              </div>

              {voiceEnabled && (
                <div className="setup-voice-status">
                  <div className={`voice-status-dot ${voice.listening ? "active" : ""}`} />
                  <span>{voice.listening ? "Escuchando..." : "Inactivo"}</span>
                </div>
              )}

              <div className="setup-voice-commands">
                <h3>Comandos disponibles</h3>
                <table className="setup-commands-table">
                  <thead>
                    <tr>
                      <th>Comando</th>
                      <th>Accion</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr><td>"Ir a pacientes"</td><td>Navega a Pacientes</td></tr>
                    <tr><td>"Ir a turnos"</td><td>Navega a Turnos</td></tr>
                    <tr><td>"Ir a pagos"</td><td>Navega a Pagos</td></tr>
                    <tr><td>"Ir a trabajos"</td><td>Navega a Trabajos</td></tr>
                    <tr><td>"Ir a tablas"</td><td>Navega a Tablas</td></tr>
                    <tr><td>"Ir a reportes"</td><td>Navega a Reportes</td></tr>
                    <tr><td>"Ir a estadistica"</td><td>Navega a Estadistica</td></tr>
                    <tr><td>"Ir a multimedia"</td><td>Navega a Multimedia</td></tr>
                    <tr><td>"Ir a presupuesto"</td><td>Navega a Presupuesto</td></tr>
                    <tr><td>"Ir a respaldo"</td><td>Navega a Respaldo</td></tr>
                    <tr><td>"Ir a setup"</td><td>Navega a Setup</td></tr>
                    <tr><td>"Buscar Juan Perez"</td><td>Busca paciente por nombre</td></tr>
                    <tr><td>"Nuevo paciente"</td><td>Ir a Pacientes</td></tr>
                  </tbody>
                </table>
              </div>

              {voice.lastCommand && (
                <p className="setup-last-command">
                  Ultimo comando: <strong>{voice.lastCommand}</strong>
                </p>
              )}
            </div>
          )}
        </div>

        <div className="panel setup-card">
          <div className="panel-title">
            <div>
              <h2>Recordatorio de turnos</h2>
              <span className="panel-subtitle">Envia recordatorios automaticos via webhook y procesa confirmacion/ cancelacion</span>
            </div>
          </div>
          {!reminderCfg ? (
            <p className="empty" style={{ padding: "var(--space-3)" }}>Cargando...</p>
          ) : (
            <div className="setup-reminder-body">
              <div className="setup-toggle">
                <span>Activar recordatorio automatico</span>
                <button
                  className={`toggle-switch ${reminderCfg.recordatorio_activo ? "on" : "off"}`}
                  onClick={() => updReminder("recordatorio_activo", !reminderCfg.recordatorio_activo)}
                >
                  <span className="toggle-knob" />
                </button>
              </div>

              {reminderCfg.recordatorio_activo && (
                <>
                  <div className="setup-reminder-field">
                    <label>Canal de envio</label>
                    <select
                      value={reminderCfg.recordatorio_canal}
                      onChange={(e) => updReminder("recordatorio_canal", e.target.value)}
                    >
                      <option value="sms">SMS (telefono)</option>
                      <option value="email">Email</option>
                    </select>
                  </div>

                  <div className="setup-reminder-field">
                    <label>Enviar</label>
                    <select
                      value={reminderCfg.recordatorio_anticipacion_hs}
                      onChange={(e) => updReminder("recordatorio_anticipacion_hs", Number(e.target.value))}
                    >
                      <option value={24}>24 horas antes</option>
                      <option value={48}>48 horas antes</option>
                      <option value={72}>72 horas antes</option>
                    </select>
                  </div>

                  <div className="setup-reminder-field">
                    <label>URL del webhook</label>
                    <input
                      type="text"
                      placeholder="https://ejemplo.com/webhook"
                      value={reminderCfg.recordatorio_webhook_url}
                      onChange={(e) => updReminder("recordatorio_webhook_url", e.target.value)}
                    />
                  </div>

                  <div className="setup-reminder-field">
                    <label>Secreto del webhook (opcional)</label>
                    <input
                      type="text"
                      placeholder="Token para verificar el origen"
                      value={reminderCfg.recordatorio_webhook_secret}
                      onChange={(e) => updReminder("recordatorio_webhook_secret", e.target.value)}
                    />
                  </div>

                  <div className="setup-reminder-field">
                    <label>Permitir turnos los domingos</label>
                    <div className="setup-toggle" style={{ margin: 0 }}>
                      <span>{reminderCfg.recordatorio_permitir_domingos ? "Si" : "No"}</span>
                      <button
                        className={`toggle-switch ${reminderCfg.recordatorio_permitir_domingos ? "on" : "off"}`}
                        onClick={() => updReminder("recordatorio_permitir_domingos", !reminderCfg.recordatorio_permitir_domingos)}
                      >
                        <span className="toggle-knob" />
                      </button>
                    </div>
                  </div>

                  <div className="setup-reminder-field">
                    <label>Plantilla SMS</label>
                    <textarea
                      rows={2}
                      placeholder="Recordatorio: turno el {fecha} a las {hora} en {consultorio}. Confirme o cancele."
                      value={reminderCfg.recordatorio_mensaje_sms}
                      onChange={(e) => updReminder("recordatorio_mensaje_sms", e.target.value)}
                    />
                    <span className="setup-reminder-hint">Variables disponibles: {`{fecha} {hora} {paciente} {consultorio}`}</span>
                  </div>

                  <div className="setup-reminder-field">
                    <label>Plantilla Email</label>
                    <textarea
                      rows={2}
                      placeholder="Recordatorio de turno para {paciente} el {fecha} a las {hora} en {consultorio}."
                      value={reminderCfg.recordatorio_mensaje_email}
                      onChange={(e) => updReminder("recordatorio_mensaje_email", e.target.value)}
                    />
                    <span className="setup-reminder-hint">Variables disponibles: {`{fecha} {hora} {paciente} {consultorio}`}</span>
                  </div>

                  <div className="setup-reminder-actions">
                    <button className="primary-action" onClick={saveReminderConfig} disabled={reminderSaving}>
                      {reminderSaving ? "Guardando..." : "Guardar configuracion"}
                    </button>
                    <button className="secondary-action" onClick={testWebhook}>
                      Probar webhook
                    </button>
                  </div>

                  {reminderMsg && (
                    <p className={`setup-reminder-msg ${reminderMsg.startsWith("Error") ? "error" : "ok"}`}>
                      {reminderMsg}
                    </p>
                  )}

                  {testWebhookStatus && (
                    <div className={`setup-reminder-test ${testWebhookStatus.ok ? "ok" : "error"}`}>
                      {testWebhookStatus.ok ? "Webhook respondio correctamente" : "Error: " + testWebhookStatus.error}
                    </div>
                  )}

                  {reminderLogs.length > 0 && (
                    <div className="setup-reminder-logs">
                      <h3>Ultimos recordatorios enviados</h3>
                      <table className="setup-commands-table">
                        <thead>
                          <tr>
                            <th>Fecha</th>
                            <th>Canal</th>
                            <th>Destino</th>
                            <th>Estado</th>
                          </tr>
                        </thead>
                        <tbody>
                          {reminderLogs.slice(0, 10).map((log) => (
                            <tr key={log.id}>
                              <td>{log.created_at ? new Date(log.created_at).toLocaleString() : "-"}</td>
                              <td>{log.canal}</td>
                              <td>{log.destinatario}</td>
                              <td>
                                <span className={`status-badge ${log.estado === "confirmed" ? "ok" : log.estado === "cancelled" ? "cancelled" : log.estado === "sent" ? "sent" : "pending"}`}>
                                  {log.estado === "confirmed" ? "Confirmado" : log.estado === "cancelled" ? "Cancelado" : log.estado === "sent" ? "Enviado" : "Pendiente"}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

function normalizePatient(patient) {
  return {
    ...emptyPatient,
    ...patient,
    legacy_number: patient.legacy_number ?? "",
    birth_date: patient.birth_date || "",
    admission_date: patient.admission_date || "",
  };
}

function serializePatient(patient) {
  return {
    ...patient,
    legacy_number: Number(patient.legacy_number),
    birth_date: patient.birth_date || null,
    admission_date: patient.admission_date || null,
  };
}

function nextLegacyNumber(patients) {
  const max = patients.reduce((value, patient) => Math.max(value, Number(patient.legacy_number) || 0), 0);
  return max + 1;
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function formatMoney(value) {
  return (Number(value) || 0).toFixed(2);
}

createRoot(document.getElementById("root")).render(<App />);
