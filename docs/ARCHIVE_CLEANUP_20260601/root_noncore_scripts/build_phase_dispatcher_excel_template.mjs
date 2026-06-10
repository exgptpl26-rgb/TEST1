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
  "phase_dispatcher_template.xlsx",
);
const TEXT_FORMAT = "@";
const INPUT_ROW_COUNT = 150;
const SOURCE_PASTE_COLS = 14;
const SOURCE_PASTE_ROWS = 90;

const INPUT_COLUMNS = [
  "ma_so_dn",
  "hs_phase_code",
  "hs_lane_code",
  "hs_business_code",
  "hs_action_code",
  "source_row_ref",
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
  "export_formats",
  "export_output_dir",
  "export_mode",
  "export_run_ref",
  "export_output_name",
  "route_note",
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
];

const GUIDE_ROWS = [
  ["Section", "Guide"],
  ["Workbook scope", "Use one workbook to route mixed Phase 1 scrape, Phase 2 submit queue, and Phase 3 export requests."],
  ["Main sheet", "Fill only sheet INPUT_QUEUE when you want the dispatcher to process data."],
  ["Phase selector", "Use hs_phase_code = P1 for scrape, P2 for submit queue, P3 for export. Blank phase can be inferred, but explicit phase is safer."],
  ["P1 meaning", "P1 = scrape latest enterprise information from portal into runtime + SQLite."],
  ["P2 meaning", "P2 = queue add/remove/status actions into SQLite draft/review lanes. This template keeps the same Phase 2 fields you already use."],
  ["P2.1 ADD quick rule", "ADD_WR needs title + 6 count fields. ADD_VIO and ADD_REVO need title + description + 6 count fields. ADD_SRC needs payload_note or extra fields only."],
  ["P3 meaning", "P3 = build export files such as xlsx/csv/docx/png from SQLite current data."],
  ["Mixed workbook rule", "One workbook can contain P1 + P2 + P3 rows together. Dispatcher always runs in safe order: P1 -> P2 -> P3."],
  ["P1 minimum fields", "For P1 rows, usually only ma_so_dn + hs_phase_code = P1 are needed."],
  ["P2 minimum fields", "For P2 rows, fill hs_phase_code + hs_lane_code + hs_business_code or hs_action_code, then the usual Phase 2 payload fields."],
  ["P2 ADD note", "Use WR/VIO/REVO as core add lanes. Keep SRC optional until the portal source screen is confirmed."],
  ["P2 ADD_VIO date planner", "For ADD_VIO, direct input dates take priority. If end/alert dates are blank, workbook can derive them from day-offset inputs."],
  ["P2 ADD_WR reason/basis", "For ADD_WR, you can fill warning_reason_removal + warning_source_violation, or use alias columns ly_do_canh_bao + can_cu_canh_bao."],
  ["P2 text trace", "For each WR row, fill optional text trace metadata: nguon_nhap_text, tham_chieu_nguon_text, cach_nhap_text, nguoi_nhap_text, ma_trace_nhap_text."],
  ["P2 mandatory review gate", "If a P2 row has text input, you must tick text_input_review_confirmed (or xac_nhan_review_text) = checked. Otherwise queue validation is blocked."],
  ["P2 evidence by row", "Use evidence_files_by_row (or alias tai_lieu_theo_co_quan) for multi-agency mapping: ATTACH_1792=>path1|path2 ;; ATTACH_1794=>path3."],
  ["P3 minimum fields", "For P3 rows, fill hs_phase_code = P3 and optionally export_formats, export_output_dir, export_mode, export_run_ref, export_output_name."],
  ["Preflight rule", "Dispatcher now validates P2 and P3 rows before calling sub-runners. Invalid rows are blocked early into dispatch_dead_letters.csv."],
  ["Phase trace", "Dispatcher writes routed_inputs, dispatch_routes.jsonl, phase_commands.jsonl, summary.json, run_manifest.json, and RUN_INDEX.md."],
  ["Safety rule", "SQLite backup runs automatically before routed P1/P2 execution unless skip-backup is explicitly requested."],
  ["Scratch area", "Use sheet 04_SOURCE_PASTE as a temporary copy/paste area before moving clean values into INPUT_QUEUE."],
];

