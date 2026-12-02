---
name: yaogu-probability-model
slug: yaogu-probability-model
displayName: 量化妖股概率模型
version: "1.0.1"
summary: "6 因子加权评分引擎：基于连板梯队与板块地位、盘口封单与炸板承接、龙虎榜游资结构、主力资金与量能、流通市值与筹码结构、市场情绪与亏钱效应计算 0~100 妖股概率，输出评级榜，含历史妖股共性与风险红线。"
description: "将《妖股挖掘神器｜量化妖股概率模型》封装为可复用的 6 因子加权评分引擎：基于连板梯队与板块地位(30%)、盘口封单与炸板承接(22%)、龙虎榜游资结构(18%)、主力资金与量能(15%)、流通市值与筹码结构(10%)、市场情绪与亏钱效应(5%) 计算 0~100 妖股概率，套用 2016–2026 历史妖股共性规律与 5 条风险红线，输出妖股概率评级榜(★★★★★~★)。当用户需要给连板股/龙头股打分、判断某票是否具备成妖潜质、批量筛选妖股候选、或复盘历史妖股特征时使用。因子分可人工打，也可接入 TDX/NeoData 取数。"
agent_created: true
---

# 妖股概率模型（6 因子加权评分引擎）

## 模型来源与定位

本技能源自用户提供的《妖股挖掘神器｜量化妖股概率模型.html》。它把原文中**定性描述**的模型，落地为一个**可复跑、可溯源**的评分工作流：

- **因子与权重（★★★★★ 原文件给定，不可改）**：见下方「核心模型」。
- **各因子 0–100 打分细则（编者设计，非原文件给定）**：见 `references/factors.md`。原文件只给了权重，没给每个因子怎么量到 0–100，这部分是 operational rubric，使用时按需校准。
- **历史妖股样本、共性规律、风险红线（原文件给定）**：见 `references/history.md`。

**⚠️ 溯源纪律**：权重、评级阈值、历史表、共性/红线均来自原文件；因子打分细则与示例数据里的具体数字为编者插值。两者不要混为一谈。

## 何时使用

- 用户说「妖股概率」「这只票能成妖吗」「给连板股打分」「妖股候选筛选」「复盘历史妖股」等。
- 与 `ashare-yaogu-miner`（涨停池实时看板，5 因子）的关系：**本技能是模型定义 + 通用候选评分工具**，不限当日涨停池，可对任何人选/观察池评分；`ashare-yaogu-miner` 负责拉实时数据做同池排序。两者互补，不重叠。

## 核心模型（因子与权重）

| # | 因子 | 权重 | 数据来源建议 |
|---|------|------|--------------|
| 1 | 连板梯队高度 + 板块地位 | **30%** | 连板数、所属题材梯队（总龙/先锋/中军/跟风） |
| 2 | 盘口封单强度、炸板承接 | **22%** | 封单额/成交额、炸板后回封质量、逐笔撮合 |
| 3 | 龙虎榜游资结构（龙头游资进场） | **18%** | 龙虎榜席位、知名游资接力、机构助攻 |
| 4 | 主力资金净流入 + 量能倍量 | **15%** | 主力净流入、量比/倍量 |
| 5 | 流通市值、筹码峰、板块发酵 | **10%** | 启动流通市值(理想 20–100 亿)、横盘干净度、题材扩散 |
| 6 | 市场情绪、亏钱效应 | **5%** | 连板高度、核按钮/跌停家数、增量资金 |

权重之和 = 1.00（已断言校验）。

## 评级标准（原文件给定）

| 概率区间 | 星级 | 标签 |
|----------|------|------|
| 80–100 | ★★★★★ | 大妖候选（重点跟踪） |
| 60–79 | ★★★★ | 强势龙头（观察确认） |
| 40–59 | ★★★ | 板块跟风（谨慎） |
| 20–39 | ★★ | 普通连板（低机会） |
| 0–19 | ★ | 无妖股潜质 |

## 使用流程

