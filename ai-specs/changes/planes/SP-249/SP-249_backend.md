# Plan de implementación backend: SP-249 Repositorio documental ligero

## 1. Resumen

Épica. Los binarios del SG-SST viven en **Cloudflare R2**. PostgreSQL guarda la clave y los metadatos. No hay VPC, ni bucket de AWS, ni disco de producción. SP-150 queda cerrada.

Hoy `AlmacenEvidencias` solo tiene `guardar` y `eliminar`, y `AlmacenLocal` escribe bajo `ALMACENAMIENTO_LOCAL_RAIZ`. Esta épica agrega `leer` y `AlmacenR2`. El mismo puerto sirve después al catálogo PHVA (SP-245); esa API no se construye aquí.

**No implementar SP-249 en una sola rama.** El código sale de `os-plan` / `os-develop` de cada subtarea, empezando por SP-282. SP-286 se planea e implementa en `sst-auditor-agent-pro-frontend`.

Stack activo: `python-fastapi` (Python 3.12 + FastAPI).

## Estimación de puntos de historia

<!-- STORY_POINTS:28 -->
- **HU total**: 28 (suma de Fibonacci de las subtareas: 8 + 5 + 5 + 3 + 5 + 2)
- **Justificación**: Confirma los 28 del enriquecimiento. Incluye el aprendizaje del panel en SP-282. No se recorta: conectar R2, modelar, publicar el API, unificar evidencias, pantalla y pruebas con doble son entregas distintas.
- **Subtareas**:

| Subtarea | Puntos | Nota |
|---|---|---|
| SP-282 | 8 | Panel + `docs/cloudflare-r2.md` + `AlmacenR2` |
| SP-283 | 5 | Modelo, ORM y migración |
| SP-284 | 5 | Cuatro operaciones HTTP |
| SP-285 | 3 | Evidencias del diagnóstico dejan el disco |
| SP-286 | 5 | Pantalla Angular (otro repo) |
| SP-287 | 2 | Suite con doble, sin red |
<!-- /STORY_POINTS -->

## 2. Contexto de arquitectura

- Stack activo: `python-fastapi` (Python 3.12 + FastAPI)
- Capas: dominio (archivo documental y puerto), aplicación (servicios de carga/listado/descarga), infraestructura (`AlmacenR2`, ORM, settings), presentación (router de archivos y DI de evidencias).
- El puerto actual está en `src/application/services/servicio_carga_evidencia.py` (`AlmacenEvidencias`). `AlmacenLocal` no gana métodos nuevos como destino de producción.
- La descarga de evidencias (`ServicioDescargaEvidencia`) hoy abre un `Path` bajo la raíz local. SP-285 la pasa a `almacen.leer`.
- Claves: evidencias `evidencias/{empresa_id}/{uuid}{ext}`. El catálogo PHVA reservará `documentos/{empresa_id}/{tipo_codigo}/{uuid}{ext}` en SP-245.
- El cliente Angular no recibe credenciales de R2 ni arma la URL del bucket. El GET del repositorio transmite el archivo con la sesión Bearer.

### Mapeo de subtareas

| Clave | Resumen | Pasos de este plan |
|---|---|---|
| SP-282 | Panel, variables, `AlmacenR2` con `guardar` / `leer` / `eliminar` | 0, 2 (puerto), 5 (almacén), 7 (503), 8 (doble), 9 (docs R2) |
| SP-283 | Tabla `archivos_documentales` y clave de objeto | 1, 2 (entidad), 3 |
| SP-284 | API autenticada de carga, listado, descarga y borrado | 4, 5 (servicio archivos), 6, 7, 8 (HTTP) |
| SP-285 | Evidencias nuevas escriben y leen en R2 | 5 (carga y descarga de evidencias), 8 |
| SP-286 | Listado Angular de la empresa | Fuera de este repo. `os-plan SP-286` en el frontend |
| SP-287 | Pruebas sin Cloudflare ni LocalStack | 8 |

