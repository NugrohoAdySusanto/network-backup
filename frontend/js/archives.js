// Archives Logic - Real Snapshot & S3 Download Integration
let currentDownloadDevice = null;
let currentDownloadPolicy = "standard_31";
let allDeviceSnapshots = [];
const downloadElapsedTimes = new Map();

function formatElapsedMs(ms) {
  if (ms >= 1000) return `${(ms / 1000).toFixed(2)} s`;
  return `${Math.round(ms)} ms`;
}

window.handleTimedSnapshotDownload = async function (event, anchorEl) {
  event.preventDefault();
  const snapshotId = String(anchorEl.dataset.snapshotId || "");
  const filename = anchorEl.dataset.filename || "backup_config";
  const url = anchorEl.getAttribute("href");
  if (!snapshotId || !url) return;

  const idCell = document.getElementById(`download-snapshot-id-${snapshotId}`);
  const timeCell = document.getElementById(`download-time-${snapshotId}`);

  if (idCell) {
    idCell.title = `Snapshot ID: ${snapshotId}`;
    idCell.innerHTML = `<span class="px-1.5 py-0.5 rounded soft border line font-mono text-[11px]">#${escapeHtml(snapshotId)}</span>`;
  }
  if (timeCell) {
    timeCell.innerHTML = `<span class="font-mono text-[11px] muted">...</span>`;
  }

  const t0 = performance.now();
  try {
    const resp = await fetch(url, { credentials: "same-origin" });
    if (!resp.ok) {
      const elapsed = formatElapsedMs(performance.now() - t0);
      let msg = `HTTP ${resp.status}`;
      try {
        const errData = await resp.json();
        msg = errData?.error?.message || errData?.detail || msg;
      } catch (_) {}
      downloadElapsedTimes.set(snapshotId, { text: elapsed, failed: true });
      if (timeCell) {
        timeCell.innerHTML = `<span class="font-mono text-[11px] text-rose-600 dark:text-rose-400 font-semibold">${escapeHtml(elapsed)}</span>`;
        timeCell.title = `Failed: ${msg}`;
      }
      if (window.inform) window.inform(`Download failed: ${msg}`, true);
      return;
    }

    const blob = await resp.blob();
    const elapsed = formatElapsedMs(performance.now() - t0);
    downloadElapsedTimes.set(snapshotId, { text: elapsed, failed: false });
    if (timeCell) {
      timeCell.innerHTML = `<span class="font-mono text-[11px] text-emerald-600 dark:text-emerald-400 font-semibold">${escapeHtml(elapsed)}</span>`;
      timeCell.title = "Download duration (fetch + decrypt + verify)";
    }

    const blobUrl = URL.createObjectURL(blob);
    const tmpA = document.createElement("a");
    tmpA.href = blobUrl;
    tmpA.download = filename;
    document.body.appendChild(tmpA);
    tmpA.click();
    document.body.removeChild(tmpA);
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
  } catch (err) {
    const elapsed = formatElapsedMs(performance.now() - t0);
    downloadElapsedTimes.set(snapshotId, { text: elapsed, failed: true });
    if (timeCell) {
      timeCell.innerHTML = `<span class="font-mono text-[11px] text-rose-600 dark:text-rose-400 font-semibold">${escapeHtml(elapsed)}</span>`;
      timeCell.title = `Error: ${err.message}`;
    }
    if (window.inform) window.inform(`Download error: ${err.message}`, true);
  }
};

window.openDownloadModal = async function (device) {
  currentDownloadDevice = device;
  currentDownloadPolicy = device.backup_settings?.retention_policy || "standard_31";
  downloadElapsedTimes.clear();

  const statusText = (device.availability_status || "UNKNOWN").toUpperCase();
  const modelText = window.formatDeviceModel
    ? window.formatDeviceModel(device)
    : ((device.vendor ? `${device.vendor} ` : '') + (device.model || '-'));

  if (downloadTitle) downloadTitle.textContent = `Backup Archives: ${device.hostname}`;
  document.getElementById("download-subtitle").textContent =
    `IP: ${device.ip_address} • Model: ${modelText} • Worker: ${device.backup_settings?.driver_key || 'None'} • Status: ${statusText}`;

  // Set initial policy tab styling
  updatePolicyTabUI();

  const tbodyList = document.getElementById("download-list-rows");
  if (tbodyList) {
    tbodyList.innerHTML = `
      <tr>
        <td colspan="8" class="text-center py-8 muted">
          <div class="flex items-center justify-center gap-2">
            <span class="w-2 h-2 rounded-full bg-sky-500 animate-ping"></span>
            <span>Loading backup archives from Ceph S3...</span>
          </div>
        </td>
      </tr>
    `;
  }

  window.openDialog(
    document.getElementById("download-dialog"),
    document.getElementById("download-close-btn")
  );

  // Fetch real snapshots from API
  try {
    const res = await window.api.snapshots.listForDevice(device.id);
    allDeviceSnapshots = res.items || [];
    renderSnapshotsList();
  } catch (err) {
    console.error("Failed to load snapshots:", err);
    if (tbodyList) {
      tbodyList.innerHTML = `
        <tr>
          <td colspan="8" class="text-center py-8 text-red-500">
            Failed to retrieve backup archives: ${escapeHtml(err.message)}
          </td>
        </tr>
      `;
    }
  }
};

