# Plan de implementación backend: SP-250 Roles perfiles y superadministrador

## 1. Resumen

Épica que reemplaza la autorización por rol fijo (`ADMINISTRADOR`, `AUDITOR_SST`, `CONSULTA`) por autorización basada en permisos. El login JWT de SP-140 se mantiene. Los permisos se leen de PostgreSQL en cada petición y **no** viajan dentro del JWT, de modo que quitar un permiso aplica en la siguiente petición con el mismo token.

Hoy el backend solo distingue lectura y escritura: `requerir_rol_escritor` rechaza a `CONSULTA`, y `ADMINISTRADOR` y `AUDITOR_SST` pueden hacer lo mismo. `requerir_roles` existe en `autenticacion.py` pero ningún router de negocio lo usa. `ServicioDescargaEvidencia._es_escritor` compara `usuario.rol != RolUsuario.CONSULTA`. No hay API de usuarios ni de perfiles.

Este plan cubre el modelo, el catálogo, la semilla, la autorización del API y la administración:

1. **SP-288** — tablas, dominio y repositorios. No cambia la autorización vigente.
2. **SP-292** — catálogo de las once funcionalidades ya lanzadas, carga idempotente.
3. **SP-289** — perfiles sembrados equivalentes a los roles actuales y asignación de usuarios.
4. **SP-290** — cada endpoint de negocio declara un código de permiso. `/auth/yo` agrega `perfiles` y `permisos` y conserva `rol`.
5. **SP-291** — API `/api/v1/accesos/*` protegida con `accesos.administrar`.

**Fuera de este plan:** la directiva, el guard y el menú (**SP-294**) y la pantalla de accesos (**SP-293**). Esas subtareas se planean e implementan en `sst-auditor-agent-pro-frontend`. Tampoco: acceso por empresa, recuperación de contraseña por correo, inicio de sesión con terceros, bitácora consultable ni creación de funcionalidades desde la pantalla.

**No implementar SP-250 en una sola subtarea.** El código sale de `os-develop SP-250 <SUB>` en este orden: SP-288, SP-292, SP-289, SP-290, SP-291. SP-289 y SP-290 se despliegan juntos. Entre el despliegue de SP-290 y el de SP-294, el backend mantiene `rol` en `/auth/yo`.

Stack activo: `python-fastapi` (Python 3.12 + FastAPI).

## Estimación de puntos de historia

<!-- STORY_POINTS:30 -->
- **HU total**: 30 (suma de Fibonacci del corte backend; la épica en Jira suma 46)
- **Justificación**: Confirma 8+3+3+8+8 de SP-288, SP-292, SP-289, SP-290 y SP-291. Hay cinco tablas, reglas de dominio, catálogo, semilla, unos sesenta endpoints y diez rutas de administración con protección del último superadministrador. SP-294 (8) y SP-293 (8) quedan en el frontend.
- **Subtareas**:
  | Subtarea | Puntos | Nota |
  |---|---|---|
  | SP-288 | 8 | Cinco tablas, reglas de dominio y repositorios |
  | SP-292 | 3 | Catálogo, carga idempotente y procedimiento de extensión |
  | SP-289 | 3 | Semilla de perfiles, asignación de usuarios y script de arranque |
  | SP-290 | 8 | Unos sesenta endpoints, canje de descargas y fixtures |
  | SP-291 | 8 | Diez endpoints, dos servicios y último superadministrador |
<!-- /STORY_POINTS -->

## 2. Contexto de arquitectura

