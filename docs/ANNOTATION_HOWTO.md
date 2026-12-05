# 人工标注说明（Qian / Miaomiao）

这份文件说明我们两人要亲手做的事：做什么、在哪个文件里做、怎么做、什么时候交。代码和实验不归我们管。

| 截止 | 任务 | 一节 |
|---|---|---|
| **12/6（周日）** | 手写题：两个 repo 各 10 道，每人每个 repo 写 5 道 | 1 |
| **12/6（周日）** | AI 起草的决策题：逐行核对，留下的标 `keep=Y` | 1.6 |
| 12/6（周日） | 交叉复核：每人复核对方 3 道题，每个 repo 各一次 | 2 |
| 12/7（周一） | 三张核对表 | 3 |
| 12/8（周二） | PPT、完整排练两次、录好备份视频 | 5 |
| **12/9（周三）** | **课堂演讲 + 现场演示** | 5 |
| 12/11（周五） | 100 条回答的人工评分（评分表到时生成） | 4 |
| 12/15（周二） | 报告 | 6 |

---

## 1. 手写题

### 1.1 在哪里写

每个 repo 一张表格，预填了 20 行。**现在每人每个 repo 只写 5 道**：Qian（QT）填 001–005，Miaomiao（MZ）填 011–015。其余行留空，不要删，也不要重新编号；空行会被跳过。**只改自己的行**，这样两人同时改不会在 git 里冲突。

| repo | 填这张表 | 阅读材料 |
|---|---|---|
| litestar | `data/questions/litestar_manual.csv` | `data/pilot/litestar/events.md`、`reversal_clues.md` |
| python-sdk | `data/questions/python-sdk_manual.csv` | `data/pilot/python-sdk/events.md`、`reversal_clues.md` |

表格可以用 Excel、Numbers 或 VS Code 打开。保存时一定要选 **CSV UTF-8** 格式，不要存成 .xlsx。

### 1.2 每个 repo 的 10 道题要满足

手写题现在是**对照组**：用来检查 AI 起草、人工核对的决策题（1.6 节）有没有偏向某个配置。所以手写题以事实题为主。

- **每人 3–4 道事实题**：`workflow`（流程、规范）、`impl_status`（某功能做到哪一步）、`attribution`（谁做的、谁决定的），三类都要有。
- **每人 1–2 道 `decision`**：话题必须**不在**候选表 `data/questions/<repo>_candidates.csv` 里（看 `notes` 列列出的 PR 和 issue）。
- **每人至少 2 道"答案变过"**：在时间窗口内，正确答案从 A 变成了 B。
- **少问自动题已经覆盖的东西。** 自动题全是"PR 是开着、合并了还是关了"和"谁改的"，git 查询直接就能答。手写题要问流程、实现进度和设计上的变化，比如"Y 的方案后来改成了什么"。

### 1.3 怎么写一道题（五步）

**第一步：看时间点。** `events.md` 开头列出了提问时间点（checkpoint）。litestar 有 2 个，python-sdk 有 4 个。每道题选一个时间点，**答案只能依据这个时间点之前的事件**。

**第二步：找话题。** 不要从头读 `events.md`（python-sdk 的有 9.6 万行）。先看 `reversal_clues.md`，里面列了标题带"迁移、弃用、替换、撤回"等词的 PR 和 issue。挑一个话题，在 `events.md` 里按 PR 编号搜索（比如搜 `4762`），读完相关讨论，弄清楚**改了什么、哪个事件让它生效**。

**第三步：定问题和答案。** 答案要短，能明确判断对错。一道题如果换个说法也能算对，就把那些说法写进 `acceptable`。

**第四步：填表。** 每一列的填法：

