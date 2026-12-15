from fastapi.testclient import TestClient
from app.main import app

# Integration tests require a configured PostgreSQL test database.
# Set DATABASE_URL to a disposable test database before running pytest.
client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
