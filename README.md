# ResearchFlow Copilot

一个基于 **LangGraph** 的多任务研究与项目分析助理，当前支持：

- **技术文档分析（document_analysis）**
- **岗位 JD 分析（jd_analysis）**
- **GitHub 仓库分析（github_analysis）**

系统通过 **Dispatcher → 对应分析链路 → Report** 的方式完成任务识别、内容分析与结构化报告生成，并支持将最终报告自动保存为本地 Markdown 文件。

---

## 项目简介

ResearchFlow Copilot 是一个面向 **研究资料、岗位信息和开源项目内容** 的分析型 Agent 系统。

这个项目的重点不是做一个“通用聊天机器人”，而是围绕以下目标构建一个**边界清晰、结构明确、可扩展**的小型工作流系统：

- 自动识别任务类型
- 对不同输入进入不同分析链路
- 生成统一格式的结构化报告
- 便于后续继续扩展更多分支和工具能力

当前版本聚焦三个典型场景：

### 1. 技术文档分析
输入 PDF 文档，系统自动完成：
- 文档解析
- 文本切块与相关内容检索
- 基于检索上下文的分析总结
- Markdown 报告生成与保存

### 2. 岗位 JD 分析
输入岗位描述文本，系统自动完成：
- 岗位关键信息提取
- 核心技术要求总结
- 加分项分析
- 面向用户的准备建议生成

### 3. GitHub 仓库分析
输入 GitHub 仓库链接，系统自动完成：
- README 抓取
- 项目定位总结
- 技术栈分析
- Agent / RAG / Workflow / Memory 能力判断
- 学习价值与简历价值分析

---

## 当前已实现功能

### Workflow 与 Agent 节点
- 使用 **LangGraph** 实现工作流编排
- 已实现以下核心节点：
  - `DispatcherAgent`
  - `RetrievalAgent`
  - `AnalysisAgent`
  - `JDAnalysisAgent`
  - `GitHubAnalysisAgent`
  - `ReportAgent`

### 文档分析能力
- 支持本地 PDF 文档读取
- 支持基础文本清洗
- 支持轻量级 chunk 切分
- 支持基于 query 的粗粒度相关内容检索
- 支持基于检索结果的文档分析与总结

### JD 分析能力
- 支持直接输入岗位 JD 文本
- 支持结构化提取岗位要求与准备建议
- 支持统一格式报告输出

### GitHub 分析能力
- 支持输入 GitHub 仓库链接
- 支持抓取 README 内容
- 支持基于 README 生成仓库分析报告

### 报告输出
- 支持统一 Markdown 报告生成
- 支持自动保存到 `outputs/` 目录
- 当前可输出：
  - `document_analysis_report.md`
  - `jd_analysis_report.md`
  - `github_analysis_report.md`

---

## 工作流设计

### 文档分析链路

`Dispatcher -> Retrieval -> Analysis -> Report`

执行过程：
1. Dispatcher 识别任务为 `document_analysis`
2. RetrievalAgent 读取 PDF、切块并检索相关内容
3. AnalysisAgent 基于检索上下文输出结构化分析结果
4. ReportAgent 统一生成最终 Markdown 报告

### 岗位 JD 分析链路

`Dispatcher -> JDAnalysis -> Report`

执行过程：
1. Dispatcher 识别任务为 `jd_analysis`
2. JDAnalysisAgent 基于岗位描述生成结构化 JSON 分析结果
3. ReportAgent 统一生成 Markdown 报告

### GitHub 仓库分析链路

`Dispatcher -> GitHubAnalysis -> Report`

执行过程：
1. Dispatcher 识别任务为 `github_analysis`
2. GitHubAnalysisAgent 抓取 README 并生成结构化分析结果
3. ReportAgent 统一生成 Markdown 报告

---

## 项目结构

