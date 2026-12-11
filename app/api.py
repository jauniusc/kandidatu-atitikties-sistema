import os

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.auth import check_password, new_token
from app.domain.criteria import create_criterion
from app.domain.criteria.education import EDUCATION_LEVELS
from app.domain.criteria.skill import SkillCriterion
from app.domain.engine import check_weights, evaluate
from app.domain.models import CANDIDATE_STATUSES, ROLE_ADMIN, ROLE_CANDIDATE, ROLE_HR, Candidate
from app.storage import DATABASE_PATH, Storage

app = FastAPI(title="Kandidatų atitikties vertinimo sistema")
storage = Storage(DATABASE_PATH)


class LoginInput(BaseModel):
    username: str
    password: str


class SettingsInput(BaseModel):
    min_score: int
    max_score: int


class PositionInput(BaseModel):
    title: str
    required_skills: list[str] = []
    criteria: list[dict]


class CandidateInput(BaseModel):
    name: str
    skills: dict[str, int] = {}
    experience_years: float | None = None
    salary_expectation: float | None = None
    education: str | None = None


class StatusInput(BaseModel):
    status: str


@app.middleware("http")
async def add_process_id(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Process-Id"] = str(os.getpid())
    return response


def current_user(authorization):
    token = authorization.replace("Bearer ", "")
    user = storage.get_user_by_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Reikia prisijungti")
    return user


def check_admin(user):
    if user["role"] != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="Veiksmas leidžiamas tik administratoriui")


def check_staff(user):
    if user["role"] != ROLE_ADMIN and user["role"] != ROLE_HR:
        raise HTTPException(status_code=403, detail="Veiksmas leidžiamas tik HR darbuotojams")


def find_position(organization_id, position_id):
    position = storage.get_position(organization_id, position_id)
    if position is None:
        raise HTTPException(status_code=404, detail="Pozicija nerasta")
    return position


def check_position(data):
    if data.title.strip() == "":
        raise HTTPException(status_code=400, detail="Įveskite pozicijos pavadinimą")
    try:
        criteria = []
        for item in data.criteria:
            criteria.append(create_criterion(item))
        check_weights(criteria)
    except (KeyError, TypeError):
        raise HTTPException(status_code=400, detail="Neteisingas kriterijaus aprašymas")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


def check_candidate(data):
    if data.name.strip() == "":
        raise HTTPException(status_code=400, detail="Įveskite kandidato vardą")
    for skill, level in data.skills.items():
        if level < 1 or level > 5:
            raise HTTPException(status_code=400, detail=f"{skill}: lygis turi būti nuo 1 iki 5")
    if data.experience_years is not None and data.experience_years < 0:
        raise HTTPException(status_code=400, detail="Patirtis negali būti neigiama")
    if data.salary_expectation is not None and data.salary_expectation < 0:
        raise HTTPException(status_code=400, detail="Atlyginimo lūkestis negali būti neigiamas")
    if data.education is not None and data.education not in EDUCATION_LEVELS:
        raise HTTPException(status_code=400, detail="Neteisingas išsilavinimo lygis")


def reevaluate_candidates(organization_id, position):
    review_zone = storage.get_review_zone(organization_id)
    for row in storage.get_candidates(organization_id, position.id):
        candidate = Candidate(
            row["name"], row["skills"], row["experience_years"], row["salary_expectation"], row["education"]
        )
        evaluation = evaluate(candidate, position, review_zone)
        storage.update_evaluation(row["id"], evaluation)


def position_to_json(position):
    criteria = []
    skills = list(position.required_skills)
    for criterion in position.criteria:
        item = criterion.to_dict()
        item["description"] = criterion.description()
        criteria.append(item)
        if isinstance(criterion, SkillCriterion) and criterion.skill not in skills:
            skills.append(criterion.skill)
    return {
        "id": position.id,
        "title": position.title,
        "required_skills": position.required_skills,
        "criteria": criteria,
        "skills": skills,
    }


@app.get("/")
def index():
    return FileResponse("app/static/index.html")


