from __future__ import annotations

from .config import HIRING_SIGNALS, JOB_SEEKER_SIGNALS, SOFTWARE_TERMS, USER_SKILLS
from .models import Lead


def _blob(lead: Lead) -> str:
    return " ".join(
        [lead.title, lead.poster, lead.summary, lead.work_type, lead.location]
    ).lower()


def looks_like_software(text: str) -> bool:
    return any(term in text.lower() for term in SOFTWARE_TERMS)


def is_hiring_person(text: str) -> bool:
    lower = text.lower()
    if any(term in lower for term in JOB_SEEKER_SIGNALS):
        return False
    return any(term in lower for term in HIRING_SIGNALS) or (
        looks_like_software(lower) and any(word in lower for word in ("need", "looking for", "hire", "hiring"))
    )


def matched_skills(text: str) -> list[str]:
    lower = text.lower()
    return [skill for skill in USER_SKILLS if skill in lower]


def score_lead(lead: Lead) -> Lead:
    text = _blob(lead)
    lead.skills = matched_skills(text)
    reasons: list[str] = []
    individual = 40
    skill = 0

    if any(term in text for term in HIRING_SIGNALS):
        individual += 25
        reasons.append("Person is asking for a developer or IT help")
    if lead.platform:
        individual += 10
        reasons.append(f"Public {lead.platform} profile or post you can message")
    if lead.contact:
        individual += 16
        reasons.append(f"Public contact: {lead.contact}")
    if any(token in text for token in ("saudi", "riyadh", "jeddah", "ksa", "dammam")):
        individual += 8
        reasons.append("Saudi Arabia mentioned")
    if lead.skills:
        skill += min(40, 10 * len(lead.skills))
        reasons.append("Mentions your stack: " + ", ".join(lead.skills[:5]))
    if looks_like_software(text):
        skill += 16

    lead.client_type = "individual"
    lead.individual_fit = max(0, min(100, individual))
    lead.skill_fit = max(0, min(100, skill))
    lead.big_company_fit = 0
    lead.score = max(0, min(100, int(lead.individual_fit * 0.6 + lead.skill_fit * 0.4)))
    lead.reasons = reasons[:6]
    return lead
