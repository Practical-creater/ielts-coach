# IELTS Coach

> 中文为主、数据驱动的雅思备考 AI 教练系统。8 个 Claude Code skill + 本地 React Dashboard，所有数据存在你自己的 `~/.ielts/`，**不上传任何东西**。

---

## 这是什么

一套装在 Claude Code 里的雅思备考工具。和"问 ChatGPT 帮我看看作文"的区别是：

1. **跨会话记忆**：每次批改、错题、同义替换都自动落到本地 `~/.ielts/`，下次打开 Claude 它能看到你的全部历史
2. **本地可视化**：自带 React Dashboard，浏览器打开就能看趋势图、雷达图、错题热力图
3. **结构化数据**：所有数据走 pydantic + zod 双层 schema 校验，坏数据写不进去，dashboard 也读不坏
4. **数据是你的**：纯本地，不联网不上传，可以 `tar` 打包带走

适合谁：
- 距离考试 1-3 个月、想用数据驱动备考的人
- Claude Pro / Max 用户（免费用户可以把 SKILL.md 当 prompt 用，但用不上自动归档）
- 偏好命令行 + 文件的人

不适合谁：
- 想要一个 web app 不写命令的人
- 想要 AI 帮你刷题练嘴的人 → Gemini Live / ChatGPT Voice 更合适

---

## 快速上手（5 分钟）

```bash
# 1. clone + 安装
git clone https://github.com/Practical-creater/ielts-coach.git ~/Desktop/ielts-coach
cd ~/Desktop/ielts-coach
./install.sh

# 2. 重启 Claude Code

# 3. 在 Claude 里输入
/ielts
# → 它会问你 3 个问题：目标分、考试日期、四科自评，然后写入 ~/.ielts/config.json

# 4. 立刻开始用
/ielts-writing   # 贴一篇作文进去
/ielts-reading   # 贴一篇阅读 + 题目
/ielts-vocab     # 加词、复习

# 5. 看可视化
/ielts-dashboard # 然后浏览器打开 http://localhost:5173
```

---

## 8 个 Skill 速查表

| 命令 | 何时用 | 一句话功能 |
|---|---|---|
| `/ielts` | 第一次 / 不知道该练什么 | 路由 + 首次设置 + `/ielts status` 一行状态 |
| `/ielts-writing` | 写完一篇作文 | 四维评分 + 句子级标注 + 改写对比 → 自动归档 |
| `/ielts-reading` | 做完一套阅读 | 同义替换提取 + T/F/NG 拆解 + 错因诊断 → 自动归档 |
| `/ielts-listening` | 做完一套听力 | 题型策略 + 5 步精听协议 + 错因拆到原子级 → 自动归档 |
| `/ielts-speaking` | 准备 Part 2 之前 | 5 个万能故事覆盖 80% 话题 + Part 3 预测 → 表达库归档 |
| `/ielts-vocab` | 每天复习时 | SM-2 间隔重复算法管理词卡 + 同义专项 |
| `/ielts-diagnostic` | 每周末 / 想调整节奏时 | 读全部数据 → 个性化日级备考计划 |
| `/ielts-dashboard` | 想直观看趋势时 | 启动本地 React 可视化 |

---

## 详细使用说明

### 1. 写作批改 `/ielts-writing`

**最常用的 skill。** 三种模式：

**审题模式** — 给题目没给作文：
```
我：审题：Some people believe that social media has improved human relationships.
   Others disagree. Discuss both views and give your opinion.

AI：[输出题型分类、关键词标注、PEEL 提纲建议、常见审题陷阱]
```

**批改模式** — 给题目 + 全文：
```
我：批改 + 题目：Some people think technology has improved education...
   作文：Many people argue that technology has changed the way we learn...
        [完整 300 词]

AI：[输出]
   - Phase 1 基本信息（字数、题型）
   - Phase 2 四维评分（TR/CC/LR/GRA）
   - Phase 3 逐句标注
   - Phase 4 改写到目标分版本（用 **加粗** 标注每处修改）
   - Phase 5 评分报告 + 提分优先级
   - Phase 6 归档：调用 save_essay.py 把这次的分数 / 错题 / 同义替换写进 ~/.ielts/

   essay_id: essay-20260528-001
   saved:    ~/.ielts/writing/2026-05-28_essay-001.md
   errors:   +3
   synonyms: +2
   snapshot: ~/.ielts/snapshots/daily/2026-05-28.json
```

