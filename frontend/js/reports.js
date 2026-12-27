// =========================================================================
// REPORTS EXPORT LOGIC (EXCEL & PDF WITH DATE RANGE PICKER & CHARTS)
// =========================================================================

let currentExportFormat = 'xlsx';
let currentExportPreset = '7days';
let currentExportMode = 'audit';

function formatLocalISOString(date) {
  const pad = num => String(num).padStart(2, '0');
  const yyyy = date.getFullYear();
  const MM = pad(date.getMonth() + 1);
  const dd = pad(date.getDate());
  const hh = pad(date.getHours());
  const mm = pad(date.getMinutes());
  return `${yyyy}-${MM}-${dd}T${hh}:${mm}`;
}

window.openExportModal = function (initialFormat = 'xlsx', mode = 'audit') {
  currentExportFormat = initialFormat;
  currentExportMode = mode === 'backup' ? 'backup' : 'audit';
  updateExportFormatUI();

  const titleEl = document.getElementById("export-dialog-title");
  const subtitleEl = document.getElementById("export-dialog-subtitle");
  const sourceWrap = document.getElementById("export-log-source-wrap");
  if (currentExportMode === 'backup') {
    if (titleEl) titleEl.textContent = "Export Backup History";
    if (subtitleEl) subtitleEl.textContent = "Export backup job history by date range.";
    if (sourceWrap) sourceWrap.classList.add("hidden");
  } else {
    if (titleEl) titleEl.textContent = "Export Audit & Security Log";
    if (subtitleEl) subtitleEl.textContent = "Export application, backup, and Nginx logs by date range.";
    if (sourceWrap) sourceWrap.classList.remove("hidden");
  }

  // Populate Device dropdown if devices exist
  const deviceSelect = document.getElementById("export-device");
  if (deviceSelect) {
    const devices = window.allDevices || [];
    deviceSelect.innerHTML = `<option value="">All Monitored Devices (${devices.length})</option>` +
      devices.map(d => `<option value="${escapeHtml(d.id)}">${escapeHtml(d.hostname)} (${escapeHtml(d.ip_address)})</option>`).join("");
  }

  // Set default: Last 7 Days
  window.setExportPreset('7days');

  // Reset log source & dynamic status filter
  const sourceSelect = document.getElementById("export-log-source");
  if (sourceSelect) sourceSelect.value = currentExportMode === 'backup' ? "app" : "all";
  window.updateExportFilterOptions();

  // Hide alert
  const alertEl = document.getElementById("export-error-alert");
  if (alertEl) alertEl.classList.add("hidden");

  // Open Dialog
  const dialog = document.getElementById("export-dialog");
  window.openDialog(dialog, document.getElementById("export-submit-btn"));
};

function updateExportFormatUI() {
  const tabXlsx = document.getElementById("export-tab-xlsx");
  const tabPdf = document.getElementById("export-tab-pdf");
  const descEl = document.getElementById("export-format-desc");

  const inactiveTab = "flex-1 py-2.5 px-3 rounded-xl text-xs font-semibold transition-all muted hover:text-inherit border-0";

  if (currentExportFormat === 'xlsx') {
    if (tabXlsx) {
      tabXlsx.className = "flex-1 py-2.5 px-3 rounded-xl text-xs font-bold transition-all bg-white dark:bg-slate-800 text-emerald-600 dark:text-emerald-400 shadow-sm border border-emerald-500/30";
    }
    if (tabPdf) {
      tabPdf.className = inactiveTab;
    }
    if (descEl) {
      descEl.textContent = "Downloads an Excel (.xlsx) file with summary stats, SLA rates, and job logs.";
    }
  } else {
    currentExportFormat = 'pdf';
    if (tabPdf) {
      tabPdf.className = "flex-1 py-2.5 px-3 rounded-xl text-xs font-bold transition-all bg-white dark:bg-slate-800 text-purple-600 dark:text-purple-400 shadow-sm border border-purple-500/30";
    }
    if (tabXlsx) {
      tabXlsx.className = inactiveTab;
    }
    if (descEl) {
      descEl.textContent = "Downloads a PDF report with charts, summary stats, failure logs, and job history.";
    }
  }
}

