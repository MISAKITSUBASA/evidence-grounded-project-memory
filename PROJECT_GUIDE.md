# 项目实施指南：Evidence-Grounded Project Memory

课程：CSCI-GA 3033-091（Fall 2026）　成员：Miaomiao Zhang、Qian Tang
依据：[proposal/final_proposal.md](proposal/final_proposal.md)　写于 2026-11-11　最终截止：2026-12-15

这份文档是给执行者（人或 coding agent）用的完整施工说明。proposal 说的是"做什么、为什么"，这里说的是"具体怎么做、按什么顺序、做到什么算完成"。两者冲突时以 proposal 为准，并把冲突告诉项目成员。

---

## 0. 给执行 agent 的工作规则

1. **按阶段做，每个阶段结束就停下来汇报。** 不要一口气从阶段 0 做到阶段 8。每个阶段末尾有"完成标准"，全部满足后给出：改了哪些文件、跑了什么命令、实际输出的数字、没做完或没验证的部分。
2. **下列事项必须由项目成员决定，不要自行决定**（见第 2 节）：选哪几个仓库、用哪个 API 模型、花费上限、人工标注的答案。可以给候选和推荐，但要等确认。
3. **任何会花钱的 LLM 调用，先用 5–10 条样本试跑并报告单价，再放量。** 所有调用必须经过第 5.3 节的带缓存、带预算上限的 client。
4. **不要编造数字。** 报告里的每个指标必须来自 `results/` 下的文件。跑不出来就说跑不出来。
5. **密钥不进仓库、不进聊天。** `GITHUB_TOKEN` 和模型 API key 只从环境变量读；`.env` 必须在 `.gitignore` 里。缺密钥时让成员自己在终端里设置，不要让他们把密钥贴出来。
6. **只读公开数据。** 不向任何被研究的 GitHub 仓库写入（不评论、不开 issue、不 star）。
7. **时间隔离是这个项目最容易出错的地方。** 在 checkpoint 时间 t 回答问题时，任何配置都只能看到时间戳 ≤ t 的事件。每写一个读数据的函数都要带 `as_of` 参数，并有测试覆盖。
8. 旧的 `smoke_test/` 属于之前废弃的题目（RLVR/GRPO），和本项目无关。阶段 0 把它移到 `archive/`，不要复用其中代码。

---

## 1. 目标与交付物

**研究问题**：要求每次记忆更新都有仓库证据支撑的 reconciliation，能否在真实软件项目上减少过时和无依据的记忆，token 代价是多少？

| 假设 | 内容 | 由哪个实验回答 |
|---|---|---|
| H1 | 准确率高于 summary、RAG、只追加的结构化记忆，在"答案随时间变过"的问题上优势最大 | 配置 (2)(3)(4) 对比 (5)，按 `answer_changed` 分组 |
| H2 | 规则把关比纯 LLM 决定产生更少的错误覆盖 | 消融 A，指标是 incorrect-overwrite rate |
| H3 | 准确率接近全量历史进 context，token 成本低很多 | 配置 (1) 对比 (5)，准确率和 token 两个维度 |

**最低交付物**（12 月 15 日）：
- 在 3 个仓库上对全部 6 个配置评测过的原型
- 3 项消融的结果
- MCP server demo 和一段录屏备份
- 一条命令可复现的脚本
- 最终报告

**可选扩展**（主线完成后才做）：Qwen2.5-7B + vLLM 对比、更多仓库、与 MemGPT/Letta 对比。

---

## 2. 需要成员先拍板的事项

| # | 事项 | 建议的默认值 | 什么时候必须定 |
|---|---|---|---|
| D1 | pilot 用哪个仓库 | 由阶段 1 的筛选脚本给出 5 个候选，成员选 1 个 | 阶段 1 开始时 |
| D2 | 正式评测的 3 个仓库 | pilot 仓库 + 另外 2 个，领域尽量不同 | 阶段 2 结束前 |
| D3 | 主实验用的 API 模型 | 一个小模型，所有配置共用同一个（proposal 的要求）。例如 `claude-haiku-5-5`；也可以换别家的小模型，代码里只改配置 | 阶段 1 结束前 |
| D4 | API 花费上限 | 先给 pilot 设 10 美元，pilot 量出单价后再定总额 | 阶段 1 开始时 |
| D5 | 决策类问题的人工标注分工 | 每个仓库 20–25 题，一人主标，另一人复核 30% | 阶段 2 |
| D6 | 置信度阈值 τ 的默认值 | 2/3（3 次采样里至少 2 次一致） | 阶段 4 |

