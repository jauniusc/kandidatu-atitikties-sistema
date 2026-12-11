from app.domain.models import Criterion


class ExperienceCriterion(Criterion):
    def __init__(self, min_years, weight):
        if min_years <= 0:
            raise ValueError("Minimali patirtis turi būti didesnė už 0")
        self.min_years = min_years
        self.weight = weight

    def name(self):
        return "patirtis"

    def description(self):
        return f"Patirtis: bent {self.min_years} m."

    def score(self, candidate):
        if candidate.experience_years is None:
            return None
        return min(candidate.experience_years / self.min_years, 1) * 100

    def to_dict(self):
        return {"type": "experience", "min_years": self.min_years, "weight": self.weight}
