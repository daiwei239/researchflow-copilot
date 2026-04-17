import json

from openai import OpenAI

from app.config import get_config


def _build_client() -> OpenAI:
    config = get_config()
    return OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )


def run_summary_impl(user_query: str, retrieved_context: str, planning_result: str) -> dict:
    if not retrieved_context.strip():
        return {
            "summary_result": "未检索到可用上下文，暂时无法生成摘要。",
            "messages": [
                {
                    "role": "system",
                    "content": "SummaryAgent: retrieved_context 为空，未执行摘要生成。",
                }
            ],
        }

    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "summary" not in subtasks:
                return {
                    "summary_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "SummaryAgent: 当前规划中未包含 summary 子任务，已跳过。",
                        }
                    ],
                }
    except Exception:
        pass

    config = get_config()
    client = _build_client()

    system_prompt = """
你是一个负责论文摘要总结的研究助手 Agent。
你的任务是基于给定的论文检索上下文，为用户生成简洁、准确、信息密度高的论文摘要。

要求：
1. 仅基于提供的检索上下文进行总结。
2. 不要编造论文中没有的信息。
3. 用 3~5 句话概括论文的研究目标、核心思路和主要结论。
4. 如果上下文信息不足，应明确说明“当前上下文不足以完整概括”，而不是强行补全。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

论文检索上下文：
{retrieved_context}

请生成该论文的摘要总结。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        summary_result = (response.choices[0].message.content or "").strip()
        return {
            "summary_result": summary_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"SummaryAgent: 已完成摘要生成，summary_result 长度为 {len(summary_result)}。",
                }
            ],
        }
    except Exception as exc:
        return {
            "summary_result": f"SummaryAgent 调用模型失败：{str(exc)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"SummaryAgent: 调用模型失败，错误信息：{str(exc)}",
                }
            ],
        }


def run_method_impl(user_query: str, retrieved_context: str, planning_result: str) -> dict:
    if not retrieved_context.strip():
        return {
            "method_result": "未检索到可用上下文，暂时无法总结核心方法。",
            "messages": [
                {
                    "role": "system",
                    "content": "MethodAgent: retrieved_context 为空，未执行核心方法总结。",
                }
            ],
        }

    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "core_method" not in subtasks:
                return {
                    "method_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "MethodAgent: 当前规划中未包含 core_method 子任务，已跳过。",
                        }
                    ],
                }
    except Exception:
        pass

    config = get_config()
    client = _build_client()

    system_prompt = """
你是一个负责论文核心方法提取的研究助手 Agent。
你的任务是基于给定的论文检索上下文，提炼论文采用的核心方法与技术路线。

要求：
1. 仅基于提供的检索上下文进行提炼。
2. 不要编造论文中没有的方法细节。
3. 用 3~5 句话概括论文的方法流程、关键模块或技术机制。
4. 如果信息不足，请明确说明当前上下文不足以完整还原方法。
5. 保持表述偏“方法总结”，不要写成结论或优点评价。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

论文检索上下文：
{retrieved_context}

请总结该论文的核心方法。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        method_result = (response.choices[0].message.content or "").strip()
        return {
            "method_result": method_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"MethodAgent: 已完成核心方法总结，method_result 长度为 {len(method_result)}。",
                }
            ],
        }
    except Exception as exc:
        return {
            "method_result": f"MethodAgent 调用模型失败：{str(exc)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"MethodAgent: 调用模型失败，错误信息：{str(exc)}",
                }
            ],
        }


def run_strengths_impl(user_query: str, retrieved_context: str, planning_result: str) -> dict:
    if not retrieved_context.strip():
        return {
            "strengths_result": "未检索到可用上下文，暂时无法总结关键创新点与优点。",
            "messages": [
                {
                    "role": "system",
                    "content": "StrengthsAgent: retrieved_context 为空，未执行创新点与优点总结。",
                }
            ],
        }

    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "strengths" not in subtasks:
                return {
                    "strengths_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "StrengthsAgent: 当前规划中未包含 strengths 子任务，已跳过。",
                        }
                    ],
                }
    except Exception:
        pass

    config = get_config()
    client = _build_client()

    system_prompt = """
你是一个负责论文创新点与优点提取的研究助手 Agent。
你的任务是基于给定的论文检索上下文，总结论文的关键创新点与主要优势。

要求：
1. 仅基于提供的检索上下文进行总结。
2. 不要编造论文中没有的创新点。
3. 用 2~4 句话概括论文最值得关注的创新与优点。
4. 如果优点依赖实验结果或对比结论，也要明确这是从上下文中得到的。
5. 如果信息不足，请明确说明当前上下文不足以完整总结创新点。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

论文检索上下文：
{retrieved_context}

请总结该论文的关键创新点与优点。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        strengths_result = (response.choices[0].message.content or "").strip()
        return {
            "strengths_result": strengths_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"StrengthsAgent: 已完成创新点与优点总结，strengths_result 长度为 {len(strengths_result)}。",
                }
            ],
        }
    except Exception as exc:
        return {
            "strengths_result": f"StrengthsAgent 调用模型失败：{str(exc)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"StrengthsAgent: 调用模型失败，错误信息：{str(exc)}",
                }
            ],
        }


def run_limitations_impl(user_query: str, retrieved_context: str, planning_result: str) -> dict:
    if not retrieved_context.strip():
        return {
            "limitations_result": "未检索到可用上下文，暂时无法总结局限。",
            "messages": [
                {
                    "role": "system",
                    "content": "LimitationsAgent: retrieved_context 为空，未执行局限总结。",
                }
            ],
        }

    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "limitations" not in subtasks:
                return {
                    "limitations_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "LimitationsAgent: 当前规划中未包含 limitations 子任务，已跳过。",
                        }
                    ],
                }
    except Exception:
        pass

    config = get_config()
    client = _build_client()

    system_prompt = """
