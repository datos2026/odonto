# Analisis Inicial Clipper ODONTO

## Punto de entrada

Archivo principal legado: `..\PRGGRAL\ODONTO\MENU.PRG`.

Menu funcional detectado:

- Pacientes
- Turnos
- Pagos de pacientes
- Estadisticas
- Cambio de fecha
- Trabajos
- Mantenimiento general
- Agenda personal
- Historico / activos

## Tablas DBF principales

### PACIENTE.DBF

Entidad principal de pacientes.

Campos detectados:

- `APELLIDO`
- `NOMBRE`
- `DOMICILIO`
- `TELEFONO`
- `LOCALIDAD`
- `COD_POSTAL`
- `DOCUMENTO`
- `TIPO`
- `SEXO`
- `FEC_NAC`
- `OBRA_SOC`
- `NUMERO_OS`
- `TITULAR`
- `GRUPO_FAM`
- `HISTORICO`
- `LISTA`
- `FEC_ING`
- `OBSERVACIO`
- `NUMERO`

### TURNO.DBF

Turnos odontologicos.

- `TRABAJO`
- `NUMERO`
- `FECHA`
- `HORA`

### PAGOS.DBF

Movimientos economicos por paciente.

- `PAGO`
- `DEUDA`
- `OBSERVACIO`
- `FECHA`
- `EF`
- `NRO`
- `NUMERO`

### TRABAJO.DBF

Tratamientos/trabajos odontologicos.

- `DIENTE`
- `CARA`
- `CODIGO`
- `TRABAJO`
- `ANTERIOR`
- `FECHA`
- `FILA`
- `COLUMNA`
- `OBSERVACIO`
- `NUMERO`

### DIENTE.DBF

Mapa auxiliar de dientes.

- `DIENTE`
- `COLUMNA`
- `FILA`

### AGENDA0.DBF

Agenda/contactos.

- `CLAVE`
- `NOMBRE`
- `DOMICILIO`
- `LOCALIDAD`
- `PROVINCIA`
- `CODPOSTAL`
- `TELEFONO`
- `FECHA`

## Criterio de migracion

No se migra linea por linea. Se reconstruye el comportamiento:

- DBF/DBT pasan a tablas SQL.
- NTX pasan a indices SQL.
- `SET FILTER` pasa a filtros de API.
- `SET RELATION` pasa a relaciones de modelos.
- `SET PRINTER` pasa a reportes PDF/exportables.
- Pantallas de texto pasan a componentes React responsive.
- El backend destino es Flask para compatibilidad directa con PythonAnywhere.

## MVP propuesto

1. Pacientes: alta, baja logica, edicion, busqueda y ficha.
2. Turnos: calendario y agenda diaria.
3. Pagos: saldo por paciente y movimientos.
4. Trabajos: odontograma simple e historial.
5. Reportes iniciales: deudores, pacientes activos/historicos.