**练习模式** — 让 AI 出题：
```
我：给我一道 Task 2 题
AI：[从高频话题库出题，等你写完进入批改模式]
```

### 2. 阅读分析 `/ielts-reading`

```
我：分析阅读 + [贴文章 + 题目 + 我的答案 + 正确答案]

AI：[输出]
   - Phase 1 题型分类
   - Phase 2 逐题拆解（定位 + 同义替换对 + 错因 + 推导）
   - Phase 3 T/F/NG 专项逻辑（如果有这类题）
   - Phase 4 完整同义替换词表
   - Phase 5 错因分布报告
   - Phase 6 归档
```

每道错题会被打上一个错因标签（如 `tfng:false-vs-ng`、`matching:keyword-trap`、`synonym-missed`），这些标签会出现在 dashboard 的错题热力图里。

### 3. 听力 `/ielts-listening`

这个 skill 的核心是 **5 步精听协议**：

1. **盲听**：不看原文不暂停做题
2. **跟读**：每 10-20 秒暂停复述
3. **听写**：只听标记的盲区，逐字写
4. **对照原文标错**：🔴 没听到 / 🟡 没识别 / 🔵 拼错
5. **影子跟读**：滞后 0.5 秒跟着说

错因会拆到原子级：`lst:number-misheard`、`lst:synonym-missed`、`lst:signal-word-missed`、`lst:capitalization`...

```
我：分析这套听力 + [贴音频原文片段 + 题目 + 答案 + 我的答案]
AI：[逐题分析每个错因 + 给"下次反应规则" + 归档]
```

### 4. 口语 `/ielts-speaking`

**核心理念**：准备 50 个完美答案是错的，准备 5 个万能故事是对的。

5 个万能故事覆盖 80%+ 的 Part 2 话题：
1. 旅行/地点
2. 人物
3. 物品/技能
4. 经历/事件
5. 媒体/学习

```
我：帮我准备一个 Part 2：Describe a memorable trip
AI：[输出]
   - 完整的 200-250 词 Part 2 回答（口语化，含具体细节）
   - 关键表达标注表
   - 4-6 个 Part 3 追问预测 + 回答框架
   - 提醒去 Gemini Live / ChatGPT Voice 练
   - 归档高分表达到 ~/.ielts/speaking/expressions.jsonl
```

### 5. 词汇 `/ielts-vocab`

用 **SM-2（SuperMemo-2）算法** 管理间隔重复。新卡每天复习一次，答对了间隔自动延长（1d → 6d → 16d → 40d ...），答错了 reset。

**加词**：
```
我：/ielts-vocab add
   [贴词列表，每个词带 definition / synonyms]
AI：批量建卡，初始 ef=2.5, due=今天
```

**复习**：
```
我：/ielts-vocab review
AI：调出今日到期卡（最多 30 张），随机出题：
   - 中→英（给定义说单词）
   - 英→中（给单词说意思）
   - 同义替换填空（"The patient's condition began to ___" → deteriorate）

   每张答完你说"4 分"（答对，有 1-2 秒迟疑）/ "2 分"（答错，给提示后想起）...
   AI 立即跑 update_card.py 更新 ef + interval + due_date
```

**同义专项**：
```
我：/ielts-vocab synonyms
AI：从 ~/.ielts/synonyms/library.jsonl 抽 15 对，让你做替换测试
```

### 6. 诊断 `/ielts-diagnostic`