researchflow-copilot/
- app/
  - agents/
    - dispatcher.py
    - retrieval_agent.py
    - analysis_agent.py
    - jd_analysis_agent.py
    - github_analysis_agent.py
    - report_agent.py
  - tools/
    - document_parser.py
    - retriever.py
    - repo_fetcher.py
  - workflow/
    - state.py
    - graph.py
  - memory/
    - store.py
  - config.py
  - main.py
- data/
  - uploads/
  - vector_store/
- outputs/
- tests/
- README.md
- requirements.txt

---

## 核心模块说明

### DispatcherAgent
负责判断任务类型，并将结果写入 `state["task_type"]`。

当前支持：
- `document_analysis`
- `jd_analysis`
- `github_analysis`

### RetrievalAgent
负责文档分析场景下的材料获取：
- 读取 PDF
- 提取文本
- 文本切块
- 检索最相关上下文
- 写入 `state["retrieved_context"]`

### AnalysisAgent
负责技术文档分析，输出固定 JSON 结构，包括：
- `summary`
- `core_method`
- `strengths`
- `limitations`
- `conclusion`

### JDAnalysisAgent
负责岗位 JD 分析，输出固定 JSON 结构，包括：
- `job_overview`
- `core_requirements`
- `bonus_points`
- `most_important_ability`
- `prep_advice`

### GitHubAnalysisAgent
负责 GitHub 仓库 README 分析，输出固定 JSON 结构，包括：
- `project_summary`
- `tech_stack`
- `agent_features`
- `learning_value`
- `resume_value`
- `limitations`

### ReportAgent
负责将各分析节点输出的结构化 JSON 转为统一格式的 Markdown 报告，并写入：
- `state["final_report"]`

---

## 技术栈

- Python
- LangGraph
- OpenAI Compatible API
- PyPDF
- python-dotenv
- FastAPI（当前已完成基础接入准备）
- 本地 Markdown 报告输出

---

## 设计取舍

为了先把主流程跑通，当前版本做了一些明确的简化：

### 已实现
- 多任务分支路由
- 多 Agent 节点拆分
- LangGraph 工作流编排
- 文档分析 / JD 分析 / GitHub 分析三条链路
- 结构化中间结果设计
- 统一报告输出

### 暂未完善
- 文档检索当前仍是轻量级规则检索，不是完整 embedding + vector store 检索
- GitHub 分析当前主要基于 README，尚未进入多文件级分析
- Memory 目录已预留，但尚未接入完整长时记忆逻辑
- 前端页面暂未完成，当前以命令行运行和 Markdown 输出为主
- 评测集与自动化测试尚未补齐

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

## Demo

当前版本支持 3 类任务：

- `document`：技术文档分析
- `jd`：岗位 JD 分析
- `github`：GitHub 仓库分析

---





```bash
python -m app.main --task document
python -m app.main --task jd
python -m app.main --task github
```

指定自定义 PDF 文件：

```bash
python -m app.main --task document --document-path data/uploads/your_file.pdf
python -m app.main --task github --repo-url https://github.com/shareAI-lab/learn-claude-code
python -m app.main --task github --repo-url https://github.com/shareAI-lab/learn-claude-code --query "请帮我分析这个仓库的定位、技术栈、学习价值以及是否适合写进简历。"

```


```mermaid
graph TD;
        __start__([<p>__start__</p>]):::first
        dispatcher(dispatcher)
        retrieval(retrieval)
        analysis(analysis)
        jd_analysis(jd_analysis)
        report(report)
        unsupported(unsupported)
        github_analysis(github_analysis)
        __end__([<p>__end__</p>]):::last
        __start__ --> dispatcher;
        analysis --> report;
        dispatcher -.-> github_analysis;
        dispatcher -.-> jd_analysis;
        dispatcher -.-> retrieval;
        dispatcher -.-> unsupported;
        github_analysis --> report;
        jd_analysis --> report;
        retrieval --> analysis;
        report --> __end__;
        unsupported --> __end__;
        classDef default fill:#f2f0ff,line-height:1.2
        classDef first fill-opacity:0
        classDef last fill:#bfb6fc
```