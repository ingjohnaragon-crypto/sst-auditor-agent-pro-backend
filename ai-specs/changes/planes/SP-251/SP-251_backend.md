# Plan de implementación backend: SP-251 Paramétricas normativas

## 1. Resumen

Épica que saca de constantes y JSON de semilla los valores que gobiernan la medición, y los guarda como parámetros con vigencia. El motor sigue calculando en el backend. El cliente no recalcula NP, NR ni el puntaje de la Resolución 0312.

Hoy esos valores están fijos:

- GTC 45: `ND_VALIDOS`, `NE_VALIDOS` y `NC_VALIDOS` en `src/domain/models/gtc45.py`; rangos de `interpretar_nr` en `evaluacion_riesgo.py`; aceptabilidad en `ACEPTABILIDAD_POR_INTERPRETACION`. `scripts/datos/catalogos_gtc45.json` solo alimenta `catalogos_referencia`.
- Resolución 0312: pesos en `estandares_minimos.valor_porcentual`; mapa en `scripts/datos/perfil_estandares_res312.json` (`TABLA_7`, `TABLA_21`, `TABLA_60`); `UMBRAL_PLAN_MEJORA = 85`. El ticket de SP-297 nombra el perfil 62; este plan versiona el mapa actual de 60 ítems.
- Indicadores: `FACTOR_NORMALIZACION_SST = 240000` y `SentidoMeta`. `ServicioIndicadoresSst` llama las fórmulas sin pasar el factor.

Este plan cubre:

1. **SP-295** — tablas, dominio y repositorios de parámetro y vigencia.
2. **SP-296** — semilla GTC 45 y motor que lee la vigencia. El preview Angular queda en el plan frontend.
3. **SP-297** — pesos, perfiles 7/21/60 y umbrales 0312 desde la vigencia.
4. **SP-298** — congelar el mapa de vigencias en autoevaluación, evaluación de riesgo y, en SP-301, período.
5. **SP-299** — API `/api/v1/parametricas` y permisos `parametricas.ver` / `parametricas.publicar`.
6. **SP-301** — factor y sentidos de meta desde la vigencia.

**Fuera de este plan:** la pantalla `/parametricas` (**SP-300**), el preview de la matriz, el umbral hardcodeado de `resultado-finalizacion` y el detalle de vigencia en Angular. Eso se planea en `sst-auditor-agent-pro-frontend`. Tampoco: reescribir NP = ND × NE ni NR = NP × NC, cambiar D1 (ND Bajo = 0), versionar clasificaciones de peligro o tipos de control, bitácora consultable ni recálculo masivo.

**No implementar SP-251 en una sola subtarea.** El código sale de `os-develop SP-251 <SUB>` en este orden: SP-295, SP-296, SP-297, SP-298, SP-299, SP-301. SP-300 espera a SP-299.

Ajuste respecto al enriquecimiento: cada norma tiene varios códigos (`gtc45.nd`, `gtc45.ne`, …). El congelado no puede ser un solo FK. Cada evaluación persiste un JSONB `{ codigo: vigencia_id }` con las vigencias usadas.

Stack activo: `python-fastapi` (Python 3.12 + FastAPI).

## Estimación de puntos de historia

<!-- STORY_POINTS:42 -->
- **HU total**: 42 (suma de Fibonacci del corte backend; la épica en Jira suma 50)
- **Justificación**: Confirma 8+8+8+5+8+5 de SP-295, SP-296, SP-297, SP-298, SP-299 y SP-301. Hay dos tablas nuevas, tres motores, congelado JSONB, catálogo de permisos y API de publicación. SP-300 (8) queda en el frontend. El preview de matriz y el umbral de la UI también van al frontend, sin restar puntos de backend porque el motor sigue siendo el grueso de SP-296 y SP-297.
- **Subtareas**:
  | Subtarea | Puntos | Nota |
  |---|---|---|
  | SP-295 | 8 | Dos tablas, invariantes de intervalo y repositorio |
  | SP-296 | 8 | Semilla GTC 45, motor y validación de sugerencias |
  | SP-297 | 8 | Pesos, mapa de perfiles, umbrales y motor 0312 |
  | SP-298 | 5 | JSONB de congelado, backfill y detalle |
  | SP-299 | 8 | Catálogo de permisos, API de consulta y publicación, impacto |
  | SP-301 | 5 | Factor, sentidos y congelado del período |
<!-- /STORY_POINTS -->

## 2. Contexto de arquitectura