```
我：生成备考计划
AI：[执行]
   1. 跑 analyze_progress.py 读所有 ~/.ielts/ 数据，输出 JSON：
      - 距考试天数、目标分、估算当前分
      - 写作：最近 3 篇均分、最弱维度、2 周趋势
      - 阅读/听力：最近 3 套正确率、最弱题型
      - 词汇：总卡数、今日到期、掌握率、7 天预测
      - Top 5 错因标签
   2. 基于 references/plan_templates.md（按"剩余天数 × 差距"分块的模板），
      生成 markdown 计划：
      - 总体策略（小时分配）
      - 阶段划分（每周一块）
      - 本周具体（每天上午/下午做什么）
      - Milestones
   3. 归档到 ~/.ielts/plans/current.md（旧计划进 archive/）
```

**数据不够（< 2 篇作文 / < 1 套阅读 / < 1 套听力）时**，skill 会拒绝出计划，要求你先去练几次。

### 7. Dashboard `/ielts-dashboard`

```
我：/ielts-dashboard
AI：[检查 ~/.ielts/dashboard/node_modules，没装就 npm install]
   [后台启动 npm run dev，端口 5173]
   ✅ Dashboard running at http://localhost:5173
      PID 12345

我：[浏览器打开 localhost:5173]
   看到：
   - TopBar：D-X 倒计时 / 目标分 / 今日推荐 / 待复习词数
   - TrendChart：写作总分 + TR/CC/LR/GRA 四线走势
   - RadarChart：四科当前 vs 目标（雷达图）
   - ErrorHeatmap：错题标签 × 近 8 周（红色深浅）
   - SynonymTable：累计同义替换库（搜索 + 虚拟列表）
   - ErrorNotebook：高频错误 Top 10（横向条形图）
   - VocabDueCards：今日待复习大字 + 7 天柱状图

我：/ielts-dashboard stop
AI：kill 进程
```

### 8. 状态查询 `/ielts status`

三种入口，输出完全一样的一行：

```
📚 IELTS · D-21 · 🎯7.5 · W6.5↑0.3 R6.5 L6.0↓ S6.0 · 今日: 听力精听 + 30词 · 待复习 28
```

- skill 内：`/ielts status`
- 任意 shell（PATH 配好后）：`ielts-status`
- 程序化：`python3 -m lib.status`

---

## `~/.ielts/` 目录布局

```
~/.ielts/
├── config.json                 # 目标分、考试日期、四科自评
├── writing/                    # 每篇作文一个 .md（frontmatter + 原文 + 报告）
├── reading/                    # 每次阅读一个 .json
├── speaking/                   # 每次口语一个 .json
│   └── expressions.jsonl       # 高分表达库
├── listening/                  # 每次听力一个 .json
├── synonyms/library.jsonl      # 累计同义替换库（append-only，可 compact）
├── errors/tagged.jsonl         # 错题事件流（dashboard 热力图基于此）
├── vocab/
│   ├── cards.jsonl             # SM-2 词卡
│   └── reviews.jsonl           # 复习历史
├── plans/
│   ├── current.md              # 当前备考计划
│   └── archive/                # 旧计划
├── snapshots/daily/            # dashboard 趋势图数据源（每天一份）
├── backups/                    # ielts-backup 输出
├── bin/                        # 软链到源仓库 bin/*
└── dashboard/                  # Vite + React 源 + node_modules
```

**错题标签词表**在源仓库 `references/common_errors_tags.json`，约 40 个标签，分 writing / reading / listening / speaking 四个段。新增标签要 bump `schema_version` 并迁移老数据 — 不能随意自创。

---

## 备份与恢复

```bash
ielts-backup                       # 生成 ~/.ielts/backups/ielts-backup-<ts>.tar.gz
ielts-restore <archive>            # 校验后恢复（先自动写 pre-restore-<ts>.tar.gz 安全快照）
ielts-restore <archive> --force    # 校验失败也强制恢复（仍写安全快照）
```

**恢复流程**：
1. 解压到临时目录
2. 每个 `.md` 跑 EssayMeta frontmatter 校验，每个 `.json` 跑对应 pydantic 模型，每个 `.jsonl` 逐行校验
3. **任何文件校验失败 → 整次拒绝**（除非 `--force`）
4. 在原 `~/.ielts/` 跑一份 `pre-restore-<ts>.tar.gz` 安全快照
5. 原子替换数据

