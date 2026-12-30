"""Pruebas de integración de la API de administración de accesos."""

from uuid import uuid4

from httpx import AsyncClient

from tests.integration.conftest import UsuariosSemilla
from tests.integration.helpers_auth import bearer, obtener_token

RUTAS_ACCESOS: list[tuple[str, str, dict[str, object] | None]] = [
    ("GET", "/api/v1/accesos/funcionalidades", None),
    ("GET", "/api/v1/accesos/usuarios", None),
    (
        "POST",
        "/api/v1/accesos/usuarios",
        {
            "nombre_completo": "Nuevo",
            "correo": "nuevo@empresa.com",
            "contrasena": "Password1!",
            "perfil_ids": [str(uuid4())],
        },
    ),
    ("PATCH", f"/api/v1/accesos/usuarios/{uuid4()}", {"nombre_completo": "Otro"}),
    ("PUT", f"/api/v1/accesos/usuarios/{uuid4()}/perfiles", {"perfil_ids": []}),
    ("GET", "/api/v1/accesos/perfiles", None),
    ("POST", "/api/v1/accesos/perfiles", {"nombre": "Temporal", "permisos": []}),
    ("PATCH", f"/api/v1/accesos/perfiles/{uuid4()}", {"nombre": "Temporal"}),
    ("PUT", f"/api/v1/accesos/perfiles/{uuid4()}/permisos", {"permisos": []}),
    ("DELETE", f"/api/v1/accesos/perfiles/{uuid4()}", None),
]


def _assert_error(body: dict[str, object], codigo: str) -> None:
    assert body["exito"] is False
    assert body["codigo"] == codigo
    assert isinstance(body["mensaje"], str)


async def _token_superadmin(cliente: AsyncClient, usuarios: UsuariosSemilla) -> dict[str, str]:
    token = await obtener_token(cliente, usuarios, correo=usuarios.correo_superadmin)
    return bearer(token)


async def _perfil_por_codigo(
    cliente: AsyncClient, headers: dict[str, str], codigo: str
) -> dict[str, object]:
    respuesta = await cliente.get("/api/v1/accesos/perfiles", headers=headers)
    assert respuesta.status_code == 200
    for perfil in respuesta.json():
        if perfil["codigo"] == codigo:
            return perfil
    raise AssertionError(f"No está el perfil {codigo}")


async def test_should_responder_403_when_administrador_llama_rutas_de_accesos(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    token = await obtener_token(cliente_async, usuarios_semilla)
    headers = bearer(token)
    for metodo, ruta, cuerpo in RUTAS_ACCESOS:
        respuesta = await cliente_async.request(metodo, ruta, headers=headers, json=cuerpo)
        assert respuesta.status_code == 403, ruta
        _assert_error(respuesta.json(), "ACCESO_DENEGADO")


async def test_should_responder_401_when_sin_token(cliente_async: AsyncClient) -> None:
    respuesta = await cliente_async.get("/api/v1/accesos/usuarios")
    assert respuesta.status_code == 401
    _assert_error(respuesta.json(), "TOKEN_INVALIDO")


async def test_should_listar_catalogo_usuarios_y_perfiles_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)

    funcionalidades = await cliente_async.get("/api/v1/accesos/funcionalidades", headers=headers)
    usuarios = await cliente_async.get("/api/v1/accesos/usuarios", headers=headers)
    perfiles = await cliente_async.get("/api/v1/accesos/perfiles", headers=headers)

    assert funcionalidades.status_code == 200
    assert any(item["codigo"] == "diagnostico" for item in funcionalidades.json())
    assert usuarios.status_code == 200
    assert [item["nombre_completo"] for item in usuarios.json()] == sorted(
        item["nombre_completo"] for item in usuarios.json()
    )
    assert all(
        "hash_contrasena" not in item and "contrasena" not in item for item in usuarios.json()
    )
    assert perfiles.status_code == 200
    assert any(item["codigo"] == "SUPERADMIN" and item["es_sistema"] for item in perfiles.json())


async def test_should_crear_usuario_e_iniciar_sesion_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    consulta = await _perfil_por_codigo(cliente_async, headers, "CONSULTA")

    creado = await cliente_async.post(
        "/api/v1/accesos/usuarios",
        headers=headers,
        json={
            "nombre_completo": "Nueva Consulta",
            "correo": "nueva.consulta@empresa.com",
            "contrasena": "Password1!",
            "perfil_ids": [consulta["id"]],
        },
    )

    assert creado.status_code == 201
    cuerpo = creado.json()
    assert cuerpo["correo"] == "nueva.consulta@empresa.com"
    assert "contrasena" not in cuerpo
    assert "hash_contrasena" not in cuerpo
    assert cuerpo["perfiles"][0]["codigo"] == "CONSULTA"

    login = await cliente_async.post(
        "/api/v1/auth/login",
        json={"correo": "nueva.consulta@empresa.com", "contrasena": "Password1!"},
    )
    assert login.status_code == 200
    yo = await cliente_async.get(
        "/api/v1/auth/yo",
        headers=bearer(str(login.json()["token_acceso"])),
    )
    assert yo.status_code == 200
    assert "diagnostico.ver" in yo.json()["permisos"]
    assert "empresas.crear" not in yo.json()["permisos"]


