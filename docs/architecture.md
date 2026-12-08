# EcommerceAgent — 电商智能客服 Agent 系统设计文档

**项目名称：** EcommerceAgent  
**项目类型：** 大模型应用 / Agent 工程项目  
**开发语言：** Python  
**当前版本：** V1.0  
**文档状态：** 初始架构设计

---

# 1. 项目概述

## 1.1 项目背景

传统电商客服系统主要依赖人工客服、固定问答规则和关键词匹配，难以灵活处理多轮对话、复杂业务咨询以及跨系统信息查询等问题。

基于大语言模型的智能客服能够理解用户自然语言问题，但简单的 LLM 问答或 RAG 系统仍然存在一些不足：

1. 无法可靠获取实时订单、物流等业务数据。
2. 缺少统一的工具管理和调用机制。
3. 容易产生业务事实幻觉。
4. 难以处理涉及多个步骤的复杂售后流程。
5. 缺少模型调用监控、业务操作审计和异常恢复能力。

因此，本项目计划开发一个基于 Agent 架构的电商智能客服系统。

系统以大语言模型作为自然语言理解和决策组件，通过工具调用、知识检索和确定性业务工作流，实现商品咨询、订单查询、物流查询、优惠券咨询和售后服务等业务。

## 1.2 项目目标

项目不仅关注模型回答能力，还关注完整的软件工程实现。

主要目标：

- 构建轻量、可扩展的 Agent 核心。
- 实现多模型供应商统一接入与动态切换。
- 构建标准化工具注册、参数校验和执行机制。
- 实现多轮会话及上下文管理。
- 引入 RAG，提高商品和业务规则咨询的准确性。
- 使用确定性 Workflow 管理复杂业务流程。
- 建立日志、调用追踪、自动化测试和 Agent 评测体系。
- 支持后续接入真实电商业务接口。

## 1.3 项目范围

第一版采用模拟电商业务环境，不直接接入淘宝、京东等第三方平台。

核心业务范围：

| 业务模块 | 功能 |
|---|---|
| 商品咨询 | 商品信息、规格、价格、库存 |
| 订单查询 | 根据订单号查询订单状态 |
| 物流查询 | 获取物流节点和配送状态 |
| 优惠券咨询 | 查询优惠券规则和使用条件 |
| 售后服务 | 退货、退款、换货咨询及申请 |
| 人工客服 | 转人工和人工审核 |

第一版重点实现商品、订单和物流查询，其他业务逐步扩展。

## 1.4 已确认的关键决策

以下决策已确定，作为后续开发的约束依据：

| 决策项 | 结论 | 说明 |
|---|---|---|
| Agent 架构 | 单 Agent + 多工具 + Workflow | 不引入多 Agent 协作；确定性流程使用 Workflow 承载 |
| 前端 | 先后端后 React | 第一版专注后端 API，前端在核心能力稳定后开发 |
| 数据库 | 从第一天使用简单 SQL | 第一版即使用 SQLite + SQLAlchemy，后续可平滑迁移至 PostgreSQL |

---

# 2. 系统总体架构

## 2.1 架构设计

系统采用分层模块化架构。

主要划分为：

1. API 接入层
2. Agent 核心层
3. LLM 模型接入层
4. Tool 工具层
5. Workflow 业务流程层
6. Knowledge 知识检索层
7. Service 业务服务层
8. Infrastructure 基础设施层

各模块通过明确的接口交互，避免直接依赖具体实现。

## 2.2 系统架构图

```text
                   用户 / 客服工作台
                          |
                          v
                  FastAPI API Layer
                          |
                          v
                Customer Service Agent
                          |
              +-----------+-----------+
              |           |           |
              v           v           v
           Context       LLM        Workflow
           Manager     Manager      Engine
                          |
                          v
                    Provider Layer
                          |
              +-----------+-----------+
              |           |           |
              v           v           v
          DeepSeek       Qwen       Ollama
              |
              v
        Tool Calling / Decision
              |
              v
           Tool Registry
              |
       +------+------+------+
       |      |      |      |
     商品   订单   物流   优惠券
       |      |      |      |
       +------+------+------+
              |
              v
          Service Layer
              |
       +------+-------+
       |              |
       v              v
   Business DB    Knowledge Base
   PostgreSQL        RAG
```

说明：

