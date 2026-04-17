name: innovation_strengths_skill
description: Reuse the current document strengths sub-agent prompt and logic to extract key innovations and strengths from `user_query` and `retrieved_context`.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - paper_strengths
  - paper_innovation_analysis
  - followup_document_qa

## 输入说明

- `user_query`: 当前用户问题，会直接传入现有 StrengthsAgent。
- `retrieved_context`: 文档检索上下文，是抽取创新点与优点的核心依据。
- `planning_result`: 可选。若存在，则沿用当前子 agent 对 `strengths` 子任务的判断逻辑。
- `document_path`: 可选。用于保持与现有 document workflow 状态结构一致。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 创新点与优点提取结果，对应当前工作流里的 `strengths_result`。
- `meta`: 元信息，包含 `skill_name`、`result_field`、以及 sub-agent 返回的 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 将该 skill 用于“创新点、优势、贡献、亮点”这类问题，保持和当前 strengths 子 agent 的职责边界一致。
- 不要在本 skill 内新增新的评估维度，保持现有 StrengthsAgent 的任务定义不变。
- 上游若提供 `planning_result`，建议保持原样传递，以复用当前 fan-out 任务选择逻辑。
- 当 `retrieved_context` 缺失时，接受现有 agent 的兜底返回，避免凭空补写创新点。
