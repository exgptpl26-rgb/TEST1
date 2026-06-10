-- SQLite local schema for the portal workflow.
-- Primary target now: Python sqlite3 + local .sqlite file + DB Browser.
-- Supabase/Postgres stays as a later migration or fallback target.

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA busy_timeout = 10000;

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_so_dn TEXT NOT NULL UNIQUE,
    ten_dn TEXT,
    ten_viet_tat TEXT,
    trang_thai_doanh_nghiep TEXT,
    trang_thai_hau_kiem TEXT,
    trang_thai_khoa TEXT,
    source_system TEXT NOT NULL DEFAULT 'portal',
    raw_json TEXT,
    normalized_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'root',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS company_portal_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    portal_ma_so_dn TEXT,
    portal_ma_noi_bo TEXT,
    profile_status TEXT,
    raw_profile_json TEXT,
    normalized_profile_json TEXT,
    source_snapshot_id INTEGER,
    synced_by_action_id INTEGER,
    lineage_level TEXT NOT NULL DEFAULT 'root',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    synced_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS company_portal_detail_nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    portal_action_id INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL,
    node_kind TEXT NOT NULL CHECK (node_kind IN ('root', 'branch', 'leaf')),
    node_code TEXT NOT NULL,
    node_label TEXT NOT NULL,
    node_value TEXT,
    source_area TEXT,
    selector_hint TEXT,
    display_order INTEGER NOT NULL DEFAULT 0,
    raw_json TEXT,
    collapse_state TEXT NOT NULL DEFAULT 'collapsed',
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS company_portal_detail_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    portal_action_id INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL,
    fact_source TEXT NOT NULL,
    branch_code TEXT,
    branch_label TEXT,
    table_code TEXT,
    row_code TEXT,
    field_code TEXT NOT NULL,
    field_label TEXT NOT NULL,
    field_value TEXT,
    field_value_normalized TEXT,
    value_type TEXT NOT NULL DEFAULT 'text',
    display_order INTEGER NOT NULL DEFAULT 0,
    raw_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS company_portal_table_cells (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    portal_action_id INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL,
    table_code TEXT NOT NULL,
    table_caption TEXT,
    row_index INTEGER NOT NULL DEFAULT 0,
    col_index INTEGER NOT NULL DEFAULT 0,
    column_name TEXT,
    cell_value TEXT,
    cell_value_normalized TEXT,
    is_header INTEGER NOT NULL DEFAULT 0,
    display_order INTEGER NOT NULL DEFAULT 0,
    raw_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS workflow_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    source_type TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    file_name TEXT,
    file_hash TEXT,
    metadata_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'branch',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS batch_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_document_id INTEGER REFERENCES workflow_documents(id) ON DELETE SET NULL,
    job_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    total_items INTEGER NOT NULL DEFAULT 0,
    completed_items INTEGER NOT NULL DEFAULT 0,
    failed_items INTEGER NOT NULL DEFAULT 0,
    metadata_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'branch',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    started_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS batch_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_job_id INTEGER NOT NULL REFERENCES batch_jobs(id) ON DELETE CASCADE,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    row_number INTEGER NOT NULL,
    ma_so_dn TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    raw_json TEXT,
    normalized_json TEXT,
    last_error TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'branch',
    root_ref TEXT NOT NULL,
    parent_ref TEXT NOT NULL,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (batch_job_id, row_number)
);

CREATE TABLE IF NOT EXISTS portal_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_item_id INTEGER REFERENCES batch_items(id) ON DELETE SET NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    source_lookup_action_id INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL,
    action_ref TEXT,
    action_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    governance_status TEXT NOT NULL DEFAULT 'not_reviewed',
    governance_note TEXT,
    idempotency_key TEXT,
    requires_pdf_upload INTEGER NOT NULL DEFAULT 0,
    payload_json TEXT,
    submit_result_json TEXT,
    verification_json TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    approved_by TEXT,
    approved_at TEXT,
    submitted_at TEXT,
    last_error TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'branch',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS portal_action_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_action_id INTEGER NOT NULL REFERENCES portal_actions(id) ON DELETE CASCADE,
    log_level TEXT NOT NULL DEFAULT 'info',
    step_name TEXT NOT NULL,
    message TEXT,
    context_json TEXT,
    latency_ms INTEGER,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT NOT NULL,
    parent_ref TEXT NOT NULL,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS portal_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_action_id INTEGER REFERENCES portal_actions(id) ON DELETE CASCADE,
    batch_item_id INTEGER REFERENCES batch_items(id) ON DELETE SET NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    snapshot_type TEXT NOT NULL,
    file_path TEXT,
    file_hash TEXT,
    metadata_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS enterprise_history_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    portal_action_id INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL,
    history_type TEXT NOT NULL,
    portal_event_id TEXT,
    event_hash TEXT,
    event_time TEXT,
    title TEXT,
    description TEXT,
    raw_json TEXT,
    normalized_json TEXT,
    evidence_snapshot_id INTEGER REFERENCES portal_snapshots(id) ON DELETE SET NULL,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT NOT NULL,
    parent_ref TEXT,
    lineage_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS portal_evidence_uploads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    portal_action_id INTEGER NOT NULL REFERENCES portal_actions(id) ON DELETE CASCADE,
    workflow_document_id INTEGER REFERENCES workflow_documents(id) ON DELETE SET NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    evidence_type TEXT NOT NULL,
    file_path TEXT,
    file_hash TEXT,
    portal_file_name TEXT,
    upload_status TEXT NOT NULL DEFAULT 'pending',
    portal_response_json TEXT,
    last_error TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    uploaded_at TEXT,
    verified_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS workflow_checkpoints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    checkpoint_name TEXT NOT NULL,
    phase_code TEXT NOT NULL,
    status TEXT NOT NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    portal_action_id INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL,
    state_json TEXT,
    fallback_json TEXT,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS dead_letters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_table TEXT,
    source_id INTEGER,
    reason TEXT NOT NULL,
    payload_json TEXT,
    last_error TEXT,
    retryable INTEGER NOT NULL DEFAULT 1,
    lineage_level TEXT NOT NULL DEFAULT 'leaf',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS export_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purpose TEXT NOT NULL,
    output_dir TEXT NOT NULL,
    manifest_json TEXT,
    status TEXT NOT NULL DEFAULT 'created',
    lineage_level TEXT NOT NULL DEFAULT 'branch',
    root_ref TEXT,
    parent_ref TEXT,
    lineage_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_companies_ma_so_dn ON companies(ma_so_dn);
CREATE UNIQUE INDEX IF NOT EXISTS uq_company_portal_profiles_company
ON company_portal_profiles(company_id);
CREATE INDEX IF NOT EXISTS idx_company_profiles_company ON company_portal_profiles(company_id);
CREATE INDEX IF NOT EXISTS idx_company_detail_nodes_company
ON company_portal_detail_nodes(company_id, portal_action_id, display_order);
CREATE INDEX IF NOT EXISTS idx_company_detail_nodes_lineage
ON company_portal_detail_nodes(root_ref, parent_ref, lineage_path);
CREATE INDEX IF NOT EXISTS idx_company_detail_nodes_kind
ON company_portal_detail_nodes(node_kind, source_area);
CREATE INDEX IF NOT EXISTS idx_company_detail_facts_company
ON company_portal_detail_facts(company_id, portal_action_id, display_order);
CREATE INDEX IF NOT EXISTS idx_company_detail_facts_lookup
ON company_portal_detail_facts(root_ref, branch_code, field_label, field_value_normalized);
CREATE INDEX IF NOT EXISTS idx_company_detail_facts_table
ON company_portal_detail_facts(table_code, row_code, field_code);
CREATE INDEX IF NOT EXISTS idx_company_table_cells_company
ON company_portal_table_cells(company_id, portal_action_id, display_order);
CREATE INDEX IF NOT EXISTS idx_company_table_cells_lookup
ON company_portal_table_cells(root_ref, table_code, row_index, col_index);
CREATE INDEX IF NOT EXISTS idx_company_table_cells_column
ON company_portal_table_cells(column_name, cell_value_normalized);
CREATE INDEX IF NOT EXISTS idx_batch_items_job_status ON batch_items(batch_job_id, status);
CREATE INDEX IF NOT EXISTS idx_portal_actions_company ON portal_actions(company_id);
CREATE INDEX IF NOT EXISTS idx_portal_actions_status ON portal_actions(status, governance_status);
CREATE UNIQUE INDEX IF NOT EXISTS uq_portal_actions_action_ref
ON portal_actions(action_ref)
WHERE action_ref IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_portal_actions_idempotency_key
ON portal_actions(idempotency_key)
WHERE idempotency_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_portal_logs_action ON portal_action_logs(portal_action_id, created_at);
CREATE INDEX IF NOT EXISTS idx_history_company ON enterprise_history_logs(company_id, created_at);
CREATE INDEX IF NOT EXISTS idx_evidence_action ON portal_evidence_uploads(portal_action_id);
CREATE INDEX IF NOT EXISTS idx_checkpoints_phase ON workflow_checkpoints(phase_code, checkpoint_name);

