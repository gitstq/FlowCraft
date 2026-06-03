<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Dependencies-Zero-success.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Node_Types-14-orange.svg" alt="14 Node Types">
  <img src="https://img.shields.io/badge/Tests-109%20Passed-brightgreen.svg" alt="Tests">
</p>

<h1 align="center">🦞 FlowCraft</h1>

<p align="center">
  <strong>Lightweight AI Agent Workflow Visual Orchestration Engine</strong><br>
  轻量级AI Agent工作流可视化编排引擎
</p>

<p align="center">
  <a href="#-简体中文">简体中文</a> ·
  <a href="#-繁體中文">繁體中文</a> ·
  <a href="#-english">English</a>
</p>

---

<a id="-简体中文"></a>

## 🎉 项目介绍

**FlowCraft** 是一款轻量级、零外部依赖的 AI Agent 工作流可视化编排引擎。它允许开发者通过简洁的 YAML/JSON 配置文件定义复杂的 AI Agent 工作流，支持 DAG（有向无环图）拓扑排序执行、条件分支、循环、并行处理等高级编排能力。

### 💡 解决的痛点

- **现有工具过重**：Dify、Coze、LangGraph 等平台部署复杂、依赖繁多，不适合轻量级场景
- **缺乏本地编排能力**：开发者需要一个可以在本地直接运行的、无需服务器的工作流引擎
- **学习成本高**：现有工具概念复杂，FlowCraft 用最直观的方式定义工作流
- **可嵌入性差**：难以作为库集成到已有项目中

### 🌟 自研差异化亮点

- ✅ **零外部依赖** — 纯 Python 标准库实现，`pip install` 后即可使用
- ✅ **14种内置节点** — 覆盖 LLM 调用、HTTP 请求、代码执行、数据转换等常见场景
- ✅ **DAG 智能执行** — 自动拓扑排序，支持条件分支、循环、并行
- ✅ **可视化输出** — 终端 ASCII 图形 + Mermaid/DOT 多格式导出
- ✅ **变量系统** — 支持 `${var}` 变量引用和 `${env:VAR}` 环境变量
- ✅ **完整校验** — 执行前自动校验工作流结构、连接和类型

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🧩 **14种节点类型** | Input、Output、LLM、Prompt、HTTP、Code、Transform、Filter、Merge、Split、Conditional、Loop、Parallel、Delay |
| 🔄 **DAG 执行引擎** | 自动拓扑排序，智能调度节点执行顺序 |
| 🔀 **条件分支** | 支持 if/else 条件路由，根据运行时数据动态选择路径 |
| 🔁 **循环控制** | 支持 while/for 循环，处理批量数据和迭代任务 |
| ⚡ **并行执行** | 支持多节点并行运行，提升工作流执行效率 |
| 📊 **实时追踪** | 执行过程实时日志输出，完整的执行历史记录 |
| 🔍 **工作流校验** | 结构合法性、连接完整性、类型匹配全面校验 |
| 🎨 **可视化** | 终端 ASCII 图形展示，支持 Mermaid/DOT/JSON 多格式导出 |
| 📝 **模板系统** | 内置 4 种常用工作流模板，快速上手 |
| 🛡️ **错误恢复** | 节点级重试机制，执行快照与恢复 |
| 🔐 **隐私优先** | 完全本地运行，数据不离开你的机器 |

---

## 🚀 快速开始

### 环境要求

- **Python 3.8+**（无需安装任何第三方依赖）

### 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/FlowCraft.git
cd FlowCraft

# 直接运行（零依赖，无需 pip install）
python flowcraft_cli.py --help
```

### 基本使用

```bash
# 1. 创建一个工作流模板
python flowcraft_cli.py template basic_agent

# 2. 校验工作流
python flowcraft_cli.py validate basic_agent.yaml

# 3. 执行工作流
python flowcraft_cli.py run basic_agent.yaml

# 4. 可视化工作流
python flowcraft_cli.py visualize basic_agent.yaml

# 5. 导出为 Mermaid 格式
python flowcraft_cli.py export basic_agent.yaml --format mermaid

