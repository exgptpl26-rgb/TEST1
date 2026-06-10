# Root Branch Leaf Taxonomy

## Purpose

Use this reference to classify portal elements into a reusable business tree.

## Canonical Tree

```text
ROOT
-> action or session

BRANCH
-> case
-> lane
-> section
-> variant branch

LEAF
-> field
-> text region
-> upload row
-> checklist gate
-> action button
```

## Precedence

- Real portal structure comes first.
- Human-friendly aliases come second.
- Never let a short alias change a node's tree level.

## Naming Pattern

- `SEC` = section branch or section leaf label, depending on local portal design.
- `CASE` / `BASIS` = branch or leaf according to the portal behavior.
- `TXT` = textarea region leaf.
- `UP` = upload row leaf.
- `SAVE` / `SUBMIT` / `DELETE` = live-risk button leaf.

## Example

```text
ROOT: ADD_VIO
BRANCH: VPTH_TA
LEAF: VIO_BASIS_090
```

```text
ROOT: ADD_VIO
BRANCH: VIO_SEC_03 (TLDK)
LEAF: VIO_UP_01 (Toa an)
```

