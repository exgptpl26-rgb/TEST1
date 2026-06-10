import fs from "node:fs/promises";
import fsSync from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const DEFAULT_OUTPUT_PATH = path.join(
  __dirname,
  "data",
  "input",
  "submit_queue_hs_label_template.xlsx",
);
const TEXT_FORMAT = "@";
const INPUT_ROW_COUNT = 120;
const SOURCE_PASTE_COLS = 12;
const SOURCE_PASTE_ROWS = 80;

const INPUT_COLUMNS = [
  "ma_so_dn",
  "hs_phase_code",
  "hs_lane_code",
  "hs_business_code",
  "hs_action_code",
  "action_type",
  "case_packet_ref",
  "queue_packet_ref",
  "bhs_mixture_mode",
  "action_sort_index",
  "tieu_de",
  "mo_ta",
  "violation_start_date_input",
  "violation_end_date_input",
  "violation_alert_date_input",
  "violation_term_days_input",
  "violation_alert_offset_days_input",
  "violation_start_date",
  "violation_end_date",
  "violation_alert_date",
  "violation_term_days_calc",
  "violation_alert_offset_days_calc",
  "warning_case_option_value",
  "warning_start_date",
  "warning_end_date",
  "warning_alert_date",
  "warning_reason_removal",
  "ly_do_canh_bao",
  "warning_source_violation",
  "can_cu_canh_bao",
  "warning_decision_violation",
  "noi_dung_quyet_dinh",
  "warning_received_violation",
  "noi_nhan",
  "text_input_source_type",
  "nguon_nhap_text",
  "text_input_source_ref",
  "tham_chieu_nguon_text",
  "text_input_capture_method",
  "cach_nhap_text",
  "text_input_capture_actor",
  "nguoi_nhap_text",
  "text_input_trace_ref",
  "ma_trace_nhap_text",
  "text_input_capture_note",
  "ghi_chu_nhap_text",
  "text_input_review_confirmed",
  "xac_nhan_review_text",
  "text_input_review_note",
  "ghi_chu_review_text",
  "text_input_review_ref",
  "ma_review_text",
  "text_input_review_actor",
  "nguoi_review_text",
  "text_input_review_method",
  "cach_review_text",
  "ma_vi_pham",
  "muc_do",
  "payload_note",
  "evidence_files",
  "evidence_files_by_row",
  "tai_lieu_theo_co_quan",
  "evidence_upload_mode",
  "evidence_packet_code",
  "evidence_group_role",
  "shared_evidence_ref",
  "pdf_policy",
  "requires_same_session",
  "execution_priority",
  "governance_status",
  "governance_note",
  "draft_status",
  "count_review_status",
  "reviewed_warning_count_current",
  "reviewed_violation_count_current",
  "reviewed_revocation_count_current",
  "expected_warning_count_after",
  "expected_violation_count_after",
  "expected_revocation_count_after",
  "target_table_code",
  "target_row_code",
  "target_portal_event_id",
  "target_title_match",
];

const GUIDE_ROWS = [
  ["Section", "Guide"],
  ["Workbook scope", "Use this Excel workbook to prepare Phase 2 queue input for the Python runner."],
  ["Main sheet", "Fill only sheet INPUT_QUEUE when you want the runner to process data."],
  ["Locked action sheets", "Use locked sheets for action-safe input: 06_ADD_WR_OPT13, 07_ADD_WR_OPT14, 08_ADD_WR_OPT24, 10_ADD_VIO, 11_ADD_REVO, 12_DEL_WR, 13_DEL_VIO, 14_DEL_REVO."],
  ["Header mapping rule", "Locked sheet headers use format field_key__portal_hint. Runner auto reads only field_key so you keep portal notes without breaking import."],
  ["Portal section hint", "Section2 = Thong tin canh bao; Section3 = Tai lieu dinh kem. Use these hints to know exactly which portal block each input belongs to."],
  ["Phase label", "Use hs_phase_code = P2 for the current implemented submit queue flow."],
  ["Lane label", "Use hs_lane_code = ADD, DEL, or STAT."],
  ["Business label", "Use hs_business_code = WR, VIO, REVO for core queue work. SRC is optional and portal-dependent. LOCK/UNLOCK are status lanes."],
  ["Action shortcut", "Optional: hs_action_code such as ADD_WR, DEL_VIO, ADD_REVO, STAT_LOCK."],
  ["Technical fallback", "action_type is optional. Leave it blank unless a technical operator needs direct control."],
  ["Company code", "Paste ma_so_dn as text. The template formats the input sheet as text to preserve leading zeroes."],
  ["Counts", "For WR/VIO/REVO actions, fill current and expected counts before queueing."],
  ["P2.1 ADD quick rule", "ADD_WR needs title + 6 count fields. ADD_VIO and ADD_REVO need title + description + 6 count fields. ADD_SRC needs payload_note or extra fields only."],
  ["P2 ADD_VIO date planner", "For ADD_VIO you can enter direct input dates or day offsets. If both are filled, direct input date wins. Worker reads effective portal date columns."],
  ["OPTION_VARIANT_FIELD_GATE", "For ADD_WR, fill warning_case_option_value (13/14/24). Only fill matching warning_* fields for that option. Non-matching fields will be sanitized or blocked by runner mode."],
  ["Alias nhập nhanh", "User co the dien ly_do_canh_bao / can_cu_canh_bao / noi_dung_quyet_dinh / noi_nhan thay cho warning_* tuong ung. Co the dung tai_lieu_theo_co_quan thay cho evidence_files_by_row."],
  ["Trace text input", "Moi row WR co trace rieng cho text input. Co the dien nguon_nhap_text + tham_chieu_nguon_text + cach_nhap_text + nguoi_nhap_text + ma_trace_nhap_text de audit."],
  ["Mandatory review gate", "Neu row co text input thi bat buoc tick text_input_review_confirmed (hoac xac_nhan_review_text) = checked. Neu khong, runner se block validation_failed."],
  ["Target locator", "For DEL actions, fill target_table_code and/or target_row_code or another locator to avoid wrong deletion."],
  ["Mixed packet", "If one BHS has multiple actions, repeat ma_so_dn on multiple rows and fill case_packet_ref + action_sort_index."],
  ["Evidence", "Use evidence_files for global file list. Use evidence_files_by_row for precise row mapping: ATTACH_1792=>path1|path2 ;; ATTACH_1793=>path3. Use evidence_upload_mode = upload_initial (first upload) or add_file (append extra file)."],
  ["Paste area", "Use sheet SOURCE_PASTE when you need a scratch area to copy data from another source before normalizing."],
  ["Run rule", "The Python runner reads INPUT_QUEUE only. Blank rows are ignored automatically."],
];

