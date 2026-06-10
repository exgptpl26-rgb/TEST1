import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { execFileSync } from "node:child_process";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const EXPORT_USER_CONFIG_PATH = path.join(__dirname, "config", "export", "export_user_config.json");

const DEFAULT_EXPORT_USER_CONFIG = {
  paths: {
    default_output_dir: "export_files",
  },
  naming: {
    append_workbook_name: "{date_prefix}.phase-3-enterprise-data-grouped.xlsx",
    new_workbook_name_with_run_ref: "{date_prefix}.phase-3-enterprise-data-grouped-{run_ref}.xlsx",
    new_workbook_name_without_run_ref: "{date_prefix}.phase-3-enterprise-data-grouped.xlsx",
  },
  excel: {
    include_search_index: true,
    search_index_max_text_chars: 600,
    freeze_overview_until_short_name: true,
    uniform_font_family: "Calibri",
    uniform_font_size: 9,
  },
};

const ARTIFACT_TOOL_RELATIVE_PATH = path.join(
  "node_modules",
  "@oai",
  "artifact-tool",
  "dist",
  "artifact_tool.mjs",
);

async function fileExists(filePath) {
  try {
    await fs.access(filePath);
    return true;
  } catch {
    return false;
  }
}

function resolveArtifactToolCandidatePaths() {
  const candidates = [];
  const seen = new Set();
  const add = (value) => {
    const normalized = String(value || "").trim();
    if (!normalized || seen.has(normalized)) {
      return;
    }
    seen.add(normalized);
    candidates.push(normalized);
  };

  add(path.join(__dirname, ARTIFACT_TOOL_RELATIVE_PATH));

  const execBased = path.resolve(path.dirname(process.execPath || ""), "..", ARTIFACT_TOOL_RELATIVE_PATH);
  add(execBased);

  const userProfile = process.env.USERPROFILE || process.env.HOME || "";
  if (userProfile) {
    add(
      path.join(
        userProfile,
        ".cache",
        "codex-runtimes",
        "codex-primary-runtime",
        "dependencies",
        "node",
        ARTIFACT_TOOL_RELATIVE_PATH,
      ),
    );
  }

  const explicitPath = process.env.ARTIFACT_TOOL_MODULE_PATH || "";
  if (explicitPath) {
    add(path.resolve(explicitPath));
  }

  return candidates;
}

function isArtifactToolModule(moduleValue) {
  return Boolean(moduleValue?.Workbook && moduleValue?.SpreadsheetFile);
}

async function loadArtifactToolModule() {
  const attempts = [];

  try {
    const moduleValue = await import("@oai/artifact-tool");
    if (isArtifactToolModule(moduleValue)) {
      return { moduleValue, source: "@oai/artifact-tool" };
    }
    attempts.push("@oai/artifact-tool returned unexpected exports");
  } catch (error) {
    attempts.push(`@oai/artifact-tool import failed: ${String(error?.message || error)}`);
  }

  for (const candidatePath of resolveArtifactToolCandidatePaths()) {
    const absolutePath = path.resolve(candidatePath);
    if (!(await fileExists(absolutePath))) {
      attempts.push(`missing candidate path: ${absolutePath}`);
      continue;
    }
    try {
      const moduleUrl = pathToFileURL(absolutePath).href;
      const moduleValue = await import(moduleUrl);
      if (isArtifactToolModule(moduleValue)) {
        return { moduleValue, source: absolutePath };
      }
      attempts.push(`invalid module exports: ${absolutePath}`);
    } catch (error) {
      attempts.push(`failed candidate path ${absolutePath}: ${String(error?.message || error)}`);
    }
  }

  throw new Error(
    `Cannot load artifact runtime @oai/artifact-tool. Attempts: ${attempts.join(" | ")}`,
  );
}

function mergeObjects(base, override) {
  const merged = { ...base };
  for (const [key, value] of Object.entries(override || {})) {
    if (
      value &&
      typeof value === "object" &&
      !Array.isArray(value) &&
      merged[key] &&
      typeof merged[key] === "object" &&
      !Array.isArray(merged[key])
    ) {
      merged[key] = mergeObjects(merged[key], value);
    } else {
      merged[key] = value;
    }
  }
  return merged;
}

