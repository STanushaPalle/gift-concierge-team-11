# Yikai's AI layer / AI 模块交接

This directory implements the three hooks in [the frozen API contract](../../../docs/ai_integration_instructions.md). It uses the existing FastAPI routes and the shared recommendation pipeline. No extra Python package is required.

本目录实现既有接口中的三个 AI 功能，直接接入 FastAPI 和统一推荐流程，无需增加 Python 依赖。

## Delivered behavior / 已实现功能

| Hook | Behavior / 行为 |
|---|---|
| `copilot_turn` → `POST /chat` | Applies validated, sparse preference edits to the current form. Returns the full form and, when requested, the existing recommendation response. / 只更新用户本轮提到的字段，保留其他表单值；请求推荐时返回统一结果。 |
| `explain_results` | Writes “Matches {interest}.”, “Matches occasion.”, and “High trend score.” only when those facts are on the row. Otherwise “Recommended for you.” Product IDs, order, and scores stay unchanged. / 仅在该行确有兴趣、场合或高趋势分时写出对应句子，否则为 Recommended for you。商品、顺序和分数不变。 |
| `draft_gift_message` → `POST /gift-messages` | Creates an editable gift note using the product name resolved by the backend from the catalog. / 根据后端校验过的真实商品名称生成可编辑赠言。 |

The model may request a recommendation search, but the Python caller executes `app.service.run_recommendations` in process. Filtering, ranking, catalog hydration and consent handling remain in the shared backend. Explanations and gift notes are deterministic templates; they do not require a paid model call.

模型负责识别偏好编辑和搜索意图，Python 端负责调用已有推荐流程。筛选、排序、商品信息和保存授权仍由后端统一处理。推荐解释和赠言采用确定性模板，不依赖在线模型。

The current form is authoritative over older conversation messages. Identity and consent fields (`user_id`, `recipient_id`, `save_preferences`) are not editable by the model. Interest tags and excluded categories must match catalog options; ambiguous or unknown values prompt a clarification instead of silently changing the form. Date interpretation uses America/Los_Angeles.

当前表单优先于旧聊天记录。模型不能修改用户 ID、收礼人 ID 或保存授权。兴趣标签与排除类别必须使用数据库中的准确名称；不明确时会追问。相对日期按洛杉矶时区解释。

## Run / 启动

Follow the repository's normal environment setup. From the repository root, with the Python environment active:

先按仓库根目录 README 安装依赖，再从仓库根目录运行：

```bash
python backend/scripts/load_data.py
cd backend
python -m uvicorn app.main:app --reload
```

In another terminal / 另开终端：

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`. The backend API is `http://127.0.0.1:8000`; its interactive API reference is `/docs`.

### Online model / 在线模型

Set these values in the ignored root `.env` file. Supply your own provider credential locally; never commit it.

在根目录被 Git 忽略的 `.env` 中配置；密钥只保存在本机：

```dotenv
LLM_API_KEY=your-key-here
LLM_MODEL=gpt-4o-mini
# Optional OpenAI-compatible API base; the default is shown below.
LLM_BASE_URL=https://api.openai.com/v1
```

Replace `your-key-here` with a working key and restart the backend. The provider must support Chat Completions function tools, `tool_choice`, and `parallel_tool_calls`. An empty model setting uses `gpt-4o-mini`. HTTP is supported only for local model services; remote API bases must use HTTPS.

替换占位密钥并重启后端。所选服务必须支持 Chat Completions 的函数工具调用；未填写模型时默认使用 `gpt-4o-mini`。

### Local parsing and fallback / 本地解析与降级

`chat_mode()` reports configuration only. A missing or placeholder key selects `demo`. A configured key selects `model` without testing connectivity. When a provider times out, rejects a request, or returns an unreadable tool call, the assistant discards that reply and tries the local English parser for this turn. The API prefixes local demo and fallback replies with `Offline demo mode. ` so the UI can display a mode indicator. Provider diagnostics and credentials stay out of shopper messages.

未配置密钥或模型调用失败时，助手使用本地英文规则解析。模式标识只说明配置，实际请求仍可能降级。推荐始终来自同一个商品库和排序服务。

Explicit shortcuts work locally in either configuration. `Likes gaming` replaces the selected interests, `also likes cooking` adds an interest in the local parser, and `remove cooking` removes one. `Show gift ideas` searches the current form without reinterpreting older messages. Unknown interest labels prompt clarification. Recommendation replies report how many products carry a matching interest tag. Ranking may also return alternatives.

快捷指令直接更新本次表单。搜索沿用最新表单并报告带匹配兴趣标签的商品数量，其他候选可能只符合部分条件。

Example sequence / 示例：

1. `A Christmas gift for a friend who loves cooking. Under $50, delivered to 94704 by December 20.`
2. `Show gift ideas`
3. `Actually, keep it under $20.`
4. `Exclude Grocery`

Inspect the synced form after each turn. A follow-up change after an explicit search reruns that search while retaining the other form fields. `Clear budget`, `clear interests` and `clear exclusions` remove only the named values. Unknown interest labels and complex negative phrasing ask the user to clarify or use the form. Use an upcoming date for rehearsal and ZIP `94704`, the demo dataset's supported ZIP.

每轮检查同步后的表单。明确发起搜索后继续修改预算，会保留其他条件并重新调用推荐接口。复杂表达可直接在表单中修改。演示时应使用未来日期和数据支持的邮编 `94704`。

If ranking is unavailable, chat preserves the edited form, returns `results: null`, and explains the failure. Load the catalog and start both servers before testing.

排序服务不可用时，聊天会保留已修改的表单并提示失败。测试前请导入商品库并启动前后端。

## Verification / 验证

From `backend/` / 在 `backend/` 目录：

```bash
python -m pytest -q
```

The tests exercise FastAPI routes and a small SQLite catalog. The cooking-to-gaming regression uses the real ranker with and without a configured key. Provider tests use mocked HTTP responses and do not verify a live credential.

测试覆盖真实接口、小型 SQLite 商品库、偏好替换与排序。模型网络响应由测试模拟，实际在线连接需要另行验证。