- Agent 负责理解用户需求、组织对话和决定下一步行动。
- LLM Manager 负责模型选择及统一调用。
- Tool Registry 负责工具注册、发现、参数校验和执行。
- Workflow 负责重要业务流程的状态控制。
- Service Layer 负责具体业务逻辑。
- Database 负责业务数据持久化。
- Knowledge 负责商品文档、售后政策等非结构化知识检索。

Agent 不直接操作数据库，必须通过工具和业务服务完成业务查询或操作。

---

# 3. 技术选型

## 3.1 后端技术

| 技术 | 用途 |
|---|---|
| Python | 核心开发语言 |
| FastAPI | HTTP API 服务 |
| Pydantic | 数据模型与参数校验 |
| SQLAlchemy | ORM |
| SQLite | 初期开发数据库 |
| PostgreSQL | 后续正式部署数据库 |
| pytest | 自动化测试 |
| Docker | 部署和环境管理 |

## 3.2 模型接入

采用统一 Provider 抽象架构。

第一版优先支持 OpenAI 兼容接口。

计划接入：

- DeepSeek
- 阿里云百炼 / Qwen
- SiliconFlow
- OpenAI
- Ollama

根据不同厂商的 API 兼容程度，决定使用通用适配器还是独立 Provider 实现。

## 3.3 Agent 相关技术

第一版不使用完整 Agent 框架。

自行实现：

- Agent Loop
- Agent State
- Tool Registry
- Tool Executor
- Context Manager
- Provider Factory
- 简单 Workflow Engine

后续可以根据复杂度引入成熟的流程编排组件，但不为了使用框架而引入框架。

## 3.4 RAG 技术

后续阶段引入：

- 文档解析
- 文本切分
- Embedding
- 向量检索
- 混合检索
- Rerank（按实际效果决定）

向量存储初期可使用 Chroma，后续根据部署需求评估 PostgreSQL + pgvector。

---

# 4. 核心模块设计

## 4.1 Agent Core

### 模块职责

Agent Core 是整个系统的核心，负责协调模型调用、工具执行和上下文管理。

主要职责：

1. 接收用户消息。
2. 加载当前会话上下文。
3. 构造模型请求。
4. 获取模型响应。
5. 判断是否存在工具调用。
6. 调用工具执行器。
7. 将工具结果交还模型。
8. 生成最终客服回答。
9. 保存会话记录。

### 核心执行流程

```text
接收用户消息
      |
      v
加载 Session Context
      |
      v
构造 LLM Request
      |
      v
调用模型
      |
      v
判断响应类型
      |
      +------ 普通文本 ------> 返回用户
      |
      +------ Tool Call
                 |
                 v
             参数校验
                 |
                 v
             执行工具
                 |
                 v
             保存工具结果
                 |
                 v
             再次调用模型
                 |
                 v
             最终回答
```

需要设置最大 Agent Loop 次数，防止模型陷入无限工具调用。

模型输出必须经过结构校验，不能默认信任模型返回的工具参数。

## 4.2 LLM Provider Layer

### 模块职责

提供统一的大模型接入接口，使 Agent 不依赖具体模型供应商。

### 核心组件

- BaseLLMProvider：统一接口定义。
- OpenAICompatibleProvider：OpenAI 兼容接口适配器。
- ProviderFactory：根据配置创建 Provider。
- ModelRegistry：模型配置注册与查询。
- ModelCapabilities：模型能力描述。
- LLMResponse：标准化模型响应。

### 统一接口

初期定义：

```python
class BaseLLMProvider:

    async def chat(self, messages, **kwargs):
        pass

    async def chat_with_tools(self, messages, tools, **kwargs):
        pass

    async def stream(self, messages, **kwargs):
        pass
```

实际实现应统一普通对话和工具调用的请求、响应结构，避免不同方法产生不一致的数据契约。

### 模型配置

通过配置文件管理模型。

配置内容包括：

- Provider 类型
- API Base URL
- API Key 环境变量名称
- Model ID
- Temperature
- Timeout
- Retry Policy
- Model Capabilities

API Key 统一使用环境变量管理，不允许直接写入代码或提交到 Git。

### 模型切换

第一版通过配置指定默认模型。

后续支持：

- 手动切换模型
- 按任务类型选择模型
- 模型调用失败时备用模型降级
- 模型调用成本统计