# 6. 查看所有可用节点类型
python flowcraft_cli.py list
```

---

## 📖 详细使用指南

### 工作流定义格式

工作流使用 YAML/JSON 格式定义，结构清晰直观：

```yaml
{
  "name": "my-workflow",
  "version": "1.0.0",
  "description": "My AI Agent workflow",
  "nodes": [
    {
      "id": "input",
      "type": "input",
      "config": {
        "data": {
          "query": "What is machine learning?"
        }
      }
    },
    {
      "id": "llm",
      "type": "llm_call",
      "config": {
        "model": "gpt-4",
        "api_key": "${env:OPENAI_API_KEY}",
        "prompt": "${input.data.query}"
      }
    },
    {
      "id": "output",
      "type": "output",
      "config": {
        "format": "text"
      }
    }
  ],
  "edges": [
    {"from": "input", "to": "llm"},
    {"from": "llm", "to": "output"}
  ]
}
```

### 内置节点类型

| 节点类型 | 说明 | 关键参数 |
|---------|------|---------|
| `input` | 📥 输入节点 | `data` — 输入数据 |
| `output` | 📤 输出节点 | `format` — 输出格式 (text/json) |
| `llm_call` | 🤖 LLM 调用 | `model`, `api_key`, `prompt`, `temperature` |
| `prompt` | 📝 提示词模板 | `template`, `variables` |
| `http` | 🌐 HTTP 请求 | `url`, `method`, `headers`, `body` |
| `code` | 💻 代码执行 | `language`, `code`, `input` |
| `transform` | 🔄 数据转换 | `mapping`, `filters` |
| `filter` | 🔍 条件过滤 | `condition`, `field` |
| `merge` | 🔗 数据合并 | `sources`, `strategy` |
| `split` | ✂️ 数据拆分 | `field`, `strategy` |
| `conditional` | 🔀 条件分支 | `condition`, `branches` |
| `loop` | 🔁 循环控制 | `count`, `condition`, `iterator` |
| `parallel` | ⚡ 并行执行 | `branches` |
| `delay` | ⏱️ 延迟等待 | `seconds` |

### 变量引用系统

```yaml
# 引用上游节点输出
"${node_id.output_field}"

# 引用环境变量
"${env:ENV_VAR_NAME}"

# 引用工作流输入
"${workflow.input.field}"
```

### 多Agent协作示例

```bash
# 使用多Agent协作模板
python flowcraft_cli.py template multi_agent
python flowcraft_cli.py run multi_agent.yaml
```

### 导出工作流图

```bash
# 导出为 Mermaid（可用于 GitHub README）
python flowcraft_cli.py export workflow.yaml --format mermaid

# 导出为 DOT（Graphviz）
python flowcraft_cli.py export workflow.yaml --format dot

# 导出为 JSON
python flowcraft_cli.py export workflow.yaml --format json
```

---

## 💡 设计思路与迭代规划

### 设计理念

FlowCraft 遵循 **"简单即力量"** 的设计哲学：

1. **零依赖策略** — 只用 Python 标准库，消除环境配置烦恼
2. **声明式定义** — 用 YAML/JSON 声明工作流，而非编写复杂代码
3. **可组合性** — 每个节点是独立单元，自由组合构建复杂流程
4. **渐进增强** — 从简单线性流程到复杂 DAG，按需使用

### 技术选型原因

- **Python 标准库** — 最大的生态系统，AI/ML 工具链原生支持
- **JSON/YAML** — 人类可读、机器可解析的通用配置格式
- **DAG 模型** — 经过验证的工作流编排模型，保证执行确定性

### 后续迭代计划

- [ ] 🔌 插件系统 — 支持自定义节点类型注册
- [ ] 🖥️ Web UI — 浏览器可视化工作流编辑器
- [ ] 📡 远程执行 — 分布式工作流执行支持
- [ ] 🤖 更多 LLM 节点 — 内置主流 LLM 服务商适配
- [ ] 📊 执行分析 — 工作流执行时间、资源消耗分析
- [ ] 🔄 版本管理 — 工作流版本控制与回滚

---

## 📦 打包与部署指南

### 作为 CLI 工具使用

```bash
# 直接运行
python flowcraft_cli.py run workflow.yaml

# 创建别名（可选）
alias flowcraft="python /path/to/flowcraft/flowcraft_cli.py"
```

### 作为 Python 库集成

```python
from core.engine import WorkflowEngine
from core.parser import WorkflowParser

# 解析工作流
parser = WorkflowParser()
workflow = parser.parse_file("my_workflow.yaml")