@app.post("/api/login")
def login(data: LoginInput):
    user = storage.get_user_by_username(data.username)
    if user is None or not check_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Neteisingas vartotojo vardas arba slaptažodis")
    token = new_token()
    storage.add_token(token, user["id"])
    return {
        "token": token,
        "username": user["username"],
        "role": user["role"],
        "organization_name": user["organization_name"],
    }


@app.get("/api/settings")
def get_settings(authorization: str = Header("")):
    user = current_user(authorization)
    return storage.get_review_zone(user["organization_id"])


@app.put("/api/settings")
def change_settings(data: SettingsInput, authorization: str = Header("")):
    user = current_user(authorization)
    check_admin(user)
    if data.min_score < 0 or data.max_score > 100:
        raise HTTPException(status_code=400, detail="Ribinė zona turi būti nuo 0 iki 100")
    if data.min_score > data.max_score:
        raise HTTPException(status_code=400, detail="Ribinės zonos pradžia didesnė už pabaigą")
    storage.set_review_zone(user["organization_id"], data.min_score, data.max_score)
    for position in storage.get_positions(user["organization_id"]):
        reevaluate_candidates(user["organization_id"], position)
    return storage.get_review_zone(user["organization_id"])


@app.get("/api/positions")
def list_positions(authorization: str = Header("")):
    user = current_user(authorization)
    result = []
    for position in storage.get_positions(user["organization_id"]):
        result.append(position_to_json(position))
    return result


@app.post("/api/positions")
def create_position(data: PositionInput, authorization: str = Header("")):
    user = current_user(authorization)
    check_staff(user)
    check_position(data)
    position_id = storage.add_position(user["organization_id"], data.title, data.required_skills, data.criteria)
    position = find_position(user["organization_id"], position_id)
    return position_to_json(position)


@app.put("/api/positions/{position_id}")
def update_position(position_id: int, data: PositionInput, authorization: str = Header("")):
    user = current_user(authorization)
    check_staff(user)
    find_position(user["organization_id"], position_id)
    check_position(data)
    storage.update_position(user["organization_id"], position_id, data.title, data.required_skills, data.criteria)
    position = find_position(user["organization_id"], position_id)
    reevaluate_candidates(user["organization_id"], position)
    return position_to_json(position)


@app.delete("/api/positions/{position_id}")
def delete_position(position_id: int, authorization: str = Header("")):
    user = current_user(authorization)
    check_staff(user)
    find_position(user["organization_id"], position_id)
    storage.delete_position(user["organization_id"], position_id)
    return {"detail": "Pozicija ištrinta"}


@app.post("/api/positions/{position_id}/candidates")
def submit_candidate(position_id: int, data: CandidateInput, authorization: str = Header("")):
    user = current_user(authorization)
    position = find_position(user["organization_id"], position_id)
    check_candidate(data)
    candidate = Candidate(data.name, data.skills, data.experience_years, data.salary_expectation, data.education)
    review_zone = storage.get_review_zone(user["organization_id"])
    try:
        evaluation = evaluate(candidate, position, review_zone)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    storage.add_candidate(user["organization_id"], position_id, candidate, evaluation)
    if user["role"] == ROLE_CANDIDATE:
        return {"detail": "Paraiška pateikta"}
    return evaluation.to_dict()


@app.get("/api/positions/{position_id}/candidates")
def list_candidates(position_id: int, authorization: str = Header("")):
    user = current_user(authorization)
    check_staff(user)
    find_position(user["organization_id"], position_id)
    return storage.get_candidates(user["organization_id"], position_id)


@app.put("/api/candidates/{candidate_id}/status")
def change_status(candidate_id: int, data: StatusInput, authorization: str = Header("")):
    user = current_user(authorization)
    check_staff(user)
    if data.status not in CANDIDATE_STATUSES:
        raise HTTPException(status_code=400, detail="Neteisinga būsena")
    if not storage.set_candidate_status(user["organization_id"], candidate_id, data.status):
        raise HTTPException(status_code=404, detail="Kandidatas nerastas")
    return {"status": data.status}
