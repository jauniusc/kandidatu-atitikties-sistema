from conftest import login

from app.domain.models import STATUS_NEW

CV = {"name": "Rasa Rasaitė", "skills": {"SQL": 3}, "experience_years": 4, "education": "magistras"}


def test_candidate_submits_cv_without_seeing_score_and_hr_sees_it(client, first):
    url = f"/api/positions/{first['position_id']}/candidates"

    response = client.post(url, json=CV, headers=login(client, first["candidate"]))
    hr_list = client.get(url, headers=login(client, first["hr"])).json()

    assert response.json() == {"detail": "Paraiška pateikta"}
    assert hr_list[0]["name"] == "Rasa Rasaitė"
    assert hr_list[0]["score"] == 100.0
    assert hr_list[0]["status"] == STATUS_NEW
