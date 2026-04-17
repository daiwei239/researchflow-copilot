name: summary_skill
description: Reuse the current document summary sub-agent prompt and logic to generate a paper summary from `user_query` and `retrieved_context`.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - paper_summary
  - followup_document_qa

## 输入说明

- `user_query`: 当前用户问题，会直接传入现有 SummaryAgent 的用户提示。
- `retrieved_context`: 文档检索上下文，是生成摘要的核心依据。
- `planning_result`: 可选。若存在，则沿用当前子 agent 的规划判断逻辑，只在包含 `summary` 子任务时执行。
- `document_path`: 可选。为了与当前 document workflow 状态结构兼容而保留。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 论文摘要文本，对应当前工作流里的 `summary_result`。
- `meta`: 元信息，包含 `skill_name`、`result_field`、以及沿用 sub-agent 返回的 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 优先复用 retrieval 阶段产出的 `retrieved_context`，不要在本 skill 内重复做文档检索。
- 保持 `planning_result` 的传入方式与现有 planner 输出一致，避免改变当前任务拆解语义。
- 该 skill 直接包装现有 SummaryAgent，因此摘要口径、长度与表述风格会跟当前 document 子 agent 保持一致。
- 如果 `retrieved_context` 为空，允许按现有 agent 逻辑返回兜底说明，而不是强行生成内容。
