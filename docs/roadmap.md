# Roadmap — AI Workspace Improver

**当前状态：** W1 stable core · W2/W3/W5 beta · W4 planned
**最后更新：** 2026-08-09

## 产品方向

`ai-workspace-improver` 由一个主 Skill 路由多个相互独立的 workflow，持续改进个人 AI Workspace 的使用效果。路线图以真实用户痛点、已验收报告和可验证收益决定优先级，不以功能数量或技术复杂度衡量进展。

它关注五类问题：

- 从 Copilot、Codex 等历史协作中发现项目和 AI 资产的不足；
- 保持 Skill、prompt、custom agent、global guidance、知识和配套文件健康；
- 优化 Token、context、model routing 和 harness 的使用效率；
- 整理值得保留的 Idea、经验、AI bad case、笔记和可公开内容；
- 根据真实反馈持续修正自身 workflow 和 Roadmap。

它不应成为后台常驻服务、原始会话仓库，或未经确认就自动重写 AI 资产的自我修改系统。

## Workflow 总览

| Workflow | 核心价值 | 当前成熟度 | 当前重点 |
|----------|----------|------------|----------|
| W1 Conversation & Collaboration Review | 从真实对话发现问题和新机会 | Stable core | 补齐 prompt、agent 和 guidance 的行为验证 |
| W2 AI Asset Health Check | 控制内容冲突、同步 drift 和仓库卫生 | Beta | 建立 inventory、drift 和 hygiene 的可靠检查能力 |
| W3 Token Efficiency Review | 跨 AI 工具找出高消耗任务类型并验证省 Token 方法 | Beta | 完成 Codex adapter，并设计可扩展的数据源边界 |
| W4 Knowledge & Content Distillation | 把选定经验转为长期笔记或内容 | Planned | 组合现有知识与文章 Skills，避免重复建设 |
| W5 Improver Evolution Review | 用证据管理自身优先级和成熟度 | Beta | 建立改进效果复查和定期 Roadmap 评审机制 |

## Workflow 关系与执行模型

下图展示各 Workflow 的主要输入与结果汇合关系。它表达信息流，不表示这些 Workflow 会在同一任务中自动串联执行：

```mermaid
flowchart LR
    H["近期历史会话"] --> W1["W1 协作复盘"]
    H --> W3["W3 Token 效率"]
    H --> W4["W4 知识与内容整理"]
    T["Token telemetry"] --> W3
    A["当前 AI 资产"] --> W2["W2 资产健康检查"]

    W1 --> R["已验收报告与 Todo"]
    W2 --> R
    W3 --> R
    W4 --> R
    R --> W5["W5 Improver 演进评审"]
```

W1、W3 和 W4 可以观察同一时期的历史会话，但解决的问题不同：W1 关注协作效果和资产缺口；W3 以可靠 Token telemetry 为主要依据，只读取有限会话解释高消耗 session；W4 只整理用户选中的 Idea、经验和 AI bad case。三者共享来源入口，不共享完成状态，也不互相推进 cursor。

W2 直接检查当前 AI 资产，与会话复盘链路独立，适合按需、重大资产变更后或约定周期执行。W5 位于治理层，读取 W1–W4 已验收的结论、重要用户纠正和里程碑证据，不重新执行前置 Workflow，也不在每次完成后自动运行。

### 执行边界

- 一个任务只执行一个 Workflow；用户一次提出多项复盘时，先说明顺序，本任务只执行第一项。
- 来源过长时，一个任务只处理一个 bounded batch；依靠该 Workflow 自己的 checkpoint 在新任务继续，而不是在同一任务不断累积上下文。
- W1、W3、W4 分别维护自己的处理状态。一个 Workflow 已检查某段会话，不代表其他 Workflow 已处理。
- Todo 保存已验收结论、后续计划和跨 Workflow handoff；运行 cursor、batch checkpoint 和原始输入位置保存在 workflow-local state。