- Stack activo: `python-fastapi` (Python 3.12 + FastAPI)
- Head Alembic actual: `b4c5d6e7f8a9`.
- Autorización: `requerir_permiso(codigo)`. Permisos en PostgreSQL, no en el JWT.
- Catálogo actual: once funcionalidades en `catalogo_accesos.py`. Falta `parametricas`.
- `EvaluacionRiesgo.crear` / `recalcular` importan constantes de `gtc45.py`. Columnas ND/NE/NC son `SmallInteger`, no enum cerrado.
- `Autoevaluacion.finalizar` usa `UMBRAL_PLAN_MEJORA`. `CalificacionEstandar.calificar` usa `estandar.valor_porcentual`.
- `cargar_mapa_perfil_estandares` está cacheado con `lru_cache`.
- `ServicioIndicadoresSst._calcular` no pasa `factor`.
- Errores: `DomainException` → `RespuestaError` (`codigo`, `mensaje`).
- Fechas de vigencia: `date`, sin hora.

| Capa | Archivos previstos |
|---|---|
| Domain | `parametro_normativo.py`, `vigencia_parametro.py`, `exceptions/parametricas.py`, `repositorio_parametro_normativo.py`; `gtc45.py`, `evaluacion_riesgo.py`, `autoevaluacion.py`; `motor_calificacion_res312.py`, `calculos_estadisticos_sst.py`, `validacion_sugerencia.py`; `codigos_permiso.py` |
| Application | `dto/parametricas.py`, `mappers/mapper_parametricas.py`, `servicio_parametricas.py`; `servicio_autoevaluaciones.py`, `servicio_matriz_riesgos.py`, `servicio_indicadores_sst.py`, `servicio_asistencia_riesgo.py`; DTOs de autoevaluación, matriz e indicadores |
| Infrastructure | `parametricas_orm.py`; repositorio SQLAlchemy; ORM de autoevaluación, evaluación de riesgo y período; `__init__.py`; migraciones; `semillas/catalogo_accesos.py`, `semilla_parametricas.py`; `scripts/sembrar_datos.py` |
| Presentation | `parametricas_router.py`, `dependencies/parametricas.py`; registro en `routers/__init__.py` |
| Docs | `api-spec.yml`, `data-model.md`, `docs/diagramas/diagrama_er_sst.dbml` |
| Tests | dominio de vigencias, motores, servicio de paramétricas, integración HTTP |

### Códigos y semilla

| Código | Valor de semilla |
|---|---|
| `gtc45.nd` | `{10, 6, 2, 0}` (D1) |
| `gtc45.ne` | `{4, 3, 2, 1}` |
| `gtc45.nc` | `{100, 60, 25, 10}` |
| `gtc45.bandas_np` | Muy Alto 24–40, Alto 10–20, Medio 6–8, Bajo 0–4 |
| `gtc45.umbrales_nr` | I 600–4000, II 150–500, III 40–120, IV 0–20 y el mapa de aceptabilidad actual |
| `res312.pesos` | numeral → peso de los 60 ítems; suma 100 |
| `res312.perfiles` | `TABLA_7`, `TABLA_21`, `TABLA_60` |
| `res312.umbrales` | crítico `< 60`, moderadamente aceptable `60–85`, aceptable `> 85`; `umbral_plan_mejora` = 85 |
| `indicadores.factor` | `240000` |
| `indicadores.sentidos_meta` | `MINIMIZAR`, `MAXIMIZAR` |

### Endpoints

Prefijo `/api/v1`.

Lectura para cálculo, sin `parametricas.ver`:

- `GET /parametricas/vigentes/{norma}` — `GTC45` con `matriz_riesgos.ver`, `RES312` con `diagnostico.ver`, `INDICADORES` con `indicadores.ver`.
- 200: `[{ codigo, norma_origen, vigencia_id, vigencia_desde, vigencia_hasta, valor }]`.

Administración:

- `GET /parametricas` y `GET /parametricas/{codigo}` — `parametricas.ver`
- `GET /parametricas/{codigo}/vigencias` y `GET /parametricas/{codigo}/vigencias/{vigencia_id}` — `parametricas.ver`
- `GET /parametricas/{codigo}/impacto` — `parametricas.ver`. Conteos de autoevaluaciones, evaluaciones de riesgo y períodos que conservarán la vigencia anterior.
- `POST /parametricas/{codigo}/vigencias` `{ vigencia_desde, valor }` → 201 — `parametricas.publicar`. Cierra la abierta el día anterior. No hay PATCH de valores.

