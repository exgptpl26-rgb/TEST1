-- ============================================================
-- Unified Supabase Schema - Business Violation Portal System
-- Generated from:
--   1) supabase_migration.sql
--   2) supabase_workflow_schema.sql
--   3) supabase_workflow_schema_v2.sql
--
-- Usage:
--   Run this single file in Supabase SQL Editor for a clean setup.
-- ============================================================

-- ============================================================
-- Supabase Migration - Business Violation Management
-- ============================================================
-- DÃ¡n vÃ o Supabase SQL Editor (https://supabase.com/dashboard/project/_/sql/new)
-- Hoáº·c cháº¡y: psql "$SUPABASE_CONNECTION_STRING" -f supabase_migration.sql

-- =========== Báº¢NG DOANH NGHIá»†P ===========
CREATE TABLE IF NOT EXISTS companies (
    id BIGSERIAL PRIMARY KEY,
    ma_so_dn VARCHAR(50) UNIQUE NOT NULL,
    ten_dn VARCHAR(300) NOT NULL,
    dia_chi TEXT,
    linh_vuc VARCHAR(100),
    ghi_chu TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_companies_masodn ON companies(ma_so_dn);
CREATE INDEX IF NOT EXISTS idx_companies_ten ON companies(ten_dn);

-- =========== Báº¢NG VI PHáº M ===========
CREATE TABLE IF NOT EXISTS violations (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    ma_vi_pham VARCHAR(50),
    tieu_de VARCHAR(200) NOT NULL,
    mo_ta TEXT,
    muc_do VARCHAR(20) NOT NULL DEFAULT 'medium',
    trang_thai VARCHAR(20) NOT NULL DEFAULT 'open',
    ngay_vi_pham TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ngay_giai_quyet TIMESTAMPTZ,
    nguon VARCHAR(50) DEFAULT 'manual',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT chk_muc_do CHECK (muc_do IN ('low','medium','high','critical')),
    CONSTRAINT chk_trang_thai CHECK (trang_thai IN ('open','resolved','pending','dismissed')),
    CONSTRAINT chk_nguon CHECK (nguon IN ('manual','auto_playwright','alert','api'))
);

CREATE INDEX IF NOT EXISTS idx_violations_company ON violations(company_id);
CREATE INDEX IF NOT EXISTS idx_violations_status ON violations(trang_thai);
CREATE INDEX IF NOT EXISTS idx_violations_mucdo ON violations(muc_do);
CREATE INDEX IF NOT EXISTS idx_violations_ngay ON violations(ngay_vi_pham);

-- =========== Báº¢NG AUDIT LOG ===========
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    table_name VARCHAR(50) NOT NULL,
    record_id BIGINT NOT NULL,
    action VARCHAR(10) NOT NULL,
    old_data JSONB,
    new_data JSONB,
    changed_by VARCHAR(100) DEFAULT 'system',
    changed_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT chk_action CHECK (action IN ('INSERT','UPDATE','DELETE'))
);

CREATE INDEX IF NOT EXISTS idx_audit_table_record ON audit_logs(table_name, record_id);
CREATE INDEX IF NOT EXISTS idx_audit_changed_at ON audit_logs(changed_at DESC);

-- =========== Báº¢NG CHECKPOINT ===========
CREATE TABLE IF NOT EXISTS checkpoints (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    snapshot JSONB NOT NULL,
    violation_count INT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_checkpoint_company ON checkpoints(company_id);

-- =========== FUNCTION: Tá»° Äá»˜NG UPDATED_AT ===========
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_companies_updated_at ON companies;
CREATE TRIGGER trg_companies_updated_at
    BEFORE UPDATE ON companies
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

DROP TRIGGER IF EXISTS trg_violations_updated_at ON violations;
CREATE TRIGGER trg_violations_updated_at
    BEFORE UPDATE ON violations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- =========== FUNCTION: AUDIT LOG TRIGGER ===========
CREATE OR REPLACE FUNCTION audit_violations()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_logs (table_name, record_id, action, new_data, changed_by)
        VALUES ('violations', NEW.id, 'INSERT',
                row_to_json(NEW)::jsonb, 'system');
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_logs (table_name, record_id, action, old_data, new_data, changed_by)
        VALUES ('violations', NEW.id, 'UPDATE',
                row_to_json(OLD)::jsonb, row_to_json(NEW)::jsonb, 'system');
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_logs (table_name, record_id, action, old_data, changed_by)
        VALUES ('violations', OLD.id, 'DELETE',
                row_to_json(OLD)::jsonb, 'system');
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_violations_audit ON violations;
CREATE TRIGGER trg_violations_audit
    AFTER INSERT OR UPDATE OR DELETE ON violations
    FOR EACH ROW EXECUTE FUNCTION audit_violations();

-- =========== FUNCTION: Táº O CHECKPOINT ===========
CREATE OR REPLACE FUNCTION create_checkpoint(p_company_id BIGINT)
RETURNS BIGINT AS $$
DECLARE
    v_snapshot JSONB;
    v_count INT;
    v_checkpoint_id BIGINT;
BEGIN
    SELECT COUNT(*) INTO v_count FROM violations WHERE company_id = p_company_id;

    SELECT jsonb_agg(
        jsonb_build_object(
            'id', v.id,
            'ma_vi_pham', v.ma_vi_pham,
            'tieu_de', v.tieu_de,
            'muc_do', v.muc_do,
            'trang_thai', v.trang_thai,
            'ngay_vi_pham', v.ngay_vi_pham,
            'ngay_giai_quyet', v.ngay_giai_quyet,
            'nguon', v.nguon
        ) ORDER BY v.id
    ) INTO v_snapshot
    FROM violations v
    WHERE v.company_id = p_company_id;

    INSERT INTO checkpoints (company_id, snapshot, violation_count)
    VALUES (p_company_id, COALESCE(v_snapshot, '[]'::jsonb), v_count)
    RETURNING id INTO v_checkpoint_id;

    RETURN v_checkpoint_id;
END;
$$ LANGUAGE plpgsql;

-- =========== FUNCTION: SO SÃNH CHECKPOINT ===========
CREATE OR REPLACE FUNCTION compare_checkpoint(p_checkpoint_id BIGINT)
RETURNS TABLE(
    diff_type TEXT,
    violation_data JSONB
) AS $$
DECLARE
    v_company_id BIGINT;
    v_snapshot JSONB;
BEGIN
    SELECT company_id, snapshot INTO v_company_id, v_snapshot
    FROM checkpoints WHERE id = p_checkpoint_id;

    IF v_snapshot IS NULL THEN
        RETURN;
    END IF;

    RETURN QUERY
    SELECT 'NEW'::TEXT,
           jsonb_build_object(
               'id', v.id,
               'ma_vi_pham', v.ma_vi_pham,
               'tieu_de', v.tieu_de,
               'muc_do', v.muc_do,
               'trang_thai', v.trang_thai,
               'ngay_vi_pham', v.ngay_vi_pham
           )
    FROM violations v
    WHERE v.company_id = v_company_id
      AND v.id > (SELECT COALESCE(MAX((elem->>'id')::BIGINT), 0)
                   FROM jsonb_array_elements(v_snapshot) AS elem);

    RETURN QUERY
    SELECT 'DELETED'::TEXT, elem
    FROM jsonb_array_elements(v_snapshot) AS elem
    WHERE NOT EXISTS (
        SELECT 1 FROM violations v
        WHERE v.id = (elem->>'id')::BIGINT
          AND v.company_id = v_company_id
    );

    RETURN QUERY
    SELECT 'CHANGED'::TEXT,
           jsonb_build_object(
               'id', v.id,
               'ma_vi_pham', v.ma_vi_pham,
               'tieu_de', v.tieu_de,
               'old_status', (elem->>'trang_thai'),
               'new_status', v.trang_thai
           )
    FROM violations v
    CROSS JOIN jsonb_array_elements(v_snapshot) AS elem
    WHERE v.id = (elem->>'id')::BIGINT
      AND v.company_id = v_company_id
      AND v.trang_thai <> (elem->>'trang_thai');
END;
$$ LANGUAGE plpgsql;

-- =========== RLS (ROW LEVEL SECURITY) - TÃ™Y CHá»ŒN ===========
-- Náº¿u báº¡n muá»‘n báº£o máº­t qua Supabase Auth, bá» comment bÃªn dÆ°á»›i
-- ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE violations ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE checkpoints ENABLE ROW LEVEL SECURITY;

-- VÃ¬ báº¡n chá»‰ cÃ³ 1 ngÆ°á»i dÃ¹ng, cÃ³ thá»ƒ bá» qua RLS hoáº·c dÃ¹ng:
-- CREATE POLICY "Chá»‰ admin Ä‘Æ°á»£c truy cáº­p" ON companies FOR ALL USING (true);

-- ============================================================
-- Workflow schema v1
-- ============================================================

-- ============================================================
-- Supabase Workflow Schema - Batch + Portal Automation
-- Dán vào Supabase SQL Editor sau supabase_migration.sql
-- ============================================================

create extension if not exists pgcrypto;

create table if not exists workflow_documents (
    id uuid primary key default gen_random_uuid(),
    company_id bigint references companies(id) on delete set null,
    source_type text not null default 'onedrive',
    original_file_name text not null,
    onedrive_path text,
    storage_bucket text,
    storage_path text,
    file_hash text,
    mime_type text,
    file_size bigint,
    uploaded_by text default 'system',
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    constraint chk_workflow_documents_source check (source_type in ('onedrive','supabase_storage','portal','manual'))
);

create table if not exists batch_jobs (
    id uuid primary key default gen_random_uuid(),
    job_name text not null,
    source_document_id uuid references workflow_documents(id) on delete set null,
    status text not null default 'draft',
    total_items int not null default 0,
    success_items int not null default 0,
    failed_items int not null default 0,
    needs_review_items int not null default 0,
    current_checkpoint text,
    created_by text default 'system',
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint chk_batch_jobs_status check (status in ('draft','validated','processing','paused','partial_success','completed','failed','cancelled'))
);

create table if not exists batch_items (
    id uuid primary key default gen_random_uuid(),
    batch_job_id uuid not null references batch_jobs(id) on delete cascade,
    company_id bigint references companies(id) on delete set null,
    row_number int not null,
    ma_so_dn text not null,
    ten_dn text,
    status text not null default 'queued',
    current_checkpoint text,
    last_success_checkpoint text,
    attempt_count int not null default 0,
    max_attempts int not null default 5,
    raw_data jsonb not null default '{}'::jsonb,
    normalized_data jsonb not null default '{}'::jsonb,
    last_error text,
    locked_by text,
    locked_at timestamptz,
    started_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint chk_batch_items_status check (status in ('queued','processing','supabase_success','portal_pending','portal_success','portal_failed','needs_review','done','failed','skipped')),
    constraint uq_batch_items_row unique (batch_job_id, row_number)
);

create table if not exists portal_actions (
    id uuid primary key default gen_random_uuid(),
    batch_item_id uuid references batch_items(id) on delete set null,
    company_id bigint references companies(id) on delete set null,
    action_type text not null,
    status text not null default 'queued',
    idempotency_key text not null,
    current_checkpoint text,
    last_success_checkpoint text,
    attempt_count int not null default 0,
    max_attempts int not null default 5,
    portal_ma_so_dn text,
    portal_ma_noi_bo text,
    payload jsonb not null default '{}'::jsonb,
    document_ids uuid[] not null default '{}',
    last_error text,
    locked_by text,
    locked_at timestamptz,
    started_at timestamptz,
    submitted_at timestamptz,
    verified_at timestamptz,
    completed_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint chk_portal_actions_type check (action_type in ('scrape_profile','add_alert','add_violation_notice','add_revocation_decision','add_alert_source','lock_business','unlock_business')),
    constraint chk_portal_actions_status check (status in ('queued','locked','running','retrying','verify_failed','success','failed','needs_review','already_exists','cancelled')),
    constraint uq_portal_actions_idempotency unique (idempotency_key)
);

create table if not exists workflow_checkpoints (
    id uuid primary key default gen_random_uuid(),
    entity_type text not null,
    entity_id uuid not null,
    checkpoint text not null,
    status text not null,
    message text,
    state_data jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    constraint chk_workflow_checkpoints_entity check (entity_type in ('batch_job','batch_item','portal_action')),
    constraint chk_workflow_checkpoints_status check (status in ('started','success','failed','skipped'))
);

create table if not exists portal_action_logs (
    id uuid primary key default gen_random_uuid(),
    portal_action_id uuid not null references portal_actions(id) on delete cascade,
    checkpoint text not null,
    status text not null,
    message text,
    request_payload jsonb,
    response_payload jsonb,
    screenshot_path text,
    html_snapshot_path text,
    trace_path text,
    error_code text,
    error_stack text,
    duration_ms int,
    created_at timestamptz not null default now(),
    constraint chk_portal_action_logs_status check (status in ('started','success','failed','retry','info'))
);

create table if not exists portal_snapshots (
    id uuid primary key default gen_random_uuid(),
    portal_action_id uuid references portal_actions(id) on delete cascade,
    batch_item_id uuid references batch_items(id) on delete set null,
    company_id bigint references companies(id) on delete set null,
    snapshot_type text not null,
    checkpoint text not null,
    storage_bucket text not null default 'portal-snapshots',
    storage_path text not null,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    constraint chk_portal_snapshots_type check (snapshot_type in ('screenshot','html','video','trace'))
);

create table if not exists dead_letters (
    id uuid primary key default gen_random_uuid(),
    entity_type text not null,
    entity_id uuid not null,
    reason text not null,
    payload jsonb not null default '{}'::jsonb,
    last_error text,
    created_at timestamptz not null default now(),
    constraint chk_dead_letters_entity check (entity_type in ('batch_item','portal_action'))
);

create index if not exists idx_workflow_documents_hash on workflow_documents(file_hash);
create index if not exists idx_batch_jobs_status on batch_jobs(status);
create index if not exists idx_batch_items_job_status on batch_items(batch_job_id, status);
create index if not exists idx_batch_items_masodn on batch_items(ma_so_dn);
create index if not exists idx_portal_actions_status on portal_actions(status);
create index if not exists idx_portal_actions_company on portal_actions(company_id);
create index if not exists idx_portal_action_logs_action on portal_action_logs(portal_action_id, created_at desc);
create index if not exists idx_workflow_checkpoints_entity on workflow_checkpoints(entity_type, entity_id, created_at desc);

create or replace function workflow_touch_updated_at()
returns trigger as $$
begin
    new.updated_at = now();
    return new;
end;
$$ language plpgsql;

drop trigger if exists trg_batch_jobs_updated_at on batch_jobs;
create trigger trg_batch_jobs_updated_at before update on batch_jobs for each row execute function workflow_touch_updated_at();

drop trigger if exists trg_batch_items_updated_at on batch_items;
create trigger trg_batch_items_updated_at before update on batch_items for each row execute function workflow_touch_updated_at();

drop trigger if exists trg_portal_actions_updated_at on portal_actions;
create trigger trg_portal_actions_updated_at before update on portal_actions for each row execute function workflow_touch_updated_at();

create or replace function add_workflow_checkpoint(
    p_entity_type text,
    p_entity_id uuid,
    p_checkpoint text,
    p_status text,
    p_message text default null,
    p_state_data jsonb default '{}'::jsonb
)
returns uuid as $$
declare
    v_id uuid;
begin
    insert into workflow_checkpoints(entity_type, entity_id, checkpoint, status, message, state_data)
    values (p_entity_type, p_entity_id, p_checkpoint, p_status, p_message, coalesce(p_state_data, '{}'::jsonb))
    returning id into v_id;

    if p_entity_type = 'batch_job' then
        update batch_jobs
        set current_checkpoint = p_checkpoint
        where id = p_entity_id;
    elsif p_entity_type = 'batch_item' then
        update batch_items
        set current_checkpoint = p_checkpoint,
            last_success_checkpoint = case when p_status = 'success' then p_checkpoint else last_success_checkpoint end
        where id = p_entity_id;
    elsif p_entity_type = 'portal_action' then
        update portal_actions
        set current_checkpoint = p_checkpoint,
            last_success_checkpoint = case when p_status = 'success' then p_checkpoint else last_success_checkpoint end
        where id = p_entity_id;
    end if;

    return v_id;
end;
$$ language plpgsql;

-- ============================================================
-- Workflow schema v2
-- ============================================================

-- ============================================================
-- Supabase Workflow Schema v2 - Portal-first operations
-- Run after:
--   1) supabase_migration.sql
--   2) supabase_workflow_schema.sql
--
-- Purpose:
--   Add portal source-of-truth profile sync, enterprise history logs,
--   PDF/evidence upload tracking, governance, and richer submit lifecycle.
-- ============================================================

