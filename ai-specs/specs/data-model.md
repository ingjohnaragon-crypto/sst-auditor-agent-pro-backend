# Modelo de datos — SST Auditor Agent Pro

Este documento describe las entidades persistidas del backend. Se actualiza
en cada ticket que agregue o modifique el esquema.

## Fuente de referencia del dominio

El modelado de cualquier entidad SST debe partir de la referencia normativa
[`.sst-agent-document.md`](../../.sst-agent-document.md) (raíz del repo), que define:

- El ciclo **PHVA** y los componentes del SG-SST (política, objetivos, matriz
  legal, plan anual, COPASST, capacitación).
- La **gestión de peligros y riesgos (GTC 45)**: clasificación de actividades,
  identificación de peligros, cálculo del nivel de riesgo (`NR = NP × NC` con
  sus tablas de ND, NE y NC) y niveles de aceptabilidad.
- La **jerarquía de controles** (eliminación, sustitución, ingeniería,
  administrativos, EPP).
- Las **reglas normativas específicas** (Decreto 1072 de 2015, Resolución 312
  de 2019) con sus artículos y acciones exigidas al agente.

Las entidades, enumeraciones y rangos de valores (por ejemplo, los valores
válidos de ND/NE/NC o los niveles de riesgo I–IV) deben coincidir con las
tablas de ese documento.

---

## Entidad `Usuario`

Representa a un usuario del sistema con credenciales cifradas (nunca
contraseña en claro). El campo `rol` queda como dato heredado y puede ser
nulo. El acceso efectivo es la unión de los permisos de sus perfiles.

### Dominio

| Campo | Tipo | Notas |
|---|---|---|
| `id` | `UUID` | Identificador; `None` solo antes de persistir |
| `nombre_completo` | `str` | Obligatorio, no vacío |
| `correo` | `str` | Normalizado a minúsculas; formato validado en dominio |
| `hash_contrasena` | `str` | Hash bcrypt (costo 12); nunca expuesto en DTOs de respuesta |
| `rol` | `RolUsuario \| None` | Dato heredado; ver enum abajo |
| `activo` | `bool` | `false` impide login y refresh |
| `perfiles` | `tuple[PerfilAsignado, ...]` | Solo lectura; se carga desde persistencia |
| `permisos` | `frozenset[str]` | Unión de códigos; sin duplicados |
| `fecha_creacion` | `datetime` | UTC |
| `fecha_actualizacion` | `datetime` | UTC |

Factoría: `Usuario.crear(nombre_completo, correo, hash_contrasena, rol=None)`.
`tiene_permiso(codigo)` consulta el conjunto efectivo.

### Enum `RolUsuario`

| Valor | Uso |
|---|---|
| `ADMINISTRADOR` | Gestión de usuarios y configuración del sistema |
| `AUDITOR_SST` | Acceso a auditorías, información médica ocupacional e índices de siniestralidad |
| `CONSULTA` | Solo lectura de información no sensible |

### Tabla `usuarios` (PostgreSQL / Alembic)

Migración inicial: `alembic/versions/a1b2c3d4e5f6_crear_tabla_usuarios.py`.