const CODEBOOK_ROWS = [
  ["hs_phase_code", "hs_lane_code", "hs_business_code", "hs_action_code", "resolved_action_type", "meaning"],
  ["P2", "ADD", "WR", "ADD_WR", "add_alert", "Create warning"],
  ["P2", "DEL", "WR", "DEL_WR", "remove_alert", "Remove warning"],
  ["P2", "ADD", "VIO", "ADD_VIO", "add_violation_notice", "Create violation notice"],
  ["P2", "DEL", "VIO", "DEL_VIO", "remove_violation_notice", "Remove violation notice"],
  ["P2", "ADD", "REVO", "ADD_REVO", "add_revocation_decision", "Create revocation decision"],
  ["P2", "DEL", "REVO", "DEL_REVO", "remove_revocation_decision", "Remove revocation decision"],
  ["P2", "ADD", "SRC", "ADD_SRC", "add_alert_source", "Add source data (optional / portal-dependent)"],
  ["P2", "DEL", "SRC", "DEL_SRC", "remove_alert_source", "Remove source data"],
  ["P2", "STAT", "LOCK", "STAT_LOCK", "lock_business", "Lock enterprise"],
  ["P2", "STAT", "UNLOCK", "STAT_UNLOCK", "unlock_business", "Unlock enterprise"],
];

const ADD_FIELD_MATRIX_ROWS = [
  ["hs_action_code", "resolved_action_type", "Business meaning", "Queue-required fields", "Recommended fields", "Rule / note"],
  ["ADD_WR", "add_alert", "Them canh bao", "ma_so_dn | P2+ADD+WR or ADD_WR | tieu_de | 6 count fields", "payload_note | mo_ta | evidence_files | governance_note", "No target locator. Count review is mandatory."],
  ["ADD_VIO", "add_violation_notice", "Them vi pham", "ma_so_dn | P2+ADD+VIO or ADD_VIO | tieu_de | mo_ta | 6 count fields", "ma_vi_pham | muc_do | payload_note | evidence_files | governance_note", "No target locator. Count review is mandatory."],
  ["ADD_REVO", "add_revocation_decision", "Them thu hoi", "ma_so_dn | P2+ADD+REVO or ADD_REVO | tieu_de | mo_ta | 6 count fields", "payload_note | evidence_files | governance_note", "No target locator. Count review is mandatory."],
  ["ADD_SRC", "add_alert_source", "Them nguon du lieu", "ma_so_dn | P2+ADD+SRC or ADD_SRC | payload_note or extra field", "tieu_de | mo_ta | evidence_files | governance_note", "Optional / portal-dependent. Use only when portal has a real source form. No count review."],
];

