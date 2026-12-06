from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_admin_sin_token():
    respuesta = client.get("/api/v1/admin/whoami")
    assert respuesta.status_code == 401


def test_admin_sin_servicio_autenticacion(monkeypatch):
    monkeypatch.delenv("USUARIOS_URL", raising=False)

    respuesta = client.get(
        "/api/v1/admin/whoami",
        headers={"Authorization": "Bearer token_prueba"},
    )

    assert respuesta.status_code == 503
