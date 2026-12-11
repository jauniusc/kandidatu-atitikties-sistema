from app.domain.models import Criterion

EDUCATION_LEVELS = ["vidurinis", "profesinis", "bakalauras", "magistras", "daktaras"]


class EducationCriterion(Criterion):
    def __init__(self, required_level, weight):
        if required_level not in EDUCATION_LEVELS:
            raise ValueError(f"Neteisingas išsilavinimo lygis: {required_level}")
        self.required_level = required_level
        self.weight = weight

    def name(self):
        return "išsilavinimas"

    def description(self):
        return f"Išsilavinimas: bent {self.required_level}"

    def score(self, candidate):
        if candidate.education is None:
            return None
        candidate_rank = EDUCATION_LEVELS.index(candidate.education) + 1
        required_rank = EDUCATION_LEVELS.index(self.required_level) + 1
        return min(candidate_rank / required_rank, 1) * 100

    def to_dict(self):
        return {"type": "education", "required_level": self.required_level, "weight": self.weight}