DROP VIEW IF EXISTS v_company_operating_summary;
DROP VIEW IF EXISTS v_bhs_roots;
DROP VIEW IF EXISTS v_bhs_detail_tree;
DROP VIEW IF EXISTS v_bhs_detail_fields;
DROP VIEW IF EXISTS v_bhs_detail_table_rows;
DROP VIEW IF EXISTS v_bhs_excel_sheet_catalog;
DROP VIEW IF EXISTS v_bhs_query_facts;
DROP VIEW IF EXISTS v_bhs_query_table_cells;
DROP VIEW IF EXISTS v_portal_query_catalog;
DROP VIEW IF EXISTS v_current_lookup_actions;
DROP VIEW IF EXISTS v_current_company_snapshot;
DROP VIEW IF EXISTS v_current_portal_detail_facts;
DROP VIEW IF EXISTS v_current_portal_table_cells;
DROP VIEW IF EXISTS v_current_portal_table_row_summary;
DROP VIEW IF EXISTS v_current_portal_issue_counts;
DROP VIEW IF EXISTS v_current_portal_enterprise_information;
DROP VIEW IF EXISTS v_portal_enterprise_information;
DROP VIEW IF EXISTS v_portal_warning_list;
DROP VIEW IF EXISTS v_portal_violation_notice_list;
DROP VIEW IF EXISTS v_portal_revocation_decision_list;
DROP VIEW IF EXISTS v_portal_data_standardization_list;
DROP VIEW IF EXISTS v_enterprise_history_summary;
DROP VIEW IF EXISTS v_portal_action_operating_counts;
DROP VIEW IF EXISTS v_enterprise_caseboard;
DROP VIEW IF EXISTS v_enterprise_behavior_tags;
DROP VIEW IF EXISTS v_enterprise_policy_queue;
DROP VIEW IF EXISTS v_submit_action_queue;
DROP VIEW IF EXISTS v_submit_action_user_labels;
DROP VIEW IF EXISTS v_submit_mixed_bhs_queue;
DROP VIEW IF EXISTS v_submit_add_wr_queue;
DROP VIEW IF EXISTS v_submit_add_vio_queue;
DROP VIEW IF EXISTS v_submit_add_revo_queue;
DROP VIEW IF EXISTS v_submit_add_queue;
DROP VIEW IF EXISTS v_submit_action_logs;
DROP VIEW IF EXISTS v_submit_wr_text_trace;
DROP VIEW IF EXISTS v_submit_wr_text_trace_user_readable;
DROP VIEW IF EXISTS v_submit_text_review_gate;
DROP VIEW IF EXISTS v_submit_evidence_queue;

CREATE VIEW IF NOT EXISTS v_company_operating_summary AS
SELECT
    c.id AS company_id,
    c.ma_so_dn,
    c.ten_dn,
    c.trang_thai_doanh_nghiep,
    c.trang_thai_hau_kiem,
    c.last_seen_at,
    COUNT(DISTINCT pa.id) AS portal_action_count,
    COUNT(DISTINCT ehl.id) AS history_log_count,
    COUNT(DISTINCT cpdn.id) AS detail_node_count,
    MAX(pa.updated_at) AS last_action_at
FROM companies c
LEFT JOIN portal_actions pa ON pa.company_id = c.id
LEFT JOIN enterprise_history_logs ehl ON ehl.company_id = c.id
LEFT JOIN company_portal_detail_nodes cpdn ON cpdn.company_id = c.id
GROUP BY c.id;

CREATE VIEW IF NOT EXISTS v_bhs_roots AS
SELECT
    c.id AS company_id,
    c.root_ref AS bhs_code,
    c.ma_so_dn,
    c.ten_dn,
    c.ten_viet_tat,
    cpp.portal_ma_noi_bo,
    cpp.portal_ma_so_dn,
    c.trang_thai_doanh_nghiep,
    c.trang_thai_hau_kiem,
    c.trang_thai_khoa,
    COUNT(cpdn.id) AS detail_node_count,
    SUM(CASE WHEN cpdn.node_kind = 'branch' THEN 1 ELSE 0 END) AS detail_branch_count,
    SUM(CASE WHEN cpdn.node_kind = 'leaf' THEN 1 ELSE 0 END) AS detail_leaf_count,
    c.lineage_path,
    c.last_seen_at,
    c.updated_at
FROM companies c
LEFT JOIN company_portal_profiles cpp ON cpp.company_id = c.id
LEFT JOIN company_portal_detail_nodes cpdn ON cpdn.company_id = c.id
GROUP BY c.id;

CREATE VIEW IF NOT EXISTS v_bhs_detail_tree AS
SELECT
    cpdn.id AS detail_node_id,
    cpdn.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cpdn.portal_action_id,
    cpdn.node_kind,
    cpdn.node_code,
    cpdn.node_label,
    cpdn.node_value,
    cpdn.source_area,
    cpdn.selector_hint,
    cpdn.display_order,
    cpdn.collapse_state,
    cpdn.root_ref,
    cpdn.parent_ref,
    cpdn.lineage_path,
    cpdn.created_at
FROM company_portal_detail_nodes cpdn
JOIN companies c ON c.id = cpdn.company_id
ORDER BY cpdn.root_ref, cpdn.display_order, cpdn.id;

CREATE VIEW IF NOT EXISTS v_bhs_detail_fields AS
SELECT
    cpdn.id AS detail_node_id,
    cpdn.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cpdn.portal_action_id,
    cpdn.source_area AS sheet_group,
    cpdn.node_code AS field_code,
    cpdn.node_label AS field_label,
    cpdn.node_value AS field_value,
    cpdn.display_order,
    cpdn.root_ref AS bhs_code,
    cpdn.parent_ref,
    cpdn.lineage_path,
    cpdn.created_at
FROM company_portal_detail_nodes cpdn
JOIN companies c ON c.id = cpdn.company_id
WHERE cpdn.node_kind = 'leaf'
  AND COALESCE(cpdn.node_value, '') <> ''
  AND COALESCE(cpdn.source_area, '') <> 'tables'
ORDER BY cpdn.root_ref, cpdn.source_area, cpdn.display_order, cpdn.id;

CREATE VIEW IF NOT EXISTS v_bhs_detail_table_rows AS
SELECT
    cpdn.id AS detail_node_id,
    cpdn.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cpdn.portal_action_id,
    cpdn.node_code AS row_code,
    cpdn.node_label AS row_label,
    cpdn.node_value AS row_text,
    cpdn.display_order,
    cpdn.root_ref AS bhs_code,
    cpdn.parent_ref AS table_branch_path,
    cpdn.lineage_path AS row_lineage_path,
    cpdn.created_at
FROM company_portal_detail_nodes cpdn
JOIN companies c ON c.id = cpdn.company_id
WHERE cpdn.node_kind = 'leaf'
  AND cpdn.source_area = 'tables'
ORDER BY cpdn.root_ref, cpdn.parent_ref, cpdn.display_order, cpdn.id;

CREATE VIEW IF NOT EXISTS v_bhs_query_facts AS
SELECT
    cpf.id AS fact_id,
    cpf.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cpf.portal_action_id,
    cpf.fact_source,
    cpf.branch_code,
    cpf.branch_label,
    cpf.table_code,
    cpf.row_code,
    cpf.field_code,
    cpf.field_label,
    cpf.field_value,
    cpf.field_value_normalized,
    cpf.value_type,
    cpf.display_order,
    cpf.root_ref AS bhs_code,
    cpf.parent_ref,
    cpf.lineage_path,
    cpf.created_at
FROM company_portal_detail_facts cpf
JOIN companies c ON c.id = cpf.company_id
ORDER BY cpf.root_ref, cpf.branch_code, cpf.display_order, cpf.id;

CREATE VIEW IF NOT EXISTS v_bhs_query_table_cells AS
SELECT
    cptc.id AS cell_id,
    cptc.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cptc.portal_action_id,
    cptc.table_code,
    cptc.table_caption,
    cptc.row_index,
    cptc.col_index,
    cptc.column_name,
    cptc.cell_value,
    cptc.cell_value_normalized,
    cptc.is_header,
    cptc.display_order,
    cptc.root_ref AS bhs_code,
    cptc.parent_ref,
    cptc.lineage_path,
    cptc.created_at
FROM company_portal_table_cells cptc
JOIN companies c ON c.id = cptc.company_id
ORDER BY cptc.root_ref, cptc.table_code, cptc.row_index, cptc.col_index, cptc.id;

CREATE VIEW IF NOT EXISTS v_current_lookup_actions AS
SELECT
    c.id AS company_id,
    c.ma_so_dn,
    c.ten_dn,
    MAX(pa.id) AS latest_portal_action_id
FROM companies c
LEFT JOIN portal_actions pa
    ON pa.company_id = c.id
   AND pa.action_type = 'lookup_profile'
