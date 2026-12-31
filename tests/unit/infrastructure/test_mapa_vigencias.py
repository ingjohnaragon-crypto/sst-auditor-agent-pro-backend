"""Serialización del mapa JSONB de vigencias congeladas."""

from uuid import uuid4

from src.infrastructure.database.mapa_vigencias import mapa_a_json, mapa_desde_json


def test_should_roundtrip_mapa_when_uuids() -> None:
    vigencia_id = uuid4()
    json_mapa = mapa_a_json({"res312.pesos": vigencia_id})
    assert json_mapa["res312.pesos"] == str(vigencia_id)
    assert mapa_desde_json(json_mapa)["res312.pesos"] == vigencia_id


def test_should_devolver_vacio_when_valor_invalido() -> None:
    assert mapa_a_json(None) == {}
    assert mapa_desde_json(None) == {}
    assert mapa_desde_json("x") == {}
