---
name: portal-root-branch-leaf
description: Use when standardizing a portal workflow into ROOT -> BRANCH -> LEAF, naming technical fields, assigning short aliases, mapping selectors, variant-gated forms, upload rows, and live-risk buttons so the structure can be reused across projects.
---

# Portal Root Branch Leaf

Use this skill when a portal needs a reusable taxonomy for automation and human review.

## Workflow

1. Identify the session root.
   Read `references/root-branch-leaf-taxonomy.md`.
2. Classify each portal node into `ROOT`, `BRANCH`, or `LEAF`.
3. Record each technical field as:
   `portal label -> technical code -> input type -> selector`.
4. If the form changes after an option is selected, treat it as a variant gate.
   Read `references/variant-and-alias-rules.md`.
5. Add short aliases in parentheses only as user-facing memory aids.
6. Never let aliases change the tree level.
7. Treat save, submit, delete, and upload as live-risk leaves.

## Core Rules

- `ROOT` = action or session.
- `BRANCH` = case, lane, section, or option branch.
- `LEAF` = field, text region, upload row, checklist item, or action button.
- Always preserve the true portal order before adding short aliases.
- Always map duplicate visible labels with technical evidence such as:
  `technical_node_index`, `portal_option_value`, `selector`, `variant_signature`.
- If a branch changes the allowed children, record the branch-specific leaf set separately.
- Short aliases in parentheses are allowed, but they are never a replacement for the canonical code.

## Output Shape

Prefer compact outputs like:

```text
ROOT: ADD_VIO
BRANCH: VPTH_TA
LEAF: VIO_BASIS_090
```

or:

```text
VIO_UP_01 (Toa an)
VIO_UP_02 (Thi hanh an)
VIO_SAVE (Save)
```

## References

- Taxonomy and precedence: `references/root-branch-leaf-taxonomy.md`
- Variant, alias, and duplicate-label rules: `references/variant-and-alias-rules.md`