# 执行工作流
engine = WorkflowEngine(workflow)
result = engine.execute()

# 获取执行结果
print(result.summary())
```

### 环境变量配置

```bash
# LLM API 密钥
export OPENAI_API_KEY="your-api-key"
export ANTHROPIC_API_KEY="your-api-key"

# 自定义配置
export FLOWCRAFT_LOG_LEVEL="debug"
export FLOWCRAFT_MAX_RETRIES="3"
```

---

## 🤝 贡献指南

欢迎社区贡献！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

### 快速贡献流程

1. Fork 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 编写代码和测试
4. 提交 PR：`git push origin feature/your-feature`

### 提交规范

遵循 Angular 提交规范：
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `test:` 测试用例
- `refactor:` 代码重构

---

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

<a id="-繁體中文"></a>

## 🎉 專案介紹

**FlowCraft** 是一款輕量級、零外部依賴的 AI Agent 工作流程視覺化編排引擎。它允許開發者透過簡潔的 YAML/JSON 設定檔定義複雜的 AI Agent 工作流程，支援 DAG（有向無環圖）拓撲排序執行、條件分支、迴圈、平行處理等進階編排能力。

### 💡 解決的痛點

- **現有工具過重**：Dify、Coze、LangGraph 等平台部署複雜、依賴繁多，不適合輕量級場景
- **缺乏本地編排能力**：開發者需要一個可以在本機直接執行的、無需伺服器的工作流程引擎
- **學習成本高**：現有工具概念複雜，FlowCraft 用最直觀的方式定義工作流程
- **可嵌入性差**：難以作為函式庫整合到已有專案中

### 🌟 自研差異化亮點

- ✅ **零外部依賴** — 純 Python 標準函式庫實作，`pip install` 後即可使用
- ✅ **14種內建節點** — 涵蓋 LLM 呼叫、HTTP 請求、程式碼執行、資料轉換等常見場景
- ✅ **DAG 智慧執行** — 自動拓撲排序，支援條件分支、迴圈、平行處理
- ✅ **視覺化輸出** — 終端 ASCII 圖形 + Mermaid/DOT 多格式匯出
- ✅ **變數系統** — 支援 `${var}` 變數引用和 `${env:VAR}` 環境變數
- ✅ **完整校驗** — 執行前自動校驗工作流程結構、連接和類型

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🧩 **14種節點類型** | Input、Output、LLM、Prompt、HTTP、Code、Transform、Filter、Merge、Split、Conditional、Loop、Parallel、Delay |
| 🔄 **DAG 執行引擎** | 自動拓撲排序，智慧調度節點執行順序 |
| 🔀 **條件分支** | 支援 if/else 條件路由，根據執行期資料動態選擇路徑 |
| 🔁 **迴圈控制** | 支援 while/for 迴圈，處理批次資料和迭代任務 |
| ⚡ **平行執行** | 支援多節點平行運行，提升工作流程執行效率 |
| 📊 **即時追蹤** | 執行過程即時日誌輸出，完整的執行歷史記錄 |
| 🔍 **工作流程校驗** | 結構合法性、連接完整性、類型匹配全面校驗 |
| 🎨 **視覺化** | 終端 ASCII 圖形展示，支援 Mermaid/DOT/JSON 多格式匯出 |
| 📝 **模板系統** | 內建 4 種常用工作流程模板，快速上手 |
| 🛡️ **錯誤恢復** | 節點級重試機制，執行快照與恢復 |
| 🔐 **隱私優先** | 完全本機執行，資料不離開你的機器 |

---

## 🚀 快速開始

### 環境要求

- **Python 3.8+**（無需安裝任何第三方依賴）

### 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/FlowCraft.git
cd FlowCraft

# 直接執行（零依賴，無需 pip install）
python flowcraft_cli.py --help
```

### 基本使用

```bash
# 1. 建立工作流程模板
python flowcraft_cli.py template basic_agent

# 2. 校驗工作流程
python flowcraft_cli.py validate basic_agent.yaml

# 3. 執行工作流程
python flowcraft_cli.py run basic_agent.yaml

# 4. 視覺化工作流程
python flowcraft_cli.py visualize basic_agent.yaml

# 5. 匯出為 Mermaid 格式
python flowcraft_cli.py export basic_agent.yaml --format mermaid

# 6. 查看所有可用節點類型
python flowcraft_cli.py list
```