async def test_should_responder_409_when_correo_duplicado(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    consulta = await _perfil_por_codigo(cliente_async, headers, "CONSULTA")

    respuesta = await cliente_async.post(
        "/api/v1/accesos/usuarios",
        headers=headers,
        json={
            "nombre_completo": "Duplicado",
            "correo": usuarios_semilla.correo_admin,
            "contrasena": "Password1!",
            "perfil_ids": [consulta["id"]],
        },
    )

    assert respuesta.status_code == 409
    _assert_error(respuesta.json(), "CORREO_DUPLICADO")


async def test_should_responder_404_when_usuario_inexistente(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    respuesta = await cliente_async.patch(
        f"/api/v1/accesos/usuarios/{uuid4()}",
        headers=headers,
        json={"nombre_completo": "Nadie"},
    )
    assert respuesta.status_code == 404
    _assert_error(respuesta.json(), "USUARIO_NO_ENCONTRADO")


async def test_should_crear_perfil_y_derivar_codigo_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)

    creado = await cliente_async.post(
        "/api/v1/accesos/perfiles",
        headers=headers,
        json={
            "nombre": "Auditoría interna",
            "descripcion": "Solo lectura de diagnóstico",
            "permisos": ["diagnostico.ver"],
        },
    )

    assert creado.status_code == 201
    cuerpo = creado.json()
    assert cuerpo["codigo"] == "AUDITORIA_INTERNA"
    assert cuerpo["permisos"] == ["diagnostico.ver"]
    assert cuerpo["es_sistema"] is False

    renombrado = await cliente_async.patch(
        f"/api/v1/accesos/perfiles/{cuerpo['id']}",
        headers=headers,
        json={"nombre": "Auditoría externa"},
    )
    assert renombrado.status_code == 200
    assert renombrado.json()["codigo"] == "AUDITORIA_INTERNA"
    assert renombrado.json()["nombre"] == "Auditoría externa"


async def test_should_responder_409_when_editar_o_borrar_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    superadmin = await _perfil_por_codigo(cliente_async, headers, "SUPERADMIN")

    editar = await cliente_async.patch(
        f"/api/v1/accesos/perfiles/{superadmin['id']}",
        headers=headers,
        json={"nombre": "Root"},
    )
    borrar = await cliente_async.delete(
        f"/api/v1/accesos/perfiles/{superadmin['id']}",
        headers=headers,
    )

    assert editar.status_code == 409
    _assert_error(editar.json(), "PERFIL_DE_SISTEMA")
    assert borrar.status_code == 409
    _assert_error(borrar.json(), "PERFIL_DE_SISTEMA")


async def test_should_responder_409_when_borrar_perfil_en_uso(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    consulta = await _perfil_por_codigo(cliente_async, headers, "CONSULTA")

    respuesta = await cliente_async.delete(
        f"/api/v1/accesos/perfiles/{consulta['id']}",
        headers=headers,
    )

    assert respuesta.status_code == 409
    _assert_error(respuesta.json(), "PERFIL_EN_USO")


async def test_should_responder_409_when_desactivar_ultimo_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    usuarios = await cliente_async.get("/api/v1/accesos/usuarios", headers=headers)
    superadmin = next(
        item for item in usuarios.json() if item["correo"] == usuarios_semilla.correo_superadmin
    )

    respuesta = await cliente_async.patch(
        f"/api/v1/accesos/usuarios/{superadmin['id']}",
        headers=headers,
        json={"activo": False},
    )

    assert respuesta.status_code == 409
    _assert_error(respuesta.json(), "ULTIMO_SUPERADMIN")


async def test_should_responder_409_when_quitar_perfil_al_ultimo_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    usuarios = await cliente_async.get("/api/v1/accesos/usuarios", headers=headers)
    superadmin = next(
        item for item in usuarios.json() if item["correo"] == usuarios_semilla.correo_superadmin
    )
    consulta = await _perfil_por_codigo(cliente_async, headers, "CONSULTA")

    respuesta = await cliente_async.put(
        f"/api/v1/accesos/usuarios/{superadmin['id']}/perfiles",
        headers=headers,
        json={"perfil_ids": [consulta["id"]]},
    )

    assert respuesta.status_code == 409
    _assert_error(respuesta.json(), "ULTIMO_SUPERADMIN")


async def test_should_responder_422_when_permiso_desconocido(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)

    respuesta = await cliente_async.post(
        "/api/v1/accesos/perfiles",
        headers=headers,
        json={"nombre": "Inventado", "permisos": ["modulo.inexistente"]},
    )

    assert respuesta.status_code == 422
    _assert_error(respuesta.json(), "PERMISO_DESCONOCIDO")


async def test_should_desactivar_usuario_y_cortar_sesion_when_siguiente_peticion(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _token_superadmin(cliente_async, usuarios_semilla)
    consulta = await _perfil_por_codigo(cliente_async, headers, "CONSULTA")
    creado = await cliente_async.post(
        "/api/v1/accesos/usuarios",
        headers=headers,
        json={
            "nombre_completo": "Para Desactivar",
            "correo": "desactivar@empresa.com",
            "contrasena": "Password1!",
            "perfil_ids": [consulta["id"]],
        },
    )
    assert creado.status_code == 201
    login = await cliente_async.post(
        "/api/v1/auth/login",
        json={"correo": "desactivar@empresa.com", "contrasena": "Password1!"},
    )
    token_usuario = bearer(str(login.json()["token_acceso"]))

    desactivado = await cliente_async.patch(
        f"/api/v1/accesos/usuarios/{creado.json()['id']}",
        headers=headers,
        json={"activo": False},
    )
    assert desactivado.status_code == 200
    assert desactivado.json()["activo"] is False

    yo = await cliente_async.get("/api/v1/auth/yo", headers=token_usuario)
    assert yo.status_code == 401