**仓库筛选标准**（来自 proposal 第 3 节）：
- issue 和 PR 里有真实讨论，不是只有代码提交
- 能找到至少 5 处有记录的决策反转（某方案被采纳后又被换掉、PR 合并后被 revert、需求被改）
- 历史足够长，全量放进 context 很贵或放不下（目标：事件总文本 > 300k token）
- 活动较新或仓库较冷门，降低模型在预训练里见过的概率；最终用配置 (0) 实测
- 英文为主，许可证允许研究使用
- 规模可控：建议截取一个 300–800 个事件的时间窗口，不要整个仓库历史

---

## 3. 技术栈与目录结构

- Python 3.12，现有 `.venv` 可以继续用；依赖写进 `pyproject.toml`
- SQLite（标准库 `sqlite3`），不用 ORM
- `pydantic` v2 做 schema 校验
- `httpx` 调 GitHub REST API；commit 和 diff 从本地 `git clone` 读，不走 API
- 本地 embedding 模型（`sentence-transformers`，如 `BAAI/bge-small-en-v1.5`），不花 API 钱
- MCP Python SDK（`mcp` 包）做 demo server
- `pytest` 做测试

```
.
├── PROJECT_GUIDE.md
├── pyproject.toml
├── .gitignore                 # .venv/ data/raw/ data/cache/ .env *.sqlite
├── configs/
│   ├── default.yaml           # 模型名、τ、top-k、预算上限
│   └── repos.yaml             # 每个仓库的 owner/name、时间窗口、checkpoint
├── src/pmem/
│   ├── llm.py                 # 带缓存和预算的 LLM client
│   ├── embed.py               # embedding 封装
│   ├── events/
│   │   ├── schema.py          # Event 模型
│   │   ├── github_fetch.py    # 抓 issue / PR / 评论 / timeline
│   │   ├── git_fetch.py       # 读 commit 和 diff
│   │   ├── normalize.py       # 原始数据 → Event，排序，权威级别
│   │   └── store.py           # events.sqlite 读写，全部带 as_of
│   ├── memory/
│   │   ├── schema.py          # Record / Claim 模型和 DDL
│   │   ├── store.py           # memory.sqlite 读写
│   │   ├── extract.py         # 步骤 1：claim 抽取
│   │   ├── candidates.py      # 步骤 2：候选检索
│   │   ├── relate.py          # 步骤 3：关系分类
│   │   ├── rules.py           # 步骤 4：规则决策（纯函数，无 LLM）
│   │   ├── verify.py          # 证据验证
│   │   ├── attribution.py     # 从 git 确定性读取 actor
│   │   └── pipeline.py        # 把四步串起来
│   ├── baselines/
│   │   ├── no_memory.py       # 配置 0
│   │   ├── full_context.py    # 配置 1
│   │   ├── rolling_summary.py # 配置 2
│   │   ├── rag.py             # 配置 3
│   │   └── append_only.py     # 配置 4
│   ├── qa/
│   │   ├── questions.py       # 问题 schema、加载
│   │   ├── autolabel.py       # 从 git 自动生成事实类问题和答案
│   │   ├── answer.py          # 统一的回答入口
│   │   └── judge.py           # LLM judge
│   ├── synth/generate.py      # 合成历史与注入矛盾
│   ├── eval/
│   │   ├── run.py             # 主评测入口
│   │   ├── metrics.py
│   │   └── report.py          # 汇总成表和图
│   └── mcp_server.py
├── scripts/                   # 薄的命令行入口
├── tests/
├── data/
│   ├── raw/<repo>/            # API 原始 JSON，不进 git
│   ├── events/<repo>.sqlite   # 规范化后的事件，不进 git
│   ├── questions/<repo>.jsonl # 问题和标注，进 git
│   └── synth/
├── results/                   # 每次运行一个目录，进 git（小文件）
├── report/
└── archive/smoke_test/        # 旧题目的遗留
```

---

## 4. 数据模型

### 4.1 事件（证据库，只追加）

```sql
CREATE TABLE events (
  event_id     TEXT PRIMARY KEY,   -- 如 "commit:3fa2c1d" "pr:412:merged" "issue:98:comment:1723"
  repo         TEXT NOT NULL,
  ts           TEXT NOT NULL,      -- ISO 8601 UTC，见下方"时间戳规则"
  kind         TEXT NOT NULL,      -- commit | pr_opened | pr_merged | pr_closed | pr_review
                                   -- | issue_opened | issue_closed | issue_reopened | comment
  source_id    TEXT NOT NULL,      -- commit sha 或 issue/PR 编号
  actor        TEXT NOT NULL,      -- GitHub login；commit 没有关联账号时用 "name <email 的哈希>"
  actor_role   TEXT,               -- OWNER | MEMBER | COLLABORATOR | CONTRIBUTOR | NONE | BOT
  authority    INTEGER NOT NULL,   -- 4..1，见下
  title        TEXT,
  body         TEXT,               -- 文本内容；commit 为 message
  diff         TEXT,               -- 只有 commit / pr_merged 有；截断到 N 行并标记
  files        TEXT,               -- JSON 数组，改动的文件路径
  parent_id    TEXT,               -- 评论所属的 issue/PR
  seq          INTEGER NOT NULL    -- 全局处理顺序：按 (ts, event_id) 排序后的序号
);
CREATE INDEX idx_events_ts ON events(repo, ts);
```