## 3. Pasos de implementación

### Paso 0: Rama

No crear `feature/SP-249-backend` para todo el trabajo. Cada subtarea de backend nace de `develop`:

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SP-282-backend
```

Repetir el patrón con SP-283, SP-284, SP-285 y SP-287. La base es `develop`, no `main`.

### Paso 1: Migración (SP-283)

Tabla `archivos_documentales`:

| Columna | Tipo | Notas |
|---|---|---|
| `id` | UUID PK | |
| `empresa_id` | UUID FK → `empresas.id` | índice |
| `nombre_original` | VARCHAR(255) | |
| `tipo_mime` | VARCHAR(100) | |
| `tamano_bytes` | INTEGER | |
| `hash` | CHAR(64) | SHA-256 hexadecimal del contenido |
| `clave_objeto` | VARCHAR(500) | clave R2, no ruta de disco |
| `usuario_id` | UUID FK → `usuarios.id` | quien cargó |
| `fecha_carga` | timestamptz | |
| `fecha_creacion` / `fecha_actualizacion` | timestamptz | igual que el resto de ORM |

El binario no va en PostgreSQL. Borrar la fila es borrado físico (a diferencia de `evidencias`, que sigue siendo lógico). `eliminar` del almacén corre sobre `clave_objeto`.

Registrar el ORM en `src/infrastructure/database/modelos/__init__.py`.

### Paso 2: Dominio (SP-282 y SP-283)

- Ampliar el protocolo `AlmacenEvidencias` con `leer(clave: str) -> bytes`. Si el objeto no está, el almacén no inventa un 404 HTTP; el servicio lanza `ArchivoNoDisponibleError` o el equivalente del repositorio documental.
- Crear `src/domain/models/archivo_documental.py`: fábrica `crear` con los mismos MIME, extensión, tope 10 MiB y magic bytes que `Evidencia` / SP-214. La clave la genera el servidor: `evidencias/{empresa_id}/{uuid}{ext}`. Dos cargas con el mismo `nombre_original` producen dos UUID y dos claves.
- No revalidar la clave como ruta de disco (`..`, `file://`). Es un identificador de objeto.

### Paso 3: Repositorio (SP-283)

- Puerto: `src/domain/repositories/repositorio_archivo_documental.py` — `guardar`, `listar_por_empresa`, `buscar`, `eliminar`.
- SQLAlchemy: `src/infrastructure/repositories/repositorio_archivo_documental_sqlalchemy.py`.

### Paso 4: DTOs (SP-284)

- Respuesta de listado/alta: `id`, `nombre_original`, `tipo_mime`, `tamano_bytes`, `fecha_carga`, usuario (id y nombre o correo, el mismo criterio que el resto del API). **Sin URL permanente y sin `clave_objeto`.**
- El POST es `multipart/form-data`, campo `archivo`. No hay DTO de ruta ni de tamaño enviado por el cliente.

### Paso 5: Servicios

**SP-282 — `AlmacenR2`** (`src/infrastructure/almacenamiento/almacen_r2.py`):

- Cliente S3 compatible contra `R2_ENDPOINT`, bucket `R2_BUCKET`.
- `guardar` / `leer` / `eliminar`. `eliminar` no falla si el objeto ya no está.
- Si falta cualquiera de las cinco variables, el ensamblado no construye un cliente a medias: el servicio lanza `AlmacenamientoNoConfiguradoError` (503) y no escribe ni en disco ni en R2.

**SP-284 — servicio de archivos de empresa**:

- Validar sesión, rol, tope (bloques de 64 KiB) y magic bytes **antes** de `guardar`.
- Escritores: `ADMINISTRADOR`, `AUDITOR_SST`. `CONSULTA` lista y descarga; POST y DELETE → 403 `ACCESO_DENEGADO`.
- Si falla persistir la fila después de `guardar`, llamar a `eliminar` (igual que `ServicioCargaEvidencia`).
- GET por id: transmite el binario (`FileResponse` o `StreamingResponse`) con el Bearer de sesión. No devolver al navegador una URL de R2. Un enlace firmado, si se usa, queda interno y de pocos minutos; la pantalla de SP-286 no lo consume.

