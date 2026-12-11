from app.domain.models import MANUAL_REVIEW, NOT_SUITABLE, SUITABLE, UNKNOWN, Evaluation

DEFAULT_REVIEW_ZONE = {"min_score": 50, "max_score": 65}


class InvalidWeightsError(ValueError):
    pass


def evaluate(candidate, position, review_zone=DEFAULT_REVIEW_ZONE):
    check_weights(position.criteria)

    missing_skills = []
    for skill in position.required_skills:
        if skill not in candidate.skills:
            missing_skills.append(skill)
    if len(missing_skills) > 0:
        note = "Netenkinti privalomi reikalavimai: " + ", ".join(missing_skills)
        return Evaluation(None, NOT_SUITABLE, {}, note, [])

    score = 0
    explanation = {}
    unknown_criteria = []
    for criterion in position.criteria:
        percent = criterion.score(candidate)
        if percent is None:
            unknown_criteria.append(criterion.name())
            explanation[criterion.name()] = UNKNOWN
        else:
            score = score + percent * criterion.weight
            explanation[criterion.name()] = round(percent)
    score = round(score, 2)

    recommendation, note = decide(score, unknown_criteria, review_zone)
    weakest_criteria = find_weakest(explanation)
    return Evaluation(score, recommendation, explanation, note, weakest_criteria)


def check_weights(criteria):
    total = 0
    for criterion in criteria:
        if criterion.weight <= 0:
            raise InvalidWeightsError("Neteisingi pozicijos svoriai")
        total = total + criterion.weight
    if round(total, 3) != 1:
        raise InvalidWeightsError("Neteisingi pozicijos svoriai")


def find_weakest(explanation):
    lowest = 100
    for percent in explanation.values():
        if percent != UNKNOWN and percent < lowest:
            lowest = percent

    weakest = []
    for name, percent in explanation.items():
        if percent == UNKNOWN:
            weakest.append(f"{name} (nežinoma)")
        elif percent == lowest and percent < 100:
            weakest.append(f"{name} ({percent} %)")
    return weakest


def decide(score, unknown_criteria, review_zone):
    min_score = review_zone["min_score"]
    max_score = review_zone["max_score"]
    if len(unknown_criteria) > 0:
        return MANUAL_REVIEW, "Trūksta duomenų: " + ", ".join(unknown_criteria)
    if min_score <= score <= max_score:
        return MANUAL_REVIEW, f"Balas ribinėje zonoje ({min_score}–{max_score})"
    if score < min_score:
        return NOT_SUITABLE, ""
    return SUITABLE, ""
