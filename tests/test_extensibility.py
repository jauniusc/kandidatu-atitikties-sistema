from pathlib import Path

from app.domain import engine
from app.domain.criteria import CRITERION_TYPES, create_criterion
from app.domain.engine import evaluate
from app.domain.models import Candidate, Criterion, Position


class SkillCountCriterion(Criterion):
    def __init__(self, min_count, weight):
        self.min_count = min_count
        self.weight = weight

    def name(self):
        return "įgūdžių skaičius"

    def description(self):
        return f"Mažiausiai {self.min_count} įgūdžiai"

    def score(self, candidate):
        return min(len(candidate.skills) / self.min_count, 1) * 100

    def to_dict(self):
        return {"type": "skill_count", "min_count": self.min_count, "weight": self.weight}


def build_position(items):
    criteria = []
    for item in items:
        criteria.append(create_criterion(item))
    return Position(1, "Python programuotojas", ["Python"], criteria)


OLD_CRITERIA = [
    {"type": "skill", "skill": "SQL", "required_level": 3, "weight": 0.2},
    {"type": "skill", "skill": "Docker", "required_level": 2, "weight": 0.2},
    {"type": "experience", "min_years": 3, "weight": 0.2},
    {"type": "salary", "min_salary": 2000, "max_salary": 2800, "weight": 0.2},
]
NEW_CRITERION = {"type": "skill_count", "min_count": 4, "weight": 0.2}


def test_new_criterion_is_added_with_one_registry_line_and_old_results_stay_the_same(monkeypatch):
    candidate = Candidate(
        "Jonas", {"Python": 3, "SQL": 2, "Docker": 2}, experience_years=4, salary_expectation=2500
    )
    old_items = OLD_CRITERIA[:3] + [dict(OLD_CRITERIA[3], weight=0.4)]
    before = evaluate(candidate, build_position(old_items))

    monkeypatch.setitem(CRITERION_TYPES, "skill_count", SkillCountCriterion)
    after = evaluate(candidate, build_position(OLD_CRITERIA + [NEW_CRITERION]))

    assert after.explanation["įgūdžių skaičius"] == 75
    assert after.score == 88.33
    for name in ["SQL", "Docker", "patirtis", "atlyginimas"]:
        assert after.explanation[name] == before.explanation[name]


def test_engine_does_not_mention_any_registered_criterion_class():
    engine_code = Path(engine.__file__).read_text(encoding="utf-8")

    for criterion_class in CRITERION_TYPES.values():
        assert criterion_class.__name__ not in engine_code