create extension if not exists pgcrypto;

-- ============================================================
-- COMMENT GUIDE (PHASE TAG)
--   Phase 1  - "Bia ho so + Noi dung ho so":
--              companies + company_portal_profiles
--   Phase 2  - "Phieu tiep nhan dau vao":
--              workflow_documents + batch_jobs + batch_items
--   Phase 3  - "Cua so tra cuu portal":
--              portal_actions (lookup_profile) + enterprise_history_logs
--   Phase 4  - "Ban quan tri nghiep vu":
--              governance_* fields on portal_actions + admin views
--   Phase 5  - "Quay nop ho so online":
--              portal_evidence_uploads + submit/verify statuses
--   Phase 6  - "Phong dieu hanh":
--              workflow_checkpoints + logs + snapshots + dead_letters + admin views
--
-- HOW TO USE:
--   If you need to edit identity/profile model -> go to Phase 1 blocks.
--   If you need to edit intake mapping flow     -> go to Phase 2 blocks.
--   If you need portal lookup/history sync      -> go to Phase 3 blocks.
--   If you need review/approve/reject rules     -> go to Phase 4 blocks.
--   If you need submit online + PDF upload      -> go to Phase 5 blocks.
--   If you need reporting/retry/ops visibility  -> go to Phase 6 blocks.
-- ============================================================

