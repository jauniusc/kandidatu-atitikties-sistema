from app.domain.criteria.education import EducationCriterion
from app.domain.criteria.experience import ExperienceCriterion
from app.domain.criteria.salary import SalaryCriterion
from app.domain.criteria.skill import SkillCriterion

CRITERION_TYPES = {
    "skill": SkillCriterion,
    "experience": ExperienceCriterion,
    "salary": SalaryCriterion,
    "education": EducationCriterion,
}


def create_criterion(data):
    fields = dict(data)
    criterion_type = fields.pop("type")
    criterion_class = CRITERION_TYPES[criterion_type]
    return criterion_class(**fields)
