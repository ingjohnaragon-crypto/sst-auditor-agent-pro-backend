# Plan de implementación backend: SP-246 Reportes PDF del SG-SST

## 1. Resumen

Épica que mueve al **backend** la generación bajo demanda de tres PDF que el mockup arma en el navegador:

1. **Evaluación inicial** Res. 0312 (SP-269)
2. **Reporte ejecutivo** SST (SP-270)
3. **Plantilla de acta COPASST** (SP-271)

El cliente Angular (SP-272) solo descarga el binario con Bearer; **no recalcula** puntaje 0312 ni NP/NR de la GTC 45. Los PDF se generan en memoria con **reportlab** y se responden con el mismo patrón de descarga ya usado en documentos/archivos (`Response` + `Content-Disposition: attachment`). **No** se persisten en R2 en esta épica.

**Fuera de alcance:** política redactada por LLM y multa potencial del mockup.

**Fuera de este plan de backend:** la UI de descarga es **SP-272** (`os-plan` / `os-develop` en `sst-auditor-agent-pro-frontend`). Este archivo cubre API/datos y el detalle de SP-269…271.

Stack activo: `python-fastapi` (Python 3.12 + FastAPI).

## Estimación de puntos de historia

<!-- STORY_POINTS:21 -->
- **HU total**: 21 (Fibonacci compuesto: 8+5+3+5)
- **Justificación**: Confirma el enriquecimiento. Tres layouts PDF + orquestación de repos existentes + tests HTTP + wiring. Sin migraciones de esquema. La pantalla Angular no se reestima aquí (SP-272).
- **Subtareas**:
  | Subtarea | Puntos | Nota |
  |---|---|---|
  | SP-269 | 8 | PDF evaluación inicial + orquestación PHVA/calificaciones |
  | SP-270 | 5 | PDF ejecutivo + matriz/resumen |
  | SP-271 | 3 | Plantilla acta COPASST |
  | SP-272 | 5 | Descargas Angular (otro repo) |
<!-- /STORY_POINTS -->

## 2. Contexto de arquitectura

- Stack activo: `python-fastapi` (Python 3.12 + FastAPI)
- Principio: la calificación vive en el backend; el PDF **lee** `puntaje_total`, `requiere_plan_mejora`, `calificaciones`, fases PHVA, evaluación GTC persistida y `distribucion_riesgos` — no invoca el motor Res. 0312 ni las fórmulas GTC para recalcular
- Generación: bytes en memoria; sin `AlmacenR2` para estos reportes
- Descarga: `fastapi.responses.Response`, `media_type="application/pdf"`, header `Content-Disposition` sanitizado (reutilizar helper de nombre seguro de documentos/archivos)
- RBAC: lectura con `obtener_usuario_actual` → `CONSULTA` puede descargar; sin token → 401
- “Valoración” en evaluación inicial = `puntaje_total` + bandera `requiere_plan_mejora` (umbral 85). Sin enum nuevo
- Empresa: usar `actividad_economica` donde el mockup decía “sector” (no existe `sector` en el modelo)

| Capa | Archivos previstos (backend) |
|---|---|
| Application | `servicio_reporte_evaluacion_inicial.py`, `servicio_reporte_ejecutivo.py`, `servicio_acta_copasst.py`, utilidades PDF (layout/nombre) |
| Presentation | `reportes_router.py` (o endpoints en routers de autoevaluación/empresa), DI |
| Domain | excepciones de reporte (`AUTOEVALUACION_NO_FINALIZADA`, etc.); **sin** entidades nuevas de persistencia |
| Infrastructure | ninguna tabla nueva; reutilizar repos existentes |
| Docs | `api-spec.yml` (tres GET); data-model sin cambio de esquema |
| Tests | unitarios de servicios (contenido mínimo / mocks) + integración HTTP |
| Frontend (SP-272) | acciones blob en el otro repo |

### Fuentes de datos (ya existen)

| Necesidad | Origen |
|---|---|
| Puntaje / plan | `GET` interno vía repos → `Autoevaluacion.puntaje_total`, `requiere_plan_mejora` |
| Fases PHVA | `calcular_cumplimiento_phva` / servicio existente (mismo que el endpoint) |
| Estándares + estado | calificaciones de la autoevaluación + catálogo `estandares_minimos` |
| Matriz detallada | repositorio/servicio de matriz GTC 45 |
| Conteos I–IV | lógica de `resumen-ejecutivo` → `distribucion_riesgos` |
| Cabecera empresa | `Empresa.razon_social`, `nit`, `actividad_economica` |

### Endpoints (contrato enriquecido)

| Método | Ruta | Notas |
|---|---|---|
| `GET` | `/api/v1/autoevaluaciones/{autoevaluacion_id}/reporte-evaluacion-inicial` | 200 PDF; 409 si no finalizada; 404 si no existe |
| `GET` | `/api/v1/empresas/{empresa_id}/reporte-ejecutivo` | 200 PDF; 404 empresa |
| `GET` | `/api/v1/empresas/{empresa_id}/acta-copasst` | 200 PDF; 404 empresa |