const PHASE_CODEBOOK_ROWS = [
  ["hs_phase_code", "Meaning", "Root -> Branch -> Leaf meaning", "Typical user action"],
  ["P1", "Scrape latest portal information", "ROOT workbook -> BRANCH P1 -> LEAF one ma_so_dn lookup row", "Collect latest enterprise profile/state"],
  ["P2", "Queue submit/review action", "ROOT workbook -> BRANCH P2 -> LEAF one action row", "Add/Remove WR VIO REVO or status action"],
  ["P3", "Export office/report file", "ROOT workbook -> BRANCH P3 -> LEAF one export request row", "Build xlsx/csv/docx/png output"],
];

const PHASE2_CODEBOOK_ROWS = [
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

const P3_CODEBOOK_ROWS = [
  ["Field", "Meaning", "Example"],
  ["export_formats", "Requested output extensions separated by comma", "xlsx or xlsx,csv"],
  ["export_output_dir", "Optional user-selected output folder", "export_files"],
  ["export_mode", "append rebuilds latest grouped workbook; new builds a new run-targeted workbook", "append"],
  ["export_run_ref", "Optional run_ref when export_mode = new", "20260515T125902Z_portal_bulk_lookup"],
  ["export_output_name", "Optional fixed file name", "20.05.26.phase-3-enterprise-data-grouped.xlsx"],
];

const EXAMPLE_ROWS = [
  INPUT_COLUMNS,
  [
    "0317120666",
    "P1",
    "",
    "",
    "",
    "ROOT-SCRAPE-001",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "Scrape latest current state before any queue action",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "P1 example",
  ],
  [
    "0314304626",
    "P2",
    "ADD",
    "REVO",
    "ADD_REVO",
    "ROOT-SUBMIT-001",
    "BHS_0314304626__PKT_001",
    "",
    "mixed",
    "10",
    "Quyet dinh thu hoi test draft",
    "Draft queue action from mixed dispatcher workbook",
    "",
    "",
    "Review before approval",
    "evidence/sample.pdf",
    "",
    "",
    "",
    "per_action",
    "",
    "normal",
    "draft",
    "Review note",
    "draft",
    "pending",
    "5",
    "9",
    "0",
    "5",
    "9",
    "1",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "P2 example",
  ],
  [
    "",
    "P3",
    "",
    "",
    "",
    "ROOT-EXPORT-001",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "Build grouped export after scrape/queue review",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "",
    "xlsx,csv",
    "export_files",
    "append",
    "",
    "20.05.26.phase-3-enterprise-data-grouped.xlsx",
    "P3 example",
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
    source_row_ref: 160,
    case_packet_ref: 220,
    queue_packet_ref: 180,
    bhs_mixture_mode: 130,
    action_sort_index: 90,
    tieu_de: 220,
    mo_ta: 260,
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
    pdf_policy: 130,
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
    export_formats: 140,
    export_output_dir: 220,
    export_mode: 120,
    export_run_ref: 220,
    export_output_name: 240,
    route_note: 220,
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
  };
  return widths[header] || 150;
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
  fullRange.getColumn(0).format.columnWidthPx = 170;
  fullRange.getColumn(1).format.columnWidthPx = 600;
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
  markColumn(sheet, 37, endRow, "#ECFDF5");
  markColumn(sheet, 38, endRow, "#ECFDF5");
  markColumn(sheet, 39, endRow, "#ECFDF5");
  markColumn(sheet, 40, endRow, "#ECFDF5");
  markColumn(sheet, 41, endRow, "#ECFDF5");
  const colRange = (header) => {
    const index = INPUT_COLUMNS.indexOf(header);
    if (index < 0) return "";
    const col = columnLabel(index + 1);
    return `${col}2:${col}${endRow}`;
  };

  sheet.getRange(`B2:B${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["P1", "P2", "P3"] },
  };
  sheet.getRange(`C2:C${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["ADD", "DEL", "STAT"] },
  };
  sheet.getRange(`D2:D${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["WR", "VIO", "REVO", "SRC", "LOCK", "UNLOCK"] },
  };
  sheet.getRange(`E2:E${endRow}`).dataValidation = {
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
  sheet.getRange(`W2:W${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["draft", "reviewed"] },
  };
  sheet.getRange(`X2:X${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["not_required", "pending", "verified"] },
  };
  sheet.getRange(`V2:V${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["draft", "not_reviewed", "approved", "rejected", "auto_approved"] },
  };
  sheet.getRange(`AM2:AM${endRow}`).dataValidation = {
    allowBlank: true,
    list: { inCellDropDown: true, source: ["append", "new"] },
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

function buildCodebookSheet(workbook) {
  const sheet = workbook.worksheets.add("02_CODEBOOK");

  const phaseEndCol = columnLabel(PHASE_CODEBOOK_ROWS[0].length);
  const phaseEndRow = PHASE_CODEBOOK_ROWS.length;
  const phaseRange = sheet.getRange(`A1:${phaseEndCol}${phaseEndRow}`);
  phaseRange.values = PHASE_CODEBOOK_ROWS;
  applyHeaderFormat(sheet.getRange(`A1:${phaseEndCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${phaseEndCol}${phaseEndRow}`), { textOnly: true });

  const p2StartRow = phaseEndRow + 3;
  const p2EndCol = columnLabel(PHASE2_CODEBOOK_ROWS[0].length);
  const p2EndRow = p2StartRow + PHASE2_CODEBOOK_ROWS.length - 1;
  const p2Range = sheet.getRange(`A${p2StartRow}:${p2EndCol}${p2EndRow}`);
  p2Range.values = PHASE2_CODEBOOK_ROWS;
  applyHeaderFormat(sheet.getRange(`A${p2StartRow}:${p2EndCol}${p2StartRow}`));
  applyBodyFormat(sheet.getRange(`A${p2StartRow + 1}:${p2EndCol}${p2EndRow}`), { textOnly: true });

  const p3StartRow = p2EndRow + 3;
  const p3EndCol = columnLabel(P3_CODEBOOK_ROWS[0].length);
  const p3EndRow = p3StartRow + P3_CODEBOOK_ROWS.length - 1;
  const p3Range = sheet.getRange(`A${p3StartRow}:${p3EndCol}${p3EndRow}`);
  p3Range.values = P3_CODEBOOK_ROWS;
  applyHeaderFormat(sheet.getRange(`A${p3StartRow}:${p3EndCol}${p3StartRow}`));
  applyBodyFormat(sheet.getRange(`A${p3StartRow + 1}:${p3EndCol}${p3EndRow}`), { textOnly: true });

  sheet.freezePanes.freezeRows(1);
  const fullWidthRange = sheet.getRange(`A1:F${p3EndRow}`);
  [90, 220, 320, 260, 220, 220].forEach((width, index) => {
    fullWidthRange.getColumn(index).format.columnWidthPx = width;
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
  sheet.freezePanes.freezeColumns(6);
  for (let index = 0; index < matrix[0].length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = defaultColumnWidth(matrix[0][index]);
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
  const matrix = [headers, ...blankRows(headers, SOURCE_PASTE_ROWS)];
  const endCol = columnLabel(headers.length);
  const endRow = matrix.length;
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;
  applyHeaderFormat(sheet.getRange(`A1:${endCol}1`));
  applyBodyFormat(sheet.getRange(`A2:${endCol}${endRow}`), { textOnly: true });
  sheet.freezePanes.freezeRows(1);
  for (let index = 0; index < headers.length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = 160;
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
