# Plan de implementación backend: SP-248 Asistencia para valoración del riesgo

## 1. Resumen

Épica que traduce la asistencia del mockup a un flujo confirmado por el auditor. El backend propone ND, NE, NC, controles y citas; **no** escribe la evaluación ni los controles. NP, NR y la planilla siguen saliendo del dominio GTC 45 ya existente (`EvaluacionRiesgo`, `ND_VALIDOS` / `NE_VALIDOS` / `NC_VALIDOS`). El llamado al modelo ocurre solo en el servidor, detrás de la sesión. La clave no llega al navegador.

Este plan cubre el API y la persistencia de auditoría:

1. **SP-277** — contrato de sugerencia de ND, NE y NC, sin persistir la evaluación.
2. **SP-278** — proveedor del modelo detrás de Bearer, con registro de quién pidió la sugerencia y sobre qué peligro.
3. **SP-279** — propuesta de controles y cita normativa; no se guarda hasta que el auditor cree los controles por el API actual.
4. **SP-281** (lado API) — consulta normativa autenticada, asociada al usuario y a la empresa, sin escribir matriz ni diagnóstico.

**Fuera de este plan:** la confirmación en la planilla (**SP-280**) y el panel Angular de **SP-281** (`os-plan` / `os-develop` en `sst-auditor-agent-pro-frontend`). Tampoco el proxy Express del mockup, escribir ND/NE/NC sin confirmación, ni estimar multas.

**Paramétrica vigente hoy:** las escalas siguen en `src/domain/models/gtc45.py` y en el catálogo sembrado. SP-295 (leer escalas desde una vigencia) aún no está hecho; este plan valida contra esos conjuntos. No se implementa el modelo de vigencias.

Stack activo: `python-fastapi` (Python 3.12 + FastAPI).

## Estimación de puntos de historia

<!-- STORY_POINTS:21 -->
- **HU total**: 21 (Fibonacci del corte backend; la épica en Jira suma 28)
- **Justificación**: Confirma 5+5+5 de SP-277, SP-278 y SP-279, más 5 de la parte API de SP-281. Hay puerto de modelo, validación posterior a la respuesta, dos tablas de auditoría y pruebas sin red. SP-280 (5) y la UI de SP-281 quedan en el frontend.
- **Subtareas**:
  | Subtarea | Puntos | Nota |
  |---|---|---|
  | SP-277 | 5 | Contrato ND/NE/NC + justificación; no persiste evaluación |
  | SP-278 | 5 | Proveedor en backend, 401, clave fuera de logs |
  | SP-279 | 5 | Controles y cita; no persiste controles |
  | SP-281 | 8 | API y conversación en este repo; el panel es frontend |
  | SP-280 | 5 | Planilla Angular (otro repo) |
<!-- /STORY_POINTS -->

## 2. Contexto de arquitectura

- Stack activo: `python-fastapi` (Python 3.12 + FastAPI)
- Dominio ya existente:
  - ND ∈ `{10, 6, 2, 0}`, NE ∈ `{4, 3, 2, 1}`, NC ∈ `{100, 60, 25, 10}`
  - `EvaluacionRiesgo.crear` / upsert recalcula NP y NR. El cliente no envía NP ni NR como verdad.
  - Controles: `TipoControl` = `ELIMINACION`, `SUSTITUCION`, `INGENIERIA`, `ADMINISTRATIVO`, `EPP`
  - Clasificación del peligro: `BIOLOGICO`, `FISICO`, `QUIMICO`, `PSICOSOCIAL`, `BIOMECANICO`, `CONDICIONES_SEGURIDAD`, `FENOMENOS_NATURALES`
- Referencia normativa: `.sst-agent-document.md` (Anexo A, Anexo B y tabla de reglas). Si la categoría no tiene norma específica, la cita por defecto es el Decreto 1072. No se inventan artículos fuera de esa lista.
- Escritura de sugerencias: `requerir_rol_escritor` (`ADMINISTRADOR`, `AUDITOR_SST`). `CONSULTA` recibe 403 en sugerencias. La consulta normativa admite cualquier usuario autenticado, incluido `CONSULTA`, porque no escribe matriz ni diagnóstico.
- Sin Bearer → 401 `TOKEN_INVALIDO`.
- Si faltan variables del modelo → 503, sin llamar al proveedor.
- Head Alembic actual: `e1f2a3b4c5d6`.

| Capa | Archivos previstos |
|---|---|
| Domain | puerto `ProveedorModelo`; validadores de sugerencia; excepciones `SugerenciaInvalidaError`, `ProveedorModeloNoConfiguradoError`; modelos de auditoría |
| Application | DTOs de sugerencia y consulta; `ServicioAsistenciaRiesgo`; `ServicioConsultaNormativa` |
| Infrastructure | adaptador HTTP del modelo; doble en memoria para tests; ORM y repositorios de auditoría; settings |
| Presentation | `asistencia_riesgo_router.py`; dependencias; registro en `routers/__init__.py` |
| Docs | `api-spec.yml`, `data-model.md`, `.env.example` |
| Tests | unitarios del validador y del servicio con doble; integración HTTP 401/403/404/422/503 |