window.selectExportFormat = function (format) {
  currentExportFormat = format;
  updateExportFormatUI();
};

window.updateExportFilterOptions = function () {
  const sourceVal = currentExportMode === 'backup'
    ? "app"
    : (document.getElementById("export-log-source")?.value || "all");
  const statusSelect = document.getElementById("export-status");
  const statusLabel = document.getElementById("export-status-label");
  const deviceWrap = document.getElementById("export-device-wrap");
  const deviceSelect = document.getElementById("export-device");

  const optionsMap = {
    all: {
      label: "Log Filter",
      options: [
        { value: "", text: "All Events" },
        { value: "success", text: "Success / 2xx-3xx" },
        { value: "errors", text: "Errors / 4xx-5xx / Failed" },
      ],
    },
    nginx: {
      label: "HTTP Status Filter",
      options: [
        { value: "", text: "All Status Codes" },
        { value: "2xx_3xx", text: "2xx / 3xx OK" },
        { value: "4xx", text: "4xx Client Error" },
        { value: "5xx", text: "5xx Server Error" },
      ],
    },
    app: {
      label: "App / Backup Filter",
      options: [
        { value: "", text: "All App Logs" },
        { value: "backup_success", text: "Backup Success Only" },
        { value: "backup_failed", text: "Backup Failed / Skipped Only" },
        { value: "security", text: "Security / WAF" },
        { value: "auth", text: "Auth / Login" },
        { value: "storage", text: "Storage / S3" },
        { value: "audit", text: "Audit" },
      ],
    },
  };

  const cfg = currentExportMode === 'backup'
    ? {
        label: "Backup Result Filter",
        options: [
          { value: "backup_all", text: "All Results (Success & Failed)" },
          { value: "backup_success", text: "Success Only" },
          { value: "backup_failed", text: "Failed / Skipped Only" },
        ],
      }
    : (optionsMap[sourceVal] || optionsMap.all);
  if (statusLabel) statusLabel.textContent = cfg.label;
  if (statusSelect) {
    statusSelect.innerHTML = cfg.options
      .map(o => `<option value="${o.value}">${escapeHtml(o.text)}</option>`)
      .join("");
  }

  // Device filter only applies when exporting backup success/failed report
  const showDevice = sourceVal === "app";
  if (deviceWrap) deviceWrap.classList.toggle("hidden", !showDevice);
  if (deviceSelect && !showDevice) deviceSelect.value = "";
};

window.setExportPreset = function (preset) {
  currentExportPreset = preset;
  const now = new Date();
  const startInput = document.getElementById("export-start-date");
  const endInput = document.getElementById("export-end-date");
  const isCustom = preset === 'custom';

  if (!isCustom) {
    let startDate = new Date(now);
    let endDate = new Date(now);
    endDate.setHours(23, 59, 59, 999);

    if (preset === 'today') {
      startDate.setHours(0, 0, 0, 0);
    } else if (preset === '7days') {
      startDate.setDate(now.getDate() - 6);
      startDate.setHours(0, 0, 0, 0);
    } else if (preset === '30days') {
      startDate.setDate(now.getDate() - 29);
      startDate.setHours(0, 0, 0, 0);
    } else if (preset === 'this_month') {
      startDate = new Date(now.getFullYear(), now.getMonth(), 1, 0, 0, 0);
    }

    if (startInput) startInput.value = formatLocalISOString(startDate);
    if (endInput) endInput.value = formatLocalISOString(endDate);
  } else {
    if (startInput && !startInput.value) {
      const defStart = new Date(now);
      defStart.setDate(now.getDate() - 6);
      defStart.setHours(0, 0, 0, 0);
      startInput.value = formatLocalISOString(defStart);
    }
    if (endInput && !endInput.value) {
      const defEnd = new Date(now);
      defEnd.setHours(23, 59, 59, 999);
      endInput.value = formatLocalISOString(defEnd);
    }
  }

  // Show and enable datetime inputs only for Custom Date
  const customRangeEl = document.getElementById("export-custom-date-range");
  if (customRangeEl) {
    customRangeEl.classList.toggle("hidden", !isCustom);
  }
  [startInput, endInput].forEach(el => {
    if (!el) return;
    el.disabled = !isCustom;
    el.classList.toggle("opacity-60", !isCustom);
    el.classList.toggle("cursor-not-allowed", !isCustom);
    el.title = isCustom ? "" : "Select Custom Date to edit time range";
  });

  if (isCustom && startInput) {
    startInput.focus();
  }

  // Update button active styling
  document.querySelectorAll(".preset-btn").forEach(btn => {
    if (btn.dataset.preset === preset) {
      btn.className = "preset-btn px-2.5 py-1 rounded-lg text-xs font-bold bg-sky-500/10 text-sky-600 dark:text-sky-400 border border-sky-500/30";
    } else {
      btn.className = "preset-btn px-2.5 py-1 rounded-lg text-xs font-medium soft border hover:border-sky-500";
    }
  });
};