**时间戳规则**（决定时间隔离是否正确）：
- commit 用它**进入默认分支的时间**，不是 author date。只取 `git log --first-parent <default_branch>` 上的提交；通过 PR 合入的提交，时间取 PR 的 `merged_at`。
- PR 拆成多个事件：`pr_opened`（`created_at`）、`pr_merged`（`merged_at`）、`pr_closed`（未合并关闭）。PR 的 diff 只挂在 `pr_merged` 上。
- 评论用 `created_at`；被编辑过的评论只保留最终文本，并记录 `edited=true`（已知局限，写进报告）。
- 同一时间戳的事件用 `event_id` 字典序定序，保证可复现。

**权威级别**（proposal：merged code > merged PR > maintainer comment > open issue）：

| authority | 来源 |
|---|---|
| 4 | 默认分支上的 commit（merged code） |
| 3 | `pr_merged` 的标题和描述 |
| 2 | maintainer 的评论或 review（`actor_role` ∈ OWNER / MEMBER / COLLABORATOR） |
| 1 | 其他：open issue、未合并 PR、非 maintainer 评论 |

bot 账号（login 以 `[bot]` 结尾或在配置的名单里）的评论默认丢弃，commit 保留但 `actor_role=BOT`。

### 4.2 结构化记忆

```sql
CREATE TABLE records (
  record_id    TEXT PRIMARY KEY,
  repo         TEXT NOT NULL,
  rtype        TEXT NOT NULL,      -- decision | requirement | impl_status
  entity       TEXT NOT NULL,      -- 规范化的实体键，如 "database" "auth.session_store"
  attribute    TEXT NOT NULL,      -- 如 "choice" "status" "min_python_version"
  value        TEXT NOT NULL,
  status       TEXT NOT NULL,      -- proposed | active | superseded | flagged
  confidence   REAL NOT NULL,
  authority    INTEGER NOT NULL,   -- 支撑证据的最高权威级别
  valid_from   TEXT NOT NULL,      -- 证据事件的 ts
  valid_to     TEXT,               -- NULL 表示仍然有效
  superseded_by TEXT,              -- 取代它的 record_id
  created_seq  INTEGER NOT NULL    -- 产生它的事件 seq
);
CREATE TABLE record_evidence (
  record_id TEXT, event_id TEXT, span TEXT, verified INTEGER,
  PRIMARY KEY (record_id, event_id)
);
CREATE TABLE entity_alias (repo TEXT, alias TEXT, entity TEXT, PRIMARY KEY (repo, alias));
CREATE TABLE audit_log (            -- 每一次 reconciliation 决策都记一行，错误分析靠它
  seq INTEGER, event_id TEXT, claim_json TEXT, candidate_id TEXT,
  relation TEXT, agreement REAL, decision TEXT, reason TEXT
);
```

**状态转换**：
- 新 claim，证据来自未合并的 PR 或 open issue → `proposed`
- 新 claim，证据权威 ≥ 2 且通过验证 → `active`
- `proposed` 的记录，对应 PR 合并后 → `active`（同一实体的旧 `active` 走取代规则）
- 被规则判定取代 → `superseded`，写 `valid_to` 和 `superseded_by`，**永不删除**
- 检测到矛盾但规则不允许取代 → 新旧两条都保留，新的标 `flagged`

**as-of 查询**：`valid_from <= t AND (valid_to IS NULL OR valid_to > t) AND created_seq <= seq(t)`。评测时按事件顺序推进并在跨过 checkpoint 时提问，同时用这条查询做一致性检查。

---

## 5. 分阶段实施

### 阶段 0：仓库初始化（半天）

1. `git init`，默认分支 `main`。
2. 写 `.gitignore`：`.venv/`、`data/raw/`、`data/cache/`、`data/events/`、`.env`、`*.sqlite`、`__pycache__/`、`.DS_Store`。
3. `smoke_test/` 移到 `archive/smoke_test/`；其中 `grpo_out/` 如果是模型权重就不要提交。
4. 建 `pyproject.toml`（包名 `pmem`，`src/` 布局），把依赖装进现有 `.venv`。
5. 建第 3 节的目录骨架和空的 `tests/`，`pytest` 能跑通（0 个测试也算）。
6. 第一次提交。提交前确认两份课程 PDF 是否要进仓库（建议不进，如果仓库将来公开）。

**完成标准**：`git status` 干净；`pip install -e .` 成功；`pytest` 退出码 0。

### 阶段 1：数据采集与 pilot（目标 11 月 14 日）

这是已经过期的 11 月 6 日里程碑，优先级最高。

