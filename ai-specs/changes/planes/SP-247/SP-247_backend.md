# Plan de implementación backend: SP-247 Indicadores de accidentalidad

## 1. Resumen

Épica que expone y persiste los indicadores de accidentalidad que **ya calcula el dominio** (`calcular_tasa_frecuencia`, `calcular_tasa_severidad`, `proyectar_valor_anual`, `comparar_meta_anual`). No se reescriben las fórmulas ni se usa el catálogo 3.3.x del mockup como motor: ese catálogo solo nombra ítems de la Resolución 0312.

Este plan cubre el API y la persistencia:

1. **SP-273** — cálculo bajo demanda, sin guardar.
2. **SP-274** — un período por empresa (`anio` + `mes`) con entradas y resultados.
3. **SP-276** — pruebas HTTP del contrato y de la persistencia.

**Fuera de este plan:** la pantalla **SP-275** (`os-plan` / `os-develop` en `sst-auditor-agent-pro-frontend`). El cliente no recalcula tasas.

**Fuente:** el enriquecimiento local. Jira no resolvió DNS al generar este plan.

Stack activo: `python-fastapi` (Python 3.12 + FastAPI).

## Estimación de puntos de historia

<!-- STORY_POINTS:13 -->
- **HU total**: 13 (Fibonacci: 5+5+3 de este lado)
- **Justificación**: Confirma el enrich en el corte backend. DTO + servicio que delega en dominio ya probado, migración de un período, tres rutas y tests HTTP. Sin librerías nuevas. La pantalla Angular (SP-275, 5 puntos) no se reestima aquí.
- **Subtareas**:
  | Subtarea | Puntos | Nota |
  |---|---|---|
  | SP-273 | 5 | POST calcular, sin persistir |
  | SP-274 | 5 | Tabla, 201 y GET cronológico |
  | SP-276 | 3 | HTTP del contrato; no duplica fórmulas |
  | SP-275 | 5 | Pantalla Angular (otro repo) |
<!-- /STORY_POINTS -->

## 2. Contexto de arquitectura

- Stack activo: `python-fastapi` (Python 3.12 + FastAPI)
- Dominio existente: `src/domain/services/calculos_estadisticos_sst.py`
  - Factor fijo `FACTOR_NORMALIZACION_SST` = 240000. El cliente no lo envía.
  - Redondeo: `redondear_dos_decimales`.
  - Error: `ValorEstadisticoInvalidoError` → HTTP 422, código `VALOR_ESTADISTICO_INVALIDO`.
- Sentido de meta: `SentidoMeta.MINIMIZAR` | `MAXIMIZAR`. Cumplida si proyectado ≤ meta (minimizar) o ≥ meta (maximizar). Desviación porcentual nula si la meta es 0.
- El servicio de aplicación **calcula** al responder y al guardar. No acepta tasas del cliente.
- RBAC: POST con el mismo rol de escritura que empresas (`ADMINISTRADOR`, `AUDITOR_SST`). GET con usuario autenticado, incluido `CONSULTA`. Sin token → 401.
- Unicidad: `(empresa_id, anio, mes)`.

| Capa | Archivos previstos |
|---|---|
| Domain | `periodo_indicador.py`; `indicadores_sst.py` (`PeriodoIndicadorDuplicadoError`, 409, `PERIODO_INDICADOR_DUPLICADO`); puerto del repositorio |
| Application | `solicitud_indicadores.py`, `respuesta_indicadores.py`, `servicio_indicadores_sst.py` |
| Infrastructure | ORM, migración Alembic, `repositorio_periodos_indicador_sqlalchemy.py` |
| Presentation | `indicadores_router.py`, dependencia de servicio, registro en `routers/__init__.py` |
| Docs | `api-spec.yml`, `data-model.md` |
| Tests | integración HTTP; las fórmulas siguen en `tests/unit/domain/services/test_calculos_estadisticos_sst.py` |

### Endpoints

Prefijo `/api/v1`.