- Stack activo: `python-fastapi` (Python 3.12 + FastAPI)
- Head Alembic actual: `f2a3b4c5d6e7`.
- Dominio actual: `Usuario.rol` es `RolUsuario` obligatorio. `UsuarioORM.rol` es `String(30)` no nulo. `TokensJWT.emitir_token_acceso` escribe el claim `rol`.
- Autorización actual: `obtener_usuario_actual` carga el usuario; `requerir_rol_escritor` en `autoevaluacion.py`; GET de negocio usan `obtener_usuario_actual`.
- Errores: `DomainException` → `RespuestaError` (`codigo`, `mensaje`). 401 `TOKEN_INVALIDO`; 403 `ACCESO_DENEGADO` (`AccesoDenegadoError`) o `PERMISOS_INSUFICIENTES`.
- Head de fixtures: `tests/integration/conftest.py` crea usuarios por rol y no siembra catálogo de accesos.
- Conceptos: funcionalidad (`diagnostico`), permiso (`diagnostico.editar`), perfil (conjunto de permisos), acceso efectivo (unión; sin permisos negativos).
- `accesos.administrar` pertenece solo a `SUPERADMIN`. Siempre debe quedar al menos un usuario activo con ese perfil.
- Los usuarios no se borran. Se desactivan.
- El primer superadministrador es `ADMIN_INICIAL_CORREO`. Los demás administradores conservan el perfil Administrador.

| Capa | Archivos previstos |
|---|---|
| Domain | `funcionalidad.py`, `permiso.py`, `perfil.py`; `usuario.py`; `exceptions/accesos.py`; `repositorio_perfil.py`, `repositorio_permiso.py`; `repositorio_usuario.py` |
| Application | `dto/accesos.py`, `mappers/mapper_accesos.py`; `servicio_gestion_usuarios.py`, `servicio_perfiles.py`; `respuesta_usuario.py`, `mapper_usuario.py`, `servicio_descarga_evidencia.py` |
| Infrastructure | `accesos_orm.py`; repositorios SQLAlchemy; `usuario_orm.py`, `__init__.py`; `tokens_jwt.py`; dos migraciones; `semillas/catalogo_accesos.py`; `scripts/crear_usuario_admin.py`, `sembrar_datos.py` |
| Presentation | `accesos_router.py`, `dependencies/accesos.py`; `autenticacion.py`, `autoevaluacion.py`; routers protegidos; registro en `routers/__init__.py` |
| Docs | `api-spec.yml`, `data-model.md`, `docs/diagramas/diagrama_er_sst.dbml` |
| Tests | unitarios de dominio, semilla, `requerir_permiso` y servicios; integración de accesos y de rutas sin permiso declarado |

### Catálogo de permisos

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
| `accesos` | `administrar` (`reservado`) |

### Sesión y administración

Prefijo `/api/v1`.

- `GET /auth/yo` agrega `perfiles: [{ id, codigo, nombre }]` y `permisos: [codigo]`, ordenados alfabéticamente. Conserva `id`, `nombre_completo`, `correo` y `rol` (este último puede ser nulo).
- Administración, toda con `accesos.administrar`:
  - `GET /accesos/funcionalidades` → `[{ codigo, nombre, permisos: [{ codigo, accion, reservado }] }]`
  - `GET /accesos/usuarios` → lista de usuarios
  - `POST /accesos/usuarios` `{ nombre_completo, correo, contrasena, perfil_ids }` → 201
  - `PATCH /accesos/usuarios/{id}` `{ nombre_completo?, correo?, activo?, contrasena? }`
  - `PUT /accesos/usuarios/{id}/perfiles` `{ perfil_ids }`
  - `GET /accesos/perfiles` → lista de perfiles
  - `POST /accesos/perfiles` `{ nombre, descripcion?, permisos: [codigo] }` → 201
  - `PATCH /accesos/perfiles/{id}` `{ nombre?, descripcion? }`
  - `PUT /accesos/perfiles/{id}/permisos` `{ permisos: [codigo] }`
  - `DELETE /accesos/perfiles/{id}` → 204
- Usuario: `{ id, nombre_completo, correo, activo, perfiles: [{ id, codigo, nombre }], fecha_creacion }`
- Perfil: `{ id, codigo, nombre, descripcion, es_sistema, permisos: [codigo], total_usuarios }`

### Mapeo de subtareas

| Clave | Resumen | Pasos de este plan |
|---|---|---|
| SP-288 | Modelar funcionalidades, permisos y perfiles | 0, 1, 2, 3, 8, 10 |
| SP-292 | Registrar las funcionalidades ya lanzadas | 4, 8, 10 |
| SP-289 | Sembrar perfiles equivalentes a los roles actuales | 4, 5, 8, 10 |
| SP-290 | Autorizar el API por código de permiso | 6, 8, 9, 10 |
| SP-291 | Publicar API de usuarios y perfiles | 7, 8, 9, 10 |