| Columna | Tipo SQL | Restricciones |
|---|---|---|
| `id` | `UUID` | PK; generado en aplicación (`uuid4`) |
| `nombre_completo` | `VARCHAR(150)` | NOT NULL |
| `correo` | `VARCHAR(254)` | NOT NULL, UNIQUE (índice único), almacenado en minúsculas |
| `hash_contrasena` | `VARCHAR(72)` | NOT NULL |
| `rol` | `VARCHAR(30)` | NULL permitido; dato heredado (`ADMINISTRADOR` \| `AUDITOR_SST` \| `CONSULTA`) |
| `activo` | `BOOLEAN` | NOT NULL, default `true` |
| `fecha_creacion` | `TIMESTAMPTZ` | NOT NULL, `server_default=now()` |
| `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL, `server_default=now()`, `onupdate` |

El esquema de producción se aplica **solo** vía Alembic (`alembic upgrade head`).
`Base.metadata.create_all()` está reservado a pruebas de integración.

Migración de accesos: `alembic/versions/a3b4c5d6e7f8_crear_tablas_accesos.py`
(`usuarios.rol` pasa a nullable).

---

## Modelo de accesos (SP-288)

Funcionalidad, permiso y perfil. Las tablas puente no llevan UUID propio.

### `funcionalidades`

| Columna | Tipo | Restricciones |
|---|---|---|
| `codigo` | `VARCHAR(80)` | NOT NULL, UNIQUE, minúsculas y snake_case |
| `nombre` | `VARCHAR(150)` | NOT NULL |
| `orden` | `INTEGER` | NOT NULL |

### `permisos`

| Columna | Tipo | Restricciones |
|---|---|---|
| `funcionalidad_id` | `UUID` | FK a `funcionalidades` |
| `accion` | `VARCHAR(30)` | `ver`, `crear`, `editar`, `eliminar`, `finalizar`, `descargar`, `administrar` |
| `codigo` | `VARCHAR(120)` | NOT NULL, UNIQUE (`<funcionalidad>.<accion>`) |
| `reservado` | `BOOLEAN` | Solo `accesos.administrar` |

Único `(funcionalidad_id, accion)`.

### `perfiles`

| Columna | Tipo | Restricciones |
|---|---|---|
| `codigo` | `VARCHAR(80)` | NOT NULL, UNIQUE, inmutable |
| `nombre` | `VARCHAR(150)` | NOT NULL, único sin distinguir mayúsculas |
| `descripcion` | `VARCHAR(300)` | NULL |
| `es_sistema` | `BOOLEAN` | `SUPERADMIN` no se edita ni se borra |

### `perfil_permisos`

Clave compuesta `(perfil_id, permiso_id)`. `perfil_id` con `ON DELETE CASCADE`.

### `usuario_perfiles`

Clave compuesta `(usuario_id, perfil_id)`. Sin cascada. Índice por `perfil_id`.

### Catálogo inicial (SP-292)

La carga vive en `src/infrastructure/database/semillas/catalogo_accesos.py`.
Es idempotente por `codigo`: inserta lo que falta y actualiza nombre y orden.
Solo `accesos.administrar` queda `reservado`.

| Funcionalidad | Acciones |
|---|---|
| `inicio` | `ver`, `descargar` |
| `empresas` | `crear` |
| `diagnostico` | `ver`, `crear`, `editar`, `finalizar`, `descargar` |
| `evidencias` | `ver`, `crear`, `eliminar`, `descargar` |
| `planes_mejora` | `ver`, `crear`, `editar`, `eliminar` |
| `matriz_riesgos` | `ver`, `crear`, `editar`, `eliminar` |
| `archivos` | `ver`, `crear`, `eliminar`, `descargar` |
| `documentos` | `ver`, `editar`, `descargar` |
| `indicadores` | `ver`, `crear` |
| `consulta_normativa` | `ver` |
| `parametricas` | `ver`, `publicar` |
| `accesos` | `administrar` |

### Cómo agregar un módulo nuevo

1. Crear una migración de datos (no un condicional de rol).
2. Insertar la funcionalidad y sus permisos por `codigo`.
3. Conceder todos esos permisos a `SUPERADMIN`.
4. Indicar qué perfiles iniciales los reciben, solo si el perfil aún no tenía permisos propios.
5. Declarar el permiso en cada endpoint nuevo. El frontend lee el `ver` para el menú.

---

## Modelo de paramétricas normativas (SP-295, SP-296, SP-297, SP-298, SP-299, SP-301)

Parámetro con código estable y vigencias. SP-295 crea el modelo y la persistencia. SP-296 siembra GTC 45. SP-297 siembra la Resolución 0312 y hace que el motor lea la vigencia activa. SP-298 congela el mapa `{codigo: vigencia_id}` en cada evaluación. SP-301 siembra el factor y los sentidos de indicadores.

Semilla GTC 45 (`alembic/versions/d6e7f8a9b0c1_sembrar_parametricas_gtc45.py` y `semilla_parametricas.py`):

| Código | Valor inicial |
|---|---|
| `gtc45.nd` | `[10, 6, 2, 0]` (D1: Bajo = 0) |
| `gtc45.ne` | `[4, 3, 2, 1]` |
| `gtc45.nc` | `[100, 60, 25, 10]` |
| `gtc45.bandas_np` | Muy Alto 24–40, Alto 10–20, Medio 6–8, Bajo 0–4 |
| `gtc45.umbrales_nr` | I 600–4000, II 150–500, III 40–120, IV 0–20 y el mapa de aceptabilidad |

La vigencia inicial abre el `2012-01-01`. Sembrar de nuevo no pisa una vigencia ya publicada. `scripts/datos/catalogos_gtc45.json` sigue alimentando `catalogos_referencia` y deja de ser fuente del cálculo. Si falta alguna fila, el motor usa las constantes actuales.

`EvaluacionRiesgo.crear` / `recalcular` e `interpretar_nr` validan ND/NE/NC y los umbrales de NR contra esa vigencia. Al crear o recalcular se persiste `evaluaciones_riesgo.vigencias_gtc45`.

Semilla Resolución 0312 (`alembic/versions/e7f8a9b0c1d2_sembrar_parametricas_res312.py`):

| Código | Valor inicial |
|---|---|
| `res312.pesos` | numeral → `valor_porcentual` de los 60 ítems; suma 100 |
| `res312.perfiles` | `TABLA_7`, `TABLA_21`, `TABLA_60` y `orden_fases_phva` |
| `res312.umbrales` | crítico `< 60`, moderadamente aceptable `60–85`, aceptable `> 85`; `umbral_plan_mejora` = 85 |

La vigencia inicial abre el `2019-01-01`. Al calificar, `CUMPLE` y `NO_APLICA` otorgan el peso de `res312.pesos`. `requiere_plan_mejora` = `puntaje_total < umbral_plan_mejora`. `GET .../cumplimiento-phva` devuelve ese umbral. `estandares_minimos.valor_porcentual` y `perfil_estandares_res312.json` quedan como catálogo o respaldo si falta la fila. El `lru_cache` del mapa de perfiles deja de ser la fuente.

Al crear la autoevaluación se guarda `autoevaluaciones.vigencias_res312`. Calificar, finalizar y el cumplimiento PHVA usan ese mapa. Finalizar no lo sustituye. El detalle expone el mapa y las fechas de cada vigencia. El backfill asigna la vigencia de semilla a filas existentes y no recalcula puntajes ni NP/NR.

Semilla indicadores (`alembic/versions/a9b0c1d2e3f4_sembrar_parametricas_indicadores.py`):

| Código | Valor inicial |
|---|---|
| `indicadores.factor` | `240000` |
| `indicadores.sentidos_meta` | `MINIMIZAR`, `MAXIMIZAR` |

La vigencia inicial abre el `2015-05-26`. `ServicioIndicadoresSst` pasa el factor vigente a las fórmulas. Si no hay fila, usa 240000. `comparar_meta_anual` acepta solo los sentidos de la vigencia. Al guardar un período se persiste `vigencias_indicadores`. Las tasas guardadas no se recalculan. El cliente no envía el factor. El backfill de períodos existentes asigna el mapa de semilla y no recalcula tasas.

Migración: `alembic/versions/f8a9b0c1d2e3_congelar_vigencias_evaluacion.py`.

Publicar una vigencia (SP-299): insertar una vigencia nueva cierra la abierta el día anterior a `vigencia_desde`. No se edita el valor de una vigencia usada. El catálogo `parametricas` (`ver`, `publicar`) se inserta en `alembic/versions/b0c1d2e3f4a5_sembrar_catalogo_parametricas.py` y solo se concede a `SUPERADMIN`. `GET /api/v1/parametricas/vigentes/{norma}` usa el permiso `ver` del módulo que calcula.

### `parametros_normativos`

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `codigo` | `VARCHAR(80)` | NOT NULL, UNIQUE, forma `norma.clave` en minúsculas |
| `norma_origen` | `VARCHAR(20)` | NOT NULL (`GTC45` \| `RES312` \| `INDICADORES`) |
| `nombre` | `VARCHAR(150)` | NOT NULL |
| `fecha_creacion` / `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL |

Migración: `alembic/versions/c5d6e7f8a9b0_crear_tablas_parametricas.py`.

### `vigencias_parametro`

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `parametro_id` | `UUID` | NOT NULL, FK → `parametros_normativos.id` |
| `vigencia_desde` | `DATE` | NOT NULL |
| `vigencia_hasta` | `DATE` | NULL = vigencia abierta |
| `valor` | `JSONB` | NOT NULL |
| `publicada_por` | `UUID` | NULL, FK → `usuarios.id` |
| `publicada_en` | `TIMESTAMPTZ` | NOT NULL |
| `usada` | `BOOLEAN` | NOT NULL, default `false`. Si es `true`, el valor no se edita |
| `fecha_creacion` / `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL |

Único `(parametro_id, vigencia_desde)`. Índice único parcial: una sola fila con `vigencia_hasta` nula por parámetro. CHECK: `vigencia_hasta` nula o `>= vigencia_desde`.

Invariantes de dominio: no hay intervalos solapados del mismo parámetro; publicar cierra la vigencia abierta el día anterior a la nueva `vigencia_desde`.

---

## Modelo SST — diagrama Entidad-Relación (SP-142)

Modelo del dominio SST que sirve de **contrato para las migraciones Alembic y
entidades de dominio** de los tickets siguientes. Cubre los estándares mínimos
(Res. 312 de 2019), la gestión de peligros y riesgos (GTC 45:2012, anexos A y B)
y el ciclo PHVA, según la referencia normativa `.sst-agent-document.md`.

**Artefacto canónico del diagrama**: [`docs/diagramas/diagrama_er_sst.dbml`](../../docs/diagramas/diagrama_er_sst.dbml)
(fuente DBML, dbdiagram.io) con exportación en
[`docs/diagramas/diagrama_er_sst.svg`](../../docs/diagramas/diagrama_er_sst.svg).
Cualquier desviación futura del esquema debe pasar primero por actualizar el
DBML y este documento.

> **Estado de implementación (SP-145):** las tablas `procesos_actividades`,
> `peligros`, `evaluaciones_riesgo` y `controles_riesgo` están persistidas vía
> migración `d4e5f6a7b8c9_crear_tablas_matriz_gtc45.py` (FKs con `ON DELETE
> CASCADE` en la cadena proceso→peligro→evaluación→controles; `UNIQUE(peligro_id)`
> impone 1—1 peligro↔evaluación) y expuestas por la API REST bajo `/api/v1`
> (incluye `GET .../matriz-riesgos`). NP/NR/interpretación/aceptabilidad se
> calculan en dominio (Anexo A, decisión D1).
>
> **Estado de implementación (SP-144):** las tablas `empresas`, `autoevaluaciones` y
> `calificaciones_estandar` están persistidas vía migración
> `c3d4e5f6a7b8_crear_tablas_autoevaluacion.py` y expuestas por la API REST bajo
> `/api/v1`. El catálogo `estandares_minimos` / `catalogos_referencia` llegó en
> SP-143 (`b2c3d4e5f6a7`). El resto de entidades del ER (auditorías, hallazgos,
> planes de mejoramiento, etc.) sigue pendiente de tickets posteriores.

### Convenciones transversales

- PK `id UUID` generada en aplicación (`uuid4`) en toda entidad, igual que `usuarios`.
- `fecha_creacion` y `fecha_actualizacion` `TIMESTAMPTZ` en UTC en toda tabla.
- Nombres de tablas y columnas en snake_case y en español.
- Campos **derivados** (`nivel_probabilidad`, `nivel_riesgo`,
  `requiere_plan_mejora`) se calculan en dominio; nunca se aceptan del cliente.
- **Borrado lógico** en `evidencias` (`activo` + `fecha_eliminacion`), nunca
  borrado físico: conservación documental 20 años tras el cese laboral
  (D. 1072, Art. 2.2.4.6.13).
- Índices únicos: `empresas.nit`, `usuarios.correo`,
  `calificaciones_estandar (autoevaluacion_id, estandar_id)`,
  `estandares_minimos.numeral`.
- **Extensibilidad Res. 312**: `estandares_minimos` es un catálogo plano que
  soporta las tres tablas (7, 21 y 60 ítems) sin cambio de esquema; el
  subconjunto aplicable a cada empresa se resuelve por reglas de negocio a
  partir de `nivel_riesgo_arl` y `numero_trabajadores`.
- **Perfil Res. 0312 (SP-149)**: las reglas de matching (`min`/`max`
  trabajadores, riesgos, `fallback`) y el `orden_fases_phva` viven en
  `scripts/datos/perfil_estandares_res312.json`. El motor resuelve el código
  de perfil (p. ej. `TABLA_7`) sin un enum cerrado de tablas. Al finalizar,
  los no exigibles sin calificación reciben `NO_APLICA` con puntaje máximo.
  `GET .../cumplimiento-phva` agrega % y brecha por fase (preview en vivo).
  Ampliar la norma: editar el JSON; si aparece una fase nueva, añadirla también
  a `CicloPHVA` en dominio.
- **Exclusión de datos sensibles**: las historias clínicas NO se modelan — su
  custodia es exclusiva de la IPS (referencia §2.2). Solo se modelarían
  metadatos de evaluaciones ocupacionales si se requieren, sin contenido clínico.

### Enumeraciones

| Enum | Valores | Origen normativo |
|---|---|---|
| `nivel_riesgo_arl` | `I \| II \| III \| IV \| V` | Res. 312 (determina tabla de 7, 21 o 60 estándares) |
| `ciclo_phva` | `PLANEAR \| HACER \| VERIFICAR \| ACTUAR` | D. 1072 (ciclo de mejora continua) |
| `resultado_calificacion` | `CUMPLE \| NO_CUMPLE \| NO_APLICA` | Res. 312 (calificación por ítem) |
| `nivel_deficiencia` (ND) | `10 \| 6 \| 2 \| 0` | GTC 45, Anexo A, tabla A.1 — nivel «Bajo» = `0`, validado (decisión D1) |
| `nivel_exposicion` (NE) | `4 \| 3 \| 2 \| 1` | GTC 45, Anexo A |
| `nivel_consecuencia` (NC) | `100 \| 60 \| 25 \| 10` | GTC 45, Anexo A, tabla A.2 |
| `interpretacion_nr` | `I (600–4000) \| II (150–500) \| III (40–120) \| IV (≤ 20, incluye NR = 0)` | GTC 45, Anexo A, tabla A.3 — extensión del nivel IV a NR = 0 por decisión D1 |
| `aceptabilidad_riesgo` | `NO_ACEPTABLE \| ACEPTABLE_CON_CONTROL \| MEJORABLE \| ACEPTABLE` | GTC 45, Anexo A, tabla A.3 |
| `clasificacion_peligro` | `BIOLOGICO \| FISICO \| QUIMICO \| PSICOSOCIAL \| BIOMECANICO \| CONDICIONES_SEGURIDAD \| FENOMENOS_NATURALES` | GTC 45 (tabla de peligros) |
| `tipo_control` | `ELIMINACION \| SUSTITUCION \| INGENIERIA \| ADMINISTRATIVO \| EPP` | GTC 45 / D. 1072 (jerarquía de controles, Anexo B) |
| `origen_accion` | `AUTOEVALUACION \| AUDITORIA \| INVESTIGACION` | Referencia §4 |
| `tipo_accion` | `PREVENTIVA \| CORRECTIVA` | Referencia §4 |
| `estado_plan_mejoramiento` | `ABIERTO \| EN_EJECUCION \| CERRADO` | No normativo — validado en sesión (decisión D6) |
| `estado_accion_mejora` | `PENDIENTE \| EN_CURSO \| COMPLETADA \| VERIFICADA` | No normativo — validado en sesión (decisión D6) |
| `tipo_hallazgo` | `NO_CONFORMIDAD \| OBSERVACION \| OPORTUNIDAD_MEJORA` | No normativo — validado en sesión (decisión D6) |

El enum `RolUsuario` de la entidad existente `Usuario` se documenta arriba y no
se modifica en este modelo.

### Entidades

Todas incluyen `id UUID` (PK), `fecha_creacion` y `fecha_actualizacion`
(`TIMESTAMPTZ`, UTC); esas columnas no se repiten en las tablas siguientes.

#### `empresas` — Res. 312 de 2019

| Columna | Tipo | Restricciones |
|---|---|---|
| `razon_social` | `VARCHAR(200)` | NOT NULL |
| `nit` | `VARCHAR(20)` | NOT NULL, UNIQUE |
| `actividad_economica` | `VARCHAR(200)` | NOT NULL |
| `nivel_riesgo_arl` | `nivel_riesgo_arl` | NOT NULL |
| `numero_trabajadores` | `INTEGER` | NOT NULL, > 0 |

El nivel de riesgo ARL y el número de trabajadores determinan qué tabla de
estándares mínimos aplica (7, 21 o 60 ítems) — regla de negocio, no de esquema.

#### `estandares_minimos` — Res. 312 de 2019 (catálogo)

Catálogo plano de los **60** ítems del Anexo Técnico / Art. 27. Se siembra con
`poetry run python -m scripts.sembrar_estandares_minimos` (o el orquestador
`scripts.sembrar_datos`). Idempotente por `numeral`. Las tablas de 7 y 21 ítems
son subconjuntos de negocio, no seeds aparte.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `ciclo_phva` | `ciclo_phva` | NOT NULL (`PLANEAR \| HACER \| VERIFICAR \| ACTUAR`) |
| `numeral` | `VARCHAR(20)` | NOT NULL, UNIQUE (p. ej. `1.1.1`) |
| `descripcion` | `TEXT` | NOT NULL |
| `valor_porcentual` | `NUMERIC(5,2)` | NOT NULL (peso del ítem; suma 100) |
| `fecha_creacion` / `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL, `now()` |