async function loadExportUserConfig() {
  try {
    const raw = await fs.readFile(EXPORT_USER_CONFIG_PATH, "utf8");
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return DEFAULT_EXPORT_USER_CONFIG;
    }
    return mergeObjects(DEFAULT_EXPORT_USER_CONFIG, parsed);
  } catch {
    return DEFAULT_EXPORT_USER_CONFIG;
  }
}

function parseArgs(argv) {
  const args = {
    dbPath: path.join(__dirname, "data", "business_violation.sqlite"),
    dataScript: path.join(__dirname, "export_enterprise_only_data.py"),
    filterScript: path.join(__dirname, "apply_excel_filters.py"),
    outputDir: "",
    pythonPath: "",
    runRef: "",
    exportMode: "new",
    outputName: "",
  };

  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    const value = argv[index + 1];
    if (token === "--db-path" && value) {
      args.dbPath = path.resolve(value);
      index += 1;
    } else if (token === "--data-script" && value) {
      args.dataScript = path.resolve(value);
      index += 1;
    } else if (token === "--filter-script" && value) {
      args.filterScript = path.resolve(value);
      index += 1;
    } else if (token === "--output-dir" && value) {
      args.outputDir = path.resolve(value);
      index += 1;
    } else if (token === "--python-path" && value) {
      args.pythonPath = path.resolve(value);
      index += 1;
    } else if (token === "--run-ref" && value) {
      args.runRef = value;
      index += 1;
    } else if (token === "--export-mode" && value) {
      args.exportMode = value;
      index += 1;
    } else if (token === "--output-name" && value) {
      args.outputName = value;
      index += 1;
    }
  }

  return args;
}

function currentDatePrefix() {
  const now = new Date();
  const dd = String(now.getDate()).padStart(2, "0");
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const yy = String(now.getFullYear()).slice(-2);
  return `${dd}.${mm}.${yy}`;
}