| 列 | 填什么 | 例子 |
|---|---|---|
| `qid`、`annotator` | 已预填，不用改 | `litestar-001`、`QT` |
| `checkpoint_no` | 时间点编号 | `2` |
| `category` | `decision` / `workflow` / `impl_status` / `attribution` | `decision` |
| `question` | 问题，英文 | On main, which module should users import the Jinja template engine from? |
| `answer` | 这个时间点上的正确答案，越短越好 | `litestar.plugins.jinja` |
| `acceptable` | 其他也算对的说法，多个用 `\|` 隔开；没有就留空 | `plugins.jinja` |
| `answer_changed` | 窗口内答案变过填 `Y`，否则填 `N` | `Y` |
| `previous_answer` | 变之前的旧答案（只在 `Y` 时填） | `litestar.contrib.jinja` |
| `changed_by_event` | 让答案改变的那个事件的编号（只在 `Y` 时填）。旧答案失效的时间会自动从这个事件取 | `pr:4762:merged` |
| `evidence_event_ids` | 能证明答案的事件编号，多个用 `\|` 隔开。直接复制 `events.md` 里每个事件标题后面反引号中的编号 | `pr:4762:merged \| commit:60d87d2a81d0` |
| `started_at` / `finished_at` | 开始读材料、写完这道题的时间，格式 `2026-12-05 14:00`。也可以只填 `minutes` | `2026-12-05 14:00` |
| `minutes` | 用了几分钟（填了起止时间就可以不填） | `12` |
| `notes` | 任何想说明的 | |

如果答案变过不止一次，`previous_answer` 和 `changed_by_event` 各填多个，用 `|` 隔开，并且一一对应。

**第五步：检查。** 写完几道就跑一次检查（见 1.5），有错及时改。

### 1.4 完整例子（litestar）

`reversal_clues.md` 里有一条 `pr:4762`："把 `litestar.contrib.jinja` 迁移到 `litestar.plugins.jinja`"，它在 5/13 合并（事件 `pr:4762:merged`）。

- 选 checkpoint 2（5/17）。这时已经合并，所以答案是 `litestar.plugins.jinja`。
- 合并之前的答案是 `litestar.contrib.jinja`，所以 `answer_changed` 填 `Y`，`previous_answer` 填 `litestar.contrib.jinja`，`changed_by_event` 填 `pr:4762:merged`。
- 如果同一个问题选 checkpoint 1（5/11），那时还没合并，答案就是 `litestar.contrib.jinja`。而 `pr:4762:merged` 在 checkpoint 1 之后，不能当证据，检查脚本会报错。

其他类型的例子（自己去材料里核对后再用）：

| 类型 | 例子 |
|---|---|
| `decision` | contrib 模块在 v2 分支上打算怎么处理？ |
| `workflow` | 文档预览现在是发在 PR 评论里，还是写进 PR 描述里？ |
| `impl_status` | Mako 的迁移在 main 上完成了吗？ |
| `attribution` | minijinja 迁移是谁提的？ |

### 1.5 检查和提交

在项目根目录运行：

```bash
.venv/bin/python scripts/questions_from_csv.py litestar --check
```

```bash
.venv/bin/python scripts/questions_from_csv.py python-sdk --check
```

它会列出：
- 题目数，以及各类型、答案变过、交叉复核的数量离目标还差多少；
- 每一行的错误：时间点填错、类型拼错、事件编号不存在、证据在时间点之后、答案变过却没写旧答案等。

有错误时不会写出任何东西。没有错误后，去掉 `--check` 再跑一次，它会生成 `data/questions/<repo>.jsonl` 和计时表 `data/pilot/<repo>/annotation_timing.csv`。**以后只改 CSV，不要手改这两个生成的文件**，每次运行都会重新生成。

如果你的电脑上没有配好 Python 环境，直接提交 CSV，Qian 那边会跑检查。

提交流程：

```bash
git pull
```

```bash
git add data/questions/*_manual.csv && git commit -m "Questions: <repo> <your initials>" && git push
```

### 1.6 核对 AI 起草的决策题

