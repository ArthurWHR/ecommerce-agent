# 开发进度文档

最后更新：2026-12-11

本文档记录 EcommerceAgent 的分阶段开发进度、已完成内容、验证方式和下一步计划。
架构依据见 [architecture.md](architecture.md)。

---

## 1. 当前状态

| 阶段 | 状态 | 说明 |
|---|---|---|
| Phase 0：项目设计 | 已完成 | 架构文档、README、项目初始化 |
| Phase 1：基础 Agent 和模型接入 | 已完成 | 两个模型渠道可切换，多轮对话可用 |
| Phase 2：工具调用系统 | 进行中（约 3/5） | 工具框架、数据层已完成；业务 Service 和真实工具待接入 |
| Phase 3：上下文与会话管理 | 未开始 | 当前为内存会话 |
| Phase 4：RAG 知识库 | 未开始 | — |
| Phase 5：Workflow 业务编排 | 未开始 | — |
| Phase 6：工程化与部署 | 未开始 | — |

测试状态：`58 passed`（2026-12-11 运行）。

---

## 2. Phase 1：基础 Agent 和模型接入（已完成）

### 已完成内容

1. Python 项目初始化（uv + Python 3.14）。
2. FastAPI 应用工厂 `create_app()` 与健康检查 `GET /api/v1/health`。
3. LLM 数据契约：`LLMMessage`、`Role`、`ToolCall`、`ToolSpec`、`Usage`、`LLMResponse`。
4. 统一供应商接口 `BaseLLMProvider.chat()` 与统一错误 `LLMError`。
5. `OpenAICompatibleProvider`：请求组装、响应解析、异常包装。
6. 接入 DeepSeek 官方渠道（`deepseek-flash`）。
7. 接入 OpenCode Go 渠道（`deepseek-v4.1-flash`，需 `x-opencode-session` 请求头）。
8. `ProviderFactory`：读取 `config/models.yaml` + 环境变量中的 Key，支持按名称切换。
9. `AgentState`：保存消息历史与步数。
10. Agent Loop：模型调用 → 工具调用回填 → 继续推理，最多 `max_steps` 轮。
11. 多轮对话 API：`POST /api/v1/chat`，内存会话 `session_id → Agent`。

### 验收情况

- [x] 至少两个模型可以切换（DeepSeek / OpenCode Go，均真实验证通过）
- [x] Agent 能完成普通对话
- [x] 支持多轮对话（HTTP 实测：“我叫小明” → “你叫小明”）
- [x] 不修改 Agent Core 即可切换模型
- [x] 基础单元测试通过

### 关键文件

| 文件 | 作用 |
|---|---|
| `app/main.py` | 应用工厂、路由注册、健康检查 |
| `app/llm/schemas.py` | LLM 数据契约 |
| `app/llm/base.py` | 供应商抽象接口与统一错误 |
| `app/llm/openai_compatible.py` | OpenAI 兼容协议实现 |
| `app/llm/factory.py` | 从 YAML + 环境变量创建供应商 |
| `app/agent/state.py` | 会话消息状态 |
| `app/agent/core.py` | Agent Loop |
| `app/api/v1/chat.py` | 聊天 API 与内存会话管理 |
| `config/models.yaml` | 模型供应商配置 |
| `scripts/smoke_llm.py` | 真实模型冒烟脚本 |

---

## 3. Phase 2：工具调用系统（进行中）

### 已完成内容

1. 工具契约 `Tool` / `ToolSpec`：业务工具与“给模型看的菜单”分离。
2. `ToolRegistry`：注册、按名称查找、列出规格、重复注册检查。
3. `ToolExecutor`：
   - 解析模型返回的 JSON 参数；
   - 按最小 JSON Schema 校验必填项、未知参数和基础类型；
   - 工具错误以 JSON 文本返回给模型，不中断 Agent Loop；
   - 未知工具、执行异常统一兜底。
