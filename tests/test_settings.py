from conftest import login

from app.domain.models import MANUAL_REVIEW, SUITABLE

CANDIDATE = {"name": "Ona Onaitė", "skills": {"SQL": 2}, "experience_years": 2}
NEW_ZONE = {"min_score": 40, "max_score": 50}


def test_hr_cannot_change_settings_but_admin_can(client, first):
    hr_response = client.put("/api/settings", json=NEW_ZONE, headers=login(client, first["hr"]))
    admin_response = client.put("/api/settings", json=NEW_ZONE, headers=login(client, first["admin"]))

    assert hr_response.status_code == 403
    assert admin_response.status_code == 200
    assert client.get("/api/settings", headers=login(client, first["hr"])).json() == NEW_ZONE


def test_review_zone_change_affects_only_own_organization(client, first, second):
    client.put("/api/settings", json=NEW_ZONE, headers=login(client, first["admin"]))

    first_result = client.post(
        f"/api/positions/{first['position_id']}/candidates", json=CANDIDATE, headers=login(client, first["hr"])
    ).json()
    second_result = client.post(
        f"/api/positions/{second['position_id']}/candidates", json=CANDIDATE, headers=login(client, second["hr"])
    ).json()

    assert first_result["score"] == second_result["score"] == 58.33
    assert first_result["recommendation"] == SUITABLE
    assert second_result["recommendation"] == MANUAL_REVIEW