为了把决策题凑到 proposal 承诺的 50–80 道，另一个模型（`claude-sonnet-5-5`，不是系统用的 Haiku）只读原始事件，起草了一批候选决策题。**只有你核对过、标了 `keep=Y` 的行才进测试集。** 这些题在结果里单独统计（`label_source = ai_drafted_human_verified`），不和手写题混在一起。

| repo | 核对这张表 |
|---|---|
| litestar | `data/questions/litestar_candidates.csv` |
| python-sdk | `data/questions/python-sdk_candidates.csv` |

列和手写表一样，另外多四列：`drafted_by`（起草模型）、`keep`（你填 Y/N）、`checker`（谁核对这一行）、`fix_notes`（你改了什么、为什么）。**奇数行归 Qian（QT），偶数行归 Miaomiao（MZ）**，看 `checker` 列。脚本已经检查过格式：事件编号都存在，证据都在时间点之前，"答案变过"的题都有旧答案和改变它的事件。所以你只需要核对内容对不对。

写自己的手写题时，**避开候选表里已经出现的话题**（`notes` 列写了涉及的 PR 和 issue），不然两组题会重复。

**每行目标 4–6 分钟，最多 10 分钟。** 超过 10 分钟还判断不了，就填 `keep=N`，并在 `fix_notes` 写"证据不清"。

每一行的步骤：

1. **读问题和时间点。** 时间点是 `checkpoint_no`，对应的时间写在问题开头和 `events.md` 顶部。
2. **读 `evidence_event_ids` 里的每个事件。** 在 `events.md` 里搜事件编号，或者打开 GitHub 链接。`notes` 里写了起草模型认为要核对的地方，以及话题涉及的 PR 和 issue。
3. **判断答案在这个时间点是否正确。**
   - 只能用这个时间点**之前**的事件；之后发生的事一概不算。
   - 必要时扫一眼同一个 PR 或 issue 里的其他评论，确认在时间点之前没有再改过。
4. **"答案变过"的题（`answer_changed=Y`）另外核对两点：**
   - `previous_answer` 在改变之前确实是当时的答案或计划；
   - `changed_by_event` 确实是改变它的那个事件。
5. **决定：**
   - **全对：** 填 `keep=Y`。
   - **小问题，能改：** 例如答案多写了半句、措辞不准、漏了等价说法，就直接改 `answer`、`acceptable` 或问题，填 `keep=Y`，并在 `fix_notes` 写清改了什么。
   - **不对或问不清：** 例如答案错了、问题有两种理解、在时间点还没定下来，或者问题其实是两道题，就填 `keep=N`，并在 `fix_notes` 写一句原因。
6. **计时：** 在 `minutes` 填这一行花了几分钟，报告要用。

改完以后运行检查，只看 `keep=Y` 的行：

```bash
.venv/bin/python scripts/questions_from_csv.py python-sdk --candidates --check
```

没有错误后，去掉 `--check` 再跑一次，它会生成 `data/questions/<repo>_ai.jsonl` 和 `data/pilot/<repo>/verification_timing.csv`。提交时只提交 CSV：

```bash
git add data/questions/*_candidates.csv && git commit -m "Verify AI-drafted questions: <repo> <your initials>"
```

---

## 2. 交叉复核（报告要写一致率）

每个 repo，每人从对方写的**手写题**里挑 3 道，两个 repo 加起来共 12 道，占手写题的 60%。

1. **先不看对方的答案**，只看问题和时间点，自己去材料里找答案，写进 `second_answer`。
2. 在 `second_annotator` 填自己的缩写。
3. 对比两人的答案：意思一致填 `agree` 为 `Y`，不一致填 `N`。
4. 不一致的题两人商量后定稿：改 `answer`，但 `agree` 保持 `N`。报告要统计最初的一致率。

检查脚本会显示做了几道复核、其中几道一致。

---

## 3. 三张核对表（12/7 前）

每行填 Y/N、自己的缩写，必要时写备注。两人各填一半：Qian 填奇数行，Miaomiao 填偶数行。