const ADD_WR_LOCKED_COLUMNS_BY_OPTION = {
  "13": [
    "ma_so_dn",
    "hs_phase_code",
    "hs_lane_code",
    "hs_business_code",
    "hs_action_code",
    "tieu_de",
    "mo_ta",
    "warning_case_option_value",
    "warning_start_date",
    "warning_end_date",
    "warning_alert_date",
    "warning_reason_removal",
    "warning_source_violation",
    "warning_decision_violation",
    "warning_received_violation",
    "payload_note",
    "evidence_files_by_row",
    "evidence_upload_mode",
    "text_input_review_confirmed",
    "text_input_review_note",
    "text_input_review_ref",
    "text_input_review_actor",
    "text_input_review_method",
    "governance_status",
    "governance_note",
    "draft_status",
    "count_review_status",
    "reviewed_warning_count_current",
    "reviewed_violation_count_current",
    "reviewed_revocation_count_current",
    "expected_warning_count_after",
    "expected_violation_count_after",
    "expected_revocation_count_after",
  ],
  "14": [
    "ma_so_dn",
    "hs_phase_code",
    "hs_lane_code",
    "hs_business_code",
    "hs_action_code",
    "tieu_de",
    "mo_ta",
    "warning_case_option_value",
    "warning_reason_removal",
    "warning_source_violation",
    "warning_received_violation",
    "payload_note",
    "evidence_files_by_row",
    "evidence_upload_mode",
    "text_input_review_confirmed",
    "text_input_review_note",
    "text_input_review_ref",
    "text_input_review_actor",
    "text_input_review_method",
    "governance_status",
    "governance_note",
    "draft_status",
    "count_review_status",
    "reviewed_warning_count_current",
    "reviewed_violation_count_current",
    "reviewed_revocation_count_current",
    "expected_warning_count_after",
    "expected_violation_count_after",
    "expected_revocation_count_after",
  ],
  "24": [
    "ma_so_dn",
    "hs_phase_code",
    "hs_lane_code",
    "hs_business_code",
    "hs_action_code",
    "tieu_de",
    "mo_ta",
    "warning_case_option_value",
    "warning_reason_removal",
    "warning_source_violation",
    "warning_received_violation",
    "payload_note",
    "evidence_files_by_row",
    "evidence_upload_mode",
    "text_input_review_confirmed",
    "text_input_review_note",
    "text_input_review_ref",
    "text_input_review_actor",
    "text_input_review_method",
    "governance_status",
    "governance_note",
    "draft_status",
    "count_review_status",
    "reviewed_warning_count_current",
    "reviewed_violation_count_current",
    "reviewed_revocation_count_current",
    "expected_warning_count_after",
    "expected_violation_count_after",
    "expected_revocation_count_after",
  ],
};

const ADD_VIO_LOCKED_COLUMNS = [
  "ma_so_dn",
  "hs_phase_code",
  "hs_lane_code",
  "hs_business_code",
  "hs_action_code",
  "tieu_de",
  "mo_ta",
  "violation_start_date_input",
  "violation_end_date_input",
  "violation_alert_date_input",
  "violation_term_days_input",
  "violation_alert_offset_days_input",
  "violation_start_date",
  "violation_end_date",
  "violation_alert_date",
  "violation_term_days_calc",
  "violation_alert_offset_days_calc",
  "ma_vi_pham",
  "muc_do",
  "payload_note",
  "evidence_files",
  "evidence_upload_mode",
  "text_input_review_confirmed",
  "text_input_review_note",
  "text_input_review_ref",
  "text_input_review_actor",
  "text_input_review_method",
  "governance_status",
  "governance_note",
  "draft_status",
  "count_review_status",
  "reviewed_warning_count_current",
  "reviewed_violation_count_current",
  "reviewed_revocation_count_current",
  "expected_warning_count_after",
  "expected_violation_count_after",
  "expected_revocation_count_after",
];

const ADD_REVO_LOCKED_COLUMNS = [
  "ma_so_dn",
  "hs_phase_code",
  "hs_lane_code",
  "hs_business_code",
  "hs_action_code",
  "tieu_de",
  "mo_ta",
  "payload_note",
  "evidence_files",
  "evidence_upload_mode",
  "text_input_review_confirmed",
  "text_input_review_note",
  "text_input_review_ref",
  "text_input_review_actor",
  "text_input_review_method",
  "governance_status",
  "governance_note",
  "draft_status",
  "count_review_status",
  "reviewed_warning_count_current",
  "reviewed_violation_count_current",
  "reviewed_revocation_count_current",
  "expected_warning_count_after",
  "expected_violation_count_after",
  "expected_revocation_count_after",
];

const DEL_LOCKED_COLUMNS = [
  "ma_so_dn",
  "hs_phase_code",
  "hs_lane_code",
  "hs_business_code",
  "hs_action_code",
  "payload_note",
  "target_table_code",
  "target_row_code",
  "target_portal_event_id",
  "target_title_match",
  "evidence_files",
  "evidence_upload_mode",
  "text_input_review_confirmed",
  "text_input_review_note",
  "text_input_review_ref",
  "text_input_review_actor",
  "text_input_review_method",
  "governance_status",
  "governance_note",
  "draft_status",
  "count_review_status",
  "reviewed_warning_count_current",
  "reviewed_violation_count_current",
  "reviewed_revocation_count_current",
  "expected_warning_count_after",
  "expected_violation_count_after",
  "expected_revocation_count_after",
];

const ADD_WR_LOCKED_SHEET_DEFS = [
  {
    sheetName: "06_ADD_WR_OPT13",
    optionValue: "13",
    optionLabelVi: "Yeu cau doanh nghiep bao cao",
    optionLabelEn: "Request enterprise report",
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "tieu_de",
      "warning_case_option_value",
      "warning_start_date",
      "warning_end_date",
      "warning_alert_date",
      "warning_reason_removal",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
  },
  {
    sheetName: "07_ADD_WR_OPT14",
    optionValue: "14",
    optionLabelVi: "Canh bao khac",
    optionLabelEn: "Other warning",
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "tieu_de",
      "warning_case_option_value",
      "warning_reason_removal",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
  },
  {
    sheetName: "08_ADD_WR_OPT24",
    optionValue: "24",
    optionLabelVi: "Thong bao tam ngung/cham dut NNKD co dieu kien",
    optionLabelEn: "Notice suspend/cease conditional business line",
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "tieu_de",
      "warning_case_option_value",
      "warning_reason_removal",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
  },
];