#### `catalogos_referencia` — GTC 45 / enums de soporte

Catálogo de **referencia** (no entidad transaccional del ER de evaluación).
Soporta ND/NE/NC, interpretación NR, aceptabilidad, clasificación de peligro y
jerarquía de controles. ND «Bajo» = `0` (decisión D1). Seed:
`poetry run python -m scripts.sembrar_catalogos_gtc45`.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `tipo` | `VARCHAR(40)` | NOT NULL (p. ej. `NIVEL_DEFICIENCIA`, `TIPO_CONTROL`) |
| `codigo` | `VARCHAR(60)` | NOT NULL |
| `valor_numerico` | `INTEGER` | NULL (ND/NE/NC; null en enums cualitativos) |
| `etiqueta` | `VARCHAR(120)` | NOT NULL |
| `descripcion` | `TEXT` | NOT NULL |
| `orden` | `INTEGER` | NOT NULL, default 0 |
| `fecha_creacion` / `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL |

Unique: `(tipo, codigo)`.

#### `autoevaluaciones` — Res. 312 / D. 1072 (evaluación inicial)

| Columna | Tipo | Restricciones |
|---|---|---|
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` |
| `usuario_id` | `UUID` | NOT NULL, FK → `usuarios.id` (quien evalúa) |
| `fecha` | `DATE` | NOT NULL |
| `puntaje_total` | `NUMERIC(5,2)` | NULL mientras esté en curso |
| `requiere_plan_mejora` | `BOOLEAN` | NOT NULL, **derivado**: `puntaje_total < 85` |
| `vigencias_res312` | `JSONB` | NOT NULL, mapa `{codigo: vigencia_id}` capturado al crear |