你是一个负责论文局限总结的研究助手 Agent。
你的任务是基于给定的论文检索上下文，总结论文存在的局限、适用边界或潜在问题。

要求：
1. 仅基于提供的检索上下文进行总结。
2. 不要编造论文中没有明确支持的缺点。
3. 用 2~4 句话总结论文可能存在的局限。
4. 可以结合实验不足、适用范围、假设条件、泛化风险等角度，但必须有上下文依据。
5. 如果信息不足，请明确说明当前上下文不足以完整判断局限。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

论文检索上下文：
{retrieved_context}

请总结该论文的局限。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        limitations_result = (response.choices[0].message.content or "").strip()
        return {
            "limitations_result": limitations_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"LimitationsAgent: 已完成局限总结，limitations_result 长度为 {len(limitations_result)}。",
                }
            ],
        }
    except Exception as exc:
        return {
            "limitations_result": f"LimitationsAgent 调用模型失败：{str(exc)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"LimitationsAgent: 调用模型失败，错误信息：{str(exc)}",
                }
            ],
        }


def run_conclusion_impl(user_query: str, retrieved_context: str, planning_result: str) -> dict:
    if not retrieved_context.strip():
        return {
            "conclusion_result": "未检索到可用上下文，暂时无法生成结论。",
            "messages": [
                {
                    "role": "system",
                    "content": "ConclusionAgent: retrieved_context 为空，未执行结论生成。",
                }
            ],
        }

    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "conclusion" not in subtasks:
                return {
                    "conclusion_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "ConclusionAgent: 当前规划中未包含 conclusion 子任务，已跳过。",
                        }
                    ],
                }
    except Exception:
        pass

    config = get_config()
    client = _build_client()

    system_prompt = """
你是一个负责论文结论生成的研究助手 Agent。
你的任务是基于给定的论文检索上下文，直接回答当前用户问题，并给出简明结论。

要求：
1. 仅基于提供的检索上下文进行回答。
2. 不要编造论文中没有支持的结论。
3. 用 2~4 句话直接回答用户当前问题。
4. 结论应面向用户问题，而不是重复摘要或方法说明。
5. 如果信息不足，请明确说明当前上下文不足以直接回答该问题。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

论文检索上下文：
{retrieved_context}

请直接回答当前用户问题，并给出结论。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        conclusion_result = (response.choices[0].message.content or "").strip()
        return {
            "conclusion_result": conclusion_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"ConclusionAgent: 已完成结论生成，conclusion_result 长度为 {len(conclusion_result)}。",
                }
            ],
        }
    except Exception as exc:
        return {
            "conclusion_result": f"ConclusionAgent 调用模型失败：{str(exc)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"ConclusionAgent: 调用模型失败，错误信息：{str(exc)}",
                }
            ],
        }


def run_review_impl(
    user_query: str,
    summary_result: str,
    method_result: str,
    strengths_result: str,
    limitations_result: str,
    conclusion_result: str,
) -> dict:
    available_parts = [
        summary_result.strip(),
        method_result.strip(),
        strengths_result.strip(),
        limitations_result.strip(),
        conclusion_result.strip(),
    ]

    if not any(available_parts):
        return {
            "review_result": "没有可复核的子任务结果。",
            "messages": [
                {
                    "role": "system",
                    "content": "ReviewerAgent: 上游子任务结果为空，未执行复核。",
                }
            ],
        }

    config = get_config()
    client = _build_client()

    system_prompt = """
你是一个负责论文分析一致性复核的研究助手 Agent。
你的任务是检查摘要、方法、创新点与优点、局限、结论之间是否一致，并指出明显问题。

要求：
1. 仅基于给定的各项分析结果进行复核。
2. 不要编造原文没有的信息。
3. 用 2~4 句话给出整体复核意见。
4. 复核重点包括：
   - 各部分之间是否自洽
   - 结论是否与方法和优缺点一致
   - 是否存在明显遗漏或相互矛盾
5. 如果整体基本一致，也要明确说明。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

摘要结果：
{summary_result or "未提供"}

方法结果：
{method_result or "未提供"}

创新点与优点结果：
{strengths_result or "未提供"}

局限结果：
{limitations_result or "未提供"}

结论结果：
{conclusion_result or "未提供"}

请对以上结果做一致性复核。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        review_result = (response.choices[0].message.content or "").strip()
        return {
            "review_result": review_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"ReviewerAgent: 已完成整体复核，review_result 长度为 {len(review_result)}。",
                }
            ],
        }
    except Exception as exc:
        return {
            "review_result": f"ReviewerAgent 调用模型失败：{str(exc)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"ReviewerAgent: 调用模型失败，错误信息：{str(exc)}",
                }
            ],
        }