排除项（regenerable，不进备份）：`bin/`、`snapshots/`、`backups/`、`dashboard/node_modules`

---

## 安装 / 升级 / 卸载

**安装**：见上面 [快速上手](#快速上手5-分钟)。`install.sh` 会：

1. 检查依赖：node ≥ 18、npm、python3 ≥ 3.10、pydantic（缺 pydantic 自动 `pip install --user`）
2. 复制 `skills/*` 到 `~/.claude/skills/`（同名 skill 会问是否覆盖）
3. 建 `~/.ielts/` 数据目录树 + 默认 `config.json`
4. 复制 `lib/` 和 `references/` 到每个 skill 的安装目录（让脚本能 import）
5. 复制 `dashboard/` 到 `~/.ielts/dashboard/` + `npm install`（约 30s，~80MB）
6. 把 `bin/*` 软链到 `~/.ielts/bin/`，问你是否把 `~/.ielts/bin` 加到 `~/.zshrc`

**升级**（从 GitHub pull 最新版本）：
```bash
cd ~/Desktop/ielts-coach
git pull
./install.sh    # 会问你每个 skill 是否覆盖
```
`~/.ielts/` 数据不会动。

**卸载**：
```bash
./uninstall.sh                     # 只删 skill，保留所有数据
./uninstall.sh --purge-dashboard   # + 删 dashboard 安装
./uninstall.sh --purge-data        # 删所有（会二次确认）
```

---

## 端到端自检清单

跑完以下 8 步能证明完整可用：

1. **首次设置**：删 `~/.ielts/config.json` → `/ielts` → 应被问 3 个问题 → 检查 `~/.ielts/config.json`
2. **写作归档**：贴一篇 Task 2 → `/ielts-writing` → 检查 `~/.ielts/writing/`、`errors/tagged.jsonl`、`synonyms/library.jsonl`、`snapshots/daily/今天.json` 都更新了
3. **数据校验**：手动改坏一个 essay frontmatter（如 `band_overall: 99`）→ dashboard 加载时角落显示「⚠️ 1 条数据格式异常」，但其它卡片正常渲染
4. **词汇 SM-2**：`/ielts-vocab add` 加 5 词 → `/ielts-vocab review` 应返回这 5 张 → 评 4 分一张、2 分一张 → 检查 `cards.jsonl` 中 ef/interval/due_date 按 SM-2 规则更新
5. **诊断**：`/ielts-diagnostic` → 输出真实分数趋势、最弱维度、个性化日级日程 → 检查 `~/.ielts/plans/current.md` 写入
6. **Dashboard**：`/ielts-dashboard` → `http://localhost:5173` → 看到 TopBar 倒计时、TrendChart 有点、RadarChart 4 个轴
7. **状态命令**：`/ielts status` 和 shell 里 `ielts-status` 输出完全一致的一行
8. **备份恢复**：`ielts-backup` → 改坏 `~/.ielts/writing/*` → `ielts-restore <最新.tar.gz>` → 数据回到改坏前

---

## 数据 schema 双层校验

每个数据类型在两边都有 schema：

| Python 端（写） | TypeScript 端（读） |
|---|---|
| `lib/schemas.py` pydantic | `dashboard/src/schemas.ts` zod |

**字段必须完全对齐**。改一边要同步另一边 — 两个文件用注释互相 cross-reference。pydantic 在 skill 写入时挡住坏数据，zod 在 dashboard 读取时挡住任何漏过去的坏数据。

---

## 项目结构

```
ielts-coach/
├── README.md
├── LICENSE                        # MIT
├── install.sh / uninstall.sh
├── skills/                        # 8 个 skill 源码（install.sh 复制到 ~/.claude/skills/）
│   ├── ielts/                     # 路由 + 首次设置 + /ielts status
│   ├── ielts-writing/
│   ├── ielts-reading/
│   ├── ielts-listening/
│   ├── ielts-speaking/
│   ├── ielts-vocab/
│   ├── ielts-diagnostic/
│   └── ielts-dashboard/
├── lib/                           # 共享 Python 模块（pydantic schemas、SM-2、备份、status 等）
│   ├── schemas.py                 # ⚠️ 改这里要同步改 dashboard/src/schemas.ts
│   ├── paths.py                   # ~/.ielts/ 路径常量
│   ├── sm2.py                     # SuperMemo-2 算法（独立可测试）
│   ├── errors.py                  # 错题标签校验 + 事件流
│   ├── synonyms.py                # 同义替换库读写、去重
│   ├── snapshots.py               # daily rollup 生成
│   ├── status.py                  # /ielts-status 文本渲染
│   └── backup.py                  # tar 打包、恢复时 pydantic 校验
├── bin/                           # 独立 CLI（install.sh 软链到 ~/.ielts/bin/）
│   ├── ielts-status               # 同 /ielts status
│   ├── ielts-backup
│   └── ielts-restore
├── dashboard/                     # Vite + React 19 + Recharts，install 时复制到 ~/.ielts/dashboard/
│   ├── src/
│   │   ├── schemas.ts             # ⚠️ 与 lib/schemas.py 同构的 zod 模型
│   │   ├── lib/dataLoader.ts      # 通过 /@fs/ 读 ~/.ielts/，zod 校验后渲染
│   │   ├── components/            # TopBar / TrendChart / RadarChart / ErrorHeatmap / ...
│   │   └── pages/                 # Dashboard / Essays / Synonyms / Errors / Vocab
│   └── vite.config.ts             # server.fs.allow 放行 ~/.ielts/
├── references/                    # 错题标签 taxonomy（受控词表，约 40 个标签）
└── data-templates/                # 给开发者看的示例数据格式
```

---

## 开发

### 加新错题标签

1. 在 `references/common_errors_tags.json` 对应 subject 段加：
   ```json
   "lr:new-thing": {
     "label": "Short description",
     "example": "Example sentence"
   }
   ```
2. bump 文件顶部 `schema_version`
3. 重跑 `install.sh` 让每个 skill 拿到新版本
4. 老数据里出现旧标签时 dashboard 会按 unknown 显示（不崩）— 必要时写一次性脚本批量替换

### 改 schema

1. 在 `lib/schemas.py` 改 pydantic 模型
2. 同步改 `dashboard/src/schemas.ts` 对应 zod 模型（**两边字段必须完全一致**）
3. bump 文件顶部 `SCHEMA_VERSION`
4. 如果是 breaking change，写迁移脚本 + `ielts-backup` 之后再迁移

### 改 dashboard

源在 `~/.ielts/dashboard/src/`（或者源仓库 `dashboard/src/`）。修改后 `npm run dev` 热重载。

---

## 限制和已知风险

- **Pro / Max only**：Claude Skills 当前只对 Pro / Max 开放。免费用户可以把 `skills/*/SKILL.md` 的内容当 prompt 直接喂给 Claude，但用不上自动归档 / dashboard。
- **Vite dev server 暴露 ~/.ielts 给浏览器**：仅 `127.0.0.1` 监听，且 dashboard 是单用户工具，风险可控。
- **生产构建无 fs 访问**：`npm run build` 出来的静态文件没法读本地文件 — 想部署成真 web 服务需要加后端，本项目不带。
- **AI 评分偏高约 0.5 分**：实际考试可能比 AI 评分低 0.5。建议同时用 2-3 个工具交叉验证（UpScore.ai / LexiBot / Engnovate）。
- **SM-2 复习需要多轮交互**：复习时 AI 在对话内存里维护"剩余卡片队列"，每张评完立即调脚本更新文件，避免对话中断丢进度。
- **错题标签 taxonomy 固定 = dashboard 热力图能成立的前提**：约 40 个标签，覆盖常见错因。要扩展需要 bump schema_version。

---

## License

MIT. 数据是你的。