---

## 📖 詳細使用指南

### 工作流程定義格式

工作流程使用 YAML/JSON 格式定義，結構清晰直觀：

```yaml
{
  "name": "my-workflow",
  "version": "1.0.0",
  "description": "My AI Agent workflow",
  "nodes": [
    {
      "id": "input",
      "type": "input",
      "config": {
        "data": {
          "query": "What is machine learning?"
        }
      }
    },
    {
      "id": "llm",
      "type": "llm_call",
      "config": {
        "model": "gpt-4",
        "api_key": "${env:OPENAI_API_KEY}",
        "prompt": "${input.data.query}"
      }
    },
    {
      "id": "output",
      "type": "output",
      "config": {
        "format": "text"
      }
    }
  ],
  "edges": [
    {"from": "input", "to": "llm"},
    {"from": "llm", "to": "output"}
  ]
}
```

### 內建節點類型

| 節點類型 | 說明 | 關鍵參數 |
|---------|------|---------|
| `input` | 📥 輸入節點 | `data` — 輸入資料 |
| `output` | 📤 輸出節點 | `format` — 輸出格式 (text/json) |
| `llm_call` | 🤖 LLM 呼叫 | `model`, `api_key`, `prompt`, `temperature` |
| `prompt` | 📝 提示詞模板 | `template`, `variables` |
| `http` | 🌐 HTTP 請求 | `url`, `method`, `headers`, `body` |
| `code` | 💻 程式碼執行 | `language`, `code`, `input` |
| `transform` | 🔄 資料轉換 | `mapping`, `filters` |
| `filter` | 🔍 條件過濾 | `condition`, `field` |
| `merge` | 🔗 資料合併 | `sources`, `strategy` |
| `split` | ✂️ 資料拆分 | `field`, `strategy` |
| `conditional` | 🔀 條件分支 | `condition`, `branches` |
| `loop` | 🔁 迴圈控制 | `count`, `condition`, `iterator` |
| `parallel` | ⚡ 平行執行 | `branches` |
| `delay` | ⏱️ 延遲等待 | `seconds` |

### 變數引用系統

```yaml
# 引用上游節點輸出
"${node_id.output_field}"

# 引用環境變數
"${env:ENV_VAR_NAME}"

# 引用工作流程輸入
"${workflow.input.field}"
```

---

## 💡 設計思路與迭代規劃

### 設計理念

FlowCraft 遵循 **「簡單即力量」** 的設計哲學：

1. **零依賴策略** — 只用 Python 標準函式庫，消除環境配置煩惱
2. **宣告式定義** — 用 YAML/JSON 宣告工作流程，而非撰寫複雜程式碼
3. **可組合性** — 每個節點是獨立單元，自由組合建構複雜流程
4. **漸進增強** — 從簡單線性流程到複雜 DAG，按需使用

### 後續迭代計畫

- [ ] 🔌 插件系統 — 支援自訂節點類型註冊
- [ ] 🖥️ Web UI — 瀏覽器視覺化工作流程編輯器
- [ ] 📡 遠端執行 — 分散式工作流程執行支援
- [ ] 🤖 更多 LLM 節點 — 內建主流 LLM 服務商適配
- [ ] 📊 執行分析 — 工作流程執行時間、資源消耗分析

---

## 📦 打包與部署指南

### 作為 CLI 工具使用

```bash
# 直接執行
python flowcraft_cli.py run workflow.yaml

# 建立別名（可選）
alias flowcraft="python /path/to/flowcraft/flowcraft_cli.py"
```

### 作為 Python 函式庫整合

```python
from core.engine import WorkflowEngine
from core.parser import WorkflowParser

# 解析工作流程
parser = WorkflowParser()
workflow = parser.parse_file("my_workflow.yaml")

# 執行工作流程
engine = WorkflowEngine(workflow)
result = engine.execute()

# 取得執行結果
print(result.summary())
```

---

## 🤝 貢獻指南

歡迎社群貢獻！請查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解詳情。

### 提交規範

遵循 Angular 提交規範：
- `feat:` 新增功能
- `fix:` 修復問題
- `docs:` 文件更新
- `test:` 測試用例
- `refactor:` 程式碼重構

---

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<a id="-english"></a>