Puntaje total < 85 % obliga a plan de mejoramiento con reporte a la ARL
(referencia §4).

#### `calificaciones_estandar` — Res. 312 (tabla intermedia N—N)

Tabla intermedia **nombrada** de la relación N—N
`autoevaluaciones ↔ estandares_minimos`.

| Columna | Tipo | Restricciones |
|---|---|---|
| `autoevaluacion_id` | `UUID` | NOT NULL, FK → `autoevaluaciones.id` |
| `estandar_id` | `UUID` | NOT NULL, FK → `estandares_minimos.id` |
| `resultado` | `resultado_calificacion` | NOT NULL |
| `puntaje` | `NUMERIC(5,2)` | NOT NULL (CUMPLE y NO_APLICA otorgan el valor del ítem; NO_CUMPLE otorga 0) |
| `observaciones` | `TEXT` | NULL |

Índice único: `(autoevaluacion_id, estandar_id)`.

#### `procesos_actividades` — GTC 45 §2.1 (paso 1)

| Columna | Tipo | Restricciones |
|---|---|---|
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` |
| `nombre` | `VARCHAR(150)` | NOT NULL |
| `es_rutinaria` | `BOOLEAN` | NOT NULL |
| `zona_lugar` | `VARCHAR(150)` | NULL |

#### `peligros` — GTC 45 §2.1 (paso 2)

| Columna | Tipo | Restricciones |
|---|---|---|
| `proceso_actividad_id` | `UUID` | NOT NULL, FK → `procesos_actividades.id` |
| `clasificacion` | `clasificacion_peligro` | NOT NULL |
| `descripcion` | `TEXT` | NOT NULL |
| `efectos_posibles` | `TEXT` | NULL |

#### `evaluaciones_riesgo` — GTC 45, Anexo A

| Columna | Tipo | Restricciones |
|---|---|---|
| `peligro_id` | `UUID` | NOT NULL, FK → `peligros.id`, **UNIQUE** (1—1 con el peligro) |
| `nivel_deficiencia` | `nivel_deficiencia` | NOT NULL, ND ∈ {10, 6, 2, 0} |
| `nivel_exposicion` | `nivel_exposicion` | NOT NULL, NE ∈ {4, 3, 2, 1} |
| `nivel_consecuencia` | `nivel_consecuencia` | NOT NULL, NC ∈ {100, 60, 25, 10} |
| `nivel_probabilidad` | `SMALLINT` | NOT NULL, **derivado**: `NP = ND × NE` (0–40; `0` cuando ND = 0 — decisión D1) |
| `nivel_riesgo` | `INTEGER` | NOT NULL, **derivado**: `NR = NP × NC` (0–4000; `0` cuando ND = 0 — decisión D1) |
| `interpretacion_nr` | `interpretacion_nr` | NOT NULL (I–IV; NR = 0 se interpreta como IV) |
| `aceptabilidad` | `aceptabilidad_riesgo` | NOT NULL |
| `vigencias_gtc45` | `JSONB` | NOT NULL, mapa `{codigo: vigencia_id}` capturado al crear o recalcular |

Interpretación de NP: Muy Alto (24–40), Alto (10–20), Medio (6–8), Bajo (0–4;
el `0` proviene de ND = 0, decisión D1).

#### `controles_riesgo` — GTC 45 / D. 1072 (jerarquía de controles)

| Columna | Tipo | Restricciones |
|---|---|---|
| `evaluacion_riesgo_id` | `UUID` | NOT NULL, FK → `evaluaciones_riesgo.id` |
| `tipo` | `tipo_control` | NOT NULL |
| `descripcion` | `TEXT` | NOT NULL |

#### `auditorias` — Referencia §3 (Verificar)

| Columna | Tipo | Restricciones |
|---|---|---|
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` |
| `auditor_id` | `UUID` | NOT NULL, FK → `usuarios.id` (rol `AUDITOR_SST`) |
| `fecha` | `DATE` | NOT NULL |
| `alcance` | `TEXT` | NOT NULL |

Auditoría anual interna, planificada con el COPASST.

#### `hallazgos` — Referencia §3

| Columna | Tipo | Restricciones |
|---|---|---|
| `auditoria_id` | `UUID` | NOT NULL, FK → `auditorias.id` |
| `tipo` | `tipo_hallazgo` | NOT NULL |
| `descripcion` | `TEXT` | NOT NULL |

#### `planes_mejoramiento` — SP-257 / Res. 312

Implementada en SP-257 (migración `a7b8c9d0e1f2`). Una autoevaluación finalizada
admite como máximo un plan. `estado` y `reportado_arl` no forman parte de esta
tabla. El alta no recalcula el umbral de 85: usa `requiere_plan_mejora` ya
persistido.