- `POST /empresas/{empresa_id}/indicadores/calcular` — 200 resultado; 404 empresa; 422 dominio. No inserta.
- `POST /empresas/{empresa_id}/indicadores` — 201 período; 404 empresa; 409 duplicado; 422 dominio.
- `GET /empresas/{empresa_id}/indicadores` — 200 lista por `anio`, `mes` ascendente; 404 empresa.

Entrada: `numero_accidentes`, `dias_incapacidad`, `dias_cargados` (≥ 0); `horas_trabajadas` (> 0); `periodos_transcurridos` (> 0 y ≤ `periodos_totales`, default 12); `meta_frecuencia`, `meta_severidad` (≥ 0); `sentido_frecuencia`, `sentido_severidad`. El POST de guardado exige además `anio` y `mes` (1–12).

Salida: `tasa_frecuencia`, `tasa_severidad`, `frecuencia_proyectada`, `severidad_proyectada`, y por tasa `meta`, `sentido`, `cumplida`, `desviacion_absoluta`, `desviacion_porcentual`. El guardado añade `id`, `empresa_id`, `anio`, `mes` y fechas.

### Mapeo de subtareas

| Subtarea | Resumen | Pasos de implementación |
|---|---|---|
| SP-273 | API de cálculo | Pasos 2, 4, 5 (parte), 6 |
| SP-274 | Persistir períodos | Pasos 1, 3, 5 (parte), 6 |
| SP-276 | Probar el API | Paso 7 |
| SP-275 | Pantalla de indicadores | Fuera de este repo — plan aparte |

## 3. Pasos de implementación