## 🎉 Introduction

**FlowCraft** is a lightweight, zero-dependency AI Agent workflow visual orchestration engine. It enables developers to define complex AI Agent workflows through clean YAML/JSON configuration files, with support for DAG (Directed Acyclic Graph) topological sorting execution, conditional branching, looping, parallel processing, and other advanced orchestration capabilities.

### 💡 Problems Solved

- **Existing tools are too heavy**: Platforms like Dify, Coze, and LangGraph require complex deployments with numerous dependencies, making them unsuitable for lightweight scenarios
- **Lack of local orchestration**: Developers need a workflow engine that runs locally without requiring a server
- **High learning curve**: Existing tools have complex concepts; FlowCraft defines workflows in the most intuitive way
- **Poor embeddability**: Difficult to integrate as a library into existing projects

### 🌟 Differentiation Highlights

- ✅ **Zero External Dependencies** — Pure Python standard library, ready to use after `pip install`
- ✅ **14 Built-in Node Types** — Covering LLM calls, HTTP requests, code execution, data transformation, and more
- ✅ **DAG Smart Execution** — Automatic topological sorting with conditional branching, looping, and parallel support
- ✅ **Visual Output** — Terminal ASCII graphics + Mermaid/DOT multi-format export
- ✅ **Variable System** — Support for `${var}` variable references and `${env:VAR}` environment variables
- ✅ **Complete Validation** — Automatic workflow structure, connection, and type validation before execution

---

## ✨ Core Features

| Feature | Description |
|----------|-------------|
| 🧩 **14 Node Types** | Input, Output, LLM, Prompt, HTTP, Code, Transform, Filter, Merge, Split, Conditional, Loop, Parallel, Delay |
| 🔄 **DAG Execution Engine** | Automatic topological sorting with intelligent node scheduling |
| 🔀 **Conditional Branching** | if/else conditional routing with runtime data-driven path selection |
| 🔁 **Loop Control** | while/for loop support for batch data and iterative tasks |
| ⚡ **Parallel Execution** | Multi-node parallel execution for improved workflow efficiency |
| 📊 **Real-time Tracking** | Live execution logs with complete execution history |
| 🔍 **Workflow Validation** | Comprehensive structure, connection, and type validation |
| 🎨 **Visualization** | Terminal ASCII graphics with Mermaid/DOT/JSON multi-format export |
| 📝 **Template System** | 4 built-in workflow templates for quick start |
| 🛡️ **Error Recovery** | Node-level retry mechanism with execution snapshots |
| 🔐 **Privacy First** | Fully local execution — your data never leaves your machine |

---

## 🚀 Quick Start

### Requirements

- **Python 3.8+** (no third-party dependencies required)

### Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/FlowCraft.git
cd FlowCraft

# Run directly (zero dependencies, no pip install needed)
python flowcraft_cli.py --help
```

### Basic Usage

```bash
# 1. Create a workflow template
python flowcraft_cli.py template basic_agent

# 2. Validate the workflow
python flowcraft_cli.py validate basic_agent.yaml

# 3. Execute the workflow
python flowcraft_cli.py run basic_agent.yaml

# 4. Visualize the workflow
python flowcraft_cli.py visualize basic_agent.yaml

# 5. Export as Mermaid format
python flowcraft_cli.py export basic_agent.yaml --format mermaid