const ACTION_LOCKED_SHEET_DEFS = [
  ...ADD_WR_LOCKED_SHEET_DEFS.map((item) => ({
    ...item,
    laneCode: "ADD",
    businessCode: "WR",
    actionCode: "ADD_WR",
    fieldKeys: ADD_WR_LOCKED_COLUMNS_BY_OPTION[item.optionValue] || [],
    note: "ADD_WR option-safe locked sheet.",
  })),
  {
    sheetName: "10_ADD_VIO",
    laneCode: "ADD",
    businessCode: "VIO",
    actionCode: "ADD_VIO",
    fieldKeys: ADD_VIO_LOCKED_COLUMNS,
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "tieu_de",
      "mo_ta",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
    note: "ADD_VIO locked sheet. Focus section 2 text + count gate + section 3 evidence.",
  },
  {
    sheetName: "11_ADD_REVO",
    laneCode: "ADD",
    businessCode: "REVO",
    actionCode: "ADD_REVO",
    fieldKeys: ADD_REVO_LOCKED_COLUMNS,
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "tieu_de",
      "mo_ta",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
    note: "ADD_REVO locked sheet. Focus section 2 text + count gate + section 3 evidence.",
  },
  {
    sheetName: "12_DEL_WR",
    laneCode: "DEL",
    businessCode: "WR",
    actionCode: "DEL_WR",
    fieldKeys: DEL_LOCKED_COLUMNS,
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "payload_note",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
    note: "DEL_WR locked sheet. Fill at least one target locator field.",
  },
  {
    sheetName: "13_DEL_VIO",
    laneCode: "DEL",
    businessCode: "VIO",
    actionCode: "DEL_VIO",
    fieldKeys: DEL_LOCKED_COLUMNS,
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "payload_note",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
    note: "DEL_VIO locked sheet. Fill at least one target locator field.",
  },
  {
    sheetName: "14_DEL_REVO",
    laneCode: "DEL",
    businessCode: "REVO",
    actionCode: "DEL_REVO",
    fieldKeys: DEL_LOCKED_COLUMNS,
    requiredFields: [
      "ma_so_dn",
      "hs_phase_code",
      "hs_lane_code",
      "hs_business_code",
      "hs_action_code",
      "payload_note",
      "text_input_review_confirmed",
      "reviewed_warning_count_current",
      "reviewed_violation_count_current",
      "reviewed_revocation_count_current",
      "expected_warning_count_after",
      "expected_violation_count_after",
      "expected_revocation_count_after",
    ],
    note: "DEL_REVO locked sheet. Fill at least one target locator field.",
  },
];