`parametricas.publicar` no es reservado. La migración lo concede solo a `SUPERADMIN`.

### Mapeo de subtareas

| Clave | Resumen | Pasos de este plan |
|---|---|---|
| SP-295 | Modelar el parámetro normativo con vigencia | 0, 1, 2, 3, 8, 10 |
| SP-296 | Leer las escalas GTC 45 desde la paramétrica vigente | 4, 5, 8, 10 |
| SP-297 | Leer pesos y umbrales de la Resolución 0312 desde la paramétrica | 4, 5, 8, 10 |
| SP-298 | Congelar la versión de paramétrica en cada evaluación | 1, 5, 8, 10 |
| SP-299 | Publicar una vigencia nueva sin tocar la anterior | 4, 6, 7, 8, 9, 10 |
| SP-301 | Parametrizar el factor de indicadores SST | 4, 5, 8, 10 |

## 3. Pasos de implementación

### Paso 0: Rama

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SP-251-backend
```

Al empezar cada subtarea: `os-develop SP-251 <SUB>`.

### Paso 1 (SP-295 y SP-298): Migraciones

- Primera migración, `down_revision = "b4c5d6e7f8a9"`:
  - `parametros_normativos`: `id` UUID, `codigo` único, `norma_origen`, `nombre`, fechas.
  - `vigencias_parametro`: `id` UUID, `parametro_id`, `vigencia_desde`, `vigencia_hasta` nula si está abierta, `valor` JSONB, `publicada_por`, `publicada_en`, fechas. Único `(parametro_id, vigencia_desde)`. Índice por `codigo` vía join o índice en `parametros_normativos.codigo`.
- Segunda migración (SP-298), posterior a la semilla de vigencias:
  - `autoevaluaciones.vigencias_res312` JSONB nulo al inicio, luego NOT NULL tras backfill.
  - `evaluaciones_riesgo.vigencias_gtc45` JSONB, mismo criterio.
  - `periodos_indicador.vigencias_indicadores` JSONB (puede esperar a SP-301 si el período aún no congela; preferible crear la columna en SP-298 y llenarla en SP-301).
- Backfill: filas existentes reciben el mapa de la vigencia de semilla. No se recalcula puntaje, NP ni NR.
- `downgrade` en ambas.

### Paso 2 (SP-295): Dominio

- `ParametroNormativo`: `codigo` en minúsculas, snake_case con punto (`gtc45.nd`); `norma_origen` en `GTC45` | `RES312` | `INDICADORES`.
- `VigenciaParametro`: invariantes de intervalo; `vigencia_hasta` nula = abierta.
- No hay solape con otra vigencia del mismo parámetro. Como máximo una abierta.
- `esta_usada` verdadero si alguna autoevaluación finalizada, evaluación de riesgo o período referencia esa vigencia. Mutar `valor` lanza `VIGENCIA_EN_USO`.
- Publicar exige `vigencia_desde` posterior al de la vigencia abierta.
- Excepciones en `src/domain/exceptions/parametricas.py`.

### Paso 3 (SP-295): Repositorio

- Puerto: obtener por código, listar por norma, vigencia activa a una fecha, historial, guardar parámetro, publicar cerrando la anterior, consultar uso.
- Implementación SQLAlchemy. Publicar corre en una transacción con bloqueo de las filas del parámetro (`SELECT … FOR UPDATE`).
- El dominio no importa ORM. Registrar modelos en `__init__.py`.

### Paso 4 (SP-296, SP-297, SP-299, SP-301): Semilla y catálogo de permisos

- `semilla_parametricas.py`: crea los diez parámetros y su primera vigencia abierta con los valores de la tabla de semilla. Idempotente por `codigo`: no pisa una vigencia ya publicada.
- Sembrar de nuevo `catalogos_gtc45.json` o `perfil_estandares_res312.json` no cambia una vigencia publicada.
- Si no hay fila, los motores usan las constantes actuales como respaldo.
- SP-299: agregar `parametricas` (`ver`, `publicar`) al catálogo; constantes `PARAMETRICAS_VER` y `PARAMETRICAS_PUBLICAR`. Migración de datos: inserta funcionalidad y permisos, los concede a `SUPERADMIN`. No los concede a Administrador, Auditor SST ni Consulta. No son `reservado`.
- `scripts/sembrar_datos.py` carga la semilla de paramétricas.
- Documentar en `data-model.md` el procedimiento de un módulo nuevo (ya existe) y el de publicar una vigencia.

### Paso 5: Motores y congelado

**SP-296**

- `EvaluacionRiesgo.crear` y `recalcular` reciben escalas y umbrales de la vigencia activa. Dejan de usar `ND_VALIDOS` y compañía como fuente.
- `interpretar_nr` y el mapa de aceptabilidad leen la vigencia.
- `validar_sugerencia_valoracion` y `ServicioAsistenciaRiesgo` validan contra la misma vigencia.
- `ServicioMatrizRiesgos` carga la vigencia activa, calcula y persiste `vigencias_gtc45` (SP-298).

**SP-297**

- Al calificar, el peso sale de `res312.pesos` de la vigencia capturada. `CUMPLE` y `NO_APLICA` otorgan ese peso; `NO_CUMPLE` otorga 0.
- `resolver_perfil_estandares` y `numerales_no_aplican` leen `res312.perfiles`. Quitar el `lru_cache` como fuente en caliente.
- `requiere_plan_mejora` = `puntaje_total < umbral_plan_mejora` de la vigencia. Semilla: 85.
- `GET .../cumplimiento-phva` devuelve el umbral de esa autoevaluación.
- `estandares_minimos.valor_porcentual` puede seguir como catálogo de lectura.

**SP-298**

- Al crear la autoevaluación se guarda `vigencias_res312`. Calificar y finalizar usan ese mapa. Finalizar no lo sustituye.
- Una autoevaluación en curso conserva el mapa capturado al crearla.
- El detalle de autoevaluación y de matriz incluye el mapa y las fechas de cada vigencia.
- PDF de evaluación inicial y reporte ejecutivo siguen leyendo puntaje y derivados persistidos.

**SP-301**

- `ServicioIndicadoresSst` lee `indicadores.factor` y lo pasa a las funciones. El default 240000 solo aplica si no hay vigencia.
- `comparar_meta_anual` acepta solo los sentidos de la vigencia.
- Al guardar un período se persiste `vigencias_indicadores`. Las tasas guardadas no se recalculan.
- El cliente no envía el factor.

### Paso 6 (SP-299): API

- Router `parametricas_router.py`, DI en `dependencies/parametricas.py`, registro en `routers/__init__.py` con prefijo `/parametricas`.
- Routers delgados: DTO Pydantic, servicio, respuesta.
- `ServicioParametricas`: listar, obtener, historial, vigentes por norma, impacto, publicar.
- Validar el `valor` según el código (conjuntos, rangos, suma de pesos = 100, mapa de perfiles con fallback, factor positivo).
- Log de publicación: quién, código e id de vigencia. Sin secretos.

### Paso 7: Contrato de errores

Reutilizar el manejador global. Códigos nuevos:

| HTTP | Código |
|---|---|
| 403 | `ACCESO_DENEGADO` (existente) |
| 404 | `PARAMETRO_NO_ENCONTRADO`, `VIGENCIA_NO_ENCONTRADA` |
| 409 | `VIGENCIA_SOLAPADA`, `VIGENCIA_ABIERTA_DUPLICADA`, `VIGENCIA_EN_USO` |
| 422 | `VALOR_PARAMETRO_INVALIDO`, `VIGENCIA_DESDE_INVALIDA` |

ND/NE/NC fuera de vigencia siguen el error de dominio actual de GTC 45. Indicadores inválidos siguen `VALOR_ESTADISTICO_INVALIDO`.

### Paso 8: Pruebas

Unitarias (dominio sin FastAPI ni SQLAlchemy):

- Solape y segunda vigencia abierta se rechazan.
- Publicar cierra la anterior el día previo.
- Mutar vigencia en uso → `VIGENCIA_EN_USO`.
- Semilla: `crear(10, 4, 100)` → NP 40, NR 4000, I. ND = 0 → NR = 0 → IV.
- Cambiar JSON o constantes sin publicar no altera el cálculo.
- Autoevaluación nueva con semilla: mismo puntaje que hoy. Umbral 85.
- Publicar pesos nuevos no cambia `puntaje_total` finalizado.
- Indicadores sin fila: 240000. Factor vigente distinto: cálculo nuevo cambia; período guardado no.
- Sentido fuera de vigencia → error de dominio.

Integración HTTP:

- `POST .../vigencias` sin `parametricas.publicar` → 403; con permiso → 201.
- `GET /parametricas/vigentes/GTC45` con `matriz_riesgos.ver` → 200; sin él → 403.
- 404, 409 y 422 de paramétricas.
- Toda ruta nueva declara permiso (prueba de catálogo existente).
- Pruebas actuales de GTC 45, 0312 e indicadores siguen verdes.

Nombres: `test_should_do_something_when_condition`. Cobertura ≥ 90 %. TDD por subtarea.

### Paso 9: Permisos en routers existentes

- No cambiar la autorización de diagnóstico, matriz e indicadores, salvo las lecturas `GET /parametricas/vigentes/{norma}`.
- Actualizar la lista de excepciones de la prueba que recorre rutas si hace falta documentar las nuevas.

### Paso 10: Documentación

- `data-model.md`: tablas, JSONB de congelado, semilla, D1 se mantiene.
- `diagrama_er_sst.dbml`: tablas y columnas nuevas.
- `api-spec.yml`: rutas `/parametricas` y campos de vigencia en detalle de autoevaluación, matriz e indicadores.
- Enums ND/NE/NC del spec pasan a enteros validados por vigencia; documentar el respaldo de semilla.

## 4. Orden de implementación

1. Paso 0 — rama `feature/SP-251-backend`
2. Paso 1 — tablas (SP-295)
3. Paso 2 — dominio (SP-295)
4. Paso 3 — repositorio (SP-295)
5. Paso 4 — semilla GTC 45 (SP-296), luego 0312 (SP-297), factor (SP-301) y catálogo de permisos (SP-299)
6. Paso 5 — motores y congelado (SP-296, SP-297, SP-298, SP-301)
7. Paso 1 (segunda migración) — JSONB y backfill (SP-298)
8. Paso 6 — API (SP-299)
9. Paso 7 y 9 — errores y permisos
10. Paso 8 — pruebas (en cada subtarea)
11. Paso 10 — documentación

TDD: cada subtarea empieza por las pruebas que fallan.

## 5. Lista de verificación de pruebas

- [ ] `pytest` pasa con 0 fallos
- [ ] `pytest --cov --cov-report=html` muestra ≥ 90 %
- [ ] Migraciones suben y bajan
- [ ] Semilla idempotente; no pisa vigencias publicadas
- [ ] Con semilla, NP/NR y puntaje 0312 coinciden con hoy
- [ ] Publicar no recalcula evaluaciones cerradas ni períodos guardados
- [ ] Publicar sin `parametricas.publicar` responde 403
- [ ] Pruebas existentes de GTC 45, 0312, indicadores y accesos no se rompen

## 6. Referencia de herramientas

| Propósito | Comando |
|---|---|
| Build | `pip install -r requirements.txt` |
| Test | `pytest` |
| Run | `uvicorn main:app --reload` |
| Lint | `ruff check .` |
| Coverage | `pytest --cov --cov-report=html` |

## 7. Formato de respuesta de error

Contrato actual del backend (`RespuestaError`):

```json
{
  "codigo": "VIGENCIA_EN_USO",
  "mensaje": "La vigencia ya fue usada por una evaluación y no admite edición"
}
```

HTTP: 401 autenticación | 403 permiso | 404 no encontrado | 409 conflicto | 422 regla de negocio | 500 interno.

## 8. Dependencias

Ninguna librería nueva. JSONB ya está disponible en PostgreSQL y SQLAlchemy.

## 9. Notas

- El cálculo vive en el backend. El frontend de esta épica solo consume vigencias y publica.
- Sin caché de proceso de vigencias activas. El `lru_cache` del mapa 0312 deja de ser la fuente.
- Cloudflare R2 no cambia.
- No reimportar el CSV de épicas.
- Permisos por código. `parametricas.publicar` lo asigna el superadministrador desde accesos.
- Coordinar despliegue: SP-299 antes de la pantalla SP-300. El preview de matriz (frontend SP-296) espera `GET /parametricas/vigentes/GTC45`.

## 10. Lista de verificación de implementación

- [ ] Dominio sin FastAPI ni SQLAlchemy; invariantes en factorías y métodos
- [ ] Servicios con DTOs y repositorios; sin acceso crudo a BD
- [ ] Routers delgados; `Depends()` para DI
- [ ] Migraciones Alembic, no `create_all` en producción
- [ ] Publicar en transacción con bloqueo de filas
- [ ] Backfill sin recalcular puntajes ni NP/NR
- [ ] Documentación de modelo, API y DBML actualizada
- [ ] Cobertura ≥ 90 %