Nombres de archivo (ASCII seguro):

- `evaluacion-inicial-{slug_empresa}-{YYYYMMDD}.pdf`
- `reporte-ejecutivo-{slug_empresa}-{YYYYMMDD}.pdf`
- `acta-copasst-{slug_empresa}-{YYYYMMDD}.pdf`

### Mapeo de subtareas

| Subtarea | Resumen | Pasos de implementación |
|---|---|---|
| SP-269 | PDF evaluación inicial 0312 | Pasos 1–2, 5–6 (parte), 7–8 |
| SP-270 | PDF reporte ejecutivo | Pasos 1, 3, 5–6 (parte), 7–8 |
| SP-271 | Plantilla acta COPASST | Pasos 1, 4, 5–6 (parte), 7–8 |
| SP-272 | Descargas Angular | Fuera de este repo — plan aparte |

## 3. Pasos de implementación

### Paso 0: Rama y prerequisitos

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SP-246-backend
```

Preferencia: **un PR de épica backend** (`feature/SP-246-backend`) con SP-269+270+271, porque comparten utilidades PDF y un solo router. Alternativa: un PR por subtarea si el equipo quiere diffs más chicos.

Verificar en `develop`: autoevaluación finalizada, cumplimiento PHVA, matriz, resumen ejecutivo, patrón `Content-Disposition` en `documentos_empresa_router` / `archivos_documentales_router`.

### Paso 1: Dependencia reportlab + utilidades PDF

- Agregar `reportlab` a Poetry/`requirements.txt` (versión pinneada) y regenerar lock.
- Módulo compartido p. ej. `src/application/services/utilidades_pdf.py`:
  - `slug_empresa(razon_social) -> str`
  - `nombre_archivo_reporte(prefijo, razon_social, fecha) -> str`
  - helpers de página A4, título, párrafo, tabla simple
- Extraer o reutilizar sanitización de `Content-Disposition` (sin comillas rotas ni caracteres de control).

### Paso 2 (SP-269): Servicio evaluación inicial

- `ServicioReporteEvaluacionInicial.generar(autoevaluacion_id) -> bytes` (+ metadatos de nombre).
- Cargar autoevaluación; si `puntaje_total is None` → excepción de dominio → 409 `AUTOEVALUACION_NO_FINALIZADA`.
- Cargar empresa, resumen PHVA (fases), calificaciones + nombres de estándares del perfil.
- Layout PDF: cabecera empresa; puntaje; texto de plan de mejora sí/no; tabla por fase; listado de estándares con `CUMPLE` / `NO_CUMPLE` / `NO_APLICA`.
- **No** llamar al motor para recalcular el total; usar persistido.

### Paso 3 (SP-270): Servicio reporte ejecutivo

- `ServicioReporteEjecutivo.generar(empresa_id) -> bytes`.
- Empresa 404 si no existe.
- Última autoevaluación **finalizada** de la empresa (definir criterio: `fecha`/`creada_en` más reciente con `puntaje_total` no nulo). Si no hay: sección “sin evaluación finalizada” (puntaje N/A); **no** 409 salvo que producto lo exija — el enrich prioriza el caso feliz con puntaje vigente y el vacío de peligros.
- Conteos I–IV desde la misma fuente que `resumen-ejecutivo`.
- Tabla de peligros desde matriz: ND, NE, NC, NP, NR, `interpretacion_nr`. Sin peligros → tabla vacía y conteos 0.
- **No** recalcular GTC en el servicio PDF.

### Paso 4 (SP-271): Servicio acta COPASST

- `ServicioActaCopasst.generar(empresa_id) -> bytes`.
- Plantilla fija: `razon_social`, `nit`, `actividad_economica`; orden del día estático (lista de ítems de plantilla); bloques de firma vacíos (empleador / trabajadores).
- No consulta `usuarios` ni inventa nombres.

### Paso 5: Excepciones y handlers

- Reutilizar `AUTOEVALUACION_NO_ENCONTRADA` / `EMPRESA_NO_ENCONTRADA` si ya existen.
- Nueva (si hace falta): `AUTOEVALUACION_NO_FINALIZADA` → 409.
- Mapear en handlers globales al cuerpo `RespuestaError` (`exito`, `codigo`, `mensaje`, `detalle`).

### Paso 6: Router y DI

- Opción A (recomendada): `reportes_router.py` con las tres rutas y tags `Reportes`.
- Opción B: colgar evaluación inicial en `autoevaluaciones_router` y los otros dos en `empresas_router` / routers de empresa.
- Registrar en `src/presentation/routers/__init__.py`.
- DI: inyectar repos/servicios existentes (autoevaluación, empresa, matriz, resumen) + servicios de reporte.
- Auth: `Depends(obtener_usuario_actual)` en los tres GET.
- Respuesta feliz:

```python
return Response(
    content=pdf_bytes,
    media_type="application/pdf",
    headers={"Content-Disposition": f'attachment; filename="{nombre_seguro}"'},
)
```

### Paso 7: Tests

**Unitarios**

- Evaluación inicial: finalizada → bytes no vacíos / magia `%PDF`; borrador → excepción de no finalizada; puntaje del “contenido” alineado al mock (assert de strings clave en texto extraído o de que el servicio recibió el puntaje persistido).
- Ejecutivo: sin peligros → genera PDF; NP/NR no se “recalculan” (doble de evaluación con valores fijos).
- Acta: contiene razón social y NIT; no contiene nombres inventados de personas.

**Integración HTTP** (`tests/integration/test_reportes_pdf.py`)

- 200 + `Content-Type: application/pdf` + `Content-Disposition` con slug y fecha (evaluación finalizada / empresa con y sin peligros / acta).
- 409 evaluación no finalizada.
- 404 ids inexistentes.
- `CONSULTA` → 200; sin token → 401.
- No romper suites existentes de autoevaluación/matriz.

### Paso 8: Documentación

- `ai-specs/specs/api-spec.yml` — tres paths, `application/pdf`, errores 401/404/409.
- `ai-specs/specs/data-model.md` — sin tablas nuevas; nota opcional de que los reportes no se persisten.
- Mencionar `reportlab` en standards/development_guide si el proyecto documenta dependencias de stack.

### Paso 9 (SP-272, recordatorio frontend)

En el repo frontend, tras merge de los endpoints en `develop`:

```bash
os-plan SP-272   # en sst-auditor-agent-pro-frontend
os-develop SP-272
```

Servicios `responseType: 'blob'`, botones en detalle de diagnóstico, inicio y gestor documental; alerta compartida en 401/403; filename desde `Content-Disposition`.

## 4. Orden de implementación

1. Paso 0 — rama desde `develop`
2. Paso 1 — reportlab + utilidades PDF
3. SP-269 — Pasos 2, 5–6 (ruta evaluación), tests de esa ruta
4. SP-270 — Paso 3 + ruta ejecutivo + tests
5. SP-271 — Paso 4 + ruta acta + tests
6. Paso 7 — suite integración completa / cobertura
7. Paso 8 — api-spec (y nota data-model si aplica)
8. SP-272 — plan/develop en frontend tras contrato estable

## 5. Lista de verificación de pruebas

- [ ] Autoevaluación finalizada → PDF evaluación inicial con puntaje persistido
- [ ] Borrador → 409 `AUTOEVALUACION_NO_FINALIZADA`
- [ ] Empresa sin peligros → ejecutivo con tabla vacía y conteos 0
- [ ] Acta con razón social/NIT y firmas vacías
- [ ] `CONSULTA` descarga; anónimo 401
- [ ] `Content-Disposition` con slug y fecha
- [ ] `pytest` verde; cobertura de ramas ≥ 90 % en código nuevo
- [ ] Sin política LLM ni multa; sin escritura a R2 de estos PDF

## 6. Referencia de herramientas

| Propósito | Comando |
|---|---|
| Build | `poetry install` / `pip install -r requirements.txt` |
| Test | `pytest` |
| Run | `poetry run uvicorn src.main:app --reload` |
| Coverage | `pytest --cov --cov-report=html` |

## 7. Formato de respuesta de error

Cuando la respuesta no es el binario:

```json
{
  "exito": false,
  "codigo": "AUTOEVALUACION_NO_FINALIZADA",
  "mensaje": "…",
  "detalle": null
}
```

Códigos esperados: `AUTOEVALUACION_NO_FINALIZADA` (409), `AUTOEVALUACION_NO_ENCONTRADA` / `EMPRESA_NO_ENCONTRADA` (404), `ACCESO_DENEGADO` (403), `TOKEN_INVALIDO` (401).

## 8. Dependencias

- **Nueva:** `reportlab` (pinnear en Poetry + `requirements.txt`).
- Reutilizar: repos/servicios de autoevaluación, cumplimiento PHVA, empresa, matriz, resumen ejecutivo, auth JWT, patrón de descarga binaria existente.
- **No** añadir weasyprint/pdfkit (evitan dependencias del sistema).

## 9. Notas

- Fuente: enriquecimiento SP-246 aplicado en Jira + código actual en `develop` (sin generador PDF previo).
- Preferir un router `Reportes` para no hinchar autoevaluaciones/empresas; las rutas REST pueden seguir anidadas bajo esos recursos.
- Criterio de “última autoevaluación finalizada” para el ejecutivo: documentar en el servicio (orden por fecha descendente, primera con `puntaje_total` no nulo).
- Distinguir estos PDF generados de los **uploads** PDF del catálogo PHVA / evidencias / archivos documentales.
- Entregar backend (269–271) antes de SP-272 para no acoplar el front a stubs.

## 10. Lista de verificación de la implementación

- [ ] reportlab instalado y pinneado
- [ ] SP-269 evaluación inicial + 409 borrador
- [ ] SP-270 ejecutivo + caso sin peligros
- [ ] SP-271 acta sin nombres inventados
- [ ] Router + DI + RBAC lectura
- [ ] Tests unitarios + integración; cobertura ≥ 90 %
- [ ] api-spec actualizado
- [ ] SP-272 planificado/desarrollado en frontend
- [ ] Sin LLM, sin multa, sin persistir PDF en R2