const LOCKED_PORTAL_HINTS = {
  ma_so_dn: "ROOT:BHS_MSDN__Portal:Ma_so_doanh_nghiep",
  hs_phase_code: "FLOW:Phase_code__Use:P2",
  hs_lane_code: "FLOW:Lane_code__Use:ADD_or_DEL",
  hs_business_code: "FLOW:Business_code__Use:WR_or_VIO_or_REVO",
  hs_action_code: "FLOW:Action_code__Use:ADD_WR_ADD_VIO_ADD_REVO_DEL_WR_DEL_VIO_DEL_REVO",
  tieu_de: "Section2__Portal:Title_hien_thi",
  mo_ta: "Section2__Portal:Noi_dung_bo_sung",
  violation_start_date_input: "Section2__PlannerInput:Ngay_bat_dau_user_nhap",
  violation_end_date_input: "Section2__PlannerInput:Ngay_ket_thuc_user_nhap__Uu_tien_neu_co",
  violation_alert_date_input: "Section2__PlannerInput:Ngay_canh_bao_user_nhap__Uu_tien_neu_co",
  violation_term_days_input: "Section2__PlannerInput:So_ngay_thoi_han__Neu_de_trong_ngay_ket_thuc",
  violation_alert_offset_days_input: "Section2__PlannerInput:So_ngay_canh_bao_tinh_tu_ngay_bat_dau",
  violation_start_date: "Section2__PortalField:VIO_START_DATE__Worker_read_only",
  violation_end_date: "Section2__PortalField:VIO_END_DATE__Worker_read_only",
  violation_alert_date: "Section2__PortalField:VIO_ALERT_DATE__Worker_read_only",
  violation_term_days_calc: "Section2__PlannerCalc:Ngay_ket_thuc_tru_ngay_bat_dau",
  violation_alert_offset_days_calc: "Section2__PlannerCalc:Ngay_canh_bao_tru_ngay_bat_dau",
  ma_vi_pham: "Section2__Portal:Ma_vi_pham_or_code",
  muc_do: "Section2__Portal:Muc_do_vi_pham",
  warning_case_option_value: "Section2__PortalField:REV_REASON_TYPE_ID",
  warning_start_date: "Section2__PortalField:START_DATE",
  warning_end_date: "Section2__PortalField:END_DATE",
  warning_alert_date: "Section2__PortalField:ALERT_DATE",
  warning_reason_removal: "Section2__PortalField:REASON_REMOVAL",
  warning_source_violation: "Section2__PortalField:SOURCE_VIOLATION",
  warning_decision_violation: "Section2__PortalField:DECISION_VIOLATION",
  warning_received_violation: "Section2__PortalField:RECEIVED_VIOLATION",
  payload_note: "SQLite_trace__Internal_note",
  evidence_files: "Section3__Attach_global_file_list",
  evidence_files_by_row: "Section3__Attach_map:ATTACH_xxxx=>file1|file2",
  evidence_upload_mode: "Section3__Use:upload_initial_or_add_file",
  text_input_review_confirmed: "Gate__TEXT_INPUT_REVIEW_GATE__Use:checked",
  text_input_review_note: "Gate_trace__Review_note",
  text_input_review_ref: "Gate_trace__Review_ref",
  text_input_review_actor: "Gate_trace__Reviewer",
  text_input_review_method: "Gate_trace__Review_method",
  target_table_code: "Target_locator__Portal_table_code",
  target_row_code: "Target_locator__Portal_row_code",
  target_portal_event_id: "Target_locator__Portal_event_id",
  target_title_match: "Target_locator__Portal_title_match",
  governance_status: "Approval__Governance_status",
  governance_note: "Approval__Governance_note",
  draft_status: "Draft_gate__draft_or_reviewed",
  count_review_status: "Count_gate__pending_or_verified",
  reviewed_warning_count_current: "Count_gate__WR_current",
  reviewed_violation_count_current: "Count_gate__VIO_current",
  reviewed_revocation_count_current: "Count_gate__REVO_current",
  expected_warning_count_after: "Count_gate__WR_after",
  expected_violation_count_after: "Count_gate__VIO_after",
  expected_revocation_count_after: "Count_gate__REVO_after",
};

const EXAMPLE_ROWS = [
  [
    "ma_so_dn",
    "hs_phase_code",
    "hs_lane_code",
    "hs_business_code",
    "hs_action_code",
    "case_packet_ref",
    "action_sort_index",
    "tieu_de",
    "payload_note",
    "count_review_status",
    "target_table_code",
    "target_row_code",
  ],
  [
    "0317120666",
    "P2",
    "ADD",
    "REVO",
    "ADD_REVO",
    "",
    "",
    "Quyet dinh thu hoi test draft",
    "Draft add REVO by HS label",
    "pending",
    "",
    "",
  ],
  [
    "0314304626",
    "P2",
    "DEL",
    "WR",
    "",
    "",
    "",
    "",
    "Draft remove WR by HS label",
    "pending",
    "warning_list",
    "warning_list_table_0001|row_0002",
  ],
  [
    "0317120666",
    "P2",
    "ADD",
    "WR",
    "",
    "BHS_0317120666__PKT_001",
    "10",
    "CANH BAO MOI",
    "Mixed packet sample row",
    "pending",
    "",
    "",
  ],
];

function parseArgs(argv) {
  const args = {
    outputPath: DEFAULT_OUTPUT_PATH,
  };
  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    const value = argv[index + 1];
    if (token === "--output-path" && value) {
      args.outputPath = path.resolve(value);
      index += 1;
    }
  }
  return args;
}

function columnLabel(columnNumber) {
  let number = columnNumber;
  let label = "";
  while (number > 0) {
    const remainder = (number - 1) % 26;
    label = String.fromCharCode(65 + remainder) + label;
    number = Math.floor((number - 1) / 26);
  }
  return label;
}

function blankRows(columns, rowCount) {
  return Array.from({ length: rowCount }, () => Array(columns.length).fill(""));
}

function padMatrixRows(matrix) {
  const targetLength = matrix[0]?.length || 0;
  return matrix.map((row) => {
    const values = Array.isArray(row) ? [...row] : [];
    while (values.length < targetLength) values.push("");
    return values.slice(0, targetLength);
  });
}

