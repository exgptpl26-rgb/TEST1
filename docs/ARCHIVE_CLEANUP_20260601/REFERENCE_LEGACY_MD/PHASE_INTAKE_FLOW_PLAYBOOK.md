# Phase Intake Flow Playbook

Tai lieu nay la playbook cho flow 5 step:

```text
Step 1 input -> Step 2 auto scrape+route -> Step 3 draft prepare -> Step 4 review gate -> Step 5 trace/checkpoint/sqlite
```

## 1. Scope

Muc tieu:

- user nhap `ma_so_dn` va co the phan loai ngay tu dau
- script tu dong route vao `ADD / DEL / INFO / MIXED`
- neu `MIXED` thi co template de user ra quyet dinh bang ma action
- tao draft P2 de user review truoc queue/submit
- moi buoc deu co trace + checkpoint + fallback + backup

## 2. Root -> Branch -> Leaf

```text
ROOT: BHS_<MSDN>
|-- BRANCH: PHASE_INTAKE_FLOW (run_dir)
|   |-- LEAF: step1_intake_normalized.csv
|   |-- LEAF: step2_caseboard_enriched.csv
|   |-- LEAF: step2_mixed_decision_template.csv (neu can)
|   |-- LEAF: step3_draft_prepare_p2.csv
|   `-- LEAF: trace.log + summary.json + manifest
`-- BRANCH: workflow_checkpoints (SQLite)
    |-- LEAF: intake_step2_route_resolved
    `-- LEAF: intake_step3_draft_prepared
```

## 3. Input Contract (Step 1)

Template:

```text
data/input/phase_intake_flow_template.csv
```

Cot quan trong:

- `ma_so_dn` bat buoc
- `intake_flow_code`: `auto | add | del | info | mixed`
- `intake_business_code`: `wr | vio | revo | all | auto`
- `intake_action_code`: action cu the, vd `ADD_WR`, `DEL_VIO`
- `mixed_decision_code`: neu muon giai mixed ngay trong file input
- `source_ref`, `note`, `evidence_files`: metadata trace

Rule:

- `1 row = 1 enterprise intake leaf`
- row trung `ma_so_dn` se vao `step1_dead_letters.csv`
- input co the den tu csv/xlsx/md/jsonl/tsv

## 4. Auto Routing Contract (Step 2)

Neu user da chon action cu the:

- route theo `intake_action_code`

Neu user chon flow `add` hoac `del`:

- route theo `intake_business_code`

Neu user de `auto`:

- current `WR+VIO+REVO = 0` -> `ADD_PREP`
- current `WR+VIO+REVO > 0` -> `MIXED_REVIEW`

Neu `MIXED_REVIEW`:

- script tao `step2_mixed_decision_template.csv`
- user dien `selected_action_code`
- rerun script voi `--mixed-decision-input`

Template mixed decision:

```text
data/input/phase_intake_mixed_decision_template.csv
```

## 5. Draft Prepare Contract (Step 3)

Output draft:

```text
step3_draft_prepare_p2.csv
```

Y nghia:

- day la du thao de review
- chua live submit
- user se bo sung field bat buoc theo lane `ADD_*`/`DEL_*`

Dispatch-ready output:

```text
step3_dispatcher_input.csv
```

## 6. Review Gate (Step 4)

Sau khi co draft:

- user review noi dung + field bat buoc
- neu `ADD_WR` can review option field gate + text review gate
- neu `DEL_*` can review target locator
- sau review moi dua vao queue worker phase 2

## 7. Trace / Checkpoint / Backup (Step 5)

Moi run tao:

- `trace.log`
- `summary.json`
- `run_manifest.json`
- `RUN_INDEX.md`

SQLite checkpoint:

- `intake_step2_route_resolved`
- `intake_step3_draft_prepared`

Backup:

- mac dinh script goi `backup_sqlite.py` truoc scrape/classify
- co the skip bang `--skip-backup` (chi dung khi test nhanh)

## 8. Run

Batch runner:

```text
run_phase_intake_flow.bat
```

Python direct:

```cmd
venv\Scripts\python.exe phase_intake_flow.py --input data/input/phase_intake_flow_template.csv
```

Run khong scrape (test routing nhanh):

```cmd
venv\Scripts\python.exe phase_intake_flow.py --input data/input/phase_intake_flow_template.csv --skip-scrape
```

Run voi mixed decision file:

```cmd
venv\Scripts\python.exe phase_intake_flow.py --input data/input/phase_intake_flow_template.csv --mixed-decision-input data/input/phase_intake_mixed_decision_template.csv
```