模型切换不应该修改 Agent Core。

## 4.3 Tool Registry

### 模块职责

管理 Agent 可以调用的所有工具。

工具是 Agent 连接真实业务系统的能力接口。

第一版计划实现：

| 工具 | 功能 |
|---|---|
| get_product_info | 查询商品信息 |
| search_products | 搜索商品 |
| get_order_detail | 查询订单详情 |
| get_logistics | 查询物流信息 |
| get_coupon_info | 查询优惠券信息 |
| check_return_policy | 查询退货规则 |

### 工具设计要求

每个工具必须具备：

1. 唯一名称。
2. 功能描述。
3. 参数 Schema。
4. 参数校验。
5. 执行函数。
6. 返回结果结构。
7. 权限要求。
8. 超时和异常处理策略。

工具执行流程：

```text
LLM Tool Call
      |
      v
Tool Registry 查询
      |
      v
参数 Schema 校验
      |
      v
权限检查
      |
      v
Tool Executor
      |
      v
Business Service
      |
      v
标准化执行结果
      |
      v
返回 Agent
```

需要注意，模型生成的工具参数属于不可信输入。

涉及用户身份和订单数据时，必须由服务端身份上下文进行授权，不能仅凭模型提供的订单号确认用户有访问权限。

## 4.4 Context Manager

### 模块职责

负责管理多轮对话中的上下文。

主要包含：

- Session ID
- 用户消息
- Assistant 消息
- Tool Call
- Tool Result
- 对话历史
- 当前业务状态

第一版采用简单的会话历史管理。

后续增加：

- 上下文窗口管理
- 历史消息裁剪
- 对话摘要
- 重要信息提取
- 长期记忆

需要区分：

Session 是一段会话的标识和持久化边界，Memory 是从历史信息中提取的长期有用信息，两者不是同一个概念。

## 4.5 Knowledge / RAG

### 模块职责

为 Agent 提供商品说明、售后政策、活动规则等非结构化知识。

第一版不急于引入复杂 RAG。

后续流程：

```text
知识文档
   |
   v
文档解析
   |
   v
文本切分
   |
   v
Embedding
   |
   v
向量存储
   |
   v
用户问题
   |
   v
检索相关文档
   |
   v
返回 Agent
   |
   v
生成带依据的回答
```

知识库主要处理无法通过结构化数据库直接查询的内容。

商品库存、订单状态等实时数据仍然通过业务工具查询，不应该依赖向量数据库。

## 4.6 Workflow Engine

### 模块职责

负责管理有明确步骤和业务规则的操作流程。

例如退款申请：

```text
用户提出退款
      |
      v
确认用户身份
      |
      v
查询订单
      |
      v
检查订单状态
      |
      v
检查退款条件
      |
      v
生成退款申请
      |
      v
人工审核
      |
      v
执行退款
      |
      v
通知用户
```

重要原则：

- Agent 负责理解用户意图。
- Workflow 负责控制业务流程。
- Service 负责执行业务规则。
- 人工确认负责高风险操作授权。

退款申请和退款执行必须区分，不能将模型生成的意图直接视为资金操作授权。

第一版先实现只读业务流程，售后工作流后续逐步加入。

## 4.7 Database Layer

### 核心业务表

第一版建议包含：

| 表 | 主要字段 |
|---|---|
| users | 用户 ID、基本信息 |
| products | 商品 ID、名称、价格、库存 |
| orders | 订单 ID、用户 ID、金额、订单状态 |
| order_items | 订单商品、数量、单价 |
| logistics | 物流单号、订单 ID、物流状态 |
| coupons | 优惠券 ID、使用条件、有效期 |
| sessions | 会话 ID、用户 ID、创建时间 |
| messages | 消息 ID、会话 ID、角色、内容 |
| tool_executions | 工具名称、参数摘要、执行状态 |
| workflow_instances | 流程 ID、流程类型、当前状态 |

后续增加售后申请、操作审计和模型调用记录等数据表。

---

# 5. 核心业务流程

## 5.1 商品咨询

用户：这款衣服是什么材质？

处理流程：

1. Agent 识别商品咨询意图。
2. 模型决定调用商品查询工具。
3. 工具根据商品 ID 或商品名称查询数据库。
4. 返回商品名称、材质、规格等信息。
5. Agent 根据查询结果生成回答。