### 关联提醒

关联 Workflow 采用 evidence-gated handoff，不采用自动串联。当前结果出现明确关联信号时，报告结尾最多建议两个后续 Workflow，并说明触发证据、建议范围和预期要解决的决策；只有用户确认后才在新任务执行。

| 当前 Workflow | 关联信号 | 可建议的后续 Workflow |
|----------------|----------|------------------------|
| W1 | 重复重试、上下文过宽或其他高消耗模式 | W3：分析指定 session 或任务类型 |
| W1 | 值得保留的 Idea、经验或 AI bad case | W4：整理用户选中的材料 |
| W1 | 资产 drift、冲突或卫生问题 | W2：单独执行有范围的 health check |
| W3 | 高消耗 session 的协作根因仍不清楚 | W1：做针对性的语义复盘 |
| W3 | 已验收的实验、经验或 bad case 值得沉淀 | W4：保存或形成内容素材 |
| W1–W4 | 重大纠正、里程碑完成或累计达到评审阈值 | W5：审查 Improver 的能力与 Roadmap |

## Workflow 路线

### W1 — Conversation & Collaboration Review — Stable core

#### 定位

复盘尚未验收的 Copilot 和 Codex 会话，发现项目痛点、用户纠正、AI 资产缺口和可复用的新机会，并将已接受的未解决事项交给 Todo。

#### 当前能力

- [x] 增量复盘、报告拒绝不消耗会话、验收后才推进 review state。
- [x] 优先分析用户纠正、明确痛点、新需求、项目中断和方向变化。
- [x] 核对当前资产与 Todo，区分 OPEN、PLANNED、RESOLVED 和不值得建项的发现。
- [x] 在当前对话中交付通俗、可直接决策的完整报告，并采用 Todo-first。

#### 下一步

- [ ] 增加 prompt 缺口、agent role 问题和 global guidance 重复纠正的行为 fixture。
- [ ] 建立“Skill vs prompt vs agent vs guidance vs knowledge vs ad hoc”的最轻资产选择规则。
- [ ] 建立可跨任务恢复的 batch checkpoint，区分“本批完成”和“整个 snapshot 完成”。
- [ ] 完成一份包含非 Skill 资产发现的真实报告并由用户验收。

#### 升级条件

1. 有证据时能稳定发现非 Skill 类型的资产问题。
2. 当前资产已覆盖需求时不会建议创建重复资产。
3. 每项建议都能解释为什么应该进入对应资产层或保持一次性处理。

### W2 — AI Asset Health Check — Beta

#### 定位

随着 AI Workspace 扩张，持续检查三类健康问题：规则、知识和流程是否冗余或冲突；Skill、文档、测试、安装目标和导出是否发生 drift；开发过程是否留下可清理的中间产物和迁移残留。详细检查方法见 [W2 workflow](../workflows/w2-asset-audit.md)。

#### 当前能力

- [x] 建立“内容健康、同步一致性、仓库卫生”三层 health model。
- [x] 使用 `workspace.toml`、`status`、`doctor`、`lint` 和 `apply --dry-run` 获取结构证据。
- [x] 区分 Quick 与 Deep health check，并限制大型私有知识语料的加载。
- [x] 明确 `dirty`、`untracked`、旧文件或未引用文件不等于垃圾，检查过程不直接删除或批量修复。
- [x] 使用独立 `health_state.json` 记录已验收检查和可选 cadence，不再由 W1 review 次数触发 W2。
- [x] 明确按需、重大资产变更后和用户约定周期三类触发条件，所有触发都只建议、不自动执行。

#### 下一步

- [ ] 增加紧凑的 asset inventory adapter，说明资产归属、用途、依赖和导出边界。
- [ ] 建立跨资产语义检查和 drift matrix，覆盖规则冲突及 Skill/README/workflow/tests/Roadmap 不一致。
- [ ] 增加只读 hygiene scanner，对缓存、生成物、孤立文件、大文件和迁移残留做保守分类。
- [ ] 增加规则冲突、文档 drift、临时产物与用户草稿并存三类 fixture。