-- ============================================================
-- 1. Companies: keep identity, add portal sync metadata
-- ============================================================
-- PHASE TAG: Phase 1 - "Bia ho so"
-- Business function:
--   Identity master for enterprise. Keep it compact and stable.
-- Edit this block when:
--   You change enterprise identity keys, source flags, sync status.

alter table companies
    add column if not exists source text not null default 'manual',
    add column if not exists portal_ma_noi_bo text,
    add column if not exists portal_last_synced_at timestamptz,
    add column if not exists portal_sync_status text not null default 'never_synced',
    add column if not exists metadata jsonb not null default '{}'::jsonb;

alter table companies
    drop constraint if exists chk_companies_source;

alter table companies
    add constraint chk_companies_source
    check (source in ('portal','manual','api','import'));

alter table companies
    drop constraint if exists chk_companies_portal_sync_status;

alter table companies
    add constraint chk_companies_portal_sync_status
    check (portal_sync_status in ('never_synced','syncing','synced','needs_review','failed'));

create index if not exists idx_companies_portal_ma_noi_bo on companies(portal_ma_noi_bo);
create index if not exists idx_companies_portal_sync_status on companies(portal_sync_status);
create index if not exists idx_companies_portal_last_synced_at on companies(portal_last_synced_at desc);

-- ============================================================
-- 2. Workflow documents: allow multi-source inputs and evidence
-- ============================================================
-- PHASE TAG: Phase 2 - "Phieu tiep nhan dau vao"
-- Business function:
--   Registry for all incoming files/payload sources.
-- Edit this block when:
--   You add a new input source type (markdown/excel/api/evidence).