GROUP BY c.id;

CREATE VIEW IF NOT EXISTS v_current_company_snapshot AS
SELECT
    c.id AS company_id,
    c.root_ref AS bhs_code,
    c.ma_so_dn,
    c.ten_dn,
    c.ten_viet_tat,
    cpp.portal_ma_so_dn,
    cpp.portal_ma_noi_bo,
    c.trang_thai_doanh_nghiep,
    c.trang_thai_hau_kiem,
    c.trang_thai_khoa,
    cla.latest_portal_action_id,
    c.first_seen_at,
    c.last_seen_at,
    c.updated_at
FROM companies c
LEFT JOIN company_portal_profiles cpp ON cpp.company_id = c.id
LEFT JOIN v_current_lookup_actions cla ON cla.company_id = c.id;

CREATE VIEW IF NOT EXISTS v_submit_action_queue AS
SELECT
    pa.id AS portal_action_id,
    pa.action_ref,
    c.id AS company_id,
    c.root_ref AS bhs_code,
    c.ma_so_dn,
    c.ten_dn,
    cpp.portal_ma_so_dn,
    cpp.portal_ma_noi_bo,
    pa.source_lookup_action_id,
    pa.action_type,
    CASE
        WHEN pa.action_type LIKE 'add_%' THEN 'add'
        WHEN pa.action_type LIKE 'remove_%' THEN 'remove'
        WHEN pa.action_type IN ('lock_business', 'unlock_business') THEN 'status'
        ELSE 'other'
    END AS sub_phase_code,
    json_extract(pa.payload_json, '$.queue_review_work_ref.work_ref_code')
        AS queue_review_work_ref_code,
    json_extract(pa.payload_json, '$.queue_review_work_ref.work_ref_short')
        AS queue_review_work_ref_short,
    json_extract(pa.payload_json, '$.queue_review_work_ref.work_ref_tech_short')
        AS queue_review_work_ref_tech_short,
    json_extract(pa.payload_json, '$.queue_review_work_ref.work_ref_user_code')
        AS queue_review_work_ref_user_code,
    json_extract(pa.payload_json, '$.action_entry_work_ref.lane_code')
        AS action_entry_lane_code,
    json_extract(pa.payload_json, '$.action_entry_work_ref.step_code')
        AS action_entry_step_code,
    json_extract(pa.payload_json, '$.action_draft_work_ref.lane_code')
        AS action_lane_code,
    json_extract(pa.payload_json, '$.action_draft_work_ref.step_code')
        AS action_step_code,
    json_extract(pa.payload_json, '$.action_draft_work_ref.work_ref_code')
        AS action_draft_work_ref_code,
    json_extract(pa.payload_json, '$.action_draft_work_ref.work_ref_short')
        AS action_draft_work_ref_short,
    json_extract(pa.payload_json, '$.action_draft_work_ref.work_ref_tech_short')
        AS action_draft_work_ref_tech_short,
    json_extract(pa.payload_json, '$.action_draft_work_ref.work_ref_user_code')
        AS action_draft_work_ref_user_code,
    json_extract(pa.payload_json, '$.latest_queue_review_work_ref.work_ref_code')
        AS latest_queue_review_work_ref_code,
    json_extract(pa.payload_json, '$.latest_queue_review_work_ref.work_ref_short')
        AS latest_queue_review_work_ref_short,
    json_extract(pa.payload_json, '$.latest_queue_review_work_ref.work_ref_tech_short')
        AS latest_queue_review_work_ref_tech_short,
    json_extract(pa.payload_json, '$.latest_queue_approval_work_ref.work_ref_code')
        AS latest_queue_approval_work_ref_code,
    json_extract(pa.payload_json, '$.latest_queue_approval_work_ref.work_ref_short')
        AS latest_queue_approval_work_ref_short,
    json_extract(pa.payload_json, '$.latest_queue_approval_work_ref.work_ref_tech_short')
        AS latest_queue_approval_work_ref_tech_short,
    json_extract(pa.payload_json, '$.action_ref_short')
        AS action_ref_short,
    json_extract(pa.payload_json, '$.action_ref_tech_short')
        AS action_ref_tech_short,
    json_extract(pa.payload_json, '$.action_ref_user_short')
        AS action_ref_user_short,
    pa.status,
    pa.governance_status,
    pa.governance_note,
    COALESCE(json_extract(pa.payload_json, '$.draft_status'), 'draft') AS draft_status,
    COALESCE(
        json_extract(pa.payload_json, '$.count_review_status'),
        'not_required'
    ) AS count_review_status,
    COALESCE(json_extract(pa.payload_json, '$.count_verification_required'), 0)
        AS count_verification_required,
    COALESCE(json_extract(pa.payload_json, '$.submit_ready_flag'), 0) AS submit_ready_flag,
    json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current')
        AS reviewed_warning_count_current,
    json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current')
        AS reviewed_violation_count_current,
    json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current')
        AS reviewed_revocation_count_current,
    json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
        AS expected_warning_count_after,
    json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
        AS expected_violation_count_after,
    json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
        AS expected_revocation_count_after,
    CASE
        WHEN pa.action_type = 'add_alert'
            AND json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current') + 1
            AND json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current')
            THEN 1
        WHEN pa.action_type = 'remove_alert'
            AND json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current') > 0
            AND json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current') - 1
            AND json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current')
            THEN 1
        WHEN pa.action_type = 'add_violation_notice'
            AND json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current') + 1
            AND json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current')
            THEN 1
        WHEN pa.action_type = 'remove_violation_notice'
            AND json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current') > 0
            AND json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current') - 1
            AND json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current')
            THEN 1
        WHEN pa.action_type = 'add_revocation_decision'
            AND json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current') + 1
            THEN 1
        WHEN pa.action_type = 'remove_revocation_decision'
            AND json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current') > 0
            AND json_extract(pa.payload_json, '$.payload.expected_warning_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_warning_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_violation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_violation_count_current')
            AND json_extract(pa.payload_json, '$.payload.expected_revocation_count_after')
                = json_extract(pa.payload_json, '$.payload.reviewed_revocation_count_current') - 1
            THEN 1
        WHEN pa.action_type IN ('add_alert_source', 'remove_alert_source', 'lock_business', 'unlock_business')
            THEN 1
        ELSE 0
    END AS count_rule_pass_flag,
    CASE
        WHEN pa.action_type = 'add_alert' THEN 'WR +1 | VIO = | REVO ='
        WHEN pa.action_type = 'remove_alert' THEN 'WR -1 | VIO = | REVO ='
        WHEN pa.action_type = 'add_violation_notice' THEN 'WR = | VIO +1 | REVO ='
        WHEN pa.action_type = 'remove_violation_notice' THEN 'WR = | VIO -1 | REVO ='
        WHEN pa.action_type = 'add_revocation_decision' THEN 'WR = | VIO = | REVO +1'
        WHEN pa.action_type = 'remove_revocation_decision' THEN 'WR = | VIO = | REVO -1'
        ELSE 'not_required'
    END AS count_rule_expected_change,
    json_extract(pa.payload_json, '$.payload.target_locator.target_table_code')
        AS target_table_code,
    json_extract(pa.payload_json, '$.payload.target_locator.target_row_code')
        AS target_row_code,
    json_extract(pa.payload_json, '$.payload.target_locator.target_portal_event_id')
        AS target_portal_event_id,
    json_extract(pa.payload_json, '$.payload.target_locator.target_title_match')
        AS target_title_match,
    pa.requires_pdf_upload,
    pa.idempotency_key,
    pa.retry_count,
    pa.last_error,
    pa.approved_by,
    pa.approved_at,
    pa.submitted_at,
    pa.payload_json,
    pa.submit_result_json,
    pa.verification_json,
    pa.root_ref,
    pa.parent_ref,
    pa.lineage_path,
    pa.created_at,
    pa.updated_at
FROM portal_actions pa
JOIN companies c ON c.id = pa.company_id
LEFT JOIN company_portal_profiles cpp ON cpp.company_id = c.id
WHERE pa.action_type <> 'lookup_profile'
ORDER BY pa.created_at DESC, pa.id DESC;