#### 升级条件

1. 能发现真实的内容冲突或冗余，并说明正确处理位置。
2. 能发现行为、文档、测试、安装目标或公开导出之间的 drift，而不只是报告 Git 状态。
3. 能识别明确可再生成的中间产物，同时不误判用户草稿、必要状态或归属不明文件。
4. Quick 与 Deep health check 各完成一次真实用户验收，删除和批量修复始终进入独立任务。

### W3 — Token Efficiency Review — Beta

#### 定位

面向 Codex、Claude Code、Hermes 等 AI 工具，基于各工具能够可靠取得的 per-session 数据，分析哪些真实任务类型消耗最多 Token、为什么昂贵，以及哪些 model、context、Skill、agent 或 harness 调整值得做受控实验。Codex 是当前首个实现的数据源，不是 W3 的长期能力边界。

#### 当前能力

- [x] 本机已有 `ccusage` 时通过当前 Codex adapter 读取 session 数据，不自动安装工具。
- [x] 将“数据源是否覆盖”与“Token 分析方法”分开；没有可靠 telemetry 的工具明确标记为 coverage gap。
- [x] 不用消息数或字符数估算任何未覆盖工具的 Token 和成本。
- [x] 区分测量结果、原因推断和优化实验，不从价格 alone 推荐降级模型。
- [x] 定义面向用户的任务类型、原因和 harness 建议报告结构。

#### 下一步

- [ ] 定义统一的 token-source adapter contract，规范 tool、session、model、time range、Token metrics、cost 和 attribution confidence。
- [ ] 把当前固定的 Codex collector 改造成可选择数据源的 adapter；优先接入实际进入 AI Workspace 的工具，若后续引入 Hermes，应能直接增加 Hermes adapter，而不重写分析流程。
- [ ] 支持在指定工具内按 session ID 读取有限上下文，避免扫描无关会话。
- [ ] 建立独立于 W1 review state 的 W3 run checkpoint，支持跨任务分批分析。
- [ ] 增加跨工具但保留来源维度的任务类型汇总，并保留 `Unclassified`。
- [ ] 只有 input、cache、output 和 reasoning 的差异会改变建议时才展开数据。
- [ ] 对 batching、任务拆分、model routing 和 reusable harness 做 before/after 实验。

#### 升级条件

1. 至少一份真实报告能把高消耗 session 可靠归因到用户可理解的任务类型。
2. 数据采集与分析逻辑解耦；增加新的受支持工具时不需要复制或重写整套 W3 workflow。
3. 至少两个实际数据源通过同一报告 contract；未覆盖的数据源不会被猜测或伪装成精确数据。
4. 优化建议能够指向具体 workflow 或 harness 原因，而不是通用省 Token 常识。
5. Before/after 实验证明消耗下降且用户验收质量没有明显降低。

### W4 — Knowledge & Content Distillation — Planned

#### 定位

整理用户选中的 Idea、经验、教训和 AI bad case，按价值和用途保存为 Todo、长期笔记或内容草稿；不自动把原始会话批量转换成文章。

#### 当前能力

- [x] 明确采用 composition-first：复用 `personal-knowledge`、`article-writer` 和 `article-curator`。
- [x] W1 可以提出值得整理的经验，但必须由用户确认后才能长期保存或进入内容创作。
- [ ] 尚未提供可直接路由和执行的综合 W4 workflow。

#### 下一步

- [ ] 定义 Idea、Todo、wiki note、AI bad case、blog draft 和 rejected material 的路由规则。
- [ ] 定义 AI bad case 的脱敏要求、证据标准和可公开边界。
- [ ] 建立 W4 自己的候选范围和 checkpoint，不把 W1 已复盘状态当作 W4 已处理状态。
- [ ] 先实现一个最小流程：把用户选中的案例整理成长期笔记，再按需交给 `article-writer`。
- [ ] 验证 W4 组合现有 Skill，而不是创建第二套知识或写作系统。