**SP-285 — evidencias**:

- `ServicioCargaEvidencia` deja de usar `AlmacenLocal` y `raiz_configurada` basado en disco. Usa `AlmacenR2` (o el doble en pruebas) y `r2_configurado`.
- La clave nueva es `evidencias/{empresa_id}/{uuid}{ext}`, no `evidencias/{calificacion_id}/…`. Hay que resolver `empresa_id` desde la calificación (autoevaluación → empresa).
- `ServicioDescargaEvidencia.canjear` deja de abrir un `Path`. Lee bytes con `almacen.leer` sobre `ruta_almacenamiento` (que pasa a ser la clave). El JWT `tipo=descarga`, el TTL y el hecho de que `CONSULTA` no descarga evidencias **no cambian**.
- Evidencias viejas solo en disco: documentar migración manual. Lo nuevo no escribe en disco.

### Paso 6: Router (SP-284)

Prefijo autenticado `/api/v1/empresas/{empresa_id}/archivos`:

| Método | Ruta | Rol | Status |
|---|---|---|---|
| GET | `/` | autenticado | 200 listado |
| POST | `/` | escritor | 201 |
| GET | `/{archivo_id}` | autenticado | 200 archivo |
| DELETE | `/{archivo_id}` | escritor | 204 y el objeto desaparece |

Registrar en `src/presentation/routers/__init__.py`. Empresa inexistente → 404. Anónimo → 401.

DI: dejar de inyectar `AlmacenLocal` en la carga de evidencias cuando R2 está configurado. `AlmacenLocal` permanece en el repo como referencia de desarrollo; producción no lo usa.

### Paso 7: Excepciones

Reutilizar:

- 503 `ALMACENAMIENTO_NO_CONFIGURADO`
- 422 `EVIDENCIA_INVALIDA` o un código de archivo documental equivalente si se crea clase propia (`ARCHIVO_INVALIDO`). No mezclar el mensaje de evidencia de calificación en el repositorio de empresa si se puede evitar; si se reutiliza el validador, el código HTTP sigue 422.
- 403 `ACCESO_DENEGADO`
- 401 del Bearer
- 404 archivo o empresa no encontrados
- 404 `ARCHIVO_NO_DISPONIBLE` si la fila existe y R2 no tiene el objeto

Cuerpo: `exito`, `codigo`, `mensaje`, `detalle`.

### Paso 8: Pruebas (SP-282, SP-284, SP-285, SP-287)

Doble en memoria del puerto (`guardar` / `leer` / `eliminar` en un `dict`). **Sin red, sin token de Cloudflare, sin LocalStack.**

Casos:

- Guardar, leer y borrar en el doble.
- Magic bytes inválidos: no se llama a `guardar`.
- Sin las cinco variables: 503 y ninguna fila.
- `CONSULTA` en POST y DELETE: 403.
- Descarga de archivo de empresa sin sesión: 401.
- Dos POST con el mismo nombre: dos claves distintas.
- Evidencia nueva: el flujo feliz no instancia `AlmacenLocal`.
- Tope 10 MiB.
- El caso contra `sst-auditor-dev` es **manual**, descrito en `docs/cloudflare-r2.md`.

No reescribir las suites del motor PHVA ni de finalizar.

### Paso 9: Documentación

- `.env.example`: nombres `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`, `R2_ENDPOINT` **sin valores**.
- `docs/cloudflare-r2.md` (SP-282, **antes** del cliente): qué es un objeto, qué es la clave, dónde se pega el token, por qué el archivo no es público, cómo ver un PDF de prueba en `sst-auditor-dev`.
- `ai-specs/specs/data-model.md`: tabla `archivos_documentales`.
- `ai-specs/specs/api-spec.yml`: los cuatro endpoints.
- `ai-specs/specs/integraciones/cloudflare-r2.md` ya existe; no contradecirlo.