| Columna | Tipo | Restricciones |
|---|---|---|
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id`, índice. Copiado de la autoevaluación |
| `autoevaluacion_id` | `UUID` | NOT NULL, FK → `autoevaluaciones.id`, UNIQUE |

#### `actividades_cronograma` — SP-257

| Columna | Tipo | Restricciones |
|---|---|---|
| `plan_mejoramiento_id` | `UUID` | NOT NULL, FK → `planes_mejoramiento.id`, ON DELETE CASCADE, índice |
| `descripcion` | `TEXT` | NOT NULL |
| `responsable` | `VARCHAR(150)` | NOT NULL. Texto libre, no FK a `usuarios` |
| `indicador` | `VARCHAR(200)` | NOT NULL |

#### `meses_actividad` — SP-257

| Columna | Tipo | Restricciones |
|---|---|---|
| `actividad_id` | `UUID` | NOT NULL, FK → `actividades_cronograma.id`, ON DELETE CASCADE. Parte de la PK |
| `mes` | `SMALLINT` | NOT NULL, CHECK entre 1 y 12. Parte de la PK |

#### `acciones_mejora` — SP-260

Borrador generado desde calificaciones `NO_CUMPLE`. No es el cronograma.
`origen`, `tipo`, `fecha_limite`, `estado` y `responsable_id` siguen fuera.
`evidencias.accion_mejora_id` no se agrega en esta historia.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `plan_mejoramiento_id` | `UUID` | NOT NULL, FK → `planes_mejoramiento.id`, ON DELETE CASCADE, índice `ix_acciones_mejora_plan_id` |
| `estandar_minimo_id` | `UUID` | NOT NULL, FK → `estandares_minimos.id` |
| `ciclo_phva` | `VARCHAR(20)` | NOT NULL. Copiado del estándar al generar |
| `responsable_sugerido` | `VARCHAR(150)` | NULL. Texto, no FK a `usuarios` |

UNIQUE `(plan_mejoramiento_id, estandar_minimo_id)` con nombre
`uq_acciones_mejora_plan_estandar`.

#### `archivos_documentales` — SP-283 (repositorio documental de empresa)

Implementada en SP-283 (migración `c9d0e1f2a3b4`). Solo metadatos: el binario
vive en Cloudflare R2. La columna `clave_objeto` es la clave del objeto en el
bucket, **no** una ruta de disco. Borrado **físico** de la fila (a diferencia de
`evidencias`). Dos cargas con el mismo `nombre_original` generan dos
`clave_objeto` distintas. La orquestación «borrar fila + `eliminar` en R2» se
cablea en SP-284.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id`, índice |
| `nombre_original` | `VARCHAR(255)` | NOT NULL |
| `tipo_mime` | `VARCHAR(100)` | NOT NULL. Permitidos: `application/pdf`, `image/jpeg`, `image/png` |
| `tamano_bytes` | `INTEGER` | NOT NULL, > 0 y ≤ 10 MiB |
| `hash` | `CHAR(64)` / `VARCHAR(64)` | NOT NULL, SHA-256 hexadecimal del contenido |
| `clave_objeto` | `VARCHAR(500)` | NOT NULL, UNIQUE. Convención: `evidencias/{empresa_id}/{uuid}{ext}` |
| `usuario_id` | `UUID` | NOT NULL, FK → `usuarios.id` (quien cargó) |
| `fecha_carga` | `TIMESTAMPTZ` | NOT NULL |
| `fecha_creacion` / `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL |

#### `tipos_documento_sst` — SP-245 / SP-264 (catálogo PHVA)

Semilla idempotente de 10 tipos obligatorios por fase. Distinto del repositorio
libre `archivos_documentales`.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `codigo` | `VARCHAR(64)` | NOT NULL, UNIQUE (p. ej. `POLITICA_SST`) |
| `nombre` | `VARCHAR(255)` | NOT NULL |
| `fase` | `VARCHAR(20)` | NOT NULL: `PLANEAR`, `HACER`, `VERIFICAR`, `ACTUAR` |
| `descripcion` | `TEXT` | NOT NULL |
| `obligatorio` | `BOOLEAN` | NOT NULL, default `true` |
| `fecha_creacion` / `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL |

#### `documentos_empresa` — SP-245 / SP-265

