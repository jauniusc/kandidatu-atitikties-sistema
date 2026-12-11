from conftest import login

NEW_POSITION = {
    "title": "Backend programuotojas",
    "required_skills": ["Python"],
    "criteria": [
        {"type": "skill", "skill": "SQL", "required_level": 3, "weight": 0.6},
        {"type": "experience", "min_years": 2, "weight": 0.4},
    ],
}


def test_candidate_cannot_manage_positions(client, first):
    candidate = login(client, first["candidate"])

    assert client.post("/api/positions", json=NEW_POSITION, headers=candidate).status_code == 403
    assert client.delete(f"/api/positions/{first['position_id']}", headers=candidate).status_code == 403