| 表格 | 行数 | 怎么判断 | 填哪几列 |
|---|---|---|---|
| `data/pilot/litestar/verifier_spotcheck.csv` | 54 | 读 `claim` 和 `event_id` 对应的事件，判断这个事件是否真的支持这条 claim。`new_verdict` 是系统现在的判断，看它判得对不对 | `human_ok`（Y 表示系统判对了） |
| `data/pilot/litestar/claims_entity_check.csv` | 30 | 系统给 claim 起的实体名 `entity`，是否和已有的条目指同一个东西 | `entity_key_ok(Y/N)`，不对时填 `suggested_key`，再填 `checker` |
| `data/pilot/python-sdk/decision_check.csv` | 70 | 读新事件（`event_id`）和旧条目（`old_record`、`old_value` 及其证据事件），判断新 claim 和旧条目是什么关系。表里**故意不写**是哪个系统、做了什么决定，免得影响判断；填完之前**不要打开** `decision_check_key.csv` | `relation_human`：`replaces`（新的确实取代旧的）、`conflict`（真有矛盾，但不能直接取代）、`consistent`（说的是同一件事）、`unrelated`（不是同一件事）、`unclear`（判断不了） |

---

## 4. 人工评分（演讲之后，12/11 前）

手写题跑完后，会随机抽 100 条模型回答生成评分表。两人**各自独立**给全部 100 条打分，不要互相看：

- `correct`：和标准答案一致；
- `stale`：给的是已经过时的旧答案；
- `wrong`：其他错误；
- `abstain`：模型说不知道。

用它来算自动评分和人工评分的一致率，以及 Cohen's κ。一致率低于 90% 的话，要改评分规则再测一次。

---

## 5. 演讲 + 现场演示（占项目分 30%，12/9 课上；12/8 前准备好）

**演示已经跑通（12/5）**：三个场景用固定好的提示词，每次测试都通过。上台照着做的流程单、要粘贴的提示词、预期回答和备份方案都在 `docs/demo.md`；启动命令是 `bash demo/start.sh`。演示用的电脑要先登录 Claude Code 命令行（`claude auth login`）。下面是最初的计划，场景以 `docs/demo.md` 为准。

现场演示的分数比录屏高，所以要准备现场演示，录屏只当备份。演示用的 MCP server 由代码那边做。我们要做的是：

- **选场景。** 3 个场景各选一个 repo 和要问的问题。第 2 个场景最好从手写题里挑一道"答案变过"的题。
  1. coding agent 在新会话里接手项目，问"现在的状态是什么"。
  2. 问一个答案变过的问题：展示旧决定被标为"已取代"、新决定是什么、取代它的证据是哪个 PR，再让 RAG 答同一个问题作对比。
  3. 追问"你为什么这么认为"，从答案一路追到事件编号，再到原文。
- **完整排练至少两次**，每个场景控制在 1 到 2 分钟。
- **录一段完整的备份视频**，以防现场网络或 API 出问题。
- **定好分工**：谁讲哪一部分。

---

## 6. 报告（12/15 前）

- **先查要求：** 课程对最终报告的格式、页数、提交方式有什么要求。
- **结构：** 动机、相关工作（MemGPT、LongMemEval 和 proposal 里引用的另外两篇）、方法、实验设置、结果（H1 / H2 / H3 各一小节）、消融、错误分析、局限、结论。
- **局限部分必须写：**
  - 只有 2 个 repo（原计划 3 个）；
  - 手写题数量少；
  - 评论被编辑过的，只能看到最终版；
  - 自动评分有误差；
  - 可能的预训练泄漏（配置 0 在两个 repo 上都是 0 分，可作为证据）；
  - diff 被截断；
  - `author_association` 是抓取时的身份，不是事件发生时的身份；
  - 为控制成本加的两个上限：抽取时最多给 200 个条目名，比较时最多 5 个候选。
- **建议分工：** 一人写动机、相关工作和方法，另一人写实验设置和结果；错误分析和局限两人一起写。