4. Agent 集成工具调用：真实模型完成一次 `get_order_detail` 工具调用，消息角色序列为
   `user → assistant → tool → assistant`，最终回答基于工具结果。
5. SQLite + SQLAlchemy 数据层：
   - 表：`users`、`products`、`orders`、`order_items`、`logistics`；
   - 引擎、Session 工厂、建表函数、FastAPI 依赖 `get_session()`；
   - `scripts/seed_db.py` 写入可重复执行的模拟数据（幂等）；
   - 生成 `data/ecommerce.db`（已被 `.gitignore` 忽略）。

### 待完成内容

1. 业务 Service 层（不涉及模型与 HTTP，只做数据库到业务数据的转换）：
   - `app/services/product_service.py`：`get_product`、`search_products`
   - `app/services/order_service.py`：`get_order_detail`（含订单项与商品名）
   - `app/services/logistics_service.py`：`get_logistics`
   - `tests/unit/test_services.py`
2. 把 Service 包装为真实工具并注册：
   - `get_product_info`
   - `search_products`
   - `get_order_detail`
   - `get_logistics`
3. 在创建 Agent 的地方接入 `tools=registry.list_specs()` 与
   `tool_executor=executor.execute`。
4. 真实验证：“我的订单 A100 到哪了”能基于数据库数据回答。

### 验收标准（来自架构文档）

用户可以通过自然语言查询商品、订单和物流信息，Agent 必须基于工具返回的真实数据回答。

---

## 4. 当前目录结构（主要部分）

```text
app/
  agent/            # AgentState 与 Agent Loop
  api/v1/           # HTTP 接口（chat）
  database/         # SQLAlchemy 模型、引擎、Session
  llm/              # 契约、供应商实现、工厂
  tools/            # Tool、Registry、Executor
config/
  models.yaml       # 模型供应商配置
data/
  ecommerce.db      # 本地 SQLite（不提交）
docs/
  architecture.md
  development_plan.md
scripts/
  seed_db.py        # 初始化并写入模拟数据
  smoke_llm.py      # 真实模型冒烟测试
tests/
  unit/             # 单元测试
  integration/      # 聊天 API 集成测试
```

---

## 5. 常用命令

```bash
# 安装依赖
uv sync

# 运行全部测试
uv run pytest -q

# 初始化数据库并写入模拟数据
uv run python -m scripts.seed_db

# 真实模型冒烟测试（需本地 .env 配置 Key）
uv run python -m scripts.smoke_llm deepseek
uv run python -m scripts.smoke_llm opencode

# 启动开发服务器
uv run uvicorn app.main:app --reload

# 健康检查
curl.exe http://127.0.0.1:8000/api/v1/health
```

---

## 6. 已知限制与注意事项

- 会话保存在进程内存中，重启服务即丢失；Phase 3 改为持久化。
- `provider` 参数只对新建会话生效，已有会话沿用原供应商。
- 当前使用 SQLite 单文件数据库，后续迁移 PostgreSQL。
- `.env` 存放真实 Key，已被 `.gitignore` 忽略；`.env.example` 只含变量名。
- `data/ecommerce.db` 为本地数据文件，不提交仓库。

---

## 7. 提交记录（阶段相关）

| 提交 | 内容 |
|---|---|
| `1d7a204` | 实现 AgentState 与 Agent Loop |
| `b43fade` | 增加模型供应商工厂与配置 |
| `a3584dd` | 增加聊天 API 与内存会话管理 |
| `563f7b8` | 实现工具注册表与工具执行器 |
| `7add94b` | 增加 SQLite 数据层与模拟数据 |

---

## 8. 下一步

按架构文档顺序继续 Phase 2：

1. 实现 `app/services/` 下的商品、订单、物流查询函数；
2. 编写 `tests/unit/test_services.py`；
3. 将 Service 包装成工具并注册到 Agent；
4. 用真实模型验证商品、订单、物流三类查询；
5. 更新本文档并提交。
