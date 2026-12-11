import pytest

from app.domain.criteria import EducationCriterion, ExperienceCriterion, SalaryCriterion, SkillCriterion
from app.domain.models import Candidate


def candidate(skills=None, experience_years=None, salary_expectation=None, education=None):
    if skills is None:
        skills = {}
    return Candidate("Jonas", skills, experience_years, salary_expectation, education)


def test_skill_score_is_level_ratio_capped_at_100():
    criterion = SkillCriterion(skill="SQL", required_level=3, weight=0.3)

    assert round(criterion.score(candidate({"SQL": 2}))) == 67
    assert criterion.score(candidate({"SQL": 5})) == 100
    assert criterion.score(candidate({"Python": 3})) is None


def test_experience_score_is_years_ratio_capped_at_100():
    criterion = ExperienceCriterion(min_years=4, weight=0.3)

    assert criterion.score(candidate(experience_years=2)) == 50
    assert criterion.score(candidate(experience_years=10)) == 100
    assert criterion.score(candidate()) is None


@pytest.mark.parametrize(
    "expectation, expected_score",
    [(1500, 100), (2000, 100), (2800, 100), (2940, 50), (3080, 0), (3500, 0)],
)
def test_salary_score_follows_range_rules(expectation, expected_score):
    criterion = SalaryCriterion(min_salary=2000, max_salary=2800, weight=0.2)

    assert round(criterion.score(candidate(salary_expectation=expectation))) == expected_score


def test_education_score_is_level_rank_ratio_capped_at_100():
    criterion = EducationCriterion(required_level="magistras", weight=0.3)

    assert criterion.score(candidate(education="bakalauras")) == 75
    assert criterion.score(candidate(education="daktaras")) == 100
    assert criterion.score(candidate()) is None