window.handleExportSubmit = async function (event) {
  event.preventDefault();

  if (currentExportPreset !== 'custom') {
    window.setExportPreset(currentExportPreset);
  }

  const startVal = document.getElementById("export-start-date")?.value;
  const endVal = document.getElementById("export-end-date")?.value;
  const sourceVal = currentExportMode === 'backup'
    ? "app"
    : (document.getElementById("export-log-source")?.value || "all");
  const statusVal = document.getElementById("export-status")?.value;
  const deviceVal = document.getElementById("export-device")?.value;

  const alertEl = document.getElementById("export-error-alert");
  if (alertEl) alertEl.classList.add("hidden");

  if (!startVal || !endVal) {
    if (alertEl) {
      alertEl.textContent = "Please select both start and end dates.";
      alertEl.classList.remove("hidden");
    }
    return;
  }

  if (new Date(startVal) > new Date(endVal)) {
    if (alertEl) {
      alertEl.textContent = "Start date cannot be after end date.";
      alertEl.classList.remove("hidden");
    }
    return;
  }

  const submitBtn = document.getElementById("export-submit-btn");
  const originalBtnHtml = submitBtn ? submitBtn.innerHTML : "";

  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerHTML = `
      <svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
      </svg>
      <span>Generating ${currentExportFormat.toUpperCase()} Report...</span>
    `;
  }

  try {
    const params = {
      format: currentExportFormat,
      log_source: sourceVal,
      start_date: startVal,
      end_date: endVal,
    };
    if (statusVal) params.status = statusVal;
    if (sourceVal === "app" && deviceVal) params.device_id = deviceVal;

    const downloadedFilename = await window.api.reports.download(params);

    if (window.inform) {
      window.inform(`Exported ${currentExportFormat.toUpperCase()} report: ${downloadedFilename}`);
    }

    window.closeDialog(document.getElementById("export-dialog"));
  } catch (err) {
    console.error("Export report failed:", err);
    if (alertEl) {
      alertEl.textContent = err.message || "Failed to generate report. Please try again.";
      alertEl.classList.remove("hidden");
    } else if (window.inform) {
      window.inform(`Export error: ${err.message}`, true);
    }
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnHtml;
    }
  }
};

document.addEventListener("DOMContentLoaded", () => {
  // Bind main Export button on dashboard
  const exportBtn = document.getElementById("export-btn");
  if (exportBtn) {
    exportBtn.onclick = (e) => {
      e.preventDefault();
      window.openExportModal('xlsx');
    };
  }

  // Bind Close buttons
  const closeBtn = document.getElementById("export-close-btn");
  if (closeBtn) closeBtn.onclick = () => window.closeDialog(document.getElementById("export-dialog"));

  const closeX = document.getElementById("export-close-x");
  if (closeX) closeX.onclick = () => window.closeDialog(document.getElementById("export-dialog"));
});
