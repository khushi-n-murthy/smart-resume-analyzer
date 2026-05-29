# backend/models/resume.py
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ParsedResume:
    raw_text: str
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    skills: List[str] = field(default_factory=list)
    experience_years: Optional[str] = None
    education: Optional[str] = None
    work_history: List[str] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)