CREATE VIEW IF NOT EXISTS v_submit_action_user_labels AS
WITH base AS (
    SELECT
        saq.*,
        CASE
            WHEN saq.action_type IS NOT NULL THEN 'SUB'
            ELSE 'UNK'
        END AS phase_label_code,
        CASE
            WHEN saq.action_type LIKE 'add_%' THEN 'ADD'
            WHEN saq.action_type LIKE 'remove_%' THEN 'DEL'
            WHEN saq.action_type IN ('lock_business', 'unlock_business') THEN 'STAT'
            ELSE 'QUEUE'
        END AS lane_label_code
    FROM v_submit_action_queue saq
),
ranked AS (
    SELECT
        base.*,
        ROW_NUMBER() OVER (
            PARTITION BY base.bhs_code
            ORDER BY base.portal_action_id
        ) AS root_action_seq_no,
        ROW_NUMBER() OVER (
            PARTITION BY base.bhs_code, base.lane_label_code
            ORDER BY base.portal_action_id
        ) AS root_lane_seq_no
    FROM base
)
SELECT
    ranked.*,
    printf('%03d', ranked.root_action_seq_no) AS root_action_seq_text,
    printf('%03d', ranked.root_lane_seq_no) AS root_lane_seq_text,
    ranked.bhs_code
        || '__'
        || ranked.phase_label_code
        || '__'
        || ranked.lane_label_code
        || '__N'
        || printf('%03d', ranked.root_lane_seq_no)
        AS action_user_ref_code,
    ranked.bhs_code
        || ' | '
        || ranked.phase_label_code
        || ' | '
        || ranked.lane_label_code
        || ' | #'
        || printf('%03d', ranked.root_lane_seq_no)
        AS action_user_ref_short
FROM ranked
ORDER BY ranked.portal_action_id DESC;

CREATE VIEW IF NOT EXISTS v_submit_mixed_bhs_queue AS
WITH evidence_counts AS (
    SELECT
        peu.portal_action_id,
        COUNT(*) AS evidence_registered_count,
        SUM(
            CASE
                WHEN peu.upload_status IN ('registered', 'uploaded', 'verified') THEN 1
                ELSE 0
            END
        ) AS evidence_ready_count
    FROM portal_evidence_uploads peu
    GROUP BY peu.portal_action_id
),
base AS (
    SELECT
        saul.portal_action_id,
        saul.action_ref,
        saul.action_ref_short,
        saul.action_ref_tech_short,
        saul.action_ref_user_short,
        saul.bhs_code,
        saul.ma_so_dn,
        saul.ten_dn,
        saul.phase_label_code,
        saul.lane_label_code,
        saul.root_action_seq_no,
        saul.root_lane_seq_no,
        saul.root_action_seq_text,
        saul.root_lane_seq_text,
        saul.action_user_ref_code,
        saul.action_user_ref_short,
        saul.action_type,
        saul.sub_phase_code,
        saul.status,
        saul.governance_status,
        saul.governance_note,
        saul.draft_status,
        saul.count_review_status,
        saul.count_verification_required,
        saul.count_rule_pass_flag,
        saul.count_rule_expected_change,
        saul.submit_ready_flag,
        saul.requires_pdf_upload,
        saul.target_table_code,
        saul.target_row_code,
        saul.target_portal_event_id,
        saul.target_title_match,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.case_packet_ref'), '')
            AS case_packet_ref,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.queue_packet_ref'), '')
            AS queue_packet_ref,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.bhs_mixture_mode'), '')
            AS bhs_mixture_mode,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.execution_priority'), '')
            AS execution_priority,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.requires_same_session'), '')
            AS requires_same_session,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.shared_evidence_ref'), '')
            AS shared_evidence_ref,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.evidence_packet_code'), '')
            AS evidence_packet_code,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.evidence_group_role'), '')
            AS evidence_group_role,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.pdf_policy'), '')
            AS pdf_policy,
        COALESCE(json_extract(saul.payload_json, '$.payload.extra_fields.action_sort_index'), '')
            AS action_sort_index_text,
        CAST(
            COALESCE(
                NULLIF(json_extract(saul.payload_json, '$.payload.extra_fields.action_sort_index'), ''),
                '9999'
            ) AS INTEGER
        ) AS action_sort_index,
        COALESCE(ec.evidence_registered_count, 0) AS evidence_registered_count,
        COALESCE(ec.evidence_ready_count, 0) AS evidence_ready_count,
        saul.created_at,
        saul.updated_at
    FROM v_submit_action_user_labels saul
    LEFT JOIN evidence_counts ec ON ec.portal_action_id = saul.portal_action_id
)
SELECT
    base.*,
    CASE
        WHEN base.action_type LIKE 'remove_%'
         AND COALESCE(base.target_table_code, '') = ''
         AND COALESCE(base.target_row_code, '') = ''
         AND COALESCE(base.target_portal_event_id, '') = ''
         AND COALESCE(base.target_title_match, '') = ''
        THEN 0
        ELSE 1
    END AS target_locator_ready_flag,
    CASE
        WHEN base.requires_pdf_upload = 0 THEN 1
        WHEN base.evidence_registered_count > 0 THEN 1
        ELSE 0
    END AS evidence_queue_ready_flag,
    CASE
        WHEN base.status = 'rejected' THEN 'rejected'
        WHEN base.draft_status <> 'reviewed' THEN 'draft_review_pending'
        WHEN base.governance_status NOT IN ('approved', 'auto_approved') THEN 'governance_pending'
        WHEN base.count_verification_required = 1 AND base.count_review_status <> 'verified'
            THEN 'count_review_pending'
        WHEN base.count_rule_pass_flag = 0 THEN 'count_rule_failed'
        WHEN base.action_type LIKE 'remove_%'
         AND COALESCE(base.target_table_code, '') = ''
         AND COALESCE(base.target_row_code, '') = ''
         AND COALESCE(base.target_portal_event_id, '') = ''
         AND COALESCE(base.target_title_match, '') = ''
            THEN 'target_locator_pending'
        WHEN base.requires_pdf_upload = 1 AND base.evidence_registered_count = 0
            THEN 'evidence_queue_pending'
        WHEN base.submit_ready_flag = 1 AND base.status = 'queued'
            THEN 'ready_for_live_submit'
        ELSE 'needs_review'
    END AS mixed_queue_stage
FROM base
ORDER BY
    COALESCE(NULLIF(base.case_packet_ref, ''), base.bhs_code),
    base.action_sort_index,
    base.portal_action_id;

CREATE VIEW IF NOT EXISTS v_submit_add_queue AS
SELECT
    saq.*,
    CASE
        WHEN saq.action_type = 'add_alert' THEN 'warning_list'
        WHEN saq.action_type = 'add_violation_notice' THEN 'violation_notice_list'
        WHEN saq.action_type = 'add_revocation_decision' THEN 'revocation_decision_list'
        WHEN saq.action_type = 'add_alert_source' THEN 'source_data'
        ELSE 'other'
    END AS expected_target_table_code,
    CASE
        WHEN saq.status = 'rejected' THEN 'rejected'
        WHEN saq.draft_status <> 'reviewed' THEN 'draft_review_pending'
        WHEN saq.governance_status NOT IN ('approved', 'auto_approved') THEN 'governance_pending'
        WHEN saq.count_verification_required = 1 AND saq.count_review_status <> 'verified'
            THEN 'count_review_pending'
        WHEN saq.count_rule_pass_flag = 0 THEN 'count_rule_failed'
        WHEN saq.submit_ready_flag = 1 AND saq.status = 'queued' THEN 'ready_for_live_submit'
        ELSE 'needs_review'
    END AS add_queue_stage,
    CASE
        WHEN saq.action_type = 'add_alert' THEN 'New Warning row expected'
        WHEN saq.action_type = 'add_violation_notice' THEN 'New Violation row expected'
        WHEN saq.action_type = 'add_revocation_decision' THEN 'New Revocation row expected'
        WHEN saq.action_type = 'add_alert_source' THEN 'New Source Data row expected'
        ELSE 'Review add payload'
    END AS add_verify_goal,
    CASE
        WHEN saq.status = 'rejected'
            THEN 'Blocked by rejected governance status'
        WHEN saq.draft_status <> 'reviewed'
            THEN 'Review draft payload before live submit'
        WHEN saq.governance_status NOT IN ('approved', 'auto_approved')
            THEN 'Wait governance approval'
        WHEN saq.count_verification_required = 1 AND saq.count_review_status <> 'verified'
            THEN 'Verify WR/VIO/REVO current -> after counts'
        WHEN saq.count_rule_pass_flag = 0
            THEN 'Fix count formula mismatch before submit'
        WHEN saq.submit_ready_flag = 1 AND saq.status = 'queued'
            THEN 'Ready for live submit worker'
        ELSE 'Review action trace and evidence'
    END AS add_review_summary
FROM v_submit_action_queue saq
WHERE saq.sub_phase_code = 'add'
ORDER BY saq.created_at DESC, saq.portal_action_id DESC;

CREATE VIEW IF NOT EXISTS v_submit_add_wr_queue AS
SELECT
    saq.*
FROM v_submit_add_queue saq
WHERE saq.action_type = 'add_alert'
ORDER BY saq.created_at DESC, saq.portal_action_id DESC;

CREATE VIEW IF NOT EXISTS v_submit_add_vio_queue AS
SELECT
    saq.*
FROM v_submit_add_queue saq
WHERE saq.action_type = 'add_violation_notice'
ORDER BY saq.created_at DESC, saq.portal_action_id DESC;

CREATE VIEW IF NOT EXISTS v_submit_add_revo_queue AS
SELECT
    saq.*
