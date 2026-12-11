import pytest
from fastapi.testclient import TestClient

from app import api
from app.auth import hash_password
from app.domain.models import ROLE_ADMIN, ROLE_CANDIDATE, ROLE_HR
from app.storage import Storage

PASSWORD = "testas"
CRITERIA = [
    {"type": "skill", "skill": "SQL", "required_level": 3, "weight": 0.5},
    {"type": "experience", "min_years": 4, "weight": 0.5},
]


@pytest.fixture
def storage(tmp_path):
    api.storage = Storage(str(tmp_path / "test.db"))
    return api.storage


@pytest.fixture
def client(storage):
    return TestClient(api.app)


def add_organization(storage, name, prefix):
    organization_id = storage.add_organization(name)
    storage.add_user(organization_id, prefix + "_admin", hash_password(PASSWORD), ROLE_ADMIN)
    storage.add_user(organization_id, prefix + "_hr", hash_password(PASSWORD), ROLE_HR)
    storage.add_user(organization_id, prefix + "_kandidatas", hash_password(PASSWORD), ROLE_CANDIDATE)
    position_id = storage.add_position(organization_id, name + " pozicija", [], CRITERIA)
    return {
        "admin": prefix + "_admin",
        "hr": prefix + "_hr",
        "candidate": prefix + "_kandidatas",
        "position_id": position_id,
    }


@pytest.fixture
def first(storage):
    return add_organization(storage, "Pirma organizacija", "pirma")


@pytest.fixture
def second(storage):
    return add_organization(storage, "Antra organizacija", "antra")


def login(client, username):
    response = client.post("/api/login", json={"username": username, "password": PASSWORD})
    return {"Authorization": "Bearer " + response.json()["token"]}
