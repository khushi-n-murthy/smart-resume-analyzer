from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SkillGapChartData:
    labels:  List[str] = field(default_factory=list)
    matched: List[int] = field(default_factory=list)
    missing: List[int] = field(default_factory=list)


@dataclass
class ScoreBreakdown:
    cosine_similarity:    float = 0.0
    cosine_contribution:  float = 0.0
    keyword_match_rate:   float = 0.0
    keyword_contribution: float = 0.0
    skill_bonus:          float = 0.0
    bonus_contribution:   float = 0.0
    jd_skills_found:      int   = 0
    resume_skills_found:  int   = 0


@dataclass
class AnalysisResult:
    candidate_name:        str                  = "Unknown"
    ats_score:             int                  = 0
    matched_keywords:      List[str]            = field(default_factory=list)
    missing_keywords:      List[str]            = field(default_factory=list)
    skill_gap_chart_data:  SkillGapChartData    = field(default_factory=SkillGapChartData)
    score_breakdown:       ScoreBreakdown       = field(default_factory=ScoreBreakdown)
    cover_letter:          str                  = ""
    career_roadmap:        List[str]            = field(default_factory=list)
    optimizer_suggestions: List[str]            = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialise to a plain dict for JSON responses."""
        return {
            "candidate_name":        self.candidate_name,
            "ats_score":             self.ats_score,
            "matched_keywords":      self.matched_keywords,
            "missing_keywords":      self.missing_keywords,
            "skill_gap_chart_data":  {
                "labels":  self.skill_gap_chart_data.labels,
                "matched": self.skill_gap_chart_data.matched,
                "missing": self.skill_gap_chart_data.missing,
            },
            "score_breakdown": {
                "cosine_similarity":    self.score_breakdown.cosine_similarity,
                "cosine_contribution":  self.score_breakdown.cosine_contribution,
                "keyword_match_rate":   self.score_breakdown.keyword_match_rate,
                "keyword_contribution": self.score_breakdown.keyword_contribution,
                "skill_bonus":          self.score_breakdown.skill_bonus,
                "bonus_contribution":   self.score_breakdown.bonus_contribution,
                "jd_skills_found":      self.score_breakdown.jd_skills_found,
                "resume_skills_found":  self.score_breakdown.resume_skills_found,
            },
            "cover_letter":          self.cover_letter,
            "career_roadmap":        self.career_roadmap,
            "optimizer_suggestions": self.optimizer_suggestions,
        }