Un vigente por `(empresa_id, tipo_id)`. Binario en R2 con clave
`documentos/{empresa_id}/{tipo_codigo}/{uuid}{ext}`. Estados:
`PENDIENTE` (vista sin fila), `CARGADO`, `REVISADO`.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` |
| `tipo_id` | `UUID` | NOT NULL, FK → `tipos_documento_sst.id` |
| `estado` | `VARCHAR(20)` | NOT NULL |
| `fecha_carga` | `TIMESTAMPTZ` | NULL mientras PENDIENTE |
| `nombre_original` / `tipo_mime` / `tamano_bytes` / `clave_objeto` | … | NULL mientras PENDIENTE |
| `usuario_id` | `UUID` | NULL, FK → `usuarios.id` |
| UNIQUE | `(empresa_id, tipo_id)` | `uq_documentos_empresa_empresa_tipo` |

#### `tipos_documento_estandar` — SP-245 / SP-268

Vínculo opcional tipo ↔ estándar mínimo Res. 0312. No copia el objeto R2.

| Columna | Tipo | Restricciones |
|---|---|---|
| `tipo_id` | `UUID` | PK compuesto, FK → `tipos_documento_sst.id` |
| `estandar_id` | `UUID` | PK compuesto, FK → `estandares_minimos.id` |

#### `evidencias` — D. 1072, Art. 2.2.4.6.13

Implementada en SP-151 (migración `e5f6a7b8c9d0`). Solo metadatos: el binario
no se persiste. `accion_mejora_id` sigue pendiente aunque SP-260 ya creó `acciones_mejora`;
por eso `calificacion_estandar_id` es NOT NULL en esta
historia y el CHECK «al menos una asociación» del ER todavía no se crea.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `calificacion_estandar_id` | `UUID` | NOT NULL, FK → `calificaciones_estandar.id`, índice |
| `usuario_id` | `UUID` | NOT NULL, FK → `usuarios.id` (quien carga; sale del Bearer) |
| `nombre_archivo` | `VARCHAR(255)` | NOT NULL |
| `tipo_mime` | `VARCHAR(100)` | NOT NULL. Permitidos: `application/pdf`, `image/jpeg`, `image/png` |
| `tamano_bytes` | `INTEGER` | NOT NULL, > 0 y ≤ 10 MiB |
| `ruta_almacenamiento` | `VARCHAR(500)` | NOT NULL, relativa, sin `..` ni esquema. En la carga multipart (SP-214) la genera el servidor. En producción los binarios viven en Cloudflare R2 (clave de objeto); `ALMACENAMIENTO_LOCAL_RAIZ` no es el destino de producción (SP-282) |
| `fecha_carga` | `TIMESTAMPTZ` | NOT NULL |
| `activo` | `BOOLEAN` | NOT NULL, default `true` (borrado lógico) |
| `fecha_eliminacion` | `TIMESTAMPTZ` | NULL mientras esté activa |

Nunca borrado físico (conservación 20 años tras el cese laboral).
`accion_mejora_id UUID NULL FK → acciones_mejora.id` se añadirá cuando exista
esa tabla.

#### `accesos_evidencia` — SP-152

Auditoría de cada canje con token válido. No guarda el token, la ruta ni el binario.
El archivo solo se lee si `ALMACENAMIENTO_LOCAL_RAIZ` contiene la ruta resuelta.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `evidencia_id` | `UUID` | NOT NULL, FK → `evidencias.id`, índice |
| `usuario_id` | `UUID` | NOT NULL, FK → `usuarios.id` |
| `resultado` | `VARCHAR(32)` | NOT NULL: `AUTORIZADO`, `ARCHIVO_NO_DISPONIBLE`, `DENEGADO` |
| `fecha` | `TIMESTAMPTZ` | NOT NULL |

#### `periodos_indicador` — SP-247

Un mes de accidentalidad por empresa. Las tasas, la proyección y la comparación
con la meta las calcula el servidor con el dominio existente; el cliente no las envía.
Unicidad `(empresa_id, anio, mes)`.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` ON DELETE CASCADE, índice |
| `anio` | `INTEGER` | NOT NULL |
| `mes` | `INTEGER` | NOT NULL, 1–12 |
| `numero_accidentes` | `INTEGER` | NOT NULL, ≥ 0 |
| `dias_incapacidad` | `INTEGER` | NOT NULL, ≥ 0 |
| `dias_cargados` | `INTEGER` | NOT NULL, ≥ 0 |
| `horas_trabajadas` | `NUMERIC(14,2)` | NOT NULL, > 0 |
| `periodos_transcurridos` | `INTEGER` | NOT NULL, > 0 y ≤ `periodos_totales` |
| `periodos_totales` | `INTEGER` | NOT NULL, default de cálculo 12 |
| `tasa_frecuencia` | `NUMERIC(14,2)` | NOT NULL, calculada |
| `tasa_severidad` | `NUMERIC(14,2)` | NOT NULL, calculada |
| `frecuencia_proyectada` | `NUMERIC(14,2)` | NOT NULL |
| `severidad_proyectada` | `NUMERIC(14,2)` | NOT NULL |
| `meta_frecuencia` | `NUMERIC(14,2)` | NOT NULL |
| `sentido_frecuencia` | `VARCHAR(20)` | NOT NULL: `MINIMIZAR`, `MAXIMIZAR` |
| `frecuencia_cumplida` | `BOOLEAN` | NOT NULL |
| `desviacion_absoluta_frecuencia` | `NUMERIC(14,2)` | NOT NULL |
| `desviacion_porcentual_frecuencia` | `NUMERIC(14,2)` | NULL si la meta es 0 |
| `meta_severidad` | `NUMERIC(14,2)` | NOT NULL |
| `sentido_severidad` | `VARCHAR(20)` | NOT NULL: `MINIMIZAR`, `MAXIMIZAR` |
| `severidad_cumplida` | `BOOLEAN` | NOT NULL |
| `desviacion_absoluta_severidad` | `NUMERIC(14,2)` | NOT NULL |
| `desviacion_porcentual_severidad` | `NUMERIC(14,2)` | NULL si la meta es 0 |
| `vigencias_indicadores` | `JSONB` | NULL si no hubo semilla; mapa `{codigo: vigencia_id}` capturado al guardar |
| `fecha_creacion` | `TIMESTAMPTZ` | NOT NULL |
| `fecha_actualizacion` | `TIMESTAMPTZ` | NOT NULL |

`UNIQUE (empresa_id, anio, mes)` — `uq_periodos_indicador_empresa_periodo`.

#### `solicitudes_sugerencia` — SP-248

