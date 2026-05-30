from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class JobDescription:
    raw_text:    str
    title:       Optional[str]       = None
    company:     Optional[str]       = None
    skills:      List[str]           = field(default_factory=list)
    by_category: dict                = field(default_factory=dict)

    @classmethod
    def from_text(cls, text: str) -> "JobDescription":
        """
        Construct a JobDescription by running keyword extraction.
        Convenience factory used in tests and the analysis pipeline.
        """
        from core.nlp.keyword_extractor import extract_skills_from_jd
        result = extract_skills_from_jd(text)
        return cls(
            raw_text=text,
            skills=result.get("skills", []),
            by_category=result.get("by_category", {}),
        )