function updatePolicyTabUI() {
  const badge = document.getElementById("download-policy-badge");
  const policyBanner = document.getElementById("policy-banner");
  const bannerText = document.getElementById("policy-banner-text");
  const hasSchedule = Boolean(currentDownloadDevice?.backup_settings?.schedule_enabled);

  if (badge && !hasSchedule) {
    badge.classList.add("hidden");
    badge.textContent = "";
  }
  if (policyBanner) {
    policyBanner.classList.toggle("hidden", !hasSchedule);
  }

  if (currentDownloadPolicy === "standard_31") {
    if (badge && hasSchedule) {
      badge.classList.remove("hidden");
      badge.textContent = "31 Days Retention";
      badge.className = "font-mono text-[11px] font-bold px-2.5 py-0.5 rounded-full border border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400";
    }
    if (bannerText) {
      bannerText.textContent = "Daily backups from the last 31 days.";
    }
  } else {
    if (badge && hasSchedule) {
      badge.classList.remove("hidden");
      badge.textContent = "Smart Retention (7D/4W/12M/3Y)";
      badge.className = "font-mono text-[11px] font-bold px-2.5 py-0.5 rounded-full border border-purple-500/30 bg-purple-500/10 text-purple-600 dark:text-purple-400";
    }
    if (bannerText) {
      bannerText.textContent = "GFS backups (7 daily, 4 weekly, 12 monthly, 3 yearly).";
    }
  }
}