FROM v_submit_add_queue saq
WHERE saq.action_type = 'add_revocation_decision'
ORDER BY saq.created_at DESC, saq.portal_action_id DESC;

CREATE VIEW IF NOT EXISTS v_submit_action_logs AS
SELECT
    pal.id AS log_id,
    pa.id AS portal_action_id,
    pa.action_ref,
    c.ma_so_dn,
    c.ten_dn,
    pa.action_type,
    pa.status AS action_status,
    pa.governance_status,
    pal.log_level,
    pal.step_name,
    pal.message,
    pal.latency_ms,
    pal.context_json,
    pal.root_ref,
    pal.parent_ref,
    pal.lineage_path,
    pal.created_at
FROM portal_action_logs pal
JOIN portal_actions pa ON pa.id = pal.portal_action_id
LEFT JOIN companies c ON c.id = pa.company_id
WHERE pa.action_type <> 'lookup_profile'
ORDER BY pal.created_at DESC, pal.id DESC;

CREATE VIEW IF NOT EXISTS v_submit_wr_text_trace AS
SELECT
    pal.id AS log_id,
    pa.id AS portal_action_id,
    pa.action_ref,
    c.ma_so_dn,
    c.ten_dn,
    pa.action_type,
    pa.status AS action_status,
    pa.governance_status,
    pal.step_name AS trace_step_name,
    json_extract(pal.context_json, '$.trace_scope') AS trace_scope,
    json_extract(pal.context_json, '$.trace_kind') AS trace_kind,
    json_extract(pal.context_json, '$.text_input_source_type') AS text_input_source_type,
    json_extract(pal.context_json, '$.text_input_source_ref') AS text_input_source_ref,
    json_extract(pal.context_json, '$.text_input_capture_method') AS text_input_capture_method,
    json_extract(pal.context_json, '$.text_input_capture_actor') AS text_input_capture_actor,
    json_extract(pal.context_json, '$.text_input_trace_ref') AS text_input_trace_ref,
    json_extract(pal.context_json, '$.text_input_capture_note') AS text_input_capture_note,
    json_extract(pal.context_json, '$.wr_text_field_count') AS wr_text_field_count,
    json_extract(pal.context_json, '$.wr_text_total_chars') AS wr_text_total_chars,
    json_extract(pal.context_json, '$.wr_text_fields.warning_reason_removal')
        AS wr_reason_text,
    json_extract(pal.context_json, '$.wr_text_fields.warning_source_violation')
        AS wr_basis_text,
    json_extract(pal.context_json, '$.wr_text_fields.warning_decision_violation')
        AS wr_decision_text,
    json_extract(pal.context_json, '$.wr_text_fields.warning_received_violation')
        AS wr_recipient_text,
    pal.context_json,
    pal.root_ref,
    pal.parent_ref,
    pal.lineage_path,
    pal.created_at
FROM portal_action_logs pal
JOIN portal_actions pa ON pa.id = pal.portal_action_id
LEFT JOIN companies c ON c.id = pa.company_id
WHERE pa.action_type = 'add_alert'
  AND pal.step_name IN ('wr_text_input_trace_registered', 'wr_text_input_trace_updated')
ORDER BY pal.created_at DESC, pal.id DESC;

CREATE VIEW IF NOT EXISTS v_submit_wr_text_trace_user_readable AS
WITH base AS (
    SELECT
        vwtt.*,
        json_extract(pa.payload_json, '$.payload.option_variant_payload.warning_case_option_value')
            AS warning_case_option_value
    FROM v_submit_wr_text_trace vwtt
    LEFT JOIN portal_actions pa ON pa.id = vwtt.portal_action_id
)
SELECT
    base.log_id,
    base.portal_action_id,
    base.action_ref,
    base.ma_so_dn,
    base.ten_dn,
    base.created_at AS trace_time,
    base.action_status,
    base.governance_status,
    base.trace_step_name,
    CASE base.trace_step_name
        WHEN 'wr_text_input_trace_registered' THEN 'Da dang ky trace nhap text WR'
        WHEN 'wr_text_input_trace_updated' THEN 'Da cap nhat trace nhap text WR'
        ELSE base.trace_step_name
    END AS trace_step_vi,
    CASE base.trace_step_name
        WHEN 'wr_text_input_trace_registered' THEN 'WR text trace registered'
        WHEN 'wr_text_input_trace_updated' THEN 'WR text trace updated'
        ELSE base.trace_step_name
    END AS trace_step_en,
    base.warning_case_option_value,
    CASE base.warning_case_option_value
        WHEN '13' THEN 'Yeu cau doanh nghiep bao cao (Request enterprise report)'
        WHEN '14' THEN 'Canh bao khac (Other warning)'
        WHEN '24' THEN 'Tam ngung/cham dut nganh nghe co dieu kien (Suspend/terminate conditional business line)'
        ELSE ''
    END AS warning_case_option_label_bilingual,
    base.text_input_source_type,
    base.text_input_source_ref,
    base.text_input_capture_method,
    base.text_input_capture_actor,
    base.text_input_trace_ref,
    base.text_input_capture_note,
    base.wr_text_field_count,
    base.wr_text_total_chars,
    CASE
        WHEN TRIM(COALESCE(base.wr_reason_text, '')) <> '' THEN 1
        ELSE 0
    END AS has_ly_do_canh_bao__warning_reason_removal,
    CASE
        WHEN TRIM(COALESCE(base.wr_basis_text, '')) <> '' THEN 1
        ELSE 0
    END AS has_can_cu_canh_bao__warning_source_violation,
    CASE
        WHEN TRIM(COALESCE(base.wr_decision_text, '')) <> '' THEN 1
        ELSE 0
    END AS has_noi_dung_quyet_dinh__warning_decision_violation,
    CASE
        WHEN TRIM(COALESCE(base.wr_recipient_text, '')) <> '' THEN 1
        ELSE 0
    END AS has_noi_nhan__warning_received_violation,
    base.wr_reason_text
        AS ly_do_canh_bao__warning_reason_removal,
    base.wr_basis_text
        AS can_cu_canh_bao__warning_source_violation,
    base.wr_decision_text
        AS noi_dung_quyet_dinh__warning_decision_violation,
    base.wr_recipient_text
        AS noi_nhan__warning_received_violation,
    RTRIM(
        CASE
            WHEN TRIM(COALESCE(base.wr_reason_text, '')) <> '' THEN 'LY_DO|'
            ELSE ''
        END
        || CASE
            WHEN TRIM(COALESCE(base.wr_basis_text, '')) <> '' THEN 'CAN_CU|'
            ELSE ''
        END
        || CASE
            WHEN TRIM(COALESCE(base.wr_decision_text, '')) <> '' THEN 'NOI_DUNG_QD|'
            ELSE ''
        END
        || CASE
            WHEN TRIM(COALESCE(base.wr_recipient_text, '')) <> '' THEN 'NOI_NHAN|'
            ELSE ''
        END,
        '|'
    ) AS text_fields_presence_code,
    (
        'Fields=' || COALESCE(CAST(base.wr_text_field_count AS TEXT), '0')
        || '; Chars=' || COALESCE(CAST(base.wr_text_total_chars AS TEXT), '0')
        || '; Trace=' || COALESCE(base.text_input_trace_ref, '')
    ) AS trace_summary_short,
    base.root_ref,
    base.parent_ref,
    base.lineage_path,
    base.context_json
FROM base
ORDER BY base.created_at DESC, base.log_id DESC;

CREATE VIEW IF NOT EXISTS v_submit_text_review_gate AS
SELECT
    pal.id AS log_id,
    pa.id AS portal_action_id,
    pa.action_ref,
    c.ma_so_dn,
    c.ten_dn,
    pa.action_type,
    pa.status AS action_status,
    pa.governance_status,
    pal.step_name AS gate_step_name,
    CASE pal.step_name
        WHEN 'text_input_review_gate_passed' THEN 'Da xac nhan review text, duoc phep di tiep'
        WHEN 'text_input_review_gate_skipped' THEN 'Khong co text input can review'
        WHEN 'text_input_review_gate_blocked' THEN 'Chua xac nhan review text, bi chan'
        ELSE pal.step_name
    END AS gate_step_vi,
    CASE pal.step_name
        WHEN 'text_input_review_gate_passed' THEN 'Text review confirmed, allowed to continue'
        WHEN 'text_input_review_gate_skipped' THEN 'No text input to review'
        WHEN 'text_input_review_gate_blocked' THEN 'Text review missing, blocked'
        ELSE pal.step_name
    END AS gate_step_en,
    json_extract(pal.context_json, '$.gate_name') AS gate_name,
    json_extract(pal.context_json, '$.gate_status') AS gate_status,
    json_extract(pal.context_json, '$.review_confirmed') AS review_confirmed,
    json_extract(pal.context_json, '$.review_confirm_token') AS review_confirm_token,
    json_extract(pal.context_json, '$.required_text_field_count') AS required_text_field_count,
    json_extract(pal.context_json, '$.required_text_fields') AS required_text_fields_json,
    json_extract(pal.context_json, '$.required_portal_input_field_count')
        AS required_portal_input_field_count,
    json_extract(pal.context_json, '$.required_portal_input_fields')
        AS required_portal_input_fields_json,
    json_extract(pal.context_json, '$.text_input_review_actor') AS text_input_review_actor,
    json_extract(pal.context_json, '$.text_input_review_method') AS text_input_review_method,
    json_extract(pal.context_json, '$.text_input_review_ref') AS text_input_review_ref,
    json_extract(pal.context_json, '$.text_input_review_note') AS text_input_review_note,
    pal.message,
    pal.context_json,
    pal.root_ref,
    pal.parent_ref,
    pal.lineage_path,
    pal.created_at