### Paso 0: Rama

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SP-247-backend
```

Un PR de épica backend (`feature/SP-247-backend`) con SP-273, SP-274 y SP-276: comparten DTO, servicio y router.

### Paso 1 (SP-274): Esquema

- Migración Alembic `periodos_indicador`.
- Columnas: `id` UUID, `empresa_id` FK a `empresas` (`ON DELETE CASCADE`), `anio`, `mes`, entradas del cálculo, tasas, proyecciones, metas, sentidos, `cumplida_*`, desviaciones, `fecha_creacion`, `fecha_actualizacion`.
- `UNIQUE (empresa_id, anio, mes)`.
- `mes` entre 1 y 12 (check o validación de dominio antes de persistir).
- Decimales en `NUMERIC`, no `float`.

### Paso 2 (SP-273): Excepción y modelo

- `PeriodoIndicadorDuplicadoError` con `code = "PERIODO_INDICADOR_DUPLICADO"` y `http_status = 409`.
- Entidad `PeriodoIndicador` con factoría que recibe entradas ya validadas y el resultado calculado. No recalcula: el servicio le pasa los `Decimal` del dominio.

### Paso 3 (SP-274): Repositorio

- Puerto: `guardar`, `existe(empresa_id, anio, mes)`, `listar_por_empresa` ordenado por `anio`, `mes`.
- Implementación SQLAlchemy. El conflicto de unicidad se traduce a la excepción de dominio (no dejar que suba un `IntegrityError` crudo).

### Paso 4: DTOs

- `SolicitudCalcularIndicadores` y `SolicitudGuardarPeriodoIndicador` (la segunda añade `anio`, `mes`).
- `RespuestaIndicadores` y `RespuestaPeriodoIndicador`.
- `SentidoMeta` reutilizado; Pydantic rechaza otro valor con 422 de validación antes de llegar al dominio cuando el tipo no es el enum.

### Paso 5: Servicio de aplicación

`ServicioIndicadoresSst`:

- `calcular(empresa_id, solicitud)` — 404 si no hay empresa; llama a las cuatro funciones de dominio; no abre transacción de escritura.
- `guardar(empresa_id, solicitud)` — mismo cálculo; si el período existe, 409; persiste entradas y resultados.
- `listar(empresa_id)` — 404 si no hay empresa; delega el orden al repositorio.

Proyección: `proyectar_valor_anual` sobre **cada tasa** (no sobre el conteo de accidentes). Comparación: una llamada por tasa.

### Paso 6: Router

- `src/presentation/routers/indicadores_router.py`, prefijo `/empresas/{empresa_id}/indicadores`.
- Registrar el router y la dependencia del servicio junto al resto de `/api/v1`.
- Respuestas de error con `RespuestaError`, igual que `empresas_router`.

### Paso 7 (SP-276): Pruebas

- Integración HTTP con la base de pruebas:
  - 200 de cálculo. Comparar contra el retorno de las funciones de dominio, sin reescribir `accidentes * 240000 / horas` en el test.
  - 422 si `horas_trabajadas` es 0 (`VALOR_ESTADISTICO_INVALIDO`).
  - 422 si `periodos_transcurridos` supera `periodos_totales`.
  - 201 al guardar y 409 al repetir `(anio, mes)`.
  - GET en orden cronológico aunque la inserción no lo sea.
  - 404 empresa inexistente.
  - 401 sin token; 403 si `CONSULTA` hace POST; GET permitido para `CONSULTA`.
- No añadir casos nuevos de la fórmula: siguen en `test_calculos_estadisticos_sst.py`.

### Paso 8: Documentación

- `ai-specs/specs/api-spec.yml` — los tres métodos.
- `ai-specs/specs/data-model.md` — tabla `periodos_indicador` y la unicidad.

## 4. Orden de implementación

1. Paso 0 — rama `feature/SP-247-backend`
2. Paso 1 — migración
3. Paso 2 — excepción y entidad
4. Paso 3 — repositorio
5. Paso 4 — DTOs
6. Paso 5 — servicio
7. Paso 6 — router (calcular, guardar, listar)
8. Paso 7 — pruebas HTTP
9. Paso 8 — api-spec y data-model

Al empezar cada subtarea de este mapeo: `os-develop SP-247 <SUB>` o `os-transition <SUB> "En curso"`.

## 5. Lista de verificación de pruebas

- [ ] `pytest` sin fallos
- [ ] Cobertura del repo ≥ 90 % (`pytest --cov --cov-report=html`)
- [ ] Horas en cero → 422, sin fila nueva
- [ ] Período duplicado → 409
- [ ] Histórico en orden `anio`, `mes`
- [ ] `CONSULTA` no escribe
- [ ] Las pruebas de dominio de las fórmulas no se duplican

## 6. Referencia de herramientas

| Propósito | Comando |
|---|---|
| Build | `pip install -r requirements.txt` |
| Test | `pytest` |
| Coverage | `pytest --cov --cov-report=html` |
| API local | `uvicorn` según el repo (`iniciar-aplicacion.bat`) |

## 7. Formato de error

El manejador de `DomainException` ya responde JSON con `codigo` y `mensaje`. Este plan no inventa otro sobre:

- 401 token ausente o inválido
- 403 `CONSULTA` en POST
- 404 empresa
- 409 `PERIODO_INDICADOR_DUPLICADO`
- 422 `VALOR_ESTADISTICO_INVALIDO` o validación de cuerpo

## 8. Dependencias

Ninguna librería nueva. Reutilizar FastAPI, SQLAlchemy, Alembic, Pydantic y el dominio de `calculos_estadisticos_sst`.

## 9. Notas

- Proyectar la **tasa** acumulada del período, no el número de accidentes.
- `periodos_totales` por defecto 12.
- Desviación porcentual `null` cuando la meta es 0 (el dominio ya lo hace).
- SP-275 solo consume estos tres endpoints. No expone el factor 240000.

## 10. Lista de verificación de la implementación

- [ ] El servicio llama a las funciones de dominio; no hay una segunda fórmula
- [ ] Migración Alembic, no `create_all` en producción
- [ ] Único `(empresa_id, anio, mes)`
- [ ] POST de guardado persiste el resultado del servidor
- [ ] Router delgado y RBAC de escritura/lectura
- [ ] `pytest` en verde y docs de API y datos actualizados
