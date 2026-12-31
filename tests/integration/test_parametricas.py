"""Pruebas HTTP de consulta y publicación de paramétricas."""

from httpx import AsyncClient
from src.domain.models.codigos_permiso import MATRIZ_RIESGOS_VER
from src.infrastructure.repositories.repositorio_perfil_sqlalchemy import (
    RepositorioPerfilSQLAlchemy,
)
from src.infrastructure.repositories.repositorio_permiso_sqlalchemy import (
    RepositorioPermisoSQLAlchemy,
)

from tests.integration.conftest import UsuariosSemilla


async def _tokens(cliente: AsyncClient, correo: str, contrasena: str) -> dict[str, str]:
    respuesta = await cliente.post(
        "/api/v1/auth/login",
        json={"correo": correo, "contrasena": contrasena},
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    return {"Authorization": f"Bearer {cuerpo['token_acceso']}"}


async def test_should_listar_vigentes_gtc45_when_tiene_matriz_riesgos_ver(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_consulta, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get("/api/v1/parametricas/vigentes/GTC45", headers=headers)

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert {item["codigo"] for item in cuerpo} >= {"gtc45.nd", "gtc45.ne", "gtc45.nc"}
    nd = next(item for item in cuerpo if item["codigo"] == "gtc45.nd")
    assert nd["valor"] == [10, 6, 2, 0]


async def test_should_responder_403_when_vigentes_gtc45_sin_matriz_riesgos_ver(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_consulta, usuarios_semilla.contrasena
    )
    fabrica = cliente_async.fabrica_sesion  # type: ignore[attr-defined]
    async with fabrica() as sesion:
        repo_perfil = RepositorioPerfilSQLAlchemy(sesion)
        repo_permiso = RepositorioPermisoSQLAlchemy(sesion)
        perfil = await repo_perfil.buscar_por_codigo("CONSULTA")
        assert perfil is not None
        catalogo = await repo_permiso.listar()
        perfil.reemplazar_permisos(
            [permiso for permiso in perfil.permisos if permiso.codigo != MATRIZ_RIESGOS_VER],
            catalogo,
        )
        await repo_perfil.guardar(perfil)
        await sesion.commit()

    respuesta = await cliente_async.get("/api/v1/parametricas/vigentes/GTC45", headers=headers)

    assert respuesta.status_code == 403
    assert respuesta.json()["codigo"] == "ACCESO_DENEGADO"


async def test_should_responder_403_when_admin_lista_parametricas(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_admin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get("/api/v1/parametricas", headers=headers)

    assert respuesta.status_code == 403
    assert respuesta.json()["codigo"] == "ACCESO_DENEGADO"


async def test_should_listar_parametricas_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get("/api/v1/parametricas", headers=headers)

    assert respuesta.status_code == 200
    assert any(item["codigo"] == "gtc45.nd" for item in respuesta.json())


async def test_should_responder_403_when_publicar_sin_parametricas_publicar(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_admin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.post(
        "/api/v1/parametricas/gtc45.nd/vigencias",
        headers=headers,
        json={"vigencia_desde": "2027-01-01", "valor": [10, 6, 2, 0]},
    )

    assert respuesta.status_code == 403
    assert respuesta.json()["codigo"] == "ACCESO_DENEGADO"


async def test_should_publicar_vigencia_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.post(
        "/api/v1/parametricas/gtc45.nd/vigencias",
        headers=headers,
        json={"vigencia_desde": "2027-01-01", "valor": [10, 6, 2, 0, 1]},
    )

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "gtc45.nd"
    assert cuerpo["vigencia_desde"] == "2027-01-01"
    assert cuerpo["valor"] == [10, 6, 2, 0, 1]

    historial = await cliente_async.get("/api/v1/parametricas/gtc45.nd/vigencias", headers=headers)
    assert historial.status_code == 200
    cerrada = next(item for item in historial.json() if item["vigencia_desde"] == "2012-01-01")
    assert cerrada["vigencia_hasta"] == "2026-12-31"


async def test_should_responder_404_when_parametro_no_existe(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get("/api/v1/parametricas/gtc45.inexistente", headers=headers)

    assert respuesta.status_code == 404
    assert respuesta.json()["codigo"] == "PARAMETRO_NO_ENCONTRADO"


async def test_should_responder_422_when_valor_invalido(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.post(
        "/api/v1/parametricas/gtc45.nd/vigencias",
        headers=headers,
        json={"vigencia_desde": "2027-01-01", "valor": []},
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "VALOR_PARAMETRO_INVALIDO"


async def test_should_responder_422_when_vigencia_desde_no_es_posterior(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.post(
        "/api/v1/parametricas/gtc45.ne/vigencias",
        headers=headers,
        json={"vigencia_desde": "2012-01-01", "valor": [4, 3, 2, 1]},
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "VIGENCIA_DESDE_INVALIDA"


async def test_should_obtener_parametro_y_vigencia_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    detalle = await cliente_async.get("/api/v1/parametricas/gtc45.nd", headers=headers)
    assert detalle.status_code == 200
    vigencia_id = detalle.json()["vigencia_activa"]["id"]

    vigencia = await cliente_async.get(
        f"/api/v1/parametricas/gtc45.nd/vigencias/{vigencia_id}",
        headers=headers,
    )
    assert vigencia.status_code == 200
    assert vigencia.json()["id"] == vigencia_id


async def test_should_responder_422_when_norma_vigente_invalida(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_consulta, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get("/api/v1/parametricas/vigentes/OTRA", headers=headers)

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "DATOS_PARAMETRO_INVALIDOS"


async def test_should_devolver_impacto_when_superadmin(
    cliente_async: AsyncClient,
    usuarios_semilla: UsuariosSemilla,
) -> None:
    headers = await _tokens(
        cliente_async, usuarios_semilla.correo_superadmin, usuarios_semilla.contrasena
    )

    respuesta = await cliente_async.get("/api/v1/parametricas/gtc45.nd/impacto", headers=headers)

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "gtc45.nd"
    assert cuerpo["evaluaciones_riesgo"] == 0