**1a. 候选仓库筛选** — `scripts/screen_repos.py`
- 输入：成员给的或用 GitHub search 找的候选列表（按筛选标准第 2 节）。
- 对每个候选输出：近 12 个月的 commit 数、PR 数、issue 数、评论数、平均每个 PR 的评论数、标题含 "revert" 的 commit/PR 数、maintainer 人数、star 数、估算的文本总 token。
- 产出一张表给成员选（D1）。不要自己选。

**1b. 抓取** — `events/github_fetch.py`、`events/git_fetch.py`
- GitHub REST：`/repos/{o}/{r}/issues?state=all`（含 PR）、`/issues/comments`、`/pulls`、`/pulls/{n}/reviews`、`/pulls/comments`、`/issues/{n}/timeline`（拿 closed / reopened / merged 事件）。
- 原始响应逐页原样存到 `data/raw/<repo>/`，**抓一次后永久缓存**，后续所有步骤只读缓存。重跑时已有的页不再请求。
- 处理分页和限流（读 `X-RateLimit-Remaining`，快用完就按 `X-RateLimit-Reset` 等待）。
- commit 和 diff：`git clone` 到 `data/raw/<repo>/git/`，用 `git log --first-parent` 和 `git show` 读。
- 在 `repos.yaml` 里记录抓取时的默认分支 HEAD sha 和抓取时间，保证可复现。

**1c. 规范化** — `events/normalize.py`
- 原始数据 → 第 4.1 节的 `events` 表，应用时间戳规则和权威级别。
- diff 截断：每个文件最多 200 行、每个事件最多 800 行，超出部分标 `[truncated]`，并保留完整的文件列表。
- 输出每个仓库的统计：各类事件数、时间跨度、总 token 数。

**1d. checkpoint 设定**
- 每个仓库 4–5 个 checkpoint，按事件数均分（如第 20%、40%、60%、80%、100% 个事件处），写进 `repos.yaml`。
- pilot 用 100 个事件、2 个 checkpoint。

**1e. pilot** — 在选定的 1 个仓库、100 个事件上：
- 手写 20 个问题（10 个事实类、10 个决策类，其中至少 6 个答案在窗口内变过），**计时**，得到每题标注耗时。
- 跑一遍最简的 claim 抽取（阶段 4 步骤 1 的雏形）和一次配置 (3) RAG 回答，记录每个事件、每个问题的 token 和费用。
- 人工检查 30 个抽取出的 claim：实体键是否一致（同一个东西是否被叫成两个名字），得到实体匹配准确率。

**完成标准**：
- `data/events/<pilot>.sqlite` 存在，事件数、时间跨度、token 总量有报告
- 测试覆盖：时间戳规则（合并时间而非 author date）、`as_of` 过滤、排序稳定性
- 一份 pilot 报告（写在阶段汇报里，不另建文档）：每题标注分钟数、每事件抽取成本、每问题回答成本、实体匹配准确率，并据此推算 3 个仓库的总成本和总标注时间
- 如果推算超出预算或时间，按 proposal 的预案提出缩减方案（2 个仓库、更多自动标注）

### 阶段 2：问题集与标准答案（目标 11 月 17 日）

**问题 schema**（`data/questions/<repo>.jsonl`，每行一题）：

```json
{
  "qid": "repoA-017",
  "checkpoint": "2026-06-30T00:00:00Z",
  "category": "decision",            // workflow | decision | impl_status | attribution
  "question": "Which database does the project currently plan to use?",
  "answer": "PostgreSQL",
  "acceptable": ["Postgres"],
  "previous_answers": [{"value": "SQLite", "valid_until": "2026-05-12T..."}],
  "answer_changed": true,
  "evidence_event_ids": ["pr:412:merged"],
  "label_source": "manual",          // auto_git | manual
  "annotator": "QT", "second_annotator": "MZ"
}
```

`previous_answers` 必须填，过时答案率（stale rate）靠它计算。同一个问题可以在多个 checkpoint 各问一次，答案不同，算作不同的行。

**自动标注**（`qa/autolabel.py`，事实类，从 git 和 API 元数据确定性生成）：
- "谁最后修改了 `<path>`？" → `git log -1 --first-parent <path>`，限定在 checkpoint 之前
- "PR #N 合并了吗？" / "issue #N 目前是开还是关？" → 由 timeline 事件按时间推出
- "`<file>` 目前还存在吗？" / "谁删除了 `<file>`？"
- "谁合并了 PR #N？"
- 每个 checkpoint 每个仓库生成 30–50 题，优先选择答案在相邻 checkpoint 之间变过的对象。
- 注意 squash merge 时 author 和 committer 不同：问题要写明问的是"作者"还是"合并者"，答案从对应字段取。

