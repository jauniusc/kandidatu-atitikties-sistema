from conftest import login

CANDIDATE = {"name": "Jonas Jonaitis", "skills": {"SQL": 3}, "experience_years": 4}


def test_organization_cannot_read_or_change_data_of_another_organization(client, first, second):
    url = f"/api/positions/{first['position_id']}/candidates"
    first_user = login(client, first["hr"])
    second_user = login(client, second["hr"])
    client.post(url, json=CANDIDATE, headers=first_user)

    foreign_read = client.get(url, headers=second_user)
    foreign_write = client.post(url, json={"name": "Svetimas"}, headers=second_user)
    own_read = client.get(url, headers=first_user)

    assert foreign_read.status_code == 404
    assert foreign_write.status_code == 404
    assert [candidate["name"] for candidate in own_read.json()] == ["Jonas Jonaitis"]