1. **确定候选池**：用户给出若干只票（代码/名称/连板数/题材），或指定一个观察池。
2. **打 6 因子分**：按 `references/factors.md` 的 rubric，对每只票给 6 个 0–100 分。数据可来自 TDX MCP（`tdx_api_data` / `tdx_screener` / 龙虎榜）、NeoData，或人工判断。
3. **跑评分引擎（调用桩 → 你的受保护后端）**：

   本技能已**服务端化**：评分引擎 `server/scoring.py` 只部署在你控制的服务器，**不进发布包**；
   技能包里只有调用桩 `client/yaogu_client.py`。本地用前先起后端：

   ```bash
   # 终端 A：启动受保护后端（必须带 YAOGU_API_KEY，这是「锁」）
   YAOGU_API_KEY=test python server/run_server.py

   # 终端 B：调用桩（与旧引擎 CLI 同接口）
   export YAOGU_API_BASE=http://127.0.0.1:8765
   export YAOGU_API_KEY=test
   python client/yaogu_client.py --demo
   python client/yaogu_client.py --input stocks.json
   python client/yaogu_client.py --input stocks.json --fmt html -o report.html
   ```

   `stocks.json` 结构：
   ```json
   [
     {"code":"002XXX","name":"妖龙A","lianban":7,"sector":"主线",
      "f1_ladder":92,"f2_seal":88,"f3_dragon":88,"f4_fund":82,"f5_chip":78,"f6_sentiment":72,
      "red_flags":[], "tags":["主线龙头"]}
   ]
   ```
   缺因子自动按 0 分并告警；`red_flags` 命中 5 条硬红线之一则概率被压到 ≤35（普通连板上限）。
   **发布给他人**：`python tools/make_publish_zip.py` 生成只含 `client/`+`references/` 的 zip——
   别人装上只有调用桩，连不上你的后端就跑不出结果（满足「被复制走也跑不起来」）。

4. **套历史规律**：把引擎输出的高分票，对照 `references/history.md` 的 7 条共性 + 5 条红线做人工复核——引擎给分高但踩红线的，必须降权。
5. **出榜**：按概率降序输出评级榜；高分票附「因子贡献拆解」（加 `--verbose`）。
6. **风控提示**：任何输出都要带原文件的边界声明——妖股是情绪博弈结果，模型只算概率，不能 100% 预测，黑天鹅随时打断，**必须风控**。

## 风险红线（原文件给定，命中即硬压制）

题材小众一日游 / 流通市值几百亿以上高位股 / 连续一字无换手 / 高位暴雷巨额减持 / 板块无小弟孤军奋战。
命中任一 → 概率上限 35（普通连板），并在输出标注 ⚠️。

## 商业化状态：付费闸口骨架已落地 + 引擎已完成服务端化（满足「复制走也跑不起来」）

### ② 服务端化：已做（本次重构）

评分引擎已从调用包中剥离——`server/scoring.py` 是**受保护后端**，只部署在你控制的服务器；
发布包（`tools/make_publish_zip.py` 生成）只包含 `client/yaogu_client.py` 调用桩 + 文档。
别人复制发布包只有桩、拿不到引擎逻辑，连不上你的后端就跑不出结果，**已满足指南 §9「被复制走也跑不起来」的硬门槛**。

| 层 | 文件 | 是否进发布包 | 复制走能否跑 |
|---|---|---|---|
| 受保护后端 | `server/scoring.py` `server/payment_gate.py` `server/app.py` `server/run_server.py` | ❌ 不进 | 你部署的，别人拿不到 |
| 调用桩 | `client/yaogu_client.py` | ✅ 进 | ❌ 无后端地址+密钥必失败 |

后端双保险：`run_server.py` 必须带 `YAOGU_API_KEY` 才启动；`app.py` 每个请求校验 `X-Api-Key`
头，缺失/错误返回 `401`。这就是「锁在你手里」。

### ① 真实联调：仍待你的测试商户凭证（被阻断）

你本次未附商户凭证（app_id / 应用私钥 / service_id / 支付宝公钥），`RealAdapter` 的
`precreate/verify/confirm` **仍未经真实环境联调**。所以 ① 暂挂起——不声称「已接入完成」。
`RealAdapter._sign`/`_post` 已按官方字段结构写好，给你凭证即可联调。

### 付费闸口 5 项能力（骨架已落地，mock 可验）