**人工标注**（决策类，总共 50–80 题）：
- 先让脚本列出可能的决策反转线索（标题含 revert / switch to / replace / migrate / instead of / deprecate 的事件），供标注者阅读，不要让 LLM 直接出答案。
- 标注者读原始讨论后写问题和答案，填 `evidence_event_ids`。
- 第二标注者独立标 30% 的子集，计算一致率（报告里要写）。

**合成数据**见阶段 5。

**完成标准**：每个仓库的 jsonl 通过 schema 校验；自动标注器有单元测试（用一个手工构造的小 git 仓库做 fixture）；`answer_changed=true` 的题目占比 ≥ 30%。

### 阶段 3：统一回答接口与配置 (0)–(4)（目标 11 月 17 日）

**统一接口**——所有配置实现同一个协议，保证比较公平：

```python
class MemorySystem(Protocol):
    def ingest(self, event: Event) -> None: ...        # 按 seq 顺序喂入
    def context_for(self, question: str, as_of: str) -> ContextBundle: ...
    # ContextBundle: text（放进 prompt 的内容）、source_event_ids、tokens
```

`qa/answer.py` 用**同一个模型、同一个回答 prompt、temperature 0** 对所有配置作答，只有 `ContextBundle.text` 不同。回答 prompt 要求输出 JSON：`{"answer": ..., "evidence_event_ids": [...], "unknown": bool}`，并允许回答"不知道"。

| 配置 | 实现要点 |
|---|---|
| (0) 无记忆 | context 为空，只给仓库名。用来测预训练泄漏：如果某仓库在 (0) 下准确率明显高于瞎猜，说明模型见过它，报告里要标出或换仓库 |
| (1) 全量历史 | 把 `as_of` 之前的全部事件按时间顺序拼进 context。超出模型窗口时保留最近的部分并截断最早的，结果里标 `truncated=true`，单独报告"放得下"的 checkpoint |
| (2) 滚动摘要 | 每处理 N 个事件（N=20）调用一次 LLM，把"旧摘要 + 新事件"更新成新摘要，摘要上限 1500 token。更新成本计入 token 统计 |
| (3) RAG | 事件切块（每块 ≤ 400 token，带 event_id 和时间戳），本地 embedding 建索引，查询时取 top-k（k=8），只在 `ts ≤ as_of` 的块里检索 |
| (4) 只追加结构化记忆 | 用和 (5) **完全相同**的 claim 抽取，抽出的记录全部以 `active` 追加，不做任何冲突检测和取代。查询时按实体键和 embedding 取相关记录 |

公平性要求：(3)(4)(5) 的检索 context 预算相同（默认 2000 token）；(4) 和 (5) 共享抽取缓存，确保差别只来自 reconciliation。

**LLM judge**（`qa/judge.py`）：
- 输入：问题、标准答案、`acceptable`、`previous_answers`、模型回答。
- 输出：`correct` / `stale`（与某个 `previous_answers` 一致）/ `incorrect` / `abstain`。
- 事实类问题先做规范化后的字符串匹配，匹配不上再交给 judge。
- **校验 judge**：随机抽 100 条回答，两位成员人工评分，报告 judge 与人工的一致率和 Cohen's κ。一致率低于 90% 就改 rubric 再测。

**完成标准**：`scripts/run_eval.py --repo <pilot> --configs 0,1,2,3,4` 能跑完并在 `results/<run_id>/` 写出逐题结果和汇总表；每个配置的 token 用量有记录；时间隔离有测试（构造一个 checkpoint 之后才出现的事实，确认所有配置都答不出来）。

### 阶段 4：reconciliation 与 guardrails（目标 11 月 28 日）

每个新事件依次经过四步。四步各自是独立模块，可以单独测试和替换（消融需要）。

**步骤 1：抽取**（`memory/extract.py`）
- LLM 输入：事件的标题、正文、截断的 diff、事件类型。
- 输出经 pydantic 校验的 JSON 列表，每个 claim：`{rtype, entity, attribute, value, evidence_span}`。
- `evidence_span` 必须是事件文本或 diff 里的原文片段。
- prompt 里给出该仓库**已有的实体键列表**（来自 `entity_alias` 和现有记录），要求优先复用已有键，确实是新实体才新建。这是降低实体不一致的主要手段。
- 一个事件可以抽出 0 个 claim（大多数闲聊评论应该是 0）。
- guardrail (iii)：JSON 不合法时重试一次，仍不合法则拒绝并写入 `audit_log`。

**步骤 2：候选检索**（`memory/candidates.py`）
- 先按 `(entity, attribute)` 精确匹配现有的 `active` 和 `proposed` 记录。
- 再对 `"{entity} {attribute} {value}"` 做 embedding，取相似度 top-k（k=5）且高于下限（0.5）的记录，用来抓换了说法的引用。
- 两路结果去重合并。没有候选 → 直接走"新记录"分支。