### Endpoints

Prefijo `/api/v1`.

- `POST /peligros/{peligro_id}/sugerencias/valoracion` — 200 `{nivel_deficiencia, nivel_exposicion, nivel_consecuencia, justificacion, requiere_confirmacion: true}`. No crea ni actualiza la evaluación. 404 peligro; 422 valor fuera de la paramétrica; 403 consulta; 401; 503.
- `POST /evaluaciones-riesgo/{evaluacion_id}/sugerencias/controles` — 200 lista de `{tipo, descripcion}` más `{norma, articulo, texto}` y `requiere_confirmacion: true`. No inserta controles. 404 evaluación; 422 tipo o cita fuera de lista; 403; 401; 503.
- `POST /empresas/{empresa_id}/consultas-normativas` — 200 `{respuesta, aviso}` con aviso de que es apoyo y no reemplaza la calificación. Persiste pregunta, respuesta, `usuario_id` y `empresa_id`. No toca matriz ni diagnóstico. 404 empresa; 401; 503.

La confirmación sigue en los endpoints actuales: `PUT /peligros/{id}/evaluacion` y `POST /evaluaciones-riesgo/{id}/controles`.

### Mapeo de subtareas

| Subtarea | Resumen | Pasos de implementación |
|---|---|---|
| SP-277 | Contrato de sugerencia ND, NE y NC | Pasos 2, 4, 5, 6 |
| SP-278 | Proveedor del modelo detrás de la sesión | Pasos 1, 3, 5, 6, 7 |
| SP-279 | Controles y cita por tipo de peligro | Pasos 2, 4, 5, 6 |
| SP-281 | Consulta normativa (API) | Pasos 1, 4, 5, 6, 8 |
| SP-280 | Confirmar en la planilla | Fuera de este repo — plan frontend |

## 3. Pasos de implementación

