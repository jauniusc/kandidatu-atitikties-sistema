SUITABLE = "TINKAMAS"
NOT_SUITABLE = "NETINKAMAS"
MANUAL_REVIEW = "PERŽIŪRĖTI RANKINIU BŪDU"
UNKNOWN = "nežinoma"

ROLE_ADMIN = "admin"
ROLE_HR = "hr"
ROLE_CANDIDATE = "kandidatas"

STATUS_NEW = "NEPERŽIŪRĖTA"
CANDIDATE_STATUSES = [STATUS_NEW, "PATVIRTINTA", "ATMESTA", "TOLESNEI PERŽIŪRAI"]


class Candidate:
    def __init__(self, name, skills, experience_years=None, salary_expectation=None, education=None):
        self.name = name
        self.skills = skills
        self.experience_years = experience_years
        self.salary_expectation = salary_expectation
        self.education = education


class Criterion:
    def name(self):
        raise NotImplementedError

    def description(self):
        raise NotImplementedError

    def score(self, candidate):
        raise NotImplementedError

    def to_dict(self):
        raise NotImplementedError


class Position:
    def __init__(self, id, title, required_skills, criteria):
        self.id = id
        self.title = title
        self.required_skills = required_skills
        self.criteria = criteria


class Evaluation:
    def __init__(self, score, recommendation, explanation, note, weakest_criteria):
        self.score = score
        self.recommendation = recommendation
        self.explanation = explanation
        self.note = note
        self.weakest_criteria = weakest_criteria

    def to_dict(self):
        return {
            "score": self.score,
            "recommendation": self.recommendation,
            "explanation": self.explanation,
            "note": self.note,
            "weakest_criteria": self.weakest_criteria,
        }