SP-286: `src/app/features/archivos/` en el frontend. Listado con nombre, fecha, tamaño y quién cargó. Eliminar pide confirmación. Sin SDK de Cloudflare en el navegador.

## 4. Orden de implementación

1. `os-plan SP-282` y `os-develop SP-282` (aprendizaje + `AlmacenR2`)
2. `os-plan SP-283` y `os-develop SP-283` (metadatos)
3. `os-plan SP-284` y `os-develop SP-284` (API)
4. `os-plan SP-285` y `os-develop SP-285` (evidencias)
5. `os-plan SP-287` y `os-develop SP-287` (cierre de la suite; los tests de cada historia previa cuentan)
6. En el frontend: `os-plan SP-286` y `os-develop SP-286`
7. Documentación OpenAPI y data-model en las historias 283–285

No correr `os-develop SP-249`.

## 5. Lista de verificación de pruebas

- [ ] `pytest` termina con 0 fallos
- [ ] Cobertura global de ramas ≥ 90 %
- [ ] La suite pasa sin red y sin token de R2
- [ ] Un anónimo recibe 401 en el repositorio
- [ ] Un tipo no permitido no crea objeto
- [ ] `CONSULTA` lista y descarga archivos de empresa; no carga ni borra
- [ ] Evidencias nuevas no dependen de `ALMACENAMIENTO_LOCAL_RAIZ`
- [ ] Manual: un PDF se ve en `sst-auditor-dev` y el secreto no está en Git

## 6. Referencia de herramientas

| Propósito | Comando |
|---|---|
| Build | `pip install -r requirements.txt` |
| Test | `pytest` |
| Run | `uvicorn src.main:app --reload` |
| Coverage | `pytest --cov --cov-report=html` |

Intérprete local: `.\.venv\Scripts\python.exe`.

## 7. Formato de respuesta de error

```json
{
  "exito": false,
  "codigo": "ALMACENAMIENTO_NO_CONFIGURADO",
  "mensaje": "El almacenamiento de archivos no está configurado",
  "detalle": null
}
```

Mapeo: 401 token | 403 `ACCESO_DENEGADO` | 404 no encontrado / `ARCHIVO_NO_DISPONIBLE` | 422 archivo inválido | 503 `ALMACENAMIENTO_NO_CONFIGURADO`.

## 8. Dependencias

Cliente S3 compatible (p. ej. `boto3` pinneado en `requirements.txt`) con `endpoint_url` de R2. No hay SDK de AWS distinto, ni LocalStack, ni Workers.

## 9. Notas

- Token de R2 solo sobre `sst-auditor-dev` en esta épica. Producción es otro bucket (SP-252 / SP-308).
- No reimplementar el disco como destino nuevo.
- DOCX y XLSX de la descripción original de SP-284 no entran: PDF, JPEG y PNG, como SP-214.
- `CONSULTA` **sí** descarga el repositorio de empresa y **no** descarga evidencias de calificación (SP-152 se mantiene).
- El título de Jira de SP-282 habla de disco; el enriquecimiento manda R2. Se sigue el enriquecimiento.
- No leer ni commitear `.env`.

## 10. Lista de verificación de la implementación

- [ ] Cada subtarea de backend tiene su rama `feature/SP-XXX-backend` desde `develop`
- [ ] No hay credenciales de R2 en Git
- [ ] `AlmacenEvidencias` incluye `leer`; producción usa `AlmacenR2`
- [ ] Tabla `archivos_documentales` con `clave_objeto`
- [ ] API de empresa lista, carga, descarga y borra
- [ ] Evidencias nuevas leen y escriben en R2
- [ ] OpenAPI y data-model actualizados en las historias que cambian contrato
- [ ] SP-286 ocurre en el frontend
- [ ] `pytest` en verde y cobertura ≥ 90 %