FROM portal_action_logs pal
JOIN portal_actions pa ON pa.id = pal.portal_action_id
LEFT JOIN companies c ON c.id = pa.company_id
WHERE pal.step_name IN (
    'text_input_review_gate_passed',
    'text_input_review_gate_skipped',
    'text_input_review_gate_blocked',
    'text_input_review_gate_checkpoint'
)
ORDER BY pal.created_at DESC, pal.id DESC;

CREATE VIEW IF NOT EXISTS v_submit_evidence_queue AS
SELECT
    peu.id AS evidence_id,
    pa.id AS portal_action_id,
    pa.action_ref,
    c.ma_so_dn,
    c.ten_dn,
    pa.action_type,
    pa.status AS action_status,
    pa.governance_status,
    peu.evidence_type,
    peu.file_path,
    peu.file_hash,
    peu.portal_file_name,
    peu.upload_status,
    peu.last_error,
    peu.uploaded_at,
    peu.verified_at,
    peu.root_ref,
    peu.parent_ref,
    peu.lineage_path,
    peu.created_at
FROM portal_evidence_uploads peu
JOIN portal_actions pa ON pa.id = peu.portal_action_id
LEFT JOIN companies c ON c.id = pa.company_id
WHERE pa.action_type <> 'lookup_profile'
ORDER BY peu.created_at DESC, peu.id DESC;

CREATE VIEW IF NOT EXISTS v_current_portal_detail_facts AS
SELECT
    cpf.id AS fact_id,
    cpf.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cpf.portal_action_id,
    cpf.fact_source,
    cpf.branch_code,
    cpf.branch_label,
    cpf.table_code,
    cpf.row_code,
    cpf.field_code,
    cpf.field_label,
    cpf.field_value,
    cpf.field_value_normalized,
    cpf.value_type,
    cpf.display_order,
    cpf.root_ref AS bhs_code,
    cpf.parent_ref,
    cpf.lineage_path,
    cpf.created_at
FROM company_portal_detail_facts cpf
JOIN v_current_lookup_actions cla
    ON cla.company_id = cpf.company_id
   AND cla.latest_portal_action_id = cpf.portal_action_id
JOIN companies c ON c.id = cpf.company_id
ORDER BY c.ma_so_dn, cpf.branch_code, cpf.display_order, cpf.id;

CREATE VIEW IF NOT EXISTS v_current_portal_table_cells AS
SELECT
    cptc.id AS cell_id,
    cptc.company_id,
    c.ma_so_dn,
    c.ten_dn,
    cptc.portal_action_id,
    cptc.table_code,
    cptc.table_caption,
    cptc.row_index,
    cptc.col_index,
    cptc.column_name,
    cptc.cell_value,
    cptc.cell_value_normalized,
    cptc.is_header,
    cptc.display_order,
    cptc.root_ref AS bhs_code,
    cptc.parent_ref,
    cptc.lineage_path,
    cptc.created_at
FROM company_portal_table_cells cptc
JOIN v_current_lookup_actions cla
    ON cla.company_id = cptc.company_id
   AND cla.latest_portal_action_id = cptc.portal_action_id
JOIN companies c ON c.id = cptc.company_id
ORDER BY c.ma_so_dn, cptc.table_code, cptc.row_index, cptc.col_index, cptc.id;

CREATE VIEW IF NOT EXISTS v_current_portal_table_row_summary AS
SELECT
    cptc.company_id,
    cptc.ma_so_dn,
    cptc.ten_dn,
    cptc.table_code,
    cptc.table_caption,
    cptc.row_index,
    COUNT(
        CASE
            WHEN cptc.is_header = 0 AND COALESCE(TRIM(cptc.cell_value), '') <> '' THEN 1
        END
    ) AS non_empty_cell_count,
    MAX(
        CASE
            WHEN COALESCE(cptc.cell_value_normalized, '') LIKE 'chua co %'
              OR COALESCE(cptc.cell_value_normalized, '') LIKE 'khong co %'
              OR COALESCE(cptc.cell_value_normalized, '') LIKE 'chua co ho so %'
            THEN 1
            ELSE 0
        END
    ) AS has_no_data_phrase,
    CASE
        WHEN cptc.row_index = 0 THEN 1
        WHEN COUNT(
            CASE
                WHEN cptc.is_header = 0 AND COALESCE(TRIM(cptc.cell_value), '') <> '' THEN 1
            END
        ) = 1
         AND MAX(
            CASE
                WHEN COALESCE(cptc.cell_value_normalized, '') LIKE 'chua co %'
                  OR COALESCE(cptc.cell_value_normalized, '') LIKE 'khong co %'
                  OR COALESCE(cptc.cell_value_normalized, '') LIKE 'chua co ho so %'
                THEN 1
                ELSE 0
            END
        ) = 1
        THEN 1
        ELSE 0
    END AS excluded_from_issue_count
FROM v_current_portal_table_cells cptc
GROUP BY
    cptc.company_id,
    cptc.ma_so_dn,
    cptc.ten_dn,
    cptc.table_code,
    cptc.table_caption,
    cptc.row_index;

CREATE VIEW IF NOT EXISTS v_current_portal_issue_counts AS
SELECT
    rs.company_id,
    rs.ma_so_dn,
    rs.ten_dn,
    SUM(
        CASE
            WHEN rs.table_code LIKE 'warning_list_%'
             AND rs.row_index > 0
             AND rs.excluded_from_issue_count = 0
            THEN 1
            ELSE 0
        END
    ) AS current_warning_count,
    SUM(
        CASE
            WHEN rs.table_code LIKE 'violation_notice_list_%'
             AND rs.row_index > 0
             AND rs.excluded_from_issue_count = 0
            THEN 1
            ELSE 0
        END
    ) AS current_violation_count,
    SUM(
        CASE
            WHEN rs.table_code LIKE 'revocation_decision_list_%'
             AND rs.row_index > 0
             AND rs.excluded_from_issue_count = 0
            THEN 1
            ELSE 0
        END
    ) AS current_revocation_count,
    SUM(
        CASE
            WHEN rs.table_code LIKE 'data_standardization_list_%'
             AND rs.row_index > 0
             AND rs.excluded_from_issue_count = 0
            THEN 1
            ELSE 0
        END
    ) AS current_standardization_count
FROM v_current_portal_table_row_summary rs
GROUP BY rs.company_id, rs.ma_so_dn, rs.ten_dn;

CREATE VIEW IF NOT EXISTS v_current_portal_enterprise_information AS
SELECT *
FROM v_current_portal_detail_facts
WHERE branch_code = 'enterprise_information'
ORDER BY ma_so_dn, display_order, fact_id;

CREATE VIEW IF NOT EXISTS v_portal_enterprise_information AS
SELECT *
FROM v_bhs_query_facts
WHERE branch_code = 'enterprise_information'
ORDER BY bhs_code, display_order, fact_id;

CREATE VIEW IF NOT EXISTS v_portal_warning_list AS
SELECT *
FROM v_bhs_query_table_cells
WHERE table_code LIKE 'warning_list_%'
ORDER BY bhs_code, table_code, row_index, col_index, cell_id;

CREATE VIEW IF NOT EXISTS v_portal_violation_notice_list AS
SELECT *
FROM v_bhs_query_table_cells
WHERE table_code LIKE 'violation_notice_list_%'
ORDER BY bhs_code, table_code, row_index, col_index, cell_id;

CREATE VIEW IF NOT EXISTS v_portal_revocation_decision_list AS
SELECT *
FROM v_bhs_query_table_cells
WHERE table_code LIKE 'revocation_decision_list_%'
ORDER BY bhs_code, table_code, row_index, col_index, cell_id;

CREATE VIEW IF NOT EXISTS v_portal_data_standardization_list AS
SELECT *
FROM v_bhs_query_table_cells
WHERE table_code LIKE 'data_standardization_list_%'
ORDER BY bhs_code, table_code, row_index, col_index, cell_id;