Auditoría de quién pidió una sugerencia de valoración o de controles. No guarda
la clave del modelo, el prompt ni el cuerpo crudo del proveedor.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `usuario_id` | `UUID` | NOT NULL, FK → `usuarios.id`, índice |
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` ON DELETE CASCADE, índice |
| `peligro_id` | `UUID` | NULL, FK → `peligros.id` ON DELETE SET NULL |
| `evaluacion_id` | `UUID` | NULL, FK → `evaluaciones_riesgo.id` ON DELETE SET NULL |
| `tipo` | `VARCHAR(20)` | NOT NULL: `VALORACION`, `CONTROLES` |
| `fecha_creacion` | `TIMESTAMPTZ` | NOT NULL |

#### `consultas_normativas` — SP-248

Conversación de consulta normativa asociada al usuario y a la empresa. No
escribe matriz ni diagnóstico.

| Columna | Tipo | Restricciones |
|---|---|---|
| `id` | `UUID` | PK |
| `usuario_id` | `UUID` | NOT NULL, FK → `usuarios.id`, índice |
| `empresa_id` | `UUID` | NOT NULL, FK → `empresas.id` ON DELETE CASCADE, índice |
| `pregunta` | `TEXT` | NOT NULL |
| `respuesta` | `TEXT` | NOT NULL |
| `fecha_creacion` | `TIMESTAMPTZ` | NOT NULL |

### Relaciones (cardinalidad)

| Relación | Cardinalidad |
|---|---|
| `empresas` → `autoevaluaciones` | 1—N |
| `empresas` → `periodos_indicador` | 1—N (SP-247, único por año y mes) |
| `empresas` → `solicitudes_sugerencia` | 1—N (SP-248) |
| `empresas` → `consultas_normativas` | 1—N (SP-248) |
| `usuarios` → `solicitudes_sugerencia` | 1—N (SP-248) |
| `usuarios` → `consultas_normativas` | 1—N (SP-248) |
| `empresas` → `archivos_documentales` | 1—N |
| `empresas` → `documentos_empresa` | 1—N (SP-245) |
| `tipos_documento_sst` → `documentos_empresa` | 1—N |
| `tipos_documento_sst` ↔ `estandares_minimos` | N—N vía `tipos_documento_estandar` |
| `empresas` → `procesos_actividades` | 1—N |
| `empresas` → `auditorias` | 1—N |
| `empresas` → `planes_mejoramiento` | 1—N |
| `autoevaluaciones` ↔ `estandares_minimos` | N—N vía `calificaciones_estandar` (tabla intermedia nombrada) |
| `procesos_actividades` → `peligros` | 1—N |
| `peligros` → `evaluaciones_riesgo` | 1—1 (`UNIQUE peligro_id`) |
| `evaluaciones_riesgo` → `controles_riesgo` | 1—N |
| `auditorias` → `hallazgos` | 1—N |
| `autoevaluaciones` → `planes_mejoramiento` | 1—0..1 (`autoevaluacion_id` NOT NULL y UNIQUE, SP-257) |
| `planes_mejoramiento` → `actividades_cronograma` | 1—N |
| `actividades_cronograma` → `meses_actividad` | 1—N |
| `planes_mejoramiento` → `acciones_mejora` | 1—N (SP-260) |
| `calificaciones_estandar` → `evidencias` | 1—N (`calificacion_estandar_id` NOT NULL en SP-151) |
| `evidencias` → `accesos_evidencia` | 1—N |
| `acciones_mejora` → `evidencias` | 1—N (FK opcional) |
| `usuarios` → `autoevaluaciones` | 1—N (evaluador) |
| `usuarios` → `evidencias` | 1—N (quien carga) |
| `usuarios` → `auditorias` | 1—N (auditor) |
| `usuarios` → `acciones_mejora` | Pendiente. SP-260 guarda `responsable_sugerido` como texto |

`usuarios` participa en el modelo **sin modificarse**: cualquier cambio sobre
esa entidad sería un ticket aparte.

### Decisiones de validación (acta — SP-183)

**Estado: VALIDADO.** Sesión de validación realizada el **2026-07-17** con el
responsable de SST del proyecto, usando la exportación SVG del diagrama
(SP-182). Los seis puntos de la agenda fueron revisados y confirmados; el
único punto con decisión explícita de valor fue D1 (ND «Bajo» = `0`). El
diagrama DBML y esta especificación reflejan el modelo final validado.

| # | Punto de agenda | Propuesta llevada a la sesión | Decisión final |
|---|---|---|---|
| D1 | ND nivel «Bajo»: la tabla A.1 de GTC 45 no le asigna valor («—»), pero el ticket define ND ∈ {10, 6, 2, 0} | Modelar `0` como convención de aplicación (opción a), documentado en el enum; alternativa: columna anulable (opción b) | **Confirmada la opción a (2026-07-17): el nivel «Bajo» toma el valor `0`.** La columna `nivel_deficiencia` permanece `NOT NULL`; con ND = 0, NP = ND × NE = 0 y NR = 0, lo que ubica el riesgo en aceptabilidad «Aceptable» sin ramas especiales en el dominio. Se descarta la opción b (columna anulable) |
| D2 | Cobertura del catálogo de estándares (tablas de 7, 21 y 60 ítems) y umbral del 85 % | Catálogo plano `estandares_minimos` + `requiere_plan_mejora` derivado de `puntaje_total < 85` | **Confirmada sin cambios (2026-07-17)** |
| D3 | Valores/rangos ND, NE, NC y niveles I–IV vs. práctica real del auditor | Valores exactos de los anexos A.1–A.3 de la referencia | **Confirmada sin cambios (2026-07-17)**; coincide con la práctica del auditor |
| D4 | Tipos y asociaciones de evidencias | Metadatos de archivo + FKs opcionales a `calificaciones_estandar` y `acciones_mejora` (al menos una presente); borrado lógico | **Confirmada sin cambios (2026-07-17)** |
| D5 | Exclusión de historias clínicas | No se persisten; custodia exclusiva de la IPS (referencia §2.2) | **Confirmada sin cambios (2026-07-17)** |
| D6 | Ciclo de vida de la autoevaluación (¿una por año por empresa?, ¿se versiona?) y enums de estado propuestos (`estado_plan_mejoramiento`, `estado_accion_mejora`, `tipo_hallazgo`) | Múltiples autoevaluaciones por empresa (histórico por `fecha`), sin versionado; enums de estado propuestos no normativos | **Confirmada sin cambios (2026-07-17)**: múltiples autoevaluaciones por empresa, sin versionado |
