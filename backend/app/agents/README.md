# Yikai's AI layer / AI 模块交接

This directory implements the three hooks in [the frozen API contract](../../../docs/ai_integration_instructions.md). It uses the existing FastAPI routes and the shared recommendation pipeline. No extra Python package is required.

本目录实现既有接口中的三个 AI 功能，直接接入 FastAPI 和统一推荐流程，无需增加 Python 依赖。

## Delivered behavior / 已实现功能

| Hook | Behavior / 行为 |
|---|---|
| `copilot_turn` → `POST /chat` | Applies validated, sparse preference edits to the current form. Returns the full form and, when requested, the existing recommendation response. / 只更新用户本轮提到的字段，保留其他表单值；请求推荐时返回统一结果。 |
| `explain_results` | Writes reasons from `matched_interests` or `matched_occasion_keywords`, preserving product IDs, order, scores and other fields. / 根据排序模块记录的匹配项说明推荐理由，保留原始商品、顺序和分数。 |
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

Configured-provider failures return a controlled 502 or 504 response; they do not silently switch to a different model or invent a successful result. A live provider call still needs verification with the team's working credential.

在线服务错误会明确返回 502/504，不会伪装为成功。真实模型调用仍需用团队可用密钥验证。

### No-key demo / 无密钥演示

When `LLM_API_KEY` is empty or the example placeholder, responses visibly say **Offline demo mode**. This mode recognizes a small set of English commands. It is a limited parser, not an LLM. It uses the same real catalog and recommendation pipeline; there is no replacement ranking algorithm.

未填写有效密钥时，回复会明确标记 **Offline demo mode**。该模式是有限的英文规则解析器，仍然调用真实数据库与正式推荐接口。

Example sequence / 示例：

1. `A Christmas gift for a friend who loves cooking. Under $50, delivered to 94704 by December 20.`
2. `Show gift ideas`
3. `Actually, keep it under $20.`
4. `Exclude Grocery`

Inspect the synced form after each turn. A follow-up change after an explicit search reruns that search while retaining the other form fields. `Clear budget`, `clear interests` and `clear exclusions` remove only the named values. Unknown interest labels and complex negative phrasing ask the user to clarify or use the form. Use an upcoming date for rehearsal and ZIP `94704`, the demo dataset's supported ZIP.

每轮检查同步后的表单。明确发起搜索后继续修改预算，会保留其他条件并重新调用推荐接口。复杂表达可直接在表单中修改。演示时应使用未来日期和数据支持的邮编 `94704`。

## Integration dependencies / 联调依赖

- **Data team:** implement `backend/app/ranking/recommend_gifts` under the frozen contract. The AI layer calls that function through the shared service. If ranking is still unavailable, `/chat` preserves the updated form, returns `results: null` and explains that the recommendation service is not ready. It does not generate substitute products.
- **Olivia:** consume the complete nested recommendation response from `/chat`, including `budget_expanded`, `ignored_interests` and `ignored_categories`; clear stale errors and route to `/results`. A separate small frontend integration change covers this behavior.
- **Tanusha / demo operator:** load the database, provide the local model credential for online mode, and run both servers.

对应联调事项：Data 组接入正式排序；前端处理聊天返回的完整推荐状态与页面跳转；演示负责人加载数据库并配置在线密钥。

## Verification / 验证

From `backend/` / 在 `backend/` 目录：

```bash
python -m pytest -q
```

The tests in `test_agents.py` exercise the actual FastAPI routes, request validation, SQLite hydration and shared service. The remote model transport and Data team's ranking callback are substituted only inside tests. Covered cases include preference preservation, manual form precedence, exact catalog vocabulary, identity/consent protection, unavailable ranking, invalid model output, provider errors, factual explanations and catalog-backed gift notes.

测试经过真实 FastAPI 路由、请求校验、SQLite 商品信息回填与共享服务；仅在测试内替换远程模型响应和排序函数。测试通过不代表已经验证了付费模型或 Data 组尚未完成的排序算法。

## Rehearsal / 演示说明

Suggested English explanation, once ranking is connected:

> I built the AI copilot that turns a shopper's message into the same preferences used by our form. Here I ask for a cooking gift under fifty dollars. When I lower the budget to twenty, it keeps the other preferences and calls our shared recommendation pipeline again. Product explanations use the recorded matches, and gift messages use the actual catalog product name.

中文理解：我负责把自然语言需求转成表单偏好，并与后端统一推荐流程连接。修改预算时保留其他条件；推荐理由来自已有匹配记录；赠言使用数据库中的真实商品名称。

If presenting without a key, say explicitly: **“This run uses the offline parser; the online model adapter is implemented separately.”** If ranking is not connected, demonstrate preference synchronization and label recommendation retrieval as pending integration.

无密钥演示需说明当前使用规则解析模式；排序未接入时，只展示已可验证的偏好同步，不宣称完整推荐流程已经运行成功。
