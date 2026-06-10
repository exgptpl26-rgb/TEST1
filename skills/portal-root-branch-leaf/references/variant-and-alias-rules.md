# Variant And Alias Rules

## Variant Gate

Treat a field as a variant gate when selecting one option changes the visible children.

Record:

- parent field label
- technical field code
- selector
- selected option value
- visible child leaves
- hidden child leaves

## Duplicate Labels

If two options show the same visible text:

- do not identify them by text alone
- assign technical differentiation using:
  - `technical_node_index`
  - `portal_option_value`
  - `variant_signature`

## Alias Rule

Short aliases in parentheses are memory aids only.

Examples:

```text
VIO_CASE (Case)
VIO_TXT_02 (Ly do)
VIO_UP_01 (Toa an)
```

Rules:

- alias must not replace the canonical code
- alias must not change `ROOT -> BRANCH -> LEAF`
- queue or code should resolve aliases back to canonical codes before execution

## Current Project Example

Confirmed live example from this workspace:

```text
ROOT: ADD_VIO
BRANCH: VPTH_TA
LEAF: VIO_BASIS_090
```

Resolution path:

```text
VPTH_TA
-> VPTH_02
-> REV_REASON_TYPE_ID = 90
-> VIO_BASIS = 090
```

