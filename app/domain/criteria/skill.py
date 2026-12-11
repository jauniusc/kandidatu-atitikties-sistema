from app.domain.models import Criterion


class SkillCriterion(Criterion):
    def __init__(self, skill, required_level, weight):
        if required_level < 1 or required_level > 5:
            raise ValueError(f"{skill}: reikalaujamas lygis turi būti nuo 1 iki 5")
        self.skill = skill
        self.required_level = required_level
        self.weight = weight

    def name(self):
        return self.skill

    def description(self):
        return f"{self.skill}: reikalaujamas lygis {self.required_level}"

    def score(self, candidate):
        if self.skill not in candidate.skills:
            return None
        level = candidate.skills[self.skill]
        return min(level / self.required_level, 1) * 100

    def to_dict(self):
        return {
            "type": "skill",
            "skill": self.skill,
            "required_level": self.required_level,
            "weight": self.weight,
        }