alter table workflow_documents
    drop constraint if exists chk_workflow_documents_source;

alter table workflow_documents
    add constraint chk_workflow_documents_source
    check (
        source_type in (
            'onedrive',
            'supabase_storage',
            'portal',
            'manual',
            'markdown',
            'excel',
            'csv',
            'api',
            'evidence_pdf',
            'portal_screenshot',
            'portal_html',
            'portal_trace'
        )
    );

-- ============================================================
-- 3. Portal actions: governance + upload + verify lifecycle
-- ============================================================
-- PHASE TAG: Phase 3/4/5 - "Cua so tra cuu" + "Ban quan tri" + "Quay nop ho so"
-- Business function:
--   Central work ticket table for portal lookup/submit operations.
-- Edit this block when:
--   You change governance rules, action lifecycle, verify states, retry behavior.

alter table portal_actions
    add column if not exists governance_status text not null default 'draft',
    add column if not exists approved_by text,
    add column if not exists approved_at timestamptz,
    add column if not exists requires_pdf_upload boolean not null default false,
    add column if not exists submit_result jsonb not null default '{}'::jsonb,
    add column if not exists portal_history_synced_at timestamptz,
    add column if not exists verification_status text not null default 'not_started',
    add column if not exists verification_data jsonb not null default '{}'::jsonb;