### Paso 0: Rama

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SP-248-backend
```

### Paso 1 (SP-278, SP-281): Configuración, puerto y persistencia de auditoría

- Settings: `modelo_api_key`, `modelo_base_url`, `modelo_nombre`. Documentar nombres en `.env.example` sin valores.
- Puerto de dominio `ProveedorModelo.completar(instruccion, contexto) -> str`. El dominio no importa HTTP.
- Migración nueva con `down_revision = "e1f2a3b4c5d6"`:
  - `solicitudes_sugerencia`: `id`, `usuario_id`, `empresa_id`, `peligro_id` nullable, `evaluacion_id` nullable, `tipo` (`VALORACION` \| `CONTROLES`), `fecha_creacion`.
  - `consultas_normativas`: `id`, `usuario_id`, `empresa_id`, `pregunta`, `respuesta`, `fecha_creacion`.
- No guardar la clave, el prompt completo con secretos ni el cuerpo crudo del proveedor.

### Paso 2 (SP-277, SP-279): Validación de dominio

- Tras parsear la respuesta del modelo, rechazar ND/NE/NC fuera de los frozensets vigentes.
- Rechazar `tipo` de control fuera de `TipoControl`.
- Citas: solo normas y artículos de `.sst-agent-document.md`. Categoría sin norma específica → Decreto 1072.
- Toda sugerencia sale con `requiere_confirmacion=true`. El servicio **no** llama a `upsert_evaluacion` ni a crear control.

### Paso 3 (SP-278): Adaptador del modelo

- Implementación HTTP en infraestructura. Timeout acotado.
- Doble en memoria para pytest: respuestas fijas, sin red.
- Logs: `usuario_id`, `peligro_id` o `evaluacion_id`, tipo de solicitud. Nunca la clave ni el header de autorización del proveedor.
- Si el proveedor falla o no está configurado: 503 con código estable (`PROVEEDOR_MODELO_NO_DISPONIBLE`).

### Paso 4: DTOs

- `RespuestaSugerenciaValoracion`, `RespuestaSugerenciaControles`, `SolicitudConsultaNormativa`, `RespuestaConsultaNormativa`.
- La consulta exige `pregunta` no vacía.
- No incluir NP ni NR en la sugerencia de valoración: esos derivados nacen al guardar la evaluación.

### Paso 5: Servicios

- `ServicioAsistenciaRiesgo.sugerir_valoracion(usuario, peligro_id)`: carga peligro y empresa, arma contexto (clasificación, descripción, efectos), llama al puerto, valida, registra la solicitud, devuelve el DTO.
- `ServicioAsistenciaRiesgo.sugerir_controles(usuario, evaluacion_id)`: exige evaluación existente; propone medidas en la jerarquía; no persiste controles.
- `ServicioConsultaNormativa.consultar(usuario, empresa_id, pregunta)`: responde sobre Decreto 1072 y Resolución 0312; persiste la conversación; incluye el aviso de apoyo.

### Paso 6: Router

- Rutas del apartado de endpoints.
- Sugerencias: `Depends(requerir_rol_escritor)`.
- Consulta: `Depends(obtener_usuario_actual)`.
- Router delgado: valida DTO, llama al servicio, devuelve el contrato.

### Paso 7: Errores

- 401 sin token; 403 `CONSULTA` en sugerencias; 404 peligro, evaluación o empresa; 422 valor o cita inválida; 503 proveedor ausente o caído.
- Reutilizar `RespuestaError` (`exito`, `codigo`, `mensaje`, `detalle`).

### Paso 8: Pruebas

- Unitarias: ND=7 se rechaza; cita inventada se rechaza; categoría sin norma usa Decreto 1072; el servicio no llama al repositorio de evaluación para guardar.
- Integración HTTP con doble: 200 de sugerencia no cambia `GET` de evaluación; 401; 403; 404; 503 sin variables.
- Consulta: 200 persiste usuario y empresa; no altera matriz.
- La suite no usa red ni clave real.

### Paso 9: Documentación

- `ai-specs/specs/api-spec.yml` — tres rutas nuevas.
- `ai-specs/specs/data-model.md` — tablas de auditoría.
- `.env.example` — nombres de variables del modelo.

## 4. Orden de implementación

1. Paso 0 — rama
2. Paso 1 — settings, puerto, migración
3. Paso 2 — validadores de dominio
4. Paso 3 — adaptador y doble
5. Paso 4 — DTOs
6. Paso 5 — servicios
7. Paso 6 — router
8. Paso 7 — errores
9. Paso 8 — pruebas
10. Paso 9 — documentación

Al empezar cada subtarea: `os-develop SP-248 SP-277` (luego 278, 279 y 281).

## 5. Checklist de pruebas

- [ ] `pytest` sin fallos
- [ ] `pytest --cov --cov-report=html` ≥ 90 %
- [ ] Sugerir valoración no modifica la evaluación
- [ ] Un ND/NE/NC fuera de la paramétrica responde 422
- [ ] Sin Bearer responde 401
- [ ] La clave no aparece en logs ni en la respuesta
- [ ] Sugerir controles no inserta filas
- [ ] Consulta normativa no escribe matriz ni diagnóstico
- [ ] La suite pasa sin red

## 6. Referencia de tooling

| Propósito | Comando |
|---|---|
| Build | `pip install -r requirements.txt` |
| Test | `pytest` |
| Run | `uvicorn main:app --reload` |
| Coverage | `pytest --cov --cov-report=html` |

## 7. Formato de error

```json
{
  "exito": false,
  "codigo": "ERROR_CODE",
  "mensaje": "Descripción",
  "detalle": null
}
```

Códigos previstos: `TOKEN_INVALIDO` 401, `ACCESO_DENEGADO` 403, `PELIGRO_NO_ENCONTRADO` / `EVALUACION_NO_ENCONTRADA` / `EMPRESA_NO_ENCONTRADA` 404, `SUGERENCIA_INVALIDA` 422, `PROVEEDOR_MODELO_NO_DISPONIBLE` 503.

## 8. Dependencias

`httpx` ya está en el stack para el adaptador. No agregar SDK del proveedor si el contrato HTTP basta. No agregar el proxy Express del mockup.

## 9. Notas

- El mockup sirve de especificación de prompts (justificación, jerarquía, cita). No se porta el proxy ni la multa.
- El backend sigue siendo la fuente de NP, NR y de la planilla.
- SP-295 podrá sustituir los frozensets por la vigencia activa; hasta entonces no se inventa esa tabla.
- `os-develop SP-248` parte de `develop`. La rama de este lado es `feature/SP-248-backend`.

## 10. Checklist de verificación

- [ ] El dominio valida ND, NE, NC, tipo de control y cita
- [ ] Los servicios no persisten evaluación ni controles al sugerir
- [ ] El router exige sesión; las sugerencias exigen rol escritor
- [ ] La clave solo vive en entorno
- [ ] Migración Alembic, no `create_all`
- [ ] Pruebas verdes y cobertura ≥ 90 %
- [ ] `api-spec.yml` y `data-model.md` actualizados

## 11. Comandos curl de verificación manual

```bash
# 401 sin Bearer
curl -i -X POST http://localhost:8000/api/v1/peligros/{peligro_id}/sugerencias/valoracion

# 200 sugerencia de valoración (no persiste)
curl -i -X POST http://localhost:8000/api/v1/peligros/{peligro_id}/sugerencias/valoracion \
  -H "Authorization: Bearer {token}"

# 200 sugerencia de controles (no inserta)
curl -i -X POST http://localhost:8000/api/v1/evaluaciones-riesgo/{evaluacion_id}/sugerencias/controles \
  -H "Authorization: Bearer {token}"

# 200 consulta normativa
curl -i -X POST http://localhost:8000/api/v1/empresas/{empresa_id}/consultas-normativas \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d "{\"pregunta\":\"Que exige el Decreto 1072 sobre peligros?\"}"

# 503 si faltan MODELO_API_KEY, MODELO_BASE_URL o MODELO_NOMBRE
```
