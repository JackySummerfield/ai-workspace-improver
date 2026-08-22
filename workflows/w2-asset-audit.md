# W2 — AI Asset Health Check

## Maturity

Beta. The workflow defines a complete health model, supports targeted manual
checks, and keeps accepted-check cadence independent from W1 conversation
review state. Automated cross-asset comparison, drift detection, and hygiene
classification remain roadmap work.

## Goal

Keep the AI workspace useful, consistent, synchronized, and clean as its
Skills, prompts, custom agents, guidance, knowledge, workflows, and supporting
files grow. Find decisions that require deletion, correction, merging,
splitting, synchronization, or cleanup without treating every dirty or
untracked path as garbage.

## Health dimensions

### 1. Content health

Check whether rules, knowledge, roles, and workflows are:

- duplicated across Skills, prompts, agents, guidance, or wiki pages;
- contradictory, stale, incorrectly scoped, or stored in the wrong layer;
- still useful for a repeated user need;
- complete enough to deliver their documented outcome;
- better merged, split, corrected, retired, or handled ad hoc.

Use indexes and targeted topic sampling for semantic checks. Never load a full
private knowledge corpus merely to search for possible duplication.

### 2. Synchronization and drift health

Check whether one asset changed while its dependent surfaces stayed stale:

- `SKILL.md` versus README, workflows, tests, examples, and Roadmap;
- canonical workspace files versus generated Copilot/Codex targets;
- `workspace.toml` declarations versus actual files and ownership;
- private canonical assets versus public-export selection and privacy rules;
- Chinese and English user documentation;
- documented maturity versus tested and user-accepted behavior.

### 3. Repository hygiene

Classify potential development residue such as:

- caches, build output, temporary export directories, debug logs, and test
  artifacts;
- stale review output, one-off scripts, screenshots, or generated previews;
- orphaned files not referenced by a workflow, index, manifest, or user-facing
  document;
- unexpected large or binary files;
- remnants from renamed, migrated, or retired assets;
- runtime state that is tracked when it should be ignored.

`dirty`, `untracked`, `ignored`, old, or currently unreferenced does not mean
garbage. Distinguish reproducible residue, suspected leftovers, active user
work, required local state, and uncertain ownership.

## Modes

- **Quick health check:** run structural checks and inspect obvious drift,
  broken links, manifest mismatches, and reproducible residue.
- **Deep health check:** add targeted semantic comparison across related asset
  groups and knowledge topics. Use this only when requested or when the review
  cadence requires it.

## Trigger and state contract

Run W2 only for one of these reasons:

- `explicit`: the user requests a health check;
- `asset-change`: a substantial asset addition, removal, migration, behavior
  change, or release creates concrete drift risk;
- `cadence`: a user-approved interval is configured and has elapsed.

A dirty worktree, one ordinary W1 completion, or a raw file count is not a W2
trigger. Never schedule or start W2 automatically. Check the independent local
state before recommending a cadence-based run:

```bash
python "{{SKILL_FOLDER}}/scripts/manage_asset_health.py" status
```

`health_state.json` stores only accepted-check time, mode, scope, trigger, and
an optional cadence. It contains no findings or scanned content. W1
`review_state.json` must never determine or record W2 cadence.

## Steps

### 1. Fix the scope

For a targeted request, inspect only the named asset or health dimension. For a
broad check, use `workspace.toml` as the ownership inventory and inspect:

- `guidance/global.md` and generated-target consistency;
- registered Skills, prompts, agents, and workflow boundaries;
- README, tests, examples, Roadmap, and public-export declarations;
- personal wiki indexes and Todo structure, not the entire knowledge corpus;
- repository metadata needed to identify temporary, orphaned, large, or
  unexpectedly tracked files.

Do not load PlantSim help or other large local corpora.

### 2. Run deterministic checks

```bash
bin/ai-workspace status
bin/ai-workspace doctor
bin/ai-workspace lint --json
bin/ai-workspace apply --dry-run
```

Also use read-only Git and filesystem metadata appropriate to the selected
scope. These checks locate candidates; they do not prove that a file is useless
or that two rules conflict semantically.

### 3. Reconcile candidates

For each candidate, inspect the smallest relevant content and decide whether to
keep, correct, synchronize, merge, split, retire, clean later, or monitor it.
State evidence, uncertainty, ownership, and user impact.

### 4. Report decisions, not inventory volume

Lead with three to five decisions. For each one, explain:

- what is inconsistent, redundant, stale, or likely disposable;
- why it affects actual AI behavior or workspace maintenance;
- evidence and uncertainty;
- the recommended action and smallest acceptance test;
- whether user approval or a separate cleanup task is required.

Keep file counts, complete inventories, and successful checks in an appendix.

### 5. Persist accepted work safely

Write accepted unresolved findings to Todo. Do not delete files, merge assets,
or rewrite multiple components during the health-check task. Cleanup and asset
changes belong in later focused tasks with ownership checks and proportional
validation.

After the report is accepted and Todo capture succeeds, record only minimal W2
metadata. Use the actual mode, scope, and trigger:

```bash
python "{{SKILL_FOLDER}}/scripts/manage_asset_health.py" record-accepted \
  --mode deep --scope "ai-workspace-improver" --trigger explicit
```

Configure a cadence only after the user chooses one:

```bash
python "{{SKILL_FOLDER}}/scripts/manage_asset_health.py" set-cadence --days 30
```

This records a reminder boundary; it does not schedule or run a check.