function timestampTag() {
  return new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

function renderNamePattern(pattern, { datePrefix, runRef }) {
  return String(pattern || "")
    .replaceAll("{date_prefix}", datePrefix)
    .replaceAll("{run_ref}", runRef || "");
}

function makeOutputName(exportConfig, runRef, explicitName = "", exportMode = "new") {
  if (explicitName) {
    return explicitName;
  }
  const prefix = currentDatePrefix();
  const naming = exportConfig.naming || {};
  if (exportMode === "append") {
    return renderNamePattern(naming.append_workbook_name, { datePrefix: prefix, runRef });
  }
  if (runRef) {
    return renderNamePattern(naming.new_workbook_name_with_run_ref, {
      datePrefix: prefix,
      runRef,
    });
  }
  return renderNamePattern(naming.new_workbook_name_without_run_ref, {
    datePrefix: prefix,
    runRef,
  });
}

function withNameSuffix(filePath, suffix) {
  const ext = path.extname(filePath);
  const stem = path.basename(filePath, ext);
  return path.join(path.dirname(filePath), `${stem}-${suffix}${ext}`);
}

async function pathExists(filePath) {
  try {
    await fs.access(filePath);
    return true;
  } catch {
    return false;
  }
}

async function resolveOutputPath({ outputDir, outputName, exportMode }) {
  const requestedPath = path.join(outputDir, outputName);
  if (exportMode !== "new") {
    return { requestedPath, outputPath: requestedPath };
  }
  if (!(await pathExists(requestedPath))) {
    return { requestedPath, outputPath: requestedPath };
  }
  return {
    requestedPath,
    outputPath: withNameSuffix(requestedPath, `new-${timestampTag()}`),
  };
}

async function saveWorkbookFile(xlsx, outputPath, exportMode) {
  try {
    await xlsx.save(outputPath);
    return outputPath;
  } catch (error) {
    if (!["EBUSY", "EPERM"].includes(error?.code || "")) {
      throw error;
    }
    const fallbackPath = withNameSuffix(outputPath, `${exportMode}-${timestampTag()}`);
    await xlsx.save(fallbackPath);
    return fallbackPath;
  }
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

function normalizeText(value) {
  return String(value || "")
    .replaceAll("đ", "d")
    .replaceAll("Đ", "D")
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

function longestVisibleLineLength(value) {
  return String(value || "")
    .split(/\r?\n/)
    .reduce((maxLength, line) => Math.max(maxLength, String(line || "").trim().length), 0);
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function isEnterpriseOverviewSheet(sheetName) {
  return sheetName === "01_Ho_so_doanh_nghiep";
}

function isSearchIndexSheet(sheetName) {
  return sheetName === "00_Tim_kiem";
}

function compactCellValue(value) {
  return String(value ?? "")
    .replace(/\s+/g, " ")
    .trim();
}

function truncateText(value, maxChars) {
  const text = compactCellValue(value);
  if (!maxChars || text.length <= maxChars) {
    return text;
  }
  return `${text.slice(0, Math.max(maxChars - 3, 0)).trim()}...`;
}

function findRowValueByHeader(row, columns, matchers) {
  for (const column of columns) {
    const key = normalizeText(column).replace(/[^a-z0-9]+/g, "");
    if (matchers.some((matcher) => matcher(key))) {
      const value = compactCellValue(row?.[column]);
      if (value) {
        return value;
      }
    }
  }
  return "";
}

function buildSearchText(row, columns, maxChars) {
  const parts = [];
  for (const column of columns) {
    const value = compactCellValue(row?.[column]);
    if (value) {
      parts.push(`${compactCellValue(column)}: ${value}`);
    }
  }
  return truncateText(parts.join(" | "), maxChars);
}

function buildSearchIndexSheetSpec(sheetSpecs, exportConfig) {
  if (exportConfig?.excel?.include_search_index === false) {
    return null;
  }

  const maxChars = Number(exportConfig?.excel?.search_index_max_text_chars || 600);
  const columns = [
    "STT",
    "Ma so doanh nghiep (Enterprise registration code)",
    "Ten doanh nghiep (Enterprise name)",
    "Trang thai/Tinh trang (Status)",
    "Sheet nguon (Source sheet)",
    "Dong nguon (Source row)",
    "Mo dong nguon (Open source row)",
    "Noi dung tim kiem (Search text)",
  ];
  const rows = [];

  for (const sheetSpec of sheetSpecs || []) {
    if (!sheetSpec?.sheet_name || isSearchIndexSheet(sheetSpec.sheet_name)) {
      continue;
    }
    const sourceColumns = sheetSpec.columns || [];
    const sourceRows = sheetSpec.rows || [];
    const sourceHeaderLayout = buildHeaderLayout(sheetSpec.sheet_name, sourceColumns);

    for (let rowIndex = 0; rowIndex < sourceRows.length; rowIndex += 1) {
      const row = sourceRows[rowIndex] || {};
      const sourceRowNumber = sourceHeaderLayout.dataStartRow + rowIndex;
      const msdn = findRowValueByHeader(row, sourceColumns, [
        (key) => key.includes("masodoanhnghiep"),
        (key) => key.includes("enterpriseregistrationcode"),
      ]);
      const enterpriseName = findRowValueByHeader(row, sourceColumns, [
        (key) => key.includes("tendoanhnghiep") && !key.includes("viettat"),
        (key) => key.includes("enterprisename") && !key.includes("shortname"),
      ]);
      const status = findRowValueByHeader(row, sourceColumns, [
        (key) => key.includes("trangthai"),
        (key) => key.includes("tinhtrang"),
        (key) => key.includes("status"),
      ]);
      const searchText = buildSearchText(row, sourceColumns, maxChars);
      if (!searchText && !msdn && !enterpriseName && !status) {
        continue;
      }
      rows.push({
        [columns[0]]: String(rows.length + 1),
        [columns[1]]: msdn,
        [columns[2]]: enterpriseName,
        [columns[3]]: status,
        [columns[4]]: sheetSpec.sheet_name,
        [columns[5]]: String(sourceRowNumber),
        [columns[6]]: "Open",
        [columns[7]]: searchText,
      });
    }
  }

  return {
    sheet_name: "00_Tim_kiem",
    columns,
    rows,
  };
}

function widthForColumn(headerLabel, dataRows, columnKey) {
  const text = normalizeText(headerLabel);
  const contentLength = dataRows.reduce((maxLength, row) => {
    return Math.max(maxLength, longestVisibleLineLength(row?.[columnKey] ?? ""));
  }, longestVisibleLineLength(headerLabel));

  let minWidth = 80;
  let maxWidth = 170;
  if (text.includes("ly do") || text.includes("ghi chu") || text.includes("message")) {
    minWidth = 170;
    maxWidth = 280;
  } else if (text.includes("dia chi")) {
    minWidth = 160;
    maxWidth = 260;
  } else if (text.includes("need review") || text.includes("summary")) {
    minWidth = 150;
    maxWidth = 260;
  } else if (
    text === "warning" ||
    text === "violation" ||
    text === "revocation" ||
    text.includes("theo doi chi tiet")
  ) {
    minWidth = 100;
    maxWidth = 145;
  } else if (
    text.includes("ten doanh nghiep") ||
    text.includes("tieu de") ||
    text.includes("ho so nguon")
  ) {
    minWidth = 140;
    maxWidth = 230;
  } else if (
    text.includes("trang thai") ||
    text.includes("nguoi") ||
    text.includes("loai hinh")
  ) {
    minWidth = 120;
    maxWidth = 180;
  } else if (text.includes("ngay") || text.includes("ma so") || text.includes("ma ")) {
    minWidth = 95;
    maxWidth = 135;
  } else if (text.includes("stt") || text.includes("no.")) {
    minWidth = 60;
    maxWidth = 70;
  }

  const estimatedWidth = 28 + Math.min(contentLength, 48) * 6;
  return clamp(estimatedWidth, minWidth, maxWidth);
}

function groupFill(groupIndex) {
  return groupIndex % 2 === 0
    ? { type: "solid", color: "#F7FBFF" }
    : { type: "solid", color: "#FFF9F0" };
}

function applyEnterpriseGrouping(
  sheet,
  columns,
  dataRows,
  endCol,
  endRow,
  dataStartRow,
  bodyFontSize,
  exportConfig,
) {
  if (!dataRows.length) {
    return;
  }

  const msdnIndex = columns.findIndex(
    (column) =>
      normalizeText(column).startsWith(normalizeText("Mã số doanh nghiệp")) ||
      normalizeText(column).includes("enterprise registration code"),
  );
  if (msdnIndex === -1) {
    return;
  }

  let currentMsdn = null;
  let currentGroupIndex = -1;

  for (let rowOffset = 0; rowOffset < dataRows.length; rowOffset += 1) {
    const rowNumber = rowOffset + dataStartRow;
    const rowMsdn = dataRows[rowOffset][columns[msdnIndex]] ?? "";
    if (rowMsdn !== currentMsdn) {
      currentMsdn = rowMsdn;
      currentGroupIndex += 1;
    }

    const rowRange = sheet.getRange(`A${rowNumber}:${endCol}${rowNumber}`);
    rowRange.format.fill = groupFill(currentGroupIndex);
    rowRange.format.borders = { preset: "outside", style: "thin", color: "#E5E7EB" };

    if (rowOffset === 0 || rowMsdn !== dataRows[rowOffset - 1][columns[msdnIndex]]) {
      rowRange.format.borders.getItem("EdgeTop").style = "medium";
      rowRange.format.borders.getItem("EdgeTop").color = "#365F91";
      const identityRange = sheet.getRange(
        `A${rowNumber}:${columnLabel(Math.min(columns.length, 8))}${rowNumber}`,
      );
      identityRange.format.font = {
        name: uniformFontFamily(exportConfig),
        size: bodyFontSize,
        color: "tx1",
        bold: true,
      };
    }
  }

  const identityBlock = sheet.getRange(`A${dataStartRow}:D${endRow}`);
  identityBlock.format.horizontalAlignment = "left";
}

function reviewValueNeedsAttention(reviewValue) {
  const countMatches = [...String(reviewValue || "").matchAll(/:\s*(\d+)/g)];
  if (countMatches.length) {
    return countMatches.some((match) => Number.parseInt(match[1], 10) > 0);
  }
  const normalizedReviewValue = normalizeText(reviewValue);
  return (
    normalizedReviewValue.includes("need review") ||
    normalizedReviewValue.startsWith(normalizeText("Cần xem lại"))
  );
}

function applyNeedReviewFormatting(sheet, columns, dataRows, dataStartRow, bodyFontSize, exportConfig) {
  const reviewIndex = columns.findIndex((column) => {
    const text = normalizeText(column);
    return text.includes("need review") || text.includes("cot theo doi");
  });
  if (reviewIndex === -1) {
    return;
  }

  for (let rowOffset = 0; rowOffset < dataRows.length; rowOffset += 1) {
    const rowNumber = rowOffset + dataStartRow;
    const cellAddress = `${columnLabel(reviewIndex + 1)}${rowNumber}`;
    const cell = sheet.getRange(cellAddress);
    const reviewValue = String(dataRows[rowOffset][columns[reviewIndex]] || "");
    const needsReview = reviewValueNeedsAttention(reviewValue);
    const reviewFontSize = uniformFontSize(exportConfig);

    cell.format = {
      fill: {
        type: "solid",
        color: needsReview ? "#FDECEC" : "#ECFDF3",
      },
      font: {
        name: uniformFontFamily(exportConfig),
        size: reviewFontSize,
        bold: true,
        color: needsReview ? "#9F1239" : "#166534",
      },
      verticalAlignment: "center",
      wrapText: true,
      borders: { preset: "outside", style: "thin", color: "#D1D5DB" },
    };
  }
}

function loadEnterpriseData({ pythonPath, dataScript, dbPath, runRef, exportMode }) {
  if (!pythonPath) {
    throw new Error("Missing --python-path for enterprise export builder.");
  }
  const commandArgs = [dataScript, "--db-path", dbPath, "--export-mode", exportMode];
  if (runRef) {
    commandArgs.push("--run-ref", runRef);
  }
  const stdout = execFileSync(pythonPath, commandArgs, {
    cwd: __dirname,
    encoding: "utf8",
    maxBuffer: 1024 * 1024 * 50,
  });
  return JSON.parse(stdout);
}

function applyWorkbookFilters({ pythonPath, filterScript, xlsxPath }) {
  if (!pythonPath) {
    throw new Error("Missing --python-path for workbook filter post-process.");
  }
  const stdout = execFileSync(
    pythonPath,
    [filterScript, "--xlsx-path", xlsxPath],
    {
      cwd: __dirname,
      encoding: "utf8",
      maxBuffer: 1024 * 1024 * 20,
    },
  );
  return JSON.parse(stdout);
}

function buildHeaderLayout(sheetName, columns) {
  if (!isEnterpriseOverviewSheet(sheetName) || columns.length < 5) {
    return {
      headerRows: [columns],
      headerRowCount: 1,
      dataStartRow: 2,
      visibleHeaderRow: columns,
    };
  }

  const profileColumns = columns.slice(5);
  return {
    headerRows: [
      [
        columns[0],
        columns[1],
        "Theo dõi chi tiết (Detailed review)",
        "",
        "",
        "Thông tin doanh nghiệp (Enterprise profile)",
        ...Array(Math.max(profileColumns.length - 1, 0)).fill(""),
      ],
      [
        columns[0],
        "Tổng quan (Summary)",
        "Warning",
        "Violation",
        "Revocation",
        ...profileColumns,
      ],
    ],
    headerRowCount: 2,
    dataStartRow: 3,
    visibleHeaderRow: [
      columns[0],
      "Tổng quan (Summary)",
      "Warning",
      "Violation",
      "Revocation",
      ...profileColumns,
    ],
  };
}

function freezeColumnCountForSheet(sheetName, columns, exportConfig) {
  if (isSearchIndexSheet(sheetName)) {
    return Math.min(4, columns.length);
  }
  if (isEnterpriseOverviewSheet(sheetName)) {
    if (!exportConfig?.excel?.freeze_overview_until_short_name) {
      return Math.min(2, columns.length);
    }
    const shortNameIndex = columns.findIndex((column) =>
      normalizeText(column).includes(normalizeText("Tên doanh nghiệp viết tắt")),
    );
    if (shortNameIndex >= 0) {
      return shortNameIndex + 1;
    }
  }
  return Math.min(2, columns.length);
}

function bodyFontSizeForHeaderLayout(headerLayout) {
  void headerLayout;
  return 9;
}

function uniformFontSize(exportConfig) {
  const rawSize = Number(exportConfig?.excel?.uniform_font_size || 9);
  if (Number.isFinite(rawSize) && rawSize >= 6) {
    return rawSize;
  }
  return 9;
}

function uniformFontFamily(exportConfig) {
  const rawFamily = String(exportConfig?.excel?.uniform_font_family || "Calibri").trim();
  return rawFamily || "Calibri";
}

function buildWorksheet(workbook, sheetSpec, exportConfig) {
  const sheet = workbook.worksheets.add(sheetSpec.sheet_name);
  const columns = sheetSpec.columns || [];
  const dataRows = sheetSpec.rows || [];
  const headerLayout = buildHeaderLayout(sheetSpec.sheet_name, columns);
  const bodyFontSize = uniformFontSize(exportConfig);
  const matrix = [
    ...headerLayout.headerRows,
    ...dataRows.map((row) => columns.map((column) => (row[column] ?? ""))),
  ];
  const endCol = columnLabel(columns.length || 1);
  const endRow = Math.max(matrix.length, 1);
  const fullRange = sheet.getRange(`A1:${endCol}${endRow}`);
  fullRange.values = matrix;

  const groupHeaderRange = sheet.getRange(`A1:${endCol}1`);
  groupHeaderRange.format = {
    fill: {
      type: "solid",
      color: { type: "theme", value: "accent1", transform: { darken: 10 } },
    },
    font: {
      name: uniformFontFamily(exportConfig),
      size: uniformFontSize(exportConfig),
      color: "lt1",
      bold: true,
    },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: "#D1D5DB" },
  };

  if (headerLayout.headerRowCount > 1) {
    const secondHeaderRange = sheet.getRange(`A2:${endCol}2`);
    secondHeaderRange.format = {
      fill: {
        type: "solid",
        color: { type: "theme", value: "accent1", transform: { darken: 2 } },
      },
      font: {
        name: uniformFontFamily(exportConfig),
        size: uniformFontSize(exportConfig),
        color: "lt1",
        bold: true,
      },
      horizontalAlignment: "center",
      verticalAlignment: "center",
      wrapText: true,
      borders: { preset: "outside", style: "thin", color: "#D1D5DB" },
    };
  }

  const bodyEndRow = Math.max(endRow, headerLayout.dataStartRow);
  const bodyRange = sheet.getRange(`A${headerLayout.dataStartRow}:${endCol}${bodyEndRow}`);
  bodyRange.format = {
    font: { name: uniformFontFamily(exportConfig), size: bodyFontSize, color: "tx1" },
    verticalAlignment: "top",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: "#E5E7EB" },
  };

  sheet.freezePanes.freezeRows(headerLayout.headerRowCount);
  sheet.freezePanes.freezeColumns(
    freezeColumnCountForSheet(sheetSpec.sheet_name, columns, exportConfig),
  );

  applyEnterpriseGrouping(
    sheet,
    columns,
    dataRows,
    endCol,
    endRow,
    headerLayout.dataStartRow,
    bodyFontSize,
    exportConfig,
  );
  if (sheetSpec.sheet_name === "01_Ho_so_doanh_nghiep") {
    applyNeedReviewFormatting(
      sheet,
      columns,
      dataRows,
      headerLayout.dataStartRow,
      bodyFontSize,
      exportConfig,
    );
  }

  for (let index = 0; index < columns.length; index += 1) {
    fullRange.getColumn(index).format.columnWidthPx = widthForColumn(
      headerLayout.visibleHeaderRow[index] || columns[index],
      dataRows,
      columns[index],
    );
  }

  return sheet;
}

async function verifyWorkbook(workbook, sheetSpecs) {
  const firstSheet = sheetSpecs[0];
  const firstHeaderLayout = buildHeaderLayout(firstSheet.sheet_name, firstSheet.columns);
  const firstEndCol = columnLabel(firstSheet.columns.length || 1);
  const firstEndRow = Math.min(
    (firstSheet.rows?.length || 0) + firstHeaderLayout.headerRowCount,
    12,
  );
  const preview = await workbook.inspect({
    kind: "table",
    range: `${firstSheet.sheet_name}!A1:${firstEndCol}${firstEndRow}`,
    include: "values",
    tableMaxRows: 10,
    tableMaxCols: Math.min(firstSheet.columns.length || 1, 12),
  });

  for (const sheetSpec of sheetSpecs) {
    const headerLayout = buildHeaderLayout(sheetSpec.sheet_name, sheetSpec.columns);
    const rows = Math.max((sheetSpec.rows?.length || 0) + headerLayout.headerRowCount, 2);
    const cols = Math.max(sheetSpec.columns.length || 1, 1);
    const endCol = columnLabel(Math.min(cols, 8));
    const endRow = Math.min(rows, 12);
    await workbook.render({
      sheetName: sheetSpec.sheet_name,
      range: `A1:${endCol}${endRow}`,
      scale: 1,
    });
  }

  return {
    preview: preview.ndjson,
    renderedSheets: sheetSpecs.map((sheetSpec) => sheetSpec.sheet_name),
  };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const exportConfig = await loadExportUserConfig();
  const { moduleValue: artifactModule, source: artifactSource } = await loadArtifactToolModule();
  const { SpreadsheetFile, Workbook } = artifactModule;
  if (!args.outputDir) {
    args.outputDir = path.resolve(
      __dirname,
      exportConfig?.paths?.default_output_dir || "export_files",
    );
  }
  const exportData = loadEnterpriseData(args);
  const workbook = Workbook.create();
  const sourceSheetSpecs = exportData.sheets || [];
  const searchIndexSheet = buildSearchIndexSheetSpec(sourceSheetSpecs, exportConfig);
  const sheetSpecs = searchIndexSheet ? [searchIndexSheet, ...sourceSheetSpecs] : sourceSheetSpecs;

  for (const sheetSpec of sheetSpecs) {
    buildWorksheet(workbook, sheetSpec, exportConfig);
  }

  const verification = await verifyWorkbook(workbook, sheetSpecs);

  await fs.mkdir(args.outputDir, { recursive: true });
  const outputMode = exportData.export_mode || args.exportMode;
  const outputName = makeOutputName(
    exportConfig,
    exportData.run_ref || args.runRef,
    args.outputName,
    outputMode,
  );
  const { requestedPath, outputPath } = await resolveOutputPath({
    outputDir: args.outputDir,
    outputName,
    exportMode: outputMode,
  });
  const xlsx = await SpreadsheetFile.exportXlsx(workbook);
  const savedPath = await saveWorkbookFile(xlsx, outputPath, outputMode);
  const filterSummary = applyWorkbookFilters({
    pythonPath: args.pythonPath,
    filterScript: args.filterScript,
    xlsxPath: savedPath,
  });

  const result = {
    output_path: savedPath,
    requested_output_path: requestedPath,
    artifact_tool_source: artifactSource,
    run_ref: exportData.run_ref,
    export_mode: outputMode,
    source_scope: exportData.source_scope,
    company_count: exportData.company_count,
    source_sheet_count: exportData.sheet_count,
    sheet_count: sheetSpecs.length,
    sheet_names: sheetSpecs.map((sheet) => sheet.sheet_name),
    filter_summary: filterSummary,
    verification,
  };
  process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`);
  process.exitCode = 1;
});