**步骤 3：关系分类**（`memory/relate.py`）
- 对每个（claim，候选记录）对，LLM 输出 `consistent | contradicts | supersedes | unrelated`。
- 采样 3 次（temperature 0.7，不同 seed），取多数标签；**置信度 = 多数标签的占比**（1/3、2/3 或 1）。
- 三次全不同时标签记为 `unrelated`，置信度 1/3，并写入 `audit_log`。

**步骤 4：规则决策**（`memory/rules.py`，纯函数，不调 LLM，必须 100% 单元测试覆盖）

```python
def decide(claim, new_event, old_record, relation, agreement, tau) -> Decision:
    if relation == "unrelated":
        return ADD_NEW
    if relation == "consistent":
        return ADD_EVIDENCE          # 给旧记录追加一条证据，提高 authority 上限
    # relation in {"contradicts", "supersedes"}
    later       = new_event.ts > old_record.valid_from
    authority_ok = new_event.authority >= old_record.authority
    confident   = agreement >= tau
    merged      = new_event.authority >= 2        # 未合并的 PR / open issue 不能取代
    if later and authority_ok and confident and merged:
        return SUPERSEDE             # 旧记录写 valid_to、superseded_by；新记录 active
    if not merged:
        return ADD_PROPOSED          # guardrail (iv)
    return FLAG                      # 新旧都保留，新记录 flagged，reason 写明哪条规则没过
```

`reason` 字段记录具体未通过的条件（`not_later` / `lower_authority` / `low_confidence`），错误分析按它分组。

**Guardrails**
- (i) **归因**（`memory/attribution.py`）：记录的 actor 永远取自 `events.actor`，LLM 的输出 schema 里**没有 actor 字段**。"谁改了 X"这类问题由回答阶段调用确定性函数（查 `events` 表和 git）得到，再交给模型组织语言。
- (ii) **证据验证**（`memory/verify.py`）：
  - 代码类 claim：`evidence_span` 规范化空白后必须是该事件 diff 的子串；并且 claim 涉及的文件必须在事件的 `files` 里。
  - 文本类 claim：先检查 `evidence_span` 是事件正文的子串（允许空白和大小写差异）；通过后再做一次 LLM 蕴含检查（"这段原文是否支持这个 claim？是/否"）。
  - 验证失败的 claim 直接拒绝，写入 `audit_log`，不进入记忆。
- (iii) JSON 重试一次后拒绝（见步骤 1）。
- (iv) 未合并的变更保持 `proposed`；对应的 `pr_merged` 事件到来时，把该 PR 产生的 `proposed` 记录提升为 `active`，并对同实体的旧 `active` 记录重新跑规则决策。PR 未合并关闭时，其 `proposed` 记录关闭（写 `valid_to`，状态 `superseded`，`reason=pr_closed`）。

**配置 (5) 的查询**：按实体键和 embedding 取相关记录；默认返回 `active` 记录，同时附上同一实体最近一条 `superseded` 记录并明确标注"已被取代，取代于何时、证据是哪个事件"，让模型能解释变化。`flagged` 记录也返回，并标明存在未解决的冲突。

**完成标准**：
- `rules.py` 的每条分支都有测试；`verify.py` 有正反例测试
- 在 pilot 仓库上完整跑通，`audit_log` 可读
- 人工抽查 30 条 `SUPERSEDE` 决策和 30 条 `FLAG` 决策，报告正确比例
- 配置 (5) 进入 `run_eval.py`

### 阶段 5：合成数据（与阶段 4 同期，目标 11 月 28 日）

用途：给冲突检测提供精确标签（真实仓库上拿不到完整的冲突标签）。

- `synth/generate.py` 用模板加 LLM 润色生成 5–10 个虚构项目的事件流，每个 60–120 个事件，事件格式与真实事件完全相同。
- 脚本**先确定性地决定**哪些实体的值在何时改变、由哪种权威级别的事件改变，再生成文本。因此每一对事件之间的真实关系（consistent / contradicts / supersedes / unrelated）是已知的。
- 必须包含的难例：
  - 换说法的引用（"the DB" / "our datastore" / "Postgres"）
  - 低权威的反对意见（非 maintainer 评论说应该换方案，但没有被采纳）→ 不应取代
  - 未合并的 PR 提出变更后被关闭 → 不应取代
  - 合并后又 revert → 应恢复原值
  - 时间顺序与权威顺序相反的情况
  - 表面相似但无关的实体
- 指标：冲突检测的 precision / recall、incorrect-overwrite rate（不该取代却取代了的比例）、missed-supersede rate。

**完成标准**：生成器确定性可复现（固定 seed）；在合成数据上得到消融 A、B、C 的初步数字。

### 阶段 6：正式评测、消融、错误分析（目标 12 月 8 日）

**主实验**：3 个仓库 × 6 个配置 × 全部 checkpoint × 3 次运行（不同 seed）。

