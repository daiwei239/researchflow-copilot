name: method_skill
description: Reuse the current document method sub-agent prompt and logic to extract the core method from `user_query` and `retrieved_context`.
version: 0.1.0
skill_type: internal
supported_tasks:
  - document_analysis
  - paper_method
  - followup_document_qa

## 输入说明

- `user_query`: 当前用户问题，会直接传入现有 MethodAgent。
- `retrieved_context`: 文档检索上下文，是提炼核心方法的主要来源。
- `planning_result`: 可选。若存在，则沿用当前子 agent 对 `core_method` 子任务的判断逻辑。
- `document_path`: 可选。仅用于保持 document workflow 状态兼容。

## 输出说明

- `success`: 是否成功完成 skill 执行。
- `result`: 核心方法提取结果，对应当前工作流里的 `method_result`。
- `meta`: 元信息，包含 `skill_name`、`result_field`、以及 sub-agent 返回的 `messages`。
- `error`: 执行失败时的错误信息，成功时为 `null`。

## Best Practices

- 保持 `retrieved_context` 尽量覆盖方法章节、实验设置和技术细节，这样结果会更稳定。
- 若上游已提供 `planning_result`，应继续复用它，避免 method skill 脱离当前任务拆解。
- 本 skill 不重新定义方法抽取规则，而是完全复用现有 MethodAgent 的提示词和输出风格。
- 对 follow-up 场景，建议继续沿用已有上下文，而不是切换新的方法定义口径。