## 3. Pasos de implementación

### Paso 0: Rama

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SP-250-backend
```

Al empezar cada subtarea: `os-develop SP-250 <SUB>`.

### Paso 1 (SP-288): Migración de tablas de accesos

- Archivo nuevo en `alembic/versions/` con `down_revision = "f2a3b4c5d6e7"`.
- Tablas con `id` UUID y fechas de creación y actualización, salvo las puente (clave compuesta):
  - `funcionalidades`: `codigo` único, `nombre`, `orden`.
  - `permisos`: `funcionalidad_id`, `accion`, `codigo` único, `reservado`. Único `(funcionalidad_id, accion)`.
  - `perfiles`: `codigo` único e inmutable, `nombre` único sin distinguir mayúsculas, `descripcion`, `es_sistema`.
  - `perfil_permisos`: `perfil_id` con cascada y `permiso_id`.
  - `usuario_perfiles`: `usuario_id` y `perfil_id` sin cascada, índice por `perfil_id`.
- `usuarios.rol` pasa a nullable. Queda solo como dato heredado.
- `downgrade` restaura `rol` no nulo solo si todas las filas tienen valor; documentar el riesgo si ya hay usuarios sin rol.

### Paso 2 (SP-288): Dominio

- `Funcionalidad`, `Permiso` y `Perfil` como dataclasses. Código de permiso: `<funcionalidad>.<accion>`, minúsculas y snake_case.
- Acciones: `ver`, `crear`, `editar`, `eliminar`, `finalizar`, `descargar`, `administrar`. Esta última se reserva para `accesos.administrar`.
- Constantes de códigos de permiso en el dominio.
- `Perfil.reemplazar_permisos`: exige el `ver` de cada funcionalidad que lo tenga (`PERMISO_VER_REQUERIDO`); rechaza permisos reservados en perfiles comunes (`PERMISO_RESERVADO`); rechaza códigos desconocidos (`PERMISO_DESCONOCIDO`).
- Perfil `es_sistema`: no se edita, no cambia de permisos y no se borra (`PERFIL_DE_SISTEMA`).
- `Usuario`: `rol: RolUsuario | None`; `permisos` y `perfiles` de solo lectura; `tiene_permiso(codigo)`. La unión de dos perfiles no repite códigos. Un usuario sin perfiles no tiene permisos.
- `Usuario.crear` admite `rol` opcional. Los usuarios nuevos de la API de accesos nacen con `rol=None`.
- Excepciones en `src/domain/exceptions/accesos.py` con `code` y `http_status` del contrato.

### Paso 3 (SP-288): Persistencia y repositorios

- ORM en `src/infrastructure/database/modelos/accesos_orm.py`. Registrar en `__init__.py`.
- `UsuarioORM.rol` nullable. El mapper de `RepositorioUsuarioSQLAlchemy` admite `rol` nulo.
- `TokensJWT` admite rol nulo: si `usuario.rol` es `None`, el claim `rol` se omite o va nulo. Los permisos **no** se escriben en el JWT.
- Puertos: buscar y listar perfiles, guardar, borrar, contar usuarios de un perfil, reemplazar los perfiles de un usuario, obtener permisos efectivos (una consulta, sin caché entre peticiones).
- Implementaciones SQLAlchemy. El dominio no importa ORM.

### Paso 4 (SP-292 y SP-289): Catálogo, semilla y migración de datos

- Catálogo en `src/infrastructure/database/semillas/catalogo_accesos.py`. Once funcionalidades y las acciones de la épica. Solo `accesos.administrar` es `reservado`.
- Carga idempotente por `codigo`: inserta lo que falta y actualiza nombre y orden. Ejecutarla dos veces deja el mismo número de filas.
- Segunda migración de datos, posterior a la de tablas: carga el catálogo, crea los perfiles y asigna usuarios. Así ningún despliegue queda con usuarios sin perfil.
- Perfiles:
  - `SUPERADMIN` (Superadministrador): de sistema, todos los permisos.
  - `ADMINISTRADOR` y `AUDITOR_SST`: todos excepto `accesos.administrar`. Hoy ambos roles tienen el mismo acceso.
  - `CONSULTA`: todos los `ver`, más `inicio.descargar`, `diagnostico.descargar`, `archivos.descargar` y `documentos.descargar`. Sin `evidencias.descargar`.
- Cada usuario recibe el perfil cuyo código coincide con su `rol`. No se toca `hash_contrasena`.
- Los permisos iniciales de un perfil se asignan solo cuando el perfil se crea. Repetir la semilla no restaura permisos que el superadministrador quitó.
- Administrador, Auditor SST y Consulta son editables.
- `scripts/crear_usuario_admin.py`: asigna `SUPERADMIN` al usuario de `ADMIN_INICIAL_CORREO`, exista o se cree, solo si no hay otro superadministrador activo. Si ese usuario existe pero está inactivo, el script termina con error. Ninguna migración contiene correos ni contraseñas.
- `scripts/sembrar_datos.py` deja un superadministrador activo tras ejecutarse con `ADMIN_INICIAL_*`.
- Documentar en `data-model.md` el procedimiento para un módulo futuro: migración de datos que agrega funcionalidad y permisos, los concede a `SUPERADMIN` e indica qué perfiles iniciales los reciben.

### Paso 5 (SP-289): Conservar el acceso de hoy

- Tras migrar, un auditor sigue pudiendo calificar y un usuario de consulta sigue sin escribir, con la misma contraseña.
- `CONSULTA` no recibe permisos de escritura ni `evidencias.descargar`.
- Las pruebas de autenticación existentes siguen pasando en SP-288; en SP-289 las fixtures asignan el perfil equivalente.

### Paso 6 (SP-290): Autorización por código de permiso

- `obtener_usuario_actual` carga permisos y perfiles vigentes desde la base, en una sola consulta, sin caché entre peticiones.
- `requerir_permiso(codigo)` reemplaza a `requerir_rol_escritor` y `requerir_roles`. Sin el código → 403 `ACCESO_DENEGADO`.
- Un usuario con `SUPERADMIN` siempre supera `requerir_permiso("accesos.administrar")`.
- Asignación por endpoint (regla general: GET → `ver`, POST → `crear`, PUT/PATCH → `editar`, DELETE → `eliminar`), con estas excepciones:

| Ruta | Permiso |
|---|---|
| `POST /autoevaluaciones/{id}/finalizar` | `diagnostico.finalizar` |
| `GET /estandares-minimos` | `diagnostico.ver` |
| `GET /catalogo-documentos` | `documentos.ver` |
| `GET /empresas/{id}/resumen-ejecutivo` | `inicio.ver` |
| `GET /empresas/{id}/reporte-ejecutivo` | `inicio.descargar` |
| `GET /autoevaluaciones/{id}/reporte-evaluacion-inicial` | `diagnostico.descargar` |
| `GET /empresas/{id}/acta-copasst` | `documentos.descargar` |
| `POST /evidencias/{id}/enlace-descarga` y `GET /descargas/evidencias` | `evidencias.descargar` (el canje vuelve a comprobar) |
| `GET /empresas/{id}/archivos/{archivo_id}` | `archivos.descargar` |
| `GET /empresas/{id}/documentos/{tipo_id}/archivo` | `documentos.descargar` |
| `POST /peligros/{id}/sugerencias/valoracion` | `matriz_riesgos.editar` |
| `POST /evaluaciones-riesgo/{id}/sugerencias/controles` | `matriz_riesgos.crear` |
| `POST /empresas/{id}/indicadores/calcular` | `indicadores.crear` |
| `POST /empresas/{id}/documentos/{tipo_id}/archivo` | `documentos.editar` |
| `POST /empresas/{id}/consultas-normativas` | `consulta_normativa.ver` |
| `POST /empresas` | `empresas.crear` |
| `GET /empresas` y `GET /empresas/{id}` | cualquier usuario autenticado (selector de empresa) |

- `/auth/login`, `/auth/refresh`, `/health` y `/ping` no cambian.
- `/auth/yo` agrega `perfiles` y `permisos`. Conserva `rol`.
- `ServicioDescargaEvidencia` deja de comparar `RolUsuario`. Comprueba `evidencias.descargar` al emitir y al canjear. Un enlace emitido antes de retirar el permiso responde 403 al canjearse.
- Recorrer los catorce routers de negocio: `empresas`, `autoevaluaciones`, `estandares`, `evidencias`, `matriz_riesgos`, `asistencia_riesgo`, `planes_mejora`, `acciones_mejora`, `archivos_documentales`, `catalogo_documentos`, `documentos_empresa`, `indicadores`, `resumen_ejecutivo`, `reportes`.
- Quitar usos de `requerir_rol_escritor`, `requerir_roles` y comparaciones con `RolUsuario` para autorizar. `RolUsuario` puede permanecer como dato heredado.
- Fixtures de integración: sembrar catálogo y perfiles; cada usuario de prueba recibe el perfil equivalente a su rol.
- Prueba de integración: toda ruta de negocio declara un permiso del catálogo, salvo `/auth/*`, `/health`, `/ping`, `GET /empresas`, `GET /empresas/{id}` y `GET /auth/yo`. Un endpoint de negocio sin permiso declarado hace fallar las pruebas.

### Paso 7 (SP-291): API de usuarios y perfiles

- Router `src/presentation/routers/accesos_router.py` y DI en `dependencies/accesos.py`. Registrar en `routers/__init__.py` con prefijo `/accesos`.
- Todas las rutas exigen `accesos.administrar`. Auditor SST y Administrador reciben 403.
- `ServicioGestionUsuarios` y `ServicioPerfiles`. Routers delgados: DTO, servicio, respuesta.
- Alta de usuario: al menos un perfil y contraseña inicial (`SecretStr`). Longitud mínima actual y máximo 72 bytes de bcrypt. Hash existente. Ni la contraseña ni el hash aparecen en respuestas o logs.
- `PATCH` permite restablecer la contraseña. Desactivar corta el acceso en la siguiente petición (`obtener_usuario_actual` ya rechaza inactivos).
- El `codigo` de un perfil nuevo se deriva del nombre y no cambia al renombrarlo.
- Los `PUT` de perfiles de usuario y de permisos reemplazan el conjunto completo en una transacción.
- Un perfil asignado a algún usuario no se borra (`PERFIL_EN_USO`).
- Quitar `SUPERADMIN` o desactivar al último superadministrador activo → 409 `ULTIMO_SUPERADMIN`. La comprobación bloquea las filas implicadas (`SELECT … FOR UPDATE`) dentro de la transacción.
- Editar o borrar `SUPERADMIN` → 409 `PERFIL_DE_SISTEMA`.
- Listados sin paginación, ordenados por nombre.
- Correo duplicado y perfil duplicado → 409. Usuario o perfil inexistente → 404.
- Un usuario creado con esta API inicia sesión y recibe los permisos de sus perfiles.
- Log de cada cambio de acceso: identificador de quien lo hace, acción e identificador afectado. Sin contraseñas.

### Paso 8: Pruebas

Unitarias (sin FastAPI ni SQLAlchemy en dominio):

- Unión de permisos de dos perfiles; usuario sin perfiles.
- `SUPERADMIN` no se borra ni se modifica; `accesos.administrar` no se asigna a otro perfil.
- Acción sin el `ver` de su funcionalidad se rechaza.
- Semilla dos veces: no duplica ni restaura permisos retirados.
- Cada rol heredado recibe su perfil; el hash no cambia.
- `requerir_permiso` deja pasar con el código y responde 403 sin él.
- Enlace de descarga emitido antes de retirar el permiso → 403 al canjear.
- 409 de correo, perfil, perfil en uso y último superadministrador.
- 404 de usuario o perfil inexistente.

Integración HTTP: 401, 403, 404, 409, 422; las pruebas existentes conservan 200 y 403 para los tres roles; retirar un permiso → 403 en la siguiente petición con el mismo token.

Nombres: `test_should_do_something_when_condition`. Cobertura ≥ 90 %.

### Paso 9: Contrato de errores

Reutilizar el manejador global de `DomainException`. Códigos nuevos:

| HTTP | Código |
|---|---|
| 401 | `TOKEN_INVALIDO` (existente) |
| 403 | `ACCESO_DENEGADO` (existente) |
| 404 | `USUARIO_NO_ENCONTRADO`, `PERFIL_NO_ENCONTRADO` |
| 409 | `CORREO_DUPLICADO`, `PERFIL_DUPLICADO`, `PERFIL_EN_USO`, `PERFIL_DE_SISTEMA`, `ULTIMO_SUPERADMIN` |
| 422 | `PERMISO_DESCONOCIDO`, `PERMISO_RESERVADO`, `PERMISO_VER_REQUERIDO` |

### Paso 10: Documentación

- `ai-specs/specs/data-model.md`: tablas de accesos, `usuarios.rol` opcional, procedimiento para agregar un módulo.
- `docs/diagramas/diagrama_er_sst.dbml`: las cinco tablas y las relaciones. Hoy el DBML deja `usuarios` sin cambios.
- `ai-specs/specs/api-spec.yml`: `/auth/yo` ampliado y las diez rutas `/accesos/*`.

## 4. Orden de implementación

1. Paso 0 — rama `feature/SP-250-backend`
2. Paso 1 — migración de tablas (SP-288)
3. Paso 2 — dominio (SP-288)
4. Paso 3 — ORM y repositorios (SP-288)
5. Paso 4 — catálogo y semilla (SP-292, luego SP-289)
6. Paso 5 — asignación y scripts (SP-289)
7. Paso 6 — `requerir_permiso` y routers (SP-290)
8. Paso 7 — API `/accesos` (SP-291)
9. Paso 8 — pruebas (en cada subtarea, no al final)
10. Paso 9 — errores (SP-288 en dominio; SP-291 en HTTP)
11. Paso 10 — documentación

TDD: cada subtarea empieza por las pruebas que fallan.

## 5. Lista de verificación de pruebas

- [ ] `pytest` pasa con 0 fallos
- [ ] `pytest --cov --cov-report=html` muestra ≥ 90 %
- [ ] Migraciones suben y bajan
- [ ] Semilla idempotente
- [ ] Los tres roles sembrados conservan 200 y 403 de las pruebas actuales
- [ ] Retirar un permiso responde 403 con el mismo token
- [ ] Rutas `/accesos` responden 403 a quien no tiene `accesos.administrar`
- [ ] Ninguna respuesta incluye contraseña ni hash
- [ ] Pruebas existentes de autenticación no se rompen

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
  "codigo": "ACCESO_DENEGADO",
  "mensaje": "No tiene permisos para acceder a este recurso"
}
```

HTTP: 401 autenticación | 403 permiso | 404 no encontrado | 409 conflicto | 422 regla de negocio | 500 interno.

## 8. Dependencias

Ninguna librería nueva. bcrypt, PyJWT, SQLAlchemy, Alembic y Pydantic ya están en el stack.

## 9. Notas

- Denegar por defecto. El frontend oculta menús; el backend autoriza.
- Los permisos no van en el JWT.
- `GET /empresas` permanece abierto a cualquier autenticado porque todos los módulos usan el selector.
- No restringir por empresa en esta épica.
- No reimportar el CSV de épicas.
- Cloudflare R2 no cambia: evidencias y documentos siguen el puerto actual; solo cambia el permiso de descarga.
- La calificación 0312 y NP/NR de GTC 45 siguen en el backend.

## 10. Lista de verificación de implementación

- [ ] Dominio sin FastAPI ni SQLAlchemy; invariantes en factorías y métodos
- [ ] Servicios con DTOs y repositorios; sin acceso crudo a BD
- [ ] Routers delgados; `Depends()` para DI
- [ ] Migraciones Alembic, no `create_all` en producción
- [ ] Ningún router autoriza por nombre de rol
- [ ] Último superadministrador protegido con bloqueo de filas
- [ ] Documentación de modelo, API y DBML actualizada
- [ ] Cobertura ≥ 90 %
