from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_perfil_sin_token():
    respuesta = client.get("/api/v1/auth/me")
    assert respuesta.status_code == 401


def test_perfil_token_invalido(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "clave-solo-para-pruebas")

    respuesta = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer token_inventado"},
    )

    assert respuesta.status_code == 401