**指标定义**（全部实现在 `eval/metrics.py`）：

| 指标 | 定义 |
|---|---|
| 项目状态准确率（主指标） | judge 判为 `correct` 的比例；总体，并按 `category` 和 `answer_changed` 分组 |
| 过时答案率 | 判为 `stale` 的比例，只在 `answer_changed=true` 的题上算 |
| 冲突检测 P / R | 合成数据上，系统判为 contradicts/supersedes 的对 vs. 真实标签 |
| 错误覆盖率 | 所有 `SUPERSEDE` 决策里不应取代的比例（合成数据精确；真实数据人工抽查） |
| 归因准确率 | `attribution` 类题目的准确率 |
| 证据忠实度 | 回答引用的 event_id 是否真实存在、时间 ≤ checkpoint、且确实支持答案（前两项自动检查，第三项抽样人工或 judge） |
| 成本 | 每次更新和每次查询的输入/输出 token 与延迟；另报"达到每个 checkpoint 的累计 token" |

统计：3 次运行的均值和 95% 置信区间；配置之间的比较用按题配对的 bootstrap。

**消融**（都在配置 (5) 上改一处）：
- A. 规则把关 vs. 纯 LLM：把步骤 4 换成"LLM 说 supersedes 就取代"。回答 H2。
- B. 去掉证据验证（guardrail ii）。
- C. τ 扫描。3 次采样只有 1/3、2/3、1 三个档位；做这项消融时把采样数提高到 5，扫 τ ∈ {0.4, 0.6, 0.8, 1.0}，画准确率和错误覆盖率随 τ 的曲线。

**错误分析**：从配置 (5) 答错的题里抽 50–100 道，结合 `audit_log` 归因到四类之一：抽取遗漏、实体不匹配、关系标签错误、规则拒绝。给出各类占比和每类 2 个具体例子。

**产出**：`results/final/` 下的 `main_table.csv`、`by_category.csv`、`ablations.csv`、`cost.csv`、`error_analysis.md`，以及 3–4 张图（准确率 vs. token 成本散点图是 H3 的核心图）。

**完成标准**：`scripts/reproduce.sh` 在缓存齐全的情况下从事件库一路跑到所有表和图；报告里每个数字都能在 `results/final/` 找到。

### 阶段 7：MCP server 与 demo（目标 12 月 12 日）

`src/pmem/mcp_server.py`，用 MCP Python SDK，stdio 传输，只读。工具：

| 工具 | 作用 |
|---|---|
| `get_project_state(topic)` | 返回与 topic 相关的 `active` 记录，带证据 event_id |
| `get_history(entity)` | 返回某实体的全部记录（含 superseded），按时间排列，说明每次变化的证据 |
| `who_changed(path_or_entity)` | 确定性归因，直接查事件库 |
| `get_evidence(event_id)` | 返回原始事件文本或 diff 片段 |
| `list_conflicts()` | 返回 `flagged` 记录 |

**demo 脚本**（3 个场景，各 1–2 分钟）：
1. coding agent 在新会话里接手一个真实项目，问"现在的状态是什么"，答案来自当前记忆。
2. 问一个答案变过的问题：展示旧决策被标为 superseded、新决策是什么、取代的证据是哪个 PR。同一个问题让 RAG 基线回答一次作对比。
3. 追问"你为什么这么认为"，展示从答案到 event_id 到原文的出处链。

把 server 接到一个支持 MCP 的 coding agent 上实际跑通，然后**录屏**作为备份。

**完成标准**：server 能被客户端连接并列出 5 个工具；三个场景端到端跑通；有录屏文件。

### 阶段 8：报告与收尾（目标 12 月 15 日）

- 报告结构：动机、相关工作（MemGPT、LongMemEval 及 proposal 引用的另两篇）、方法、实验设置、结果（H1/H2/H3 各一小节）、消融、错误分析、局限、结论。
- 必须写明的局限：仓库数量少；人工标注题量小；评论被编辑过的只见最终版；LLM judge 的误差；可能的预训练泄漏（附配置 (0) 的结果）；diff 被截断。
- README：安装、设置环境变量、复现命令、demo 启动方式。
- 交付前检查课程 syllabus 里对最终报告格式、页数、提交方式的要求（两份 PDF 在项目根目录）。

---

## 6. 贯穿全程的工程要求

### 6.1 LLM client（`src/pmem/llm.py`）