function renderSnapshotsList() {
  const tbody = document.getElementById("download-list-rows");
  if (!tbody) return;

  const filtered = allDeviceSnapshots;

  if (filtered.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" class="text-center py-8 muted">
          No backup archives match the current filter.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = filtered.map(s => {
    const d = new Date(s.captured_at);
    const dateStr = d.toLocaleDateString([], { year: 'numeric', month: 'short', day: 'numeric' });
    const timeStr = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

    let statusPill = "";
    if (s.change_status === "baseline") {
      statusPill = `<span class="px-2 py-0.5 rounded text-[10px] font-bold border border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">Baseline</span>`;
    } else if (s.change_status === "changed") {
      statusPill = `<span class="px-2 py-0.5 rounded text-[10px] font-bold border border-sky-500/30 bg-sky-500/10 text-sky-600 dark:text-sky-400">Changed</span>`;
    } else {
      statusPill = `<span class="px-2 py-0.5 rounded text-[10px] font-bold border border-slate-500/30 bg-slate-500/10 text-slate-600 dark:text-slate-400">No Change</span>`;
    }

    const sizeKb = s.object?.size_bytes ? (s.object.size_bytes / 1024).toFixed(1) + " KB" : "-";
    const sha = s.object?.object_sha256 || "";
    const shortSha = sha ? sha.substring(0, 8) : "-";
    const safeFilename = escapeHtml(s.display_filename || "backup_config");
    const safeSha = escapeHtml(sha);
    const safeShortSha = escapeHtml(shortSha);
    const safeSnapshotId = escapeHtml(s.id);
    const snapshotIdCellHtml = `<span class="px-1.5 py-0.5 rounded soft border line font-mono text-[11px]">#${safeSnapshotId}</span>`;
    const timing = downloadElapsedTimes.get(String(s.id));
    const timeCellHtml = timing
      ? `<span class="font-mono text-[11px] ${timing.failed ? "text-rose-600 dark:text-rose-400" : "text-emerald-600 dark:text-emerald-400"} font-semibold">${escapeHtml(timing.text)}</span>`
      : "";

    const isViewer = window.authModule?.currentUser()?.role === "viewer";
    const lockTitle = isViewer
      ? "Read-only (Viewer role cannot download backup files)"
      : "Download unavailable (S3 storage is disconnected or unmounted)";
    const lockText = isViewer ? "Locked (Viewer)" : "Unavailable (Storage Disconnected)";

    const downloadBtn = s.download_available
      ? `<a href="/api/v1/snapshots/${safeSnapshotId}/download" download="${safeFilename}"
           data-snapshot-id="${safeSnapshotId}" data-filename="${safeFilename}"
           onclick="handleTimedSnapshotDownload(event, this)"
           class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold btn-primary shadow-sm transition-transform active:scale-95"
           title="Download config object from Ceph S3 storage">
           <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
             <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
           </svg>
           <span>Download</span>
         </a>`
      : `<span class="text-xs muted px-2 py-1 bg-slate-100 dark:bg-slate-800 rounded font-medium" title="${lockTitle}">${lockText}</span>`;

    return `
      <tr class="hover:bg-slate-50/50 dark:hover:bg-slate-800/40 transition-colors">
        <td class="py-2.5 px-3.5 whitespace-nowrap">
          <div class="font-medium text-xs">${escapeHtml(dateStr)}</div>
          <div class="muted text-[11px] font-mono">${escapeHtml(timeStr)}</div>
        </td>
        <td class="py-2.5 px-3.5 whitespace-nowrap">
          ${statusPill}
        </td>
        <td class="py-2.5 px-3.5 font-mono text-xs text-sky-700 dark:text-sky-300 font-semibold">
          ${safeFilename}
        </td>
        <td class="py-2.5 px-3.5 font-mono text-xs">
          ${escapeHtml(sizeKb)}
        </td>
        <td class="py-2.5 px-3.5 font-mono text-xs text-muted" title="Full SHA-256: ${safeSha}">
          <span class="inline-flex items-center gap-1 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded border line">
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
            <span>${safeShortSha}</span>
          </span>
        </td>
        <td class="py-2.5 px-3.5 text-right whitespace-nowrap">
          ${downloadBtn}
        </td>
        <td id="download-snapshot-id-${safeSnapshotId}" class="py-2.5 px-3.5 whitespace-nowrap muted" title="Snapshot ID: ${safeSnapshotId}">
          ${snapshotIdCellHtml}
        </td>
        <td id="download-time-${safeSnapshotId}" class="py-2.5 px-3.5 whitespace-nowrap muted">
          ${timeCellHtml}
        </td>
      </tr>
    `;
  }).join("");
}

window.downloadManifest = function () {
  if (!currentDownloadDevice || allDeviceSnapshots.length === 0) {
    if (window.inform) window.inform("No snapshots available to export manifest.", true);
    return;
  }

  let content = `========================================================================\n`;
  content += `NETWORK BACKUP MANIFEST ARCHIVE INDEX\n`;
  content += `========================================================================\n`;
  content += `Hostname       : ${currentDownloadDevice.hostname}\n`;
  content += `IP Address     : ${currentDownloadDevice.ip_address}\n`;
  content += `Model          : ${currentDownloadDevice.vendor || ''} ${currentDownloadDevice.model || ''}\n`;
  content += `Driver Key     : ${currentDownloadDevice.backup_settings?.driver_key || 'unassigned'}\n`;
  content += `Generated At   : ${new Date().toISOString()}\n`;
  content += `Total Snapshots: ${allDeviceSnapshots.length}\n`;
  content += `========================================================================\n\n`;

  allDeviceSnapshots.forEach((s, idx) => {
    content += `[Snapshot #${idx + 1}]\n`;
    content += `ID             : ${s.id}\n`;
    content += `Captured At    : ${s.captured_at}\n`;
    content += `Filename       : ${s.display_filename}\n`;
    content += `Status         : ${s.change_status}\n`;
    content += `Retention      : ${s.retention_policy_at_capture}\n`;
    content += `Size Bytes     : ${s.object?.size_bytes ?? 0}\n`;
    content += `SHA-256 Object : ${s.object?.object_sha256 ?? '-'}\n`;
    content += `SHA-256 Content: ${s.object?.content_sha256 ?? '-'}\n`;
    content += `------------------------------------------------------------------------\n`;
  });

  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `manifest_${currentDownloadDevice.hostname}_${new Date().toISOString().slice(0, 10)}.txt`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  if (window.inform) window.inform("Backup manifest index downloaded.");
};

document.addEventListener("DOMContentLoaded", () => {
  const closeBtn = document.getElementById("download-close-btn");
  if (closeBtn) closeBtn.addEventListener("click", () => window.closeDialog(document.getElementById("download-dialog")));

  const closeX = document.getElementById("download-close-x");
  if (closeX) closeX.addEventListener("click", () => window.closeDialog(document.getElementById("download-dialog")));
});