#### 升级条件

1. 同一份输入能够根据用户目的进入正确载体，不重复存储。
2. 原始会话、敏感信息和未经确认的推断不会进入长期知识或公开内容。
3. 至少完成一次“选定案例 → 长期笔记 → 可选文章交接”的真实验收。

### W5 — Improver Evolution Review — Beta

#### 定位

根据真实反馈、已验收报告和测试结果审查 `ai-workspace-improver` 自身的价值、缺口和优先级，维护 Roadmap，但不形成失控的自动自我修改循环。

#### 当前能力

- [x] 建立显式 Roadmap 和 capability migration matrix。
- [x] 使用 NOW、NEXT、LATER、REJECTED 区分路线图提案。
- [x] 将 Roadmap 评审、Todo 建项和功能实施分开。
- [x] workflow 成熟度升级必须有行为证据和用户验收。

#### 下一步

- [ ] 当已实施改进达到约定的 review signal 时，进行轻量效果复查。
- [ ] 汇总 W1–W4 的已验收结果、重要用户反馈和 milestone signal，达到约定阈值后再建议检查 Roadmap。
- [ ] 验证 evidence-gated handoff 只在有明确证据时提示，且不会在同一任务继续执行关联 Workflow。
- [ ] 记录被拒绝的想法和原因，但不形成持续增长的 always-loaded memory。
- [ ] 检查 README、workflow、测试、Roadmap 和 maturity label 是否保持同步。

#### 升级条件

1. 至少一次后续复查能证明某项改进有效、无效或需要调整。
2. Roadmap 优先级能追溯到用户反馈、验收报告或测试证据。
3. 被拒绝或延期的功能不会被后续重构无意恢复。

## 整体优先级

| 优先级 | 重点 | 原因 |
|--------|------|------|
| NOW | 完成 W1 的跨资产发现验证 | 会话复盘是当前最重要、使用最频繁的反馈入口 |
| NOW | 固化单 Workflow、跨任务 batching 和 evidence-gated handoff | 防止相关 Workflow 重新合并成上下文失控的单体流程 |
| NEXT | 建设 W2 inventory、drift 和 hygiene 基础能力 | 资产扩张后需要可重复的 health check，而不是临时人工盘点 |
| NEXT | 建立 W3 数据源 adapter 边界并补齐 session 定位和任务类型分析 | 当前只有 Codex adapter；先解耦采集与分析，才能在引入 Hermes 等工具时平滑扩展 |
| LATER | 实现 W4 最小知识与内容交接 | 需求明确，但应先复用并验证现有 Skills 的组合方式 |
| CONTINUOUS | 用 W5 管理验收、成熟度和 Roadmap | 防止功能膨胀、迁移破坏和文档漂移 |

## 后续观察项

只有出现真实证据后，以下方向才进入正式里程碑：

- 不同 AI assistant 之间的 model routing 实验；
- 按实际使用需求接入 `ccusage` 已支持或其他能提供可靠 telemetry 的 AI 工具；
- Token 与 workflow 结果的可选可视化趋势；
- 不暴露原始会话的跨设备 review state 同步；
- 使用原生 automation 提醒定期复盘，但不建立后台自我修改服务；
- 面向公开贡献者的 reusable evaluation fixture。

## 明确不做

- 复盘后自动重写 Skill、prompt、agent 或 guidance。
- 把原始 Copilot 或 Codex transcript 保存进仓库。
- 估算任何当前无法可靠获取的 Token 或成本数据。
- 因为一个短语重复出现或一次性问题就创建新 Skill。
- 用第二套存储系统取代 Todo、个人 wiki、`article-writer` 或 `article-curator`。
- 在这个 Skill 内建设通用 multi-agent platform。
