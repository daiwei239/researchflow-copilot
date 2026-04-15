from dataclasses import asdict, dataclass, field
from typing import List


@dataclass
class SkillDefinition:
    """
    Skill 的统一定义。

    这里先不做复杂运行逻辑，只先把“一个 skill 是什么”描述清楚。
    后面可以继续扩展：
    - skill 绑定哪些 agents
    - skill 绑定哪些 prompts
    - skill 的输入输出规范
    - skill 的 artifact 规范
    """
    # skill 唯一名称
    name: str

    # skill 简介
    description: str

    # 适用场景 / 输入类型说明
    applicable_inputs: List[str] = field(default_factory=list)

    # 执行这个 skill 需要 state 中具备哪些字段
    required_state_fields: List[str] = field(default_factory=list)

    # 这个 skill 主要会产出哪些结果字段
    output_fields: List[str] = field(default_factory=list)

    # skill 内部包含哪些 agents / sub-agents
    agents: List[str] = field(default_factory=list)

    # 默认分析维度（更偏业务语义）
    default_dimensions: List[str] = field(default_factory=list)

    # 备注
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)