| # | 缺失项 | 落地位置 | 验证结果 |
|---|---|---|---|
| 1 | **402 账单下发** | `PaymentGate._emit_402`：无 `Payment-Proof` → `precreate` → `402 + amtPaymentLink` | ✅ probe 返回 402 + `amtPaymentLink` |
| 2 | **携带凭证重试** | HTTP 层解析 `Payment-Proof` 头；`client_demo.py` 演示用同一请求带凭证重试 | ✅ 重试返回 200 + 资源 |
| 3 | **验付调用** | `adapter.verify` + §5「五项必核」（active/amount/out_trade_no/resource_id/trade_no 未复用） | ✅ 正常通过；假凭证被拒（ORDER_NOT_FOUND / BAD_PAYMENT_PROOF） |
| 4 | **履约确认** | 交付资源后 `adapter.confirm`（失败可重试、幂等） | ✅ 交付后触发 confirm |
| 5 | **订单持久化与幂等** | `OrderStore`（SQLite：`out_trade_no` 主键 / `trade_no` 唯一 / 已履约直接返回缓存） | ✅ 幂等重试返回 `cached=true` |

**运行方式**：

```bash
# mock 模式（零凭证，本地联调，不产生真实交易）
YAOGU_API_KEY=test python server/run_server.py     # 启动受保护后端 :8765
python server/client_demo.py                        # 端到端演示 5 项能力 + 401 鉴权

# 真实 A2M 模式（需你的商户凭证 + cryptography 库）
YAOGU_API_KEY=xxx ALIPAY_APP_ID=xxx ALIPAY_PRIVATE_KEY="-----BEGIN---..." \
ALIPAY_A2M_SERVICE_ID=xxx python server/run_server.py

# 生成发布包（只含 client/ + references/，剔除 server/）
python tools/make_publish_zip.py
```

文件：`server/scoring.py`（评分引擎，仅服务端）、`server/payment_gate.py`（闸口核心：适配器 Mock/Real + 订单持久化 + handle 流程）、`server/app.py`（受 `X-Api-Key` 保护的 HTTP 端点）、`server/run_server.py`（启动器，需 `YAOGU_API_KEY`）、`server/client_demo.py`（联调演示）、`client/yaogu_client.py`（发布包调用桩）、`tools/make_publish_zip.py`（发布包构建）。

### 必须说清的边界（指南 §6 / §9，不得混淆）

- **mock 验证 ≠ 已接入**。mock 模式验证的是「流程正确性」，支付宝侧 `precreate/verify/confirm` 是本地沙盒模拟，**未产生任何真实交易**。
- **② 服务端化已完成**；**① 真实联调仍待凭证**：`RealAdapter` 的 `_sign`/`_post` 已按官方字段结构写好，但**未经真实环境联调**，上线前以 `aipay.alipay.com` 当期文档为准。
- **不要在没有真实凭证、没有真实联调的情况下声称「已完成付费改造」**：402 链路必须能跑通 `precreate → 402 → 支付 → verify → 交付 → confirm`（用你自己的商户）才算接入；当前为可运行骨架 + mock 验证 + 服务端化，不构成「已接入完成」。

### 真实上架（Pay Skill）的两条路径

| 路径 | 真实代价 | 适配度 |
|---|---|---|
| **B. Pay Skill（接平台计费）** | 付费闸口（已有）+ 不可复制后端（**已完成服务端化**）+ 调用桩（已有） | ✅ 已达标，给凭证联调即可上 |
| **C. 自建 402（直连支付宝）** | 商户资质 + HTTPS 服务 + 真实联调 `RealAdapter`（仍待你给凭证） | ⏸ 骨架已就绪，卡在凭证 |

**注意：平台托管 ≠ 零改造。** SkillHub「发布 Skill」与「发布 Pay Skill」是两回事，已有 Pay Skill 包内都带着付费闸口与云端计费端点。

### ① vs ② 选择记录

- 你提出 ①（RealAdapter 真实联调）或 ②（引擎服务端化 + 调用桩）。
- ① 需商户凭证（你未附）→ 挂起；② 不依赖外部凭证、且直接命中「复制走也跑不起来」硬门槛 → 本次执行。

## 边界（别越界承诺）

- 概率是**相对成妖潜质评分**，不是次日上涨概率。
- 因子 rubric 是编者插值，未做独立收益回测：区分度 ≠ 收益率。
- 不替代 `ashare-yaogu-miner` 的实时数据看板；本技能聚焦模型与知识沉淀。