# 6. List all available node types
python flowcraft_cli.py list
```

---

## 📖 Detailed Usage Guide

### Workflow Definition Format

Workflows are defined in YAML/JSON format with a clean, intuitive structure:

```yaml
{
  "name": "my-workflow",
  "version": "1.0.0",
  "description": "My AI Agent workflow",
  "nodes": [
    {
      "id": "input",
      "type": "input",
      "config": {
        "data": {
          "query": "What is machine learning?"
        }
      }
    },
    {
      "id": "llm",
      "type": "llm_call",
      "config": {
        "model": "gpt-4",
        "api_key": "${env:OPENAI_API_KEY}",
        "prompt": "${input.data.query}"
      }
    },
    {
      "id": "output",
      "type": "output",
      "config": {
        "format": "text"
      }
    }
  ],
  "edges": [
    {"from": "input", "to": "llm"},
    {"from": "llm", "to": "output"}
  ]
}
```

### Built-in Node Types

| Node Type | Description | Key Parameters |
|-----------|-------------|----------------|
| `input` | 📥 Input Node | `data` — Input data |
| `output` | 📤 Output Node | `format` — Output format (text/json) |
| `llm_call` | 🤖 LLM Call | `model`, `api_key`, `prompt`, `temperature` |
| `prompt` | 📝 Prompt Template | `template`, `variables` |
| `http` | 🌐 HTTP Request | `url`, `method`, `headers`, `body` |
| `code` | 💻 Code Execution | `language`, `code`, `input` |
| `transform` | 🔄 Data Transform | `mapping`, `filters` |
| `filter` | 🔍 Conditional Filter | `condition`, `field` |
| `merge` | 🔗 Data Merge | `sources`, `strategy` |
| `split` | ✂️ Data Split | `field`, `strategy` |
| `conditional` | 🔀 Conditional Branch | `condition`, `branches` |
| `loop` | 🔁 Loop Control | `count`, `condition`, `iterator` |
| `parallel` | ⚡ Parallel Execution | `branches` |
| `delay` | ⏱️ Delay | `seconds` |

### Variable Reference System

```yaml
# Reference upstream node output
"${node_id.output_field}"

# Reference environment variable
"${env:ENV_VAR_NAME}"

# Reference workflow input
"${workflow.input.field}"
```

### Multi-Agent Collaboration Example

```bash
# Use the multi-agent collaboration template
python flowcraft_cli.py template multi_agent
python flowcraft_cli.py run multi_agent.yaml
```

### Export Workflow Graph

```bash
# Export as Mermaid (for GitHub README)
python flowcraft_cli.py export workflow.yaml --format mermaid

# Export as DOT (Graphviz)
python flowcraft_cli.py export workflow.yaml --format dot

# Export as JSON
python flowcraft_cli.py export workflow.yaml --format json
```

---

## 💡 Design Philosophy & Roadmap

### Design Principles

FlowCraft follows the philosophy of **"Simplicity is Power"**:

1. **Zero Dependency Strategy** — Only Python standard library, eliminating environment configuration headaches
2. **Declarative Definition** — Define workflows with YAML/JSON instead of writing complex code
3. **Composability** — Each node is an independent unit, freely composable for complex flows
4. **Progressive Enhancement** — From simple linear flows to complex DAGs, use what you need

### Technology Choices

- **Python Standard Library** — Largest ecosystem with native AI/ML toolchain support
- **JSON/YAML** — Human-readable, machine-parseable universal configuration format
- **DAG Model** — Proven workflow orchestration model ensuring execution determinism

### Roadmap

- [ ] 🔌 Plugin System — Custom node type registration
- [ ] 🖥️ Web UI — Browser-based visual workflow editor
- [ ] 📡 Remote Execution — Distributed workflow execution support
- [ ] 🤖 More LLM Nodes — Built-in adapters for mainstream LLM providers
- [ ] 📊 Execution Analytics — Workflow execution time and resource consumption analysis
- [ ] 🔄 Version Management — Workflow versioning and rollback

---

## 📦 Packaging & Deployment

### As a CLI Tool

```bash
# Run directly
python flowcraft_cli.py run workflow.yaml

# Create an alias (optional)
alias flowcraft="python /path/to/flowcraft/flowcraft_cli.py"
```

### As a Python Library

```python
from core.engine import WorkflowEngine
from core.parser import WorkflowParser

# Parse workflow
parser = WorkflowParser()
workflow = parser.parse_file("my_workflow.yaml")

# Execute workflow
engine = WorkflowEngine(workflow)
result = engine.execute()

# Get execution results
print(result.summary())
```

### Environment Variables

```bash
# LLM API keys
export OPENAI_API_KEY="your-api-key"
export ANTHROPIC_API_KEY="your-api-key"

# Custom configuration
export FLOWCRAFT_LOG_LEVEL="debug"
export FLOWCRAFT_MAX_RETRIES="3"
```

---

## 🤝 Contributing

Community contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### Quick Contribution Flow

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Write code and tests
4. Submit a PR: `git push origin feature/your-feature`

### Commit Convention

Follow the Angular commit convention:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation update
- `test:` Test cases
- `refactor:` Code refactoring

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  Built with 🦞 by <a href="https://github.com/gitstq">gitstq</a>
</p>
