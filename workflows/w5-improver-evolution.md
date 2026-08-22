# W5 — Improver Evolution Review

## Maturity

Beta. This workflow manages evidence and priorities for the Skill's own
evolution. It must not become an uncontrolled self-modification loop.

## Goal

Review whether `ai-workspace-improver` is delivering useful outcomes, identify
gaps across its workflows, and update an evidence-backed roadmap without
automatically implementing every idea.

## Trigger boundary

Run W5 after meaningful evidence has accumulated: an accepted W1–W4 report, a
significant user correction, completion of a roadmap milestone, or an agreed
review threshold. One ordinary workflow completion is evidence input, not an
automatic W5 invocation. Read accepted conclusions and change evidence rather
than rerunning the source workflow or reopening raw conversations.

## Steps

### 1. Read the smallest relevant evidence set

Inspect:

- [roadmap.md](../docs/roadmap.md);
- [migration-matrix.md](../references/migration-matrix.md);
- `reviews/index.json`, then only the redacted reports whose index status is
  explicitly `accepted`;
- `skill_change_log.md` when an existing change is due for review;
- current README, workflow files, tests, and explicit user feedback.

Reports that are pending, rejected, unindexed, or identified only as old
backups are not W5 evidence. Do not reread raw historical chats unless W1 is
explicitly requested.

### 2. Evaluate each workflow

For W1–W5, assess:

- user value delivered;
- recurring complaints or corrections;
- missing capabilities;
- overlap with another installed Skill or native tool;
- reliability and test coverage;
- documentation accuracy;
- complexity added versus real benefit.

### 3. Make roadmap decisions

Classify proposals as:

- `NOW`: validated pain blocks a core workflow;
- `NEXT`: useful and evidenced, but core behavior still works;
- `LATER`: plausible, awaiting real usage evidence;
- `REJECTED`: duplicate, overengineered, unsafe, or outside this Skill.

Every roadmap proposal must include evidence, expected user outcome, smallest
deliverable, acceptance criteria, and a reason for its priority.

### 4. Separate roadmap updates from implementation

Present proposed roadmap changes first. After user acceptance, update the
roadmap and create or link Todo items. Implement features in later focused
tasks, one milestone at a time.

### 5. Preserve migration integrity

When a roadmap item replaces an old capability, update the migration matrix and
add behavioral acceptance evidence. Do not mark a workflow stable merely
because files or tests exist; require a realistic run or user acceptance.