function defaultColumnWidth(header) {
  const widths = {
    ma_so_dn: 120,
    hs_phase_code: 90,
    hs_lane_code: 90,
    hs_business_code: 110,
    hs_action_code: 120,
    action_type: 160,
    case_packet_ref: 220,
    queue_packet_ref: 180,
    bhs_mixture_mode: 180,
    action_sort_index: 90,
    tieu_de: 220,
    mo_ta: 240,
    violation_start_date_input: 125,
    violation_end_date_input: 125,
    violation_alert_date_input: 125,
    violation_term_days_input: 115,
    violation_alert_offset_days_input: 125,
    violation_start_date: 125,
    violation_end_date: 125,
    violation_alert_date: 125,
    violation_term_days_calc: 115,
    violation_alert_offset_days_calc: 125,
    warning_case_option_value: 120,
    warning_start_date: 120,
    warning_end_date: 120,
    warning_alert_date: 120,
    warning_reason_removal: 220,
    ly_do_canh_bao: 220,
    warning_source_violation: 180,
    can_cu_canh_bao: 180,
    warning_decision_violation: 180,
    noi_dung_quyet_dinh: 180,
    warning_received_violation: 180,
    noi_nhan: 180,
    text_input_source_type: 150,
    nguon_nhap_text: 150,
    text_input_source_ref: 240,
    tham_chieu_nguon_text: 240,
    text_input_capture_method: 170,
    cach_nhap_text: 170,
    text_input_capture_actor: 150,
    nguoi_nhap_text: 150,
    text_input_trace_ref: 170,
    ma_trace_nhap_text: 170,
    text_input_capture_note: 220,
    ghi_chu_nhap_text: 220,
    text_input_review_confirmed: 140,
    xac_nhan_review_text: 150,
    text_input_review_note: 220,
    ghi_chu_review_text: 220,
    text_input_review_ref: 170,
    ma_review_text: 170,
    text_input_review_actor: 150,
    nguoi_review_text: 150,
    text_input_review_method: 170,
    cach_review_text: 170,
    ma_vi_pham: 130,
    muc_do: 110,
    payload_note: 230,
    evidence_files: 260,
    evidence_files_by_row: 280,
    tai_lieu_theo_co_quan: 280,
    evidence_upload_mode: 150,
    evidence_packet_code: 150,
    evidence_group_role: 140,
    shared_evidence_ref: 170,
    pdf_policy: 140,
    requires_same_session: 120,
    execution_priority: 120,
    governance_status: 130,
    governance_note: 180,
    draft_status: 110,
    count_review_status: 130,
    reviewed_warning_count_current: 110,
    reviewed_violation_count_current: 110,
    reviewed_revocation_count_current: 110,
    expected_warning_count_after: 110,
    expected_violation_count_after: 110,
    expected_revocation_count_after: 110,
    target_table_code: 140,
    target_row_code: 180,
    target_portal_event_id: 150,
    target_title_match: 220,
  };
  return widths[header] || 140;
}

function applyHeaderFormat(range) {
  range.format = {
    fill: {
      type: "solid",
      color: { type: "theme", value: "accent1", transform: { darken: 10 } },
    },
    font: {
      name: "Calibri",
      size: 10,
      bold: true,
      color: "lt1",
    },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: "#CBD5E1" },
  };
}

function applyBodyFormat(range, { textOnly = false } = {}) {
  range.format = {
    font: { name: "Calibri", size: 9, color: "tx1" },
    verticalAlignment: "top",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: "#E5E7EB" },
  };
  if (textOnly) {
    range.format.numberFormat = TEXT_FORMAT;
  }
}

function markColumn(sheet, columnNumber, rowEnd, color) {
  const range = sheet.getRange(`${columnLabel(columnNumber)}2:${columnLabel(columnNumber)}${rowEnd}`);
  range.format.fill = { type: "solid", color };
}

