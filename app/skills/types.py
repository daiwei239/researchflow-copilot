from typing import Any, Dict, Optional, TypedDict


class SkillResult(TypedDict, total=False):
    success: bool
    result: Any
    meta: Dict[str, Any]
    error: Optional[str]