## 5.2 订单查询

用户：帮我看看我的订单到哪里了。

处理流程：

1. 识别订单物流查询意图。
2. 获取当前会话关联的用户身份。
3. 确认订单号，不存在时向用户询问。
4. 查询订单信息。
5. 查询物流信息。
6. 汇总结果并生成回答。

## 5.3 售后申请

用户：这个商品有质量问题，我想退款。

处理流程：

1. 识别售后意图。
2. 获取订单信息。
3. 查询商品及订单状态。
4. 根据售后规则判断是否符合条件。
5. 收集必要的售后信息。
6. 创建待审核申请。
7. 返回申请结果。
8. 人工审核后执行后续操作。

所有业务判断都必须由明确的规则和业务服务支持，不允许模型自行编造退款条件。

---

# 6. API 接口设计

第一版提供以下接口：

| HTTP 方法 | API | 功能 |
|---|---|---|
| POST | /api/v1/chat | 发送客服消息 |
| GET | /api/v1/sessions | 获取会话列表 |
| GET | /api/v1/sessions/{id} | 获取会话详情 |
| DELETE | /api/v1/sessions/{id} | 删除或归档会话 |
| GET | /api/v1/models | 查询可用模型 |
| GET | /api/v1/health | 健康检查 |

后续增加：

- SSE 流式对话
- 人工接管接口
- 售后申请接口
- 工作流状态查询接口
- 管理员模型配置接口

API 返回统一的数据结构，并提供错误码和错误信息。

---

# 7. 项目目录结构

