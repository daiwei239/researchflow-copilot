from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import List

from app.skills.types import SkillResult


@dataclass
class SkillDefinition:
    """
    Skill definition metadata.
    """

    name: str
    description: str
    applicable_inputs: List[str] = field(default_factory=list)
    required_state_fields: List[str] = field(default_factory=list)
    output_fields: List[str] = field(default_factory=list)
    agents: List[str] = field(default_factory=list)
    default_dimensions: List[str] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class BaseSkill(ABC):
    name: str = ""
    description: str = ""
    version: str = "0.1.0"
    skill_type: str = ""
    supported_tasks: List[str] = []

    @abstractmethod
    def run(self, **kwargs) -> SkillResult:
        raise NotImplementedError
