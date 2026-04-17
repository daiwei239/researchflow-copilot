# ResearchFlow Copilot

ResearchFlow Copilot 是一个基于 LangGraph 的多阶段分析项目，当前主要支持三类任务：

- `document_analysis`：对论文 PDF 做检索、分解、总结与报告生成
- `jd_analysis`：对岗位 JD 做结构化分析
- `github_analysis`：对 GitHub 仓库做上下文抓取与总结分析

项目同时提供：

- FastAPI 接口
- CLI 运行入口
- SQLite 历史记录存储
- document internal skills 机制

## Current Status

当前 document 主链路已经切换为：

`agent entrypoint -> internal skill -> document implementation -> model`

这意味着：

- workflow 里的 agent 入口函数名保持不变
- document 子任务执行改为通过 internal skill 调用
- skill 负责统一返回 `SkillResult`
- report 仍通过 `ReportRenderSkill` 生成论文风格 Markdown

## Project Structure

核心目录如下：

```text
app/
  agents/
    sub_agents/
      summary_agent.py
      method_agent.py
      strengths_agent.py
      limitations_agent.py
      conclusion_agent.py
      reviewer_agent.py
  api/
    routes.py
  skills/
    base.py
    types.py
    registry.py
    load_internal_skills.py
    internal/
      retrieval_skill/
      github_fetch_skill/
      report_render_skill/
      summary_skill/
      method_skill/
      innovation_strengths_skill/
      limitations_skill/
      conclusion_skill/
      review_skill/
      document_agent_impls.py
      document_analysis_skill_utils.py
  storage/
    history_store.py
  workflow/
    graph.py
    state.py
tests/
  test_document_regression.py
```

## Document Workflow

`document_analysis` 当前是一个 fan-out / fan-in 的多阶段链路：

```text
dispatcher
  -> retrieval
  -> planner
  -> summary
  -> method
  -> strengths
  -> limitations
  -> conclusion
  -> reviewer
  -> report
```

职责说明：

- `dispatcher`：识别任务类型
- `retrieval`：解析 PDF、构建或复用 `retrieved_context`
- `planner`：生成 document 子任务规划
- `summary`：生成论文摘要
- `method`：提取核心方法
- `strengths`：提取创新点与优点
- `limitations`：总结局限
- `conclusion`：直接回答当前用户问题
- `reviewer`：对各子结果做一致性复核
- `report`：输出最终论文风格报告

## Internal Skills

当前已注册的 internal skills：

- `RetrievalSkill`
- `GithubFetchSkill`
- `ReportRenderSkill`
- `SummarySkill`
- `MethodSkill`
- `InnovationStrengthsSkill`
- `LimitationsSkill`
- `ConclusionSkill`
- `ReviewSkill`

### Document Skills

document analysis 相关的 internal skills 位于 `app/skills/internal/`：

- `summary_skill`
- `method_skill`
- `innovation_strengths_skill`
- `limitations_skill`
- `conclusion_skill`
- `review_skill`

每个 skill 目录下都包含：

- `SKILL.md`
- `skill.py`

这些 skill 的共同特点：

- 继承 `BaseSkill`
- 返回统一 `SkillResult` 结构
- 保持与当前 document 子任务一致的输入输出字段

统一返回结构：

```python
{
    "success": bool,
    "result": Any,
    "meta": dict,
    "error": str | None,
}
```

### Agent to Skill Mapping

当前 document 子 agent 与 skill 的映射关系：

- `run_summary_agent` -> `SummarySkill`
- `run_method_agent` -> `MethodSkill`
- `run_strengths_agent` -> `InnovationStrengthsSkill`
- `run_limitations_agent` -> `LimitationsSkill`
- `run_conclusion_agent` -> `ConclusionSkill`
- `run_reviewer_agent` -> `ReviewSkill`

注意：

- `strengths_agent` 的 workflow 输出字段仍然保持 `strengths_result`
- 主流程 graph 与 state 字段没有被重命名

## API Endpoints

当前 FastAPI 路由：