```text
ecommerce-agent/
│
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── chat.py
│   │   │   ├── sessions.py
│   │   │   └── models.py
│   │   └── dependencies.py
│   │
│   ├── agent/
│   │   ├── core.py
│   │   ├── state.py
│   │   ├── context.py
│   │   └── prompts.py
│   │
│   ├── llm/
│   │   ├── base.py
│   │   ├── schemas.py
│   │   ├── capabilities.py
│   │   ├── openai_compatible.py
│   │   ├── factory.py
│   │   └── registry.py
│   │
│   ├── tools/
│   │   ├── registry.py
│   │   ├── executor.py
│   │   ├── schemas.py
│   │   └── ecommerce/
│   │       ├── product.py
│   │       ├── order.py
│   │       ├── logistics.py
│   │       └── coupon.py
│   │
│   ├── workflows/
│   │   ├── engine.py
│   │   └── after_sales/
│   │
│   ├── services/
│   │   ├── product_service.py
│   │   ├── order_service.py
│   │   └── logistics_service.py
│   │
│   ├── knowledge/
│   │
│   ├── database/
│   │   ├── models.py
│   │   ├── session.py
│   │   └── repositories/
│   │
│   ├── schemas/
│   ├── config/
│   └── main.py
│
├── config/
│   └── models.yaml
│
├── data/
│   └── mock/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── evaluation/
│
├── scripts/
├── docs/
│   ├── architecture.md
│   ├── development_plan.md
│   └── coding_standards.md
│
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

目录按开发阶段逐步创建，不要求初始化时全部实现。

---

# 8. 非功能性设计

## 8.1 可扩展性

- 模型供应商通过 Provider 抽象接入。
- 工具通过 Registry 注册。
- 业务逻辑通过 Service 层组织。
- 复杂流程通过 Workflow 管理。
- 各模块保持低耦合。

## 8.2 安全性

- API Key 使用环境变量。
- 用户身份由后端验证。
- 订单查询执行用户级权限检查。
- 工具参数必须经过校验。
- 高风险业务操作需要明确授权。
- 关键操作记录审计日志。
- 防止 Prompt Injection 影响系统权限和业务规则。

## 8.3 可靠性

- 模型调用设置超时。
- 对临时错误实施有限重试。
- 支持备用模型。
- 工具执行设置超时。
- 限制 Agent Loop 次数。
- 业务操作采用幂等机制。
- 关键工作流状态持久化。

## 8.4 可观测性

记录以下信息：

- Request ID
- Session ID
- 模型供应商
- 模型名称
- 模型调用耗时
- Token 使用量
- Tool Call 名称
- 工具执行耗时
- 工具执行结果
- Agent 最终响应
- 异常信息

敏感数据应脱敏，不在普通日志中记录 API Key、完整个人身份信息等内容。

## 8.5 可测试性

建立三层测试：

1. Unit Test：测试单个模块。
2. Integration Test：测试 Agent、模型和工具之间的协作。
3. Evaluation Test：评估客服回答质量、工具选择准确率和业务流程正确性。

模型评测不应只依赖人工主观感受，应逐步建立固定测试数据集。

---

# 9. 分阶段开发计划

## Phase 0：项目设计

目标：明确架构、接口、数据流和开发约束。

产物：

- architecture.md
- development_plan.md
- coding_standards.md

不编写业务代码。

## Phase 1：基础 Agent 和模型接入

目标：完成可以运行的多模型 Agent。

开发内容：

1. 初始化 Python 项目。
2. 配置 FastAPI。
3. 定义 LLM Request / Response。
4. 定义 BaseLLMProvider。
5. 实现 OpenAICompatibleProvider。
6. 接入 DeepSeek。
7. 接入第二个模型供应商。
8. 实现 ProviderFactory。
9. 实现 AgentState。
10. 实现 Agent Loop。
11. 实现多轮对话 API。

验收：

- 至少两个模型可以切换。
- Agent 能完成普通对话。
- 支持多轮对话。
- 不修改 Agent Core 即可切换模型。
- 基础单元测试通过。

## Phase 2：工具调用系统

目标：让 Agent 能够查询实际业务数据。

开发内容：

- Tool Registry
- Tool Schema
- Tool Executor
- 商品查询
- 订单查询
- 物流查询
- 异常处理

验收：

用户可以通过自然语言查询商品、订单和物流信息，Agent 必须基于工具返回的真实数据回答。

## Phase 3：上下文与会话管理

目标：实现稳定的多轮业务对话。

开发内容：

- Session 管理
- Message 持久化
- Context Manager
- 上下文裁剪
- 历史消息管理

验收：

能够在同一会话中持续理解用户之前提供的信息。

## Phase 4：RAG 知识库

目标：增强商品和业务规则咨询能力。

开发内容：

- 文档加载
- 文本切分
- Embedding
- 向量检索
- 检索结果整合
- 回答依据约束

验收：

Agent 能够根据知识库中的商品说明和售后政策回答问题，并在缺乏依据时明确说明。

## Phase 5：Workflow 业务编排

目标：从问答系统升级为业务处理系统。

开发内容：

- 售后申请流程
- 退款审核流程
- 人工接管
- 工作流状态持久化
- 权限和操作审计

验收：

用户可以发起售后申请，系统按照业务规则推进流程，未经授权不会执行高风险操作。

## Phase 6：工程化与部署

目标：达到可演示、可测试、可维护的项目状态。

开发内容：

- Docker
- PostgreSQL
- SSE
- 结构化日志
- 调用链追踪
- Agent 评测
- 安全测试
- README 和部署文档

验收：

能够完整部署、运行、演示和测试，具备可追踪的业务执行过程。

---

# 10. 开发约束

本项目采用小步迭代的 Vibe Coding 开发方式。

每次 AI 编码任务必须遵守：

1. 一次只实现一个明确功能。
2. 默认每次最多新增或修改 1～2 个文件。
3. 编码前先说明实现方案和文件修改范围。
4. 未经确认不得修改公共接口。
5. 未经确认不得大规模重构。
6. 不得擅自引入新的第三方依赖。
7. 必须提供必要的单元测试。
8. 必须提供运行和测试命令。
9. 完成后解释关键设计和代码逻辑。
10. 每个阶段完成后更新开发进度文档。

架构文档是项目开发的约束依据。如果实现中发现设计存在问题，应先说明问题、影响范围和修改方案，再进行调整。

---

# 11. 项目最终目标

最终形成一个具备以下能力的电商智能客服 Agent：

- 多模型供应商接入和切换。
- 多轮对话和上下文管理。
- 基于 LLM 的工具调用。
- 结构化业务数据查询。
- RAG 知识检索。
- 确定性业务流程编排。
- 售后申请与人工审核。
- 异常处理和备用模型。
- 日志追踪和调用成本统计。
- 自动化测试和 Agent 效果评测。

项目不以堆叠技术组件为目标，而以业务闭环、架构清晰、执行可靠和可持续扩展为主要评价标准。
