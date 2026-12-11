from app.domain.models import Criterion


class SalaryCriterion(Criterion):
    def __init__(self, min_salary, max_salary, weight):
        if min_salary <= 0 or min_salary > max_salary:
            raise ValueError("Atlyginimo intervalas neteisingas")
        self.min_salary = min_salary
        self.max_salary = max_salary
        self.weight = weight

    def name(self):
        return "atlyginimas"

    def description(self):
        return f"Atlyginimas: {self.min_salary}–{self.max_salary}"

    def score(self, candidate):
        expectation = candidate.salary_expectation
        if expectation is None:
            return None
        if expectation <= self.max_salary:
            return 100
        allowed_excess = 0.1 * self.max_salary
        if expectation <= self.max_salary + allowed_excess:
            return (1 - (expectation - self.max_salary) / allowed_excess) * 100
        return 0

    def to_dict(self):
        return {
            "type": "salary",
            "min_salary": self.min_salary,
            "max_salary": self.max_salary,
            "weight": self.weight,
        }