alter table portal_actions
    drop constraint if exists chk_portal_actions_status;

alter table portal_actions
    add constraint chk_portal_actions_status
    check (
        status in (
            'queued',
            'locked',
            'running',
            'retrying',
            'upload_pending',
            'uploading',
            'upload_success',
            'upload_failed',
            'submitted',
            'verifying',
            'verify_failed',
            'success',
            'failed',
            'needs_review',
            'already_exists',
            'cancelled'
        )
    );

alter table portal_actions
    drop constraint if exists chk_portal_actions_governance_status;

alter table portal_actions
    add constraint chk_portal_actions_governance_status
    check (governance_status in ('draft','review_pending','approved','rejected','needs_changes'));

alter table portal_actions
    drop constraint if exists chk_portal_actions_verification_status;

alter table portal_actions
    add constraint chk_portal_actions_verification_status
    check (verification_status in ('not_started','verifying','verified','verify_failed','needs_review'));

create index if not exists idx_portal_actions_governance_status on portal_actions(governance_status);
create index if not exists idx_portal_actions_verification_status on portal_actions(verification_status);
create index if not exists idx_portal_actions_requires_pdf_upload on portal_actions(requires_pdf_upload);
create index if not exists idx_portal_actions_approved_at on portal_actions(approved_at desc);

