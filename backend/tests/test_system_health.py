import pytest

pytestmark = [pytest.mark.non_functional, pytest.mark.unit]


from app.config import settings
from app.services.guardrails import security_health



def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_system_status(client):
    response = client.get("/api/system/status")
    assert response.status_code == 200
    body = response.json()
    assert body["database"]["status"] == "connected"
    assert body["security"]["overall"] in {"ACTIVE", "DEGRADED"}
    assert set(body["supported_languages"]) == {"English", "Hindi", "Telugu", "Tamil", "French"}


def test_configuration_health():
    assert settings.DATABASE_URL
    assert settings.JWT_ALGORITHM
    assert settings.SARVAM_STT_MODEL == "saaras:v4"
    assert settings.SARVAM_TTS_MODEL == "bulbul:v4-flash"
    assert security_health()["overall"] == "ACTIVE"
