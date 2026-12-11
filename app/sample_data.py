from app.auth import hash_password
from app.domain.engine import evaluate
from app.domain.models import ROLE_ADMIN, ROLE_CANDIDATE, ROLE_HR, Candidate
from app.storage import DATABASE_PATH, Storage

DEMO_PASSWORD = "demo123"


def load_sample_data(storage):
    if len(storage.get_organizations()) > 0:
        return

    code_workshop = storage.add_organization("UAB Kodo Dirbtuvės")
    data_house = storage.add_organization("UAB Duomenų Namai")

    storage.add_user(code_workshop, "kodo_admin", hash_password(DEMO_PASSWORD), ROLE_ADMIN)
    storage.add_user(code_workshop, "kodo_hr", hash_password(DEMO_PASSWORD), ROLE_HR)
    storage.add_user(code_workshop, "kandidatas", hash_password(DEMO_PASSWORD), ROLE_CANDIDATE)
    storage.add_user(data_house, "duomenu_admin", hash_password(DEMO_PASSWORD), ROLE_ADMIN)
    storage.add_user(data_house, "duomenu_hr", hash_password(DEMO_PASSWORD), ROLE_HR)

    developer = storage.add_position(
        code_workshop,
        "Python programuotojas",
        ["Python"],
        [
            {"type": "skill", "skill": "SQL", "required_level": 3, "weight": 0.3},
            {"type": "skill", "skill": "Docker", "required_level": 2, "weight": 0.2},
            {"type": "experience", "min_years": 3, "weight": 0.3},
            {"type": "salary", "min_salary": 2000, "max_salary": 2800, "weight": 0.2},
        ],
    )
    storage.add_position(
        code_workshop,
        "Testuotojas (klaidos pavyzdys: svoriai nesusumuoja į 1,0)",
        [],
        [
            {"type": "skill", "skill": "Testavimas", "required_level": 3, "weight": 0.5},
            {"type": "experience", "min_years": 2, "weight": 0.4},
        ],
    )
    analyst = storage.add_position(
        data_house,
        "Duomenų analitikas",
        ["SQL"],
        [
            {"type": "skill", "skill": "Excel", "required_level": 3, "weight": 0.2},
            {"type": "skill", "skill": "Python", "required_level": 2, "weight": 0.2},
            {"type": "experience", "min_years": 2, "weight": 0.3},
            {"type": "salary", "min_salary": 1500, "max_salary": 2200, "weight": 0.3},
        ],
    )
    system_analyst = storage.add_position(
        code_workshop,
        "Sistemų analitikas",
        ["SQL"],
        [
            {"type": "skill", "skill": "UML", "required_level": 3, "weight": 0.3},
            {"type": "experience", "min_years": 2, "weight": 0.2},
            {"type": "salary", "min_salary": 1800, "max_salary": 2600, "weight": 0.2},
            {"type": "education", "required_level": "magistras", "weight": 0.3},
        ],
    )

    ona = Candidate("Ona Onaitė", {"Python": 3, "SQL": 1}, 4, 2500)
    petras = Candidate("Petras Petraitis", {"SQL": 4, "Docker": 3}, 6, 2400)
    tomas = Candidate("Tomas Tomaitis", {"SQL": 3, "UML": 2}, 3, 2200, "bakalauras")
    rasa = Candidate("Rasa Rasaitė", {"SQL": 4, "Excel": 3, "Python": 1}, 3, 2300)

    add_candidate(storage, code_workshop, developer, ona)
    add_candidate(storage, code_workshop, developer, petras)
    add_candidate(storage, code_workshop, system_analyst, tomas)
    add_candidate(storage, data_house, analyst, rasa)


def add_candidate(storage, organization_id, position_id, candidate):
    position = storage.get_position(organization_id, position_id)
    evaluation = evaluate(candidate, position)
    storage.add_candidate(organization_id, position_id, candidate, evaluation)


if __name__ == "__main__":
    load_sample_data(Storage(DATABASE_PATH))