- 唯一的 LLM 调用入口，其他模块不得直接调 SDK。
- 与厂商无关的接口：`complete(messages, *, model, temperature, max_tokens, seed, json_schema=None, tag) -> Result`。模型名来自 `configs/default.yaml`。具体 SDK 的用法以厂商当前文档为准，不要凭记忆写。
- **磁盘缓存**：SQLite，键为 `hash(model, messages, temperature, max_tokens, seed, run_id 是否参与)`。temperature 0 的调用跨运行共享缓存；需要采样多样性的调用（关系分类的 3 次采样、3 次重复运行）把 `seed` 放进键里。
- **用量记录**：每次调用记 `tag`（如 `extract` / `relate` / `answer` / `judge` / `summary`）、输入输出 token、延迟、是否命中缓存。成本指标直接从这张表汇总。
- **预算上限**：累计花费超过配置的上限时抛异常并停止，不要静默继续。
- 重试：对限流和 5xx 做指数退避，最多 5 次。

### 6.2 可复现性

- 所有随机性由配置里的 seed 控制。
- 每次运行在 `results/<run_id>/` 存：使用的完整配置、git commit sha、逐题原始输出、汇总。
- 原始 API 数据不进 git，但 `repos.yaml` 里的 HEAD sha 和时间窗口足以让别人重新抓到同样的数据。

### 6.3 测试重点

必须有测试的地方，按重要性排序：
1. 时间隔离（每个 `MemorySystem` 都不泄漏 checkpoint 之后的信息）
2. `rules.py` 的全部分支
3. `verify.py` 的子串匹配与拒绝路径
4. 事件规范化的时间戳规则和排序稳定性
5. 自动标注器（用小型 fixture git 仓库）
6. `proposed → active` 的提升和 PR 关闭时的处理

LLM 相关的测试用假 client（返回预设响应），不花钱。

### 6.4 成本控制

- 先 pilot 量单价，再定规模。
- 抽取是最大的开销（每个事件一次，外加每个候选对 3 次关系分类）。降低办法：没有候选就不调关系分类；明显无信息量的事件（纯 "+1"、"LGTM"、bot 评论）用规则预先过滤；diff 截断。
- (4) 和 (5) 共享抽取缓存。
- 3 次重复运行只对含采样的步骤重跑，temperature 0 的步骤命中缓存。

---

## 7. 时间表（从 11 月 11 日起）

| 日期 | 里程碑 | 对应阶段 |
|---|---|---|
| 11 月 12 日 | 仓库初始化；候选仓库筛选表交给成员选 | 0、1a |
| 11 月 14 日 | pilot 完成：100 个事件、20 个问题、成本和标注耗时的数字 | 1 |
| 11 月 17 日 | 3 个仓库的事件库；自动标注题目；配置 (0)–(4) 跑通 | 1、2、3 |
| 11 月 21 日 | 人工标注完成；judge 校验完成 | 2、3 |
| 11 月 28 日 | reconciliation 和 guardrails；合成数据上的结果 | 4、5 |
| 12 月 8 日 | 真实仓库评测、消融、错误分析 | 6 |
| 12 月 12 日 | MCP demo 和录屏 | 7 |
| 12 月 15 日 | 报告、仓库、demo | 8 |

原 proposal 的 11 月 6 日 pilot 已经过期；上表把它压到 11 月 14 日，并把人工标注挪到 11 月 21 日以保住 11 月 17 日的工程里程碑。**人工标注是唯一不能交给 agent 的部分**，两位成员应该在 11 月 14 日拿到 pilot 的标注耗时后立刻开始。

**进度落后时的缩减顺序**（按先砍谁排）：可选扩展 → 第 3 个仓库 → τ 扫描的档位数 → 人工题量降到 50 → 3 次运行降到在主表上做、消融只跑 1 次。不能砍的：6 个配置的主对比、消融 A（H2 靠它）、成本统计（H3 靠它）、MCP demo。

---

## 8. 已知的坑

- **实体键不一致**是这类系统最常见的失败原因：同一个东西被抽成 `database`、`db`、`storage_backend` 三个键，冲突就永远检测不到。对策：抽取时给出已有键列表；维护 `entity_alias`；步骤 2 的 embedding 检索兜底；pilot 时专门测这一项。
- **author date 不等于合并时间**。用错会造成时间泄漏，而且很难从结果里看出来。
- **squash merge 和 rebase merge** 会让 commit 作者与 PR 作者、合并者不一致。归因类问题要明确问的是哪一个。
- **revert** 不是普通的新决策：它让一个已被取代的值恢复有效。处理方式是新建一条值相同的 `active` 记录并取代中间那条，不要把旧记录"复活"（保持只追加）。
- **全量 context 可能和完整系统准确率持平**。这不算失败，proposal 已说明成本对比仍然支撑 H3；确保 token 统计从第一天就在记。
- **judge 偏向冗长的回答**。让所有配置都输出同样格式的短答案，judge 只看 `answer` 字段。
- **配置 (0) 准确率偏高**说明仓库被模型见过。要么换仓库，要么只在较新的时间窗口上评测。
- **GitHub API 的 `author_association`** 反映的是抓取时的身份，不是事件发生时的身份。已知局限，写进报告。
- **bot 噪声**（dependabot、CI 评论）会淹没事件流，规范化阶段就过滤。
