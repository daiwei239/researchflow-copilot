from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable
from uuid import uuid4

from app.agents.sub_agents.contracts import SubagentOutput, build_subagent_output
from app.workflow.state import ResearchFlowState


InputBuilder = Callable[[ResearchFlowState], dict[str, Any]]
SkillFactory = Callable[[], Any]


@dataclass(frozen=True)
class SubagentSpec:
    agent_name: str
    result_field: str
    skill_factory: SkillFactory
    input_builder: InputBuilder | None = None
    max_retries: int = 0
    failure_mode: str = "soft"


@dataclass(frozen=True)
class ParallelSubagentTask:
    task_id: str
    spec: SubagentSpec
    input_state: dict[str, Any]


def _build_parent_scope_summary(state: ResearchFlowState | None) -> dict[str, Any]:
    if not state:
        return {
            "task_type": "",
            "document_path": None,
            "document_paths_count": 0,
            "followup_mode": False,
        }

    document_paths = state.get("document_paths") or []
    return {
        "task_type": state.get("task_type", ""),
        "document_path": state.get("document_path"),
        "document_paths_count": len(document_paths),
        "followup_mode": bool(state.get("followup_mode", False)),
    }


def _build_value_preview(value: Any, *, max_chars: int = 160) -> Any:
    if value is None:
        return None

    if isinstance(value, str):
        normalized = " ".join(value.split())
        if len(normalized) <= max_chars:
            return normalized
        return f"{normalized[: max_chars - 3]}..."

    if isinstance(value, list):
        return {
            "type": "list",
            "length": len(value),
            "preview": [_build_value_preview(item, max_chars=60) for item in value[:3]],
        }

    if isinstance(value, dict):
        preview: dict[str, Any] = {}
        for key in list(value.keys())[:5]:
            preview[str(key)] = _build_value_preview(value[key], max_chars=60)
        return {
            "type": "dict",
            "keys": list(value.keys())[:5],
            "preview": preview,
        }

    return str(value)


def _build_local_memory_scope(
    *,
    spec: SubagentSpec,
    input_state: dict[str, Any],
    skill_result: dict[str, Any],
    parent_state: ResearchFlowState | None,
) -> dict[str, Any]:
    result_text = str(skill_result.get("result", "") or "")
    error_text = skill_result.get("error")
    internal_messages = list((skill_result.get("meta") or {}).get("messages", []))

    reusable_summary_parts = [
        f"agent={spec.agent_name}",
        f"result_field={spec.result_field}",
        f"success={bool(skill_result.get('success', False))}",
        f"input_keys={','.join(sorted(input_state.keys()))}",
    ]
    if result_text:
        reusable_summary_parts.append(
            f"result_preview={_build_value_preview(result_text, max_chars=120)}"
        )
    if error_text:
        reusable_summary_parts.append(f"error={error_text}")

    return {
        "scope_id": f"{spec.agent_name}:{uuid4().hex[:12]}",
        "agent_name": spec.agent_name,
        "result_field": spec.result_field,
        "parent_scope": _build_parent_scope_summary(parent_state),
        "input_memory": {
            key: _build_value_preview(value)
            for key, value in input_state.items()
        },
        "result_memory": {
            "success": bool(skill_result.get("success", False)),
            "result_preview": _build_value_preview(result_text, max_chars=200),
            "error": error_text,
        },
        "trace_memory": {
            "internal_message_count": len(internal_messages),
            "internal_message_preview": [
                _build_value_preview(message.get("content", ""), max_chars=100)
                for message in internal_messages[:3]
                if isinstance(message, dict)
            ],
            "artifact_keys": list(((skill_result.get("meta") or {}).get("artifacts", {}) or {}).keys()),
            "evidence_count": len(list((skill_result.get("meta") or {}).get("evidence", []) or [])),
        },
        "reusable_summary": " | ".join(reusable_summary_parts),
    }


def _build_artifact_preview(artifacts: dict[str, Any]) -> dict[str, Any]:
    preview: dict[str, Any] = {}
    for key, value in list(artifacts.items())[:5]:
        preview[key] = _build_value_preview(value, max_chars=120)
    return preview