CREATE VIEW IF NOT EXISTS v_enterprise_history_summary AS
SELECT
    c.id AS company_id,
    c.ma_so_dn,
    c.ten_dn,
    COUNT(ehl.id) AS history_log_count,
    COUNT(DISTINCT ehl.history_type) AS history_type_diversity_count,
    SUM(CASE WHEN ehl.history_type = 'alert' THEN 1 ELSE 0 END) AS history_alert_count,
    SUM(CASE WHEN ehl.history_type = 'violation_notice' THEN 1 ELSE 0 END)
        AS history_violation_count,
    SUM(CASE WHEN ehl.history_type = 'revocation' THEN 1 ELSE 0 END)
        AS history_revocation_count,
    SUM(
        CASE
            WHEN ehl.history_type IN ('status', 'status_history') THEN 1
            ELSE 0
        END
    ) AS history_status_count,
    SUM(CASE WHEN ehl.history_type = 'source_data' THEN 1 ELSE 0 END)
        AS history_source_data_count,
    SUM(CASE WHEN ehl.history_type = 'data_standardization' THEN 1 ELSE 0 END)
        AS history_data_standardization_count,
    MAX(COALESCE(ehl.event_time, ehl.created_at)) AS latest_history_at
FROM companies c
LEFT JOIN enterprise_history_logs ehl ON ehl.company_id = c.id
GROUP BY c.id;

CREATE VIEW IF NOT EXISTS v_portal_action_operating_counts AS
SELECT
    c.id AS company_id,
    c.ma_so_dn,
    c.ten_dn,
    COUNT(pa.id) AS submit_action_count,
    SUM(CASE WHEN pa.action_type LIKE 'add_%' THEN 1 ELSE 0 END) AS add_action_count,
    SUM(CASE WHEN pa.action_type LIKE 'remove_%' THEN 1 ELSE 0 END) AS remove_action_count,
    SUM(
        CASE
            WHEN pa.action_type IN ('lock_business', 'unlock_business') THEN 1
            ELSE 0
        END
    ) AS status_action_count,
    SUM(CASE WHEN pa.status = 'draft_review_pending' THEN 1 ELSE 0 END)
        AS pending_review_action_count,
    SUM(CASE WHEN pa.status = 'queued' THEN 1 ELSE 0 END) AS queued_action_count,
    SUM(CASE WHEN pa.status = 'rejected' THEN 1 ELSE 0 END) AS rejected_action_count,
    SUM(CASE WHEN pa.requires_pdf_upload = 1 THEN 1 ELSE 0 END) AS pdf_required_action_count,
    MAX(pa.id) AS latest_submit_action_id,
    MAX(pa.updated_at) AS latest_submit_action_at
FROM companies c
LEFT JOIN portal_actions pa
    ON pa.company_id = c.id
   AND pa.action_type <> 'lookup_profile'
GROUP BY c.id;

CREATE VIEW IF NOT EXISTS v_enterprise_caseboard AS
SELECT
    c.id AS company_id,
    c.root_ref AS bhs_code,
    c.ma_so_dn,
    c.ten_dn,
    c.ten_viet_tat,
    cpp.portal_ma_noi_bo,
    cpp.portal_ma_so_dn,
    c.trang_thai_doanh_nghiep,
    c.trang_thai_hau_kiem,
    c.trang_thai_khoa,
    COALESCE(pic.current_warning_count, 0) AS current_warning_count,
    COALESCE(pic.current_violation_count, 0) AS current_violation_count,
    COALESCE(pic.current_revocation_count, 0) AS current_revocation_count,
    COALESCE(pic.current_standardization_count, 0) AS current_standardization_count,
    COALESCE(ehs.history_log_count, 0) AS history_log_count,
    COALESCE(ehs.history_type_diversity_count, 0) AS history_type_diversity_count,
    COALESCE(ehs.history_alert_count, 0) AS history_alert_count,
    COALESCE(ehs.history_violation_count, 0) AS history_violation_count,
    COALESCE(ehs.history_revocation_count, 0) AS history_revocation_count,
    COALESCE(ehs.history_status_count, 0) AS history_status_count,
    COALESCE(paoc.submit_action_count, 0) AS submit_action_count,
    COALESCE(paoc.add_action_count, 0) AS add_action_count,
    COALESCE(paoc.remove_action_count, 0) AS remove_action_count,
    COALESCE(paoc.status_action_count, 0) AS status_action_count,
    COALESCE(paoc.pending_review_action_count, 0) AS pending_review_action_count,
    COALESCE(paoc.queued_action_count, 0) AS queued_action_count,
    COALESCE(paoc.rejected_action_count, 0) AS rejected_action_count,
    COALESCE(paoc.pdf_required_action_count, 0) AS pdf_required_action_count,
    paoc.latest_submit_action_id,
    paoc.latest_submit_action_at,
    ehs.latest_history_at,
    c.last_seen_at,
    c.updated_at,
    CASE
        WHEN COALESCE(pic.current_revocation_count, 0) > 0
          OR COALESCE(c.trang_thai_khoa, '') LIKE '%Có%'
        THEN 'critical'
        WHEN COALESCE(pic.current_violation_count, 0) > 0
          OR COALESCE(paoc.queued_action_count, 0) > 0
        THEN 'high'
        WHEN COALESCE(pic.current_warning_count, 0) > 0
          OR COALESCE(paoc.pending_review_action_count, 0) > 0
          OR COALESCE(pic.current_standardization_count, 0) > 0
        THEN 'medium'
        ELSE 'low'
    END AS monitor_priority_code,
    CASE
        WHEN COALESCE(pic.current_revocation_count, 0) > 0
          OR COALESCE(c.trang_thai_khoa, '') LIKE '%Có%'
        THEN 'critical'
        WHEN COALESCE(pic.current_violation_count, 0) > 0
          OR COALESCE(ehs.history_type_diversity_count, 0) >= 5
          OR COALESCE(ehs.history_log_count, 0) >= 30
        THEN 'high'
        WHEN COALESCE(pic.current_warning_count, 0) > 0
          OR COALESCE(ehs.history_log_count, 0) >= 10
          OR COALESCE(paoc.pending_review_action_count, 0) > 0
        THEN 'medium'
        ELSE 'low'
    END AS behavior_complexity_code,
    CASE
        WHEN COALESCE(c.trang_thai_doanh_nghiep, '') LIKE '%Không còn hoạt động%'
        THEN 'inactive_or_closed'
        WHEN COALESCE(pic.current_revocation_count, 0) > 0
        THEN 'revocation_control'
        WHEN COALESCE(c.trang_thai_khoa, '') LIKE '%Có%'
        THEN 'lock_control'
        WHEN COALESCE(pic.current_violation_count, 0) > 0
        THEN 'violation_remediation'
        WHEN COALESCE(paoc.pending_review_action_count, 0) > 0
        THEN 'submit_review_backlog'
        WHEN COALESCE(paoc.queued_action_count, 0) > 0
        THEN 'submit_execution_ready'
        WHEN COALESCE(pic.current_warning_count, 0) > 0
        THEN 'warning_watch'
        WHEN COALESCE(pic.current_standardization_count, 0) > 0
        THEN 'data_standardization_watch'
        ELSE 'clean_monitor'
    END AS primary_policy_lane_code
FROM companies c
LEFT JOIN company_portal_profiles cpp ON cpp.company_id = c.id
LEFT JOIN v_current_portal_issue_counts pic ON pic.company_id = c.id
LEFT JOIN v_enterprise_history_summary ehs ON ehs.company_id = c.id
LEFT JOIN v_portal_action_operating_counts paoc ON paoc.company_id = c.id;

CREATE VIEW IF NOT EXISTS v_enterprise_behavior_tags AS
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'issue_warning_present' AS behavior_tag_code,
    'Issue group: warning rows exist' AS behavior_tag_label,
    'warning_watch' AS suggested_policy_lane_code,
    40 AS tag_priority_score
FROM v_enterprise_caseboard ecb
WHERE ecb.current_warning_count > 0
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'issue_violation_present',
    'Issue group: violation rows exist',
    'violation_remediation',
    70
FROM v_enterprise_caseboard ecb
WHERE ecb.current_violation_count > 0
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'issue_revocation_present',
    'Issue group: revocation rows exist',
    'revocation_control',
    100
FROM v_enterprise_caseboard ecb
WHERE ecb.current_revocation_count > 0
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'status_locked',
    'Status group: enterprise is locked',
    'lock_control',
    95
FROM v_enterprise_caseboard ecb
WHERE COALESCE(ecb.trang_thai_khoa, '') LIKE '%Có%'
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'workflow_pending_review',
    'Workflow group: submit review backlog exists',
    'submit_review_backlog',
    60
FROM v_enterprise_caseboard ecb
WHERE ecb.pending_review_action_count > 0
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'workflow_ready_submit',
    'Workflow group: queued actions are ready for execution',
    'submit_execution_ready',
    65
FROM v_enterprise_caseboard ecb
WHERE ecb.queued_action_count > 0
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'history_dense',
    'History group: enterprise has dense log volume',
    'surveillance_deep_dive',
    55
FROM v_enterprise_caseboard ecb
WHERE ecb.history_log_count >= 30
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'history_diverse',
    'History group: enterprise spans many behavior types',
    'surveillance_deep_dive',
    58