function buildGuideSheet(workbook) {
  const sheet = workbook.worksheets.add("00_GUIDE");
  const matrix = GUIDE_ROWS;
  const endCol = "B";
  const endRow = matrix.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`));
  sheet.freezePanes.freezeRows(1);
  fullRange.getColumn(0).format.columnWidthPx = 160;
  fullRange.getColumn(1).format.columnWidthPx = 520;
  return sheet;
}

function buildInputQueueSheet(workbook) {
  const sheet = workbook.worksheets.add("INPUT_QUEUE");
  const matrix = [INPUT_COLUMNS, ...blankRows(INPUT_COLUMNS, INPUT_ROW_COUNT)];
  const endCol = columnLabel(INPUT_COLUMNS.length);
  const endRow = matrix.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  sheet.freezePanes.freezeColumns(6);

  for (let index = 0; index < INPUT_COLUMNS.length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = defaultColumnWidth(INPUT_COLUMNS[index]);
  }

  markColumn(sheet, 1, endRow, "#FFF8DB");
  markColumn(sheet, 2, endRow, "#E8F4FD");
  markColumn(sheet, 3, endRow, "#E8F4FD");
  markColumn(sheet, 4, endRow, "#E8F4FD");
  markColumn(sheet, 15, endRow, "#F5F3FF");
  markColumn(sheet, 13, endRow, "#FFF1F2");

  const colRange = (header) => {
    const index = INPUT_COLUMNS.indexOf(header);
    if (index < 0) return "";
    const col = columnLabel(index + 1);
    return `${col}2:${col}${endRow}`;
  };

  sheet.getRange(colRange("hs_phase_code")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["P2"] },
  };
  sheet.getRange(colRange("hs_lane_code")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["ADD", "DEL", "STAT"] },
  };
  sheet.getRange(colRange("hs_business_code")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["WR", "VIO", "REVO", "SRC", "LOCK", "UNLOCK"] },
  };
  sheet.getRange(colRange("hs_action_code")).dataValidation = {
    allowBlank: true,
    list: {
      inCellDropDown: true,
      source: [
        "ADD_WR",
        "DEL_WR",
        "ADD_VIO",
        "DEL_VIO",
        "ADD_REVO",
        "DEL_REVO",
        "ADD_SRC",
        "DEL_SRC",
        "STAT_LOCK",
        "STAT_UNLOCK",
      ],
    },
  };
  sheet.getRange(colRange("warning_case_option_value")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["13", "14", "24"] },
  };
  sheet.getRange(colRange("evidence_upload_mode")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["upload_initial", "add_file"] },
  };
  sheet.getRange(colRange("draft_status")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["draft", "reviewed"] },
  };
  sheet.getRange(colRange("count_review_status")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["not_required", "pending", "verified"] },
  };
  sheet.getRange(colRange("governance_status")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["draft", "not_reviewed", "approved", "rejected", "auto_approved"] },
  };
  sheet.getRange(colRange("text_input_review_confirmed")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["checked", "unchecked"] },
  };
  sheet.getRange(colRange("xac_nhan_review_text")).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["checked", "unchecked"] },
  };

  return sheet;
}

function buildAnnotatedHeader(fieldKey) {
  const hint = LOCKED_PORTAL_HINTS[fieldKey] || "QueueField";
  return `${fieldKey}__${hint}`;
}

function buildActionLockedSheet(workbook, sheetDef) {
  const fieldKeys = sheetDef.fieldKeys || [];
  if (!fieldKeys.length) return null;
  const headers = fieldKeys.map((fieldKey) => buildAnnotatedHeader(fieldKey));
  const sheet = workbook.worksheets.add(sheetDef.sheetName);
  const matrix = [headers, ...blankRows(headers, INPUT_ROW_COUNT)];
  const endCol = columnLabel(headers.length);
  const endRow = matrix.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  sheet.freezePanes.freezeColumns(Math.min(5, headers.length));

  for (let index = 0; index < fieldKeys.length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = defaultColumnWidth(fieldKeys[index]);
  }

  const requiredSet = new Set(sheetDef.requiredFields || []);
  for (let index = 0; index < fieldKeys.length; index += 1) {
    const fieldKey = fieldKeys[index];
    if (requiredSet.has(fieldKey)) {
      markColumn(sheet, index + 1, endRow, "#FFF1F2");
    }
  }

  const colRange = (fieldKey) => {
    const index = fieldKeys.indexOf(fieldKey);
    if (index < 0) return "";
    const col = columnLabel(index + 1);
    return `${col}2:${col}${endRow}`;
  };
  const setListValidation = (fieldKey, source) => {
    const range = colRange(fieldKey);
    if (!range) return;
    sheet.getRange(range).dataValidation = {
      allowBlank: true,
      list: { inCellDropDown: true, source },
    };
  };
  setListValidation("hs_phase_code", ["P2"]);
  setListValidation("hs_lane_code", [sheetDef.laneCode || "ADD"]);
  setListValidation("hs_business_code", [sheetDef.businessCode || "WR"]);
  setListValidation("hs_action_code", [sheetDef.actionCode || "ADD_WR"]);
  setListValidation(
    "warning_case_option_value",
    sheetDef.optionValue ? [sheetDef.optionValue] : ["13", "14", "24"],
  );
  setListValidation("evidence_upload_mode", ["upload_initial", "add_file"]);
  setListValidation("draft_status", ["draft", "reviewed"]);
  setListValidation("count_review_status", ["pending", "verified"]);
  setListValidation("governance_status", [
    "draft",
    "not_reviewed",
    "approved",
    "rejected",
    "auto_approved",
  ]);
  setListValidation("text_input_review_confirmed", ["checked", "unchecked"]);
  return sheet;
}

function buildLockedInputGuideSheet(workbook) {
  const rows = [
    [
      "sheet_name",
      "lane_code",
      "business_code",
      "action_code",
      "option_value",
      "runner_sheet_name",
      "note",
    ],
    ...ACTION_LOCKED_SHEET_DEFS.map((item) => [
      item.sheetName,
      item.laneCode,
      item.businessCode,
      item.actionCode,
      item.optionValue || "",
      item.sheetName,
      item.note || "Use this sheet directly with --sheet-name. Fields are action-locked.",
    ]),
  ];
  const sheet = workbook.worksheets.add("09_ADD_WR_LOCKED_GUIDE");
  const endCol = columnLabel(rows[0].length);
  const endRow = rows.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = rows;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  [170, 95, 110, 140, 110, 170, 380].forEach((width, index) => {
    fullRange.getColumn(index).format.columnWidthPx = width;
  });
  return sheet;
}

function buildCodebookSheet(workbook) {
  const sheet = workbook.worksheets.add("02_CODEBOOK");
  const endCol = columnLabel(CODEBOOK_ROWS[0].length);
  const endRow = CODEBOOK_ROWS.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = CODEBOOK_ROWS;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  [90, 90, 120, 130, 210, 210].forEach((width, index) => {
    fullRange.getColumn(index).format.columnWidthPx = width;
  });
  return sheet;
}

function buildExampleSheet(workbook) {
  const sheet = workbook.worksheets.add("03_EXAMPLES");
  const matrix = padMatrixRows(EXAMPLE_ROWS);
  const endCol = columnLabel(matrix[0].length);
  const endRow = matrix.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  for (let index = 0; index < matrix[0].length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = 180;
  }
  return sheet;
}

function buildAddFieldMatrixSheet(workbook) {
  const sheet = workbook.worksheets.add("05_ADD_FIELDS");
  const endCol = columnLabel(ADD_FIELD_MATRIX_ROWS[0].length);
  const endRow = ADD_FIELD_MATRIX_ROWS.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = ADD_FIELD_MATRIX_ROWS;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  [110, 180, 180, 360, 300, 330].forEach((width, index) => {
    fullRange.getColumn(index).format.columnWidthPx = width;
  });
  return sheet;
}

function buildSourcePasteSheet(workbook) {
  const sheet = workbook.worksheets.add("04_SOURCE_PASTE");
  const headers = Array.from({ length: SOURCE_PASTE_COLS }, (_, index) => `paste_${String(index + 1).padStart(2, "0")}`);
  const matrix = [
    headers,
    ...blankRows(headers, SOURCE_PASTE_ROWS),
  ];
  const endCol = columnLabel(headers.length);
  const endRow = matrix.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  for (let index = 0; index < headers.length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = 150;
  }
  return sheet;
}

async function verifyWorkbook(workbook) {
  const inspectPreview = await workbook.inspect({
    kind: "table",
    range: "INPUT_QUEUE!A1:J8",
    include: "values",
    tableMaxRows: 8,
    tableMaxCols: 10,
  });

  const renderTargets = [
    { sheetName: "00_GUIDE", range: "A1:B12" },
    { sheetName: "INPUT_QUEUE", range: "A1:J8" },
    { sheetName: "02_CODEBOOK", range: "A1:F8" },
    { sheetName: "03_EXAMPLES", range: "A1:J8" },
    { sheetName: "05_ADD_FIELDS", range: "A1:F6" },
    { sheetName: "06_ADD_WR_OPT13", range: "A1:L8" },
    { sheetName: "07_ADD_WR_OPT14", range: "A1:K8" },
    { sheetName: "08_ADD_WR_OPT24", range: "A1:K8" },
    { sheetName: "09_ADD_WR_LOCKED_GUIDE", range: "A1:G10" },
    { sheetName: "10_ADD_VIO", range: "A1:AK8" },
    { sheetName: "11_ADD_REVO", range: "A1:M8" },
    { sheetName: "12_DEL_WR", range: "A1:M8" },
    { sheetName: "13_DEL_VIO", range: "A1:M8" },
    { sheetName: "14_DEL_REVO", range: "A1:M8" },
  ];
  for (const target of renderTargets) {
    const { sheetName, range } = target;
    await workbook.render({ sheetName, range, scale: 1 });
  }

  return { preview: inspectPreview.ndjson };
}

function findProjectPython() {
  const candidates = [
    path.join(__dirname, "venv", "Scripts", "python.exe"),
    path.join(__dirname, ".venv", "Scripts", "python.exe"),
    "python",
    "py",
  ];
  for (const candidate of candidates) {
    if (candidate === "python" || candidate === "py") {
      return candidate;
    }
    if (fsSync.existsSync(candidate)) {
      return candidate;
    }
  }
  return "python";
}

function applyWorkbookPostprocess(outputPath) {
  const python = findProjectPython();
  const helperPath = path.join(__dirname, "apply_vio_date_planner_to_workbook.py");
  const result = spawnSync(python, [helperPath, "--workbook", outputPath], {
    cwd: __dirname,
    encoding: "utf-8",
  });
  if (result.status !== 0) {
    throw new Error(
      `Workbook postprocess failed: ${result.stderr || result.stdout || "unknown error"}`,
    );
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const workbook = Workbook.create();
  buildGuideSheet(workbook);
  buildInputQueueSheet(workbook);
  buildCodebookSheet(workbook);
  buildExampleSheet(workbook);
  buildSourcePasteSheet(workbook);
  buildAddFieldMatrixSheet(workbook);
  ACTION_LOCKED_SHEET_DEFS.forEach((sheetDef) => {
    buildActionLockedSheet(workbook, sheetDef);
  });
  buildLockedInputGuideSheet(workbook);
  const verification = await verifyWorkbook(workbook);

  await fs.mkdir(path.dirname(args.outputPath), { recursive: true });
  const xlsx = await SpreadsheetFile.exportXlsx(workbook);
  await xlsx.save(args.outputPath);
  applyWorkbookPostprocess(args.outputPath);
  process.stdout.write(
    `${JSON.stringify(
      {
        output_path: args.outputPath,
        sheet_names: [
          "00_GUIDE",
          "INPUT_QUEUE",
          "02_CODEBOOK",
          "03_EXAMPLES",
          "04_SOURCE_PASTE",
          "05_ADD_FIELDS",
          "06_ADD_WR_OPT13",
          "07_ADD_WR_OPT14",
          "08_ADD_WR_OPT24",
          "09_ADD_WR_LOCKED_GUIDE",
          "10_ADD_VIO",
          "11_ADD_REVO",
          "12_DEL_WR",
          "13_DEL_VIO",
          "14_DEL_REVO",
        ],
        verification,
      },
      null,
      2,
    )}\n`,
  );
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`);
  process.exitCode = 1;
});