- `POST /analyze`
- `POST /analyze-document-upload`
- `GET /history`
- `GET /history/{record_id}`

### 1. Analyze Existing Inputs

统一分析入口：

```json
POST /analyze
{
  "task": "document",
  "query": "请总结这篇论文的方法与优点",
  "document_path": "data/uploads/demo.pdf"
}
```

支持：

- `task=document`
- `task=jd`
- `task=github`

### 2. Upload PDF and Analyze

上传 PDF 并立即走 document 主流程：

```http
POST /analyze-document-upload
Content-Type: multipart/form-data
```

表单字段：

- `file`
- `query`
- `session_id`

### 3. Follow-up Reuse

document follow-up 支持通过历史记录复用 `retrieved_context`：

- 传 `session_id`
- 或传 `history_record_id`

follow-up 模式下，系统会优先复用历史：

- `retrieved_context`
- `planning_result`
- `summary_result`
- `method_result`
- `strengths_result`
- `limitations_result`
- `conclusion_result`
- `review_result`

## Storage

历史分析结果存储在 SQLite 中，核心字段包括：

- `session_id`
- `task_type`
- `user_query`
- `document_path`
- `retrieved_context`
- `planning_result`
- `summary_result`
- `method_result`
- `strengths_result`
- `limitations_result`
- `conclusion_result`
- `review_result`
- `repo_readme`
- `repo_tree`
- `repo_dependency_text`
- `repo_config_text`
- `final_report`
- `messages_json`

## Run Locally

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start API

```bash
uvicorn app.server:app --reload
```

启动后可访问：

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/docs`

### 3. Run CLI

示例：

```bash
python -m app.main --task document --document-path data/uploads/demo.pdf --query "请总结这篇论文的方法、优点与局限"
```

也可以运行：

- `--task jd`
- `--task github`

## Environment Variables

项目主要使用以下环境变量：

- `MODEL_NAME`
- `API_KEY`
- `BASE_URL`
- `UPLOAD_DIR`
- `VECTOR_STORE_DIR`
- `HISTORY_DB_PATH`
- `EMBEDDING_MODEL`
- `RAG_CHUNK_SIZE`
- `RAG_CHUNK_OVERLAP`
- `RAG_TOP_K`

默认配置定义在 [app/config.py](/d:/DDocuments/researchflow-copilot/app/config.py:1)。

## Regression Validation

已补充 document 回归测试，覆盖以下链路：

1. document 上传分析
2. document follow-up 复用历史 `retrieved_context`
3. summary/method/strengths/limitations/conclusion/reviewer 通过 skill 执行
4. report 输出论文风格报告

测试文件：

[tests/test_document_regression.py](/d:/DDocuments/researchflow-copilot/tests/test_document_regression.py:1)

运行命令：

```bash
.venv\Scripts\python.exe -m unittest tests.test_document_regression -v
```

## Mermaid Graph

当前 workflow graph 如下：

```mermaid
graph TD;
    __start__(<p>__start__</p>)
    dispatcher(dispatcher)
    retrieval(retrieval)
    analysis(analysis)
    jd_analysis(jd_analysis)
    github_analysis(github_analysis)
    report(report)
    unsupported(unsupported)
    planner(planner)
    summary(summary)
    method(method)
    strengths(strengths)
    limitations(limitations)
    conclusion(conclusion)
    reviewer(reviewer)
    __end__(<p>__end__</p>)
    __start__ --> dispatcher;
    dispatcher -.-> retrieval;
    dispatcher -.-> jd_analysis;
    dispatcher -.-> github_analysis;
    dispatcher -.-> unsupported;
    retrieval --> planner;
    planner --> summary;
    planner --> method;
    planner --> strengths;
    planner --> limitations;
    summary --> conclusion;
    method --> conclusion;
    strengths --> conclusion;
    limitations --> conclusion;
    conclusion --> reviewer;
    reviewer --> report;
    jd_analysis --> report;
    github_analysis --> report;
    report --> __end__;
    unsupported --> __end__;
```