def build_subagent_trace(task_id: str, subagent_output: SubagentOutput) -> dict[str, Any]:
    local_memory = subagent_output["meta"].get("local_memory") or {}
    artifacts = subagent_output["meta"].get("artifacts") or {}
    evidence = subagent_output["meta"].get("evidence") or []
    return {
        "task_id": task_id,
        "scope_id": local_memory.get("scope_id"),
        "agent_name": subagent_output["meta"].get("agent_name"),
        "result_field": subagent_output["result_field"],
        "success": subagent_output["success"],
        "error": subagent_output.get("error"),
        "public_messages": subagent_output["meta"].get("public_messages", []),
        "local_context": subagent_output["meta"].get("local_context"),
        "execution_summary": subagent_output["meta"].get("execution_summary", ""),
        "reusable_summary": local_memory.get("reusable_summary", ""),
        "artifact_keys": list(artifacts.keys()),
        "artifact_preview": _build_artifact_preview(artifacts),
        "evidence_count": len(evidence),
        "evidence_preview": [_build_value_preview(item, max_chars=120) for item in evidence[:3]],
        "local_memory": local_memory,
    }


def run_subagent_with_input(
    spec: SubagentSpec,
    *,
    input_state: dict[str, Any],
    parent_state: ResearchFlowState | None = None,
) -> SubagentOutput:
    local_context = {
        "agent_name": spec.agent_name,
        "result_field": spec.result_field,
        "input_keys": sorted(input_state.keys()),
        "parent_scope": _build_parent_scope_summary(parent_state),
    }

    attempts = 0
    max_attempts = max(1, spec.max_retries + 1)
    skill_result: dict[str, Any]
    while True:
        attempts += 1
        try:
            skill = spec.skill_factory()
            skill_result = skill.run(**input_state)
            break
        except Exception as exc:
            if attempts < max_attempts:
                continue
            skill_result = {
                "success": False,
                "result": "",
                "meta": {
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                f"{spec.agent_name}: isolated subagent execution failed: {exc}"
                            ),
                        }
                    ]
                },
                "error": str(exc),
            }
            break

    subagent_output = build_subagent_output(
        agent_name=spec.agent_name,
        result_field=spec.result_field,
        skill_result=skill_result,
        input_state=input_state,
    )
    subagent_output["meta"]["local_memory"] = _build_local_memory_scope(
        spec=spec,
        input_state=input_state,
        skill_result=skill_result,
        parent_state=parent_state,
    )
    subagent_output["meta"]["local_context"] = local_context
    subagent_output["meta"]["attempts"] = attempts
    subagent_output["meta"]["failure_mode"] = spec.failure_mode
    subagent_output["meta"]["execution_summary"] = (
        f"{spec.agent_name} executed in isolated scope with "
        f"{len(local_context['input_keys'])} input fields and {attempts} attempt(s)."
    )
    return subagent_output


def run_subagent(spec: SubagentSpec, state: ResearchFlowState) -> SubagentOutput:
    if spec.input_builder is None:
        raise ValueError(f"{spec.agent_name} requires explicit input_state.")

    input_state = spec.input_builder(state)
    return run_subagent_with_input(
        spec,
        input_state=input_state,
        parent_state=state,
    )


def to_workflow_update(subagent_output: SubagentOutput) -> dict[str, Any]:
    return {
        subagent_output["result_field"]: subagent_output["result"],
        "messages": subagent_output["meta"].get("public_messages", []),
        "subagent_traces": [
            build_subagent_trace(
                subagent_output["meta"].get("local_memory", {}).get("scope_id")
                or subagent_output["meta"].get("agent_name", "subagent"),
                subagent_output,
            )
        ],
    }


def run_subagents_in_parallel(
    tasks: list[ParallelSubagentTask],
    *,
    parent_state: ResearchFlowState | None = None,
    max_workers: int | None = None,
) -> list[dict[str, Any]]:
    if not tasks:
        return []

    if max_workers is None:
        max_workers = min(4, len(tasks))

    indexed_results: dict[str, dict[str, Any]] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_task = {
            executor.submit(
                run_subagent_with_input,
                task.spec,
                input_state=task.input_state,
                parent_state=parent_state,
            ): task
            for task in tasks
        }

        for future in as_completed(future_to_task):
            task = future_to_task[future]
            output = future.result()
            indexed_results[task.task_id] = {
                "task_id": task.task_id,
                "output": output,
            }

    return [indexed_results[task.task_id] for task in tasks if task.task_id in indexed_results]