FROM v_enterprise_caseboard ecb
WHERE ecb.history_type_diversity_count >= 5
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'data_standardization_present',
    'Data group: standardization rows exist',
    'data_standardization_watch',
    35
FROM v_enterprise_caseboard ecb
WHERE ecb.current_standardization_count > 0
UNION ALL
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    'status_inactive_or_closed',
    'Status group: enterprise is inactive or closed',
    'inactive_or_closed',
    50
FROM v_enterprise_caseboard ecb
WHERE COALESCE(ecb.trang_thai_doanh_nghiep, '') LIKE '%Không còn hoạt động%';

CREATE VIEW IF NOT EXISTS v_enterprise_policy_queue AS
SELECT
    ecb.company_id,
    ecb.bhs_code,
    ecb.ma_so_dn,
    ecb.ten_dn,
    ecb.monitor_priority_code,
    ecb.behavior_complexity_code,
    ecb.primary_policy_lane_code,
    CASE ecb.primary_policy_lane_code
        WHEN 'revocation_control' THEN 'Immediate control and legal review'
        WHEN 'lock_control' THEN 'Lock-state review and unblock/control decision'
        WHEN 'violation_remediation' THEN 'Violation remediation and evidence follow-up'
        WHEN 'submit_review_backlog' THEN 'Review queued drafts before more intake'
        WHEN 'submit_execution_ready' THEN 'Execute approved ready-to-submit actions'
        WHEN 'warning_watch' THEN 'Monitor warnings and prevent escalation'
        WHEN 'data_standardization_watch' THEN 'Clean and standardize enterprise data'
        WHEN 'inactive_or_closed' THEN 'Archive, monitor passively, or verify closure'
        ELSE 'Routine monitoring only'
    END AS policy_action_label,
    CASE
        WHEN ecb.primary_policy_lane_code IN ('revocation_control', 'lock_control') THEN 'daily'
        WHEN ecb.primary_policy_lane_code IN (
            'violation_remediation',
            'submit_review_backlog',
            'submit_execution_ready'
        ) THEN 'daily'
        WHEN ecb.primary_policy_lane_code IN ('warning_watch', 'data_standardization_watch')
            THEN 'weekly'
        ELSE 'monthly'
    END AS suggested_review_frequency_code,
    CASE
        WHEN ecb.primary_policy_lane_code = 'revocation_control'
            THEN 'Review revocation root cause, confirm portal evidence, and define control policy'
        WHEN ecb.primary_policy_lane_code = 'lock_control'
            THEN 'Check lock reason, active actions, and whether add/remove workflow should pause'
        WHEN ecb.primary_policy_lane_code = 'violation_remediation'
            THEN 'Group violation rows by pattern, owner, and remediation deadline'
        WHEN ecb.primary_policy_lane_code = 'submit_review_backlog'
            THEN 'Clear draft/governance backlog before opening more submit work'
        WHEN ecb.primary_policy_lane_code = 'submit_execution_ready'
            THEN 'Run approved queue with controlled monitoring and write-back'
        WHEN ecb.primary_policy_lane_code = 'warning_watch'
            THEN 'Watch warning trend and decide whether preventive action is needed'
        WHEN ecb.primary_policy_lane_code = 'data_standardization_watch'
            THEN 'Normalize inconsistent data and re-check portal structure'
        WHEN ecb.primary_policy_lane_code = 'inactive_or_closed'
            THEN 'Keep clean archive and verify if any further action is still required'
        ELSE 'Keep in low-touch monitoring queue'
    END AS recommended_next_step
FROM v_enterprise_caseboard ecb;

CREATE VIEW IF NOT EXISTS v_bhs_excel_sheet_catalog AS
SELECT '01_bhs_roots' AS sheet_name,
       'v_bhs_roots' AS sqlite_object,
       'ROOT sheet: one row per BHS/company' AS purpose
UNION ALL
SELECT '02_bhs_detail_fields',
       'v_bhs_detail_fields',
       'Filterable/sortable detail fields from portal full scrape'
UNION ALL
SELECT '03_bhs_detail_table_rows',
       'v_bhs_detail_table_rows',
       'Rows scraped from portal tables'
UNION ALL
SELECT '04_bhs_detail_tree',
       'v_bhs_detail_tree',
       'Full collapsible ROOT/BRANCH/LEAF tree'
UNION ALL
SELECT '05_portal_enterprise_information',
       'v_portal_enterprise_information',
       'Thong tin doanh nghiep dang field/value'
UNION ALL
SELECT '06_portal_warning_list',
       'v_portal_warning_list',
       'Danh sach canh bao theo row/cell'
UNION ALL
SELECT '07_portal_violation_notice_list',
       'v_portal_violation_notice_list',
       'Danh sach thong bao vi pham theo row/cell'
UNION ALL
SELECT '08_portal_revocation_decision_list',
       'v_portal_revocation_decision_list',
       'Danh sach quyet dinh thu hoi theo row/cell'
UNION ALL
SELECT '09_portal_data_standardization_list',
       'v_portal_data_standardization_list',
       'Danh sach chuan hoa du lieu theo row/cell';

CREATE VIEW IF NOT EXISTS v_portal_query_catalog AS
SELECT 'company_portal_detail_facts' AS query_object,
       'table' AS object_type,
       'Bang fact query cho field portal dang label/value' AS purpose,
       'SELECT * FROM company_portal_detail_facts WHERE field_label = ?' AS sample_sql
UNION ALL
SELECT 'company_portal_table_cells',
       'table',
       'Bang o du lieu cua cac table portal' AS purpose,
       'SELECT * FROM company_portal_table_cells WHERE table_code = ? AND column_name = ?' AS sample_sql
UNION ALL
SELECT 'v_bhs_query_facts',
       'view',
       'Sheet query filter/sort cho facts da join company' AS purpose,
       'SELECT * FROM v_bhs_query_facts WHERE ma_so_dn = ? AND field_label LIKE ?' AS sample_sql
UNION ALL
SELECT 'v_bhs_query_table_cells',
       'view',
       'Sheet query filter/sort cho table cells da join company' AS purpose,
       'SELECT * FROM v_bhs_query_table_cells WHERE bhs_code = ? ORDER BY table_code, row_index, col_index' AS sample_sql
UNION ALL
SELECT 'v_portal_enterprise_information',
       'view',
       'Thong tin doanh nghiep theo field/value' AS purpose,
       'SELECT * FROM v_portal_enterprise_information WHERE ma_so_dn = ?' AS sample_sql
UNION ALL
SELECT 'v_portal_warning_list',
       'view',
       'Danh sach canh bao theo row/cell' AS purpose,
       'SELECT * FROM v_portal_warning_list WHERE ma_so_dn = ? ORDER BY row_index, col_index' AS sample_sql
UNION ALL
SELECT 'v_portal_violation_notice_list',
       'view',
       'Danh sach thong bao vi pham theo row/cell' AS purpose,
       'SELECT * FROM v_portal_violation_notice_list WHERE ma_so_dn = ? ORDER BY row_index, col_index' AS sample_sql
UNION ALL
SELECT 'v_portal_revocation_decision_list',
       'view',
       'Danh sach quyet dinh thu hoi theo row/cell' AS purpose,
       'SELECT * FROM v_portal_revocation_decision_list WHERE ma_so_dn = ? ORDER BY row_index, col_index' AS sample_sql
UNION ALL
SELECT 'v_portal_data_standardization_list',
       'view',
       'Danh sach chuan hoa du lieu theo row/cell' AS purpose,
       'SELECT * FROM v_portal_data_standardization_list WHERE ma_so_dn = ? ORDER BY row_index, col_index' AS sample_sql
UNION ALL
SELECT 'v_current_company_snapshot',
       'view',
       'Current state root: 1 dong moi doanh nghiep voi latest lookup action' AS purpose,
       'SELECT * FROM v_current_company_snapshot WHERE ma_so_dn = ?' AS sample_sql
UNION ALL
SELECT 'v_current_portal_detail_facts',
       'view',
       'Current state facts: chi du lieu moi nhat cua moi doanh nghiep' AS purpose,
       'SELECT * FROM v_current_portal_detail_facts WHERE ma_so_dn = ? ORDER BY branch_code, display_order' AS sample_sql
UNION ALL
SELECT 'v_current_portal_table_cells',
       'view',
       'Current state table cells: chi bang moi nhat cua moi doanh nghiep' AS purpose,
       'SELECT * FROM v_current_portal_table_cells WHERE ma_so_dn = ? ORDER BY table_code, row_index, col_index' AS sample_sql
UNION ALL
SELECT 'v_current_portal_enterprise_information',
       'view',
       'Current state enterprise_information: field/value moi nhat cua moi doanh nghiep' AS purpose,
       'SELECT * FROM v_current_portal_enterprise_information WHERE ma_so_dn = ? ORDER BY display_order' AS sample_sql;