-- ============================================================
-- 4. Company portal profiles: mirror/cache from portal
-- ============================================================
-- PHASE TAG: Phase 1 - "Noi dung ho so"
-- Business function:
--   Mirror of enterprise profile scraped from portal (source of truth snapshot).
-- Edit this block when:
--   You add/remove profile fields coming from portal detail page.

create table if not exists company_portal_profiles (
    id uuid primary key default gen_random_uuid(),
    company_id bigint not null references companies(id) on delete cascade,
    portal_ma_so_dn text not null,
    portal_ma_noi_bo text,
    ten_dn text,
    ten_viet_tat text,
    loai_hinh text,
    trang_thai_doanh_nghiep text,
    trang_thai_hau_kiem text,
    trang_thai_khoa text,
    legal_representative_data jsonb not null default '{}'::jsonb,
    raw_data jsonb not null default '{}'::jsonb,
    normalized_data jsonb not null default '{}'::jsonb,
    source_snapshot_id uuid references portal_snapshots(id) on delete set null,
    synced_by_action_id uuid references portal_actions(id) on delete set null,
    synced_at timestamptz not null default now(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists idx_company_portal_profiles_company on company_portal_profiles(company_id);
create index if not exists idx_company_portal_profiles_masodn on company_portal_profiles(portal_ma_so_dn);
create index if not exists idx_company_portal_profiles_ma_noi_bo on company_portal_profiles(portal_ma_noi_bo);
create index if not exists idx_company_portal_profiles_synced_at on company_portal_profiles(synced_at desc);

-- One current profile mirror per company. Historical raw evidence remains in snapshots/history logs.
create unique index if not exists uq_company_portal_profiles_company_current
    on company_portal_profiles(company_id);

drop trigger if exists trg_company_portal_profiles_updated_at on company_portal_profiles;
create trigger trg_company_portal_profiles_updated_at
    before update on company_portal_profiles
    for each row execute function workflow_touch_updated_at();

-- ============================================================
-- 5. Enterprise history logs from portal
-- ============================================================
-- PHASE TAG: Phase 3 - "Nhat ky dien bien doanh nghiep"
-- Business function:
--   Persist enterprise timeline/history events scraped from portal.
-- Edit this block when:
--   You add new history event types or dedup strategy.

create table if not exists enterprise_history_logs (
    id uuid primary key default gen_random_uuid(),
    company_id bigint not null references companies(id) on delete cascade,
    portal_action_id uuid references portal_actions(id) on delete set null,
    history_type text not null,
    portal_event_id text,
    event_hash text,
    event_title text,
    event_status text,
    event_at timestamptz,
    raw_data jsonb not null default '{}'::jsonb,
    normalized_data jsonb not null default '{}'::jsonb,
    evidence_snapshot_id uuid references portal_snapshots(id) on delete set null,
    created_at timestamptz not null default now(),
    constraint chk_enterprise_history_logs_type
        check (history_type in ('profile','alert','violation_notice','revocation','status','submit_result','source_data','other'))
);

create index if not exists idx_enterprise_history_logs_company on enterprise_history_logs(company_id, created_at desc);
create index if not exists idx_enterprise_history_logs_action on enterprise_history_logs(portal_action_id);
create index if not exists idx_enterprise_history_logs_type on enterprise_history_logs(history_type);
create index if not exists idx_enterprise_history_logs_event_at on enterprise_history_logs(event_at desc);

create unique index if not exists uq_enterprise_history_logs_event_id
    on enterprise_history_logs(company_id, history_type, portal_event_id)
    where portal_event_id is not null;

create unique index if not exists uq_enterprise_history_logs_event_hash
    on enterprise_history_logs(company_id, history_type, event_hash)
    where event_hash is not null;

-- ============================================================
-- 6. Portal evidence uploads: PDF/evidence upload tracking
-- ============================================================
-- PHASE TAG: Phase 5 - "Phieu upload chung tu"
-- Business function:
--   Track evidence/PDF lifecycle for portal online submission.
-- Edit this block when:
--   You change upload status flow, required documents, verification metadata.

create table if not exists portal_evidence_uploads (
    id uuid primary key default gen_random_uuid(),
    portal_action_id uuid not null references portal_actions(id) on delete cascade,
    workflow_document_id uuid references workflow_documents(id) on delete set null,
    company_id bigint references companies(id) on delete set null,
    evidence_type text not null default 'pdf',
    required_for_action boolean not null default true,
    local_path text,
    storage_bucket text,
    storage_path text,
    file_hash text,
    upload_status text not null default 'registered',
    portal_file_name text,
    portal_response jsonb not null default '{}'::jsonb,
    uploaded_at timestamptz,
    verified_at timestamptz,
    last_error text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint chk_portal_evidence_uploads_type
        check (evidence_type in ('pdf','image','html','trace','video','other')),
    constraint chk_portal_evidence_uploads_status
        check (upload_status in ('registered','local_backed_up','portal_uploading','portal_uploaded','upload_failed','verified','needs_review','archived'))
);

create index if not exists idx_portal_evidence_uploads_action on portal_evidence_uploads(portal_action_id);
create index if not exists idx_portal_evidence_uploads_company on portal_evidence_uploads(company_id);
create index if not exists idx_portal_evidence_uploads_document on portal_evidence_uploads(workflow_document_id);
create index if not exists idx_portal_evidence_uploads_status on portal_evidence_uploads(upload_status);
create index if not exists idx_portal_evidence_uploads_hash on portal_evidence_uploads(file_hash);

drop trigger if exists trg_portal_evidence_uploads_updated_at on portal_evidence_uploads;
create trigger trg_portal_evidence_uploads_updated_at
    before update on portal_evidence_uploads
    for each row execute function workflow_touch_updated_at();

-- ============================================================
-- 7. Workflow checkpoints: allow new entity types
-- ============================================================
-- PHASE TAG: Phase 6 - "Phong dieu hanh"
-- Business function:
--   Operational milestone ledger for every important workflow step.
-- Edit this block when:
--   You introduce new tracked entities or checkpoint update behavior.

alter table workflow_checkpoints
    drop constraint if exists chk_workflow_checkpoints_entity;

alter table workflow_checkpoints
    add constraint chk_workflow_checkpoints_entity
    check (
        entity_type in (
            'batch_job',
            'batch_item',
            'portal_action',
            'company_portal_profile',
            'enterprise_history_log',
            'portal_evidence_upload'
        )
    );

-- Recreate checkpoint helper to update v2 entities when applicable.
create or replace function add_workflow_checkpoint(
    p_entity_type text,
    p_entity_id uuid,
    p_checkpoint text,
    p_status text,
    p_message text default null,
    p_state_data jsonb default '{}'::jsonb
)
returns uuid as $$
declare
    v_id uuid;
begin
    insert into workflow_checkpoints(entity_type, entity_id, checkpoint, status, message, state_data)
    values (p_entity_type, p_entity_id, p_checkpoint, p_status, p_message, coalesce(p_state_data, '{}'::jsonb))
    returning id into v_id;

    if p_entity_type = 'batch_job' then
        update batch_jobs
        set current_checkpoint = p_checkpoint
        where id = p_entity_id;
    elsif p_entity_type = 'batch_item' then
        update batch_items
        set current_checkpoint = p_checkpoint,
            last_success_checkpoint = case when p_status = 'success' then p_checkpoint else last_success_checkpoint end
        where id = p_entity_id;
    elsif p_entity_type = 'portal_action' then
        update portal_actions
        set current_checkpoint = p_checkpoint,
            last_success_checkpoint = case when p_status = 'success' then p_checkpoint else last_success_checkpoint end
        where id = p_entity_id;
    end if;

    return v_id;
end;
$$ language plpgsql;

-- ============================================================
-- 8. Helpful admin views
-- ============================================================
-- PHASE TAG: Phase 4/6 - "Ban quan tri" + "Phong dieu hanh"
-- Business function:
--   Read models for governance and operations monitoring.
-- Edit this block when:
--   You need different admin columns or queue/reporting dimensions.

create or replace view v_portal_action_admin as
select
    pa.id,
    pa.action_type,
    pa.status,
    pa.governance_status,
    pa.verification_status,
    pa.requires_pdf_upload,
    pa.portal_ma_so_dn,
    pa.portal_ma_noi_bo,
    pa.attempt_count,
    pa.max_attempts,
    pa.current_checkpoint,
    pa.last_success_checkpoint,
    pa.last_error,
    pa.created_at,
    pa.updated_at,
    c.ma_so_dn,
    c.ten_dn,
    c.portal_sync_status,
    c.portal_last_synced_at,
    (
        select count(*)
        from portal_evidence_uploads peu
        where peu.portal_action_id = pa.id
    ) as evidence_upload_count,
    (
        select count(*)
        from portal_action_logs pal
        where pal.portal_action_id = pa.id
    ) as action_log_count
from portal_actions pa
left join companies c on c.id = pa.company_id;

create or replace view v_company_portal_admin as
select
    c.id as company_id,
    c.ma_so_dn,
    c.ten_dn,
    c.portal_ma_noi_bo,
    c.portal_sync_status,
    c.portal_last_synced_at,
    cpp.trang_thai_doanh_nghiep,
    cpp.trang_thai_hau_kiem,
    cpp.trang_thai_khoa,
    cpp.synced_at as profile_synced_at,
    (
        select count(*)
        from enterprise_history_logs ehl
        where ehl.company_id = c.id
    ) as history_log_count,
    (
        select count(*)
        from portal_actions pa
        where pa.company_id = c.id
          and pa.status in ('queued','locked','running','retrying','needs_review')
    ) as open_portal_action_count
from companies c
left join company_portal_profiles cpp on cpp.company_id = c.id;

-- ============================================================
-- 9. Notes for future RLS
-- ============================================================
-- company_portal_profiles.legal_representative_data may contain personal data
-- such as CCCD/DDCN, date of birth, and residential address.
-- Before exposing this schema to multiple users or frontend clients:
--   1) enable RLS,
--   2) restrict PII columns/views,
--   3) avoid public buckets for evidence,
--   4) use signed URLs for private evidence access.

