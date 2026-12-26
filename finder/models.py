from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Lead:
    id: str
    title: str
    poster: str
    location: str
    source: str
    url: str
    summary: str
    posted: str = ""
    posted_at: str = ""
    work_type: str = ""
    salary: str = ""
    contact: str = ""
    platform: str = ""
    skills: list[str] = field(default_factory=list)
    client_type: str = "individual"
    score: int = 0
    reasons: list[str] = field(default_factory=list)
    individual_fit: int = 0
    skill_fit: int = 0
    big_company_fit: int = 0

    def to_dict(self) -> dict:
        return asdict(self)
