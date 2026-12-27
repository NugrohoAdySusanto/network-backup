from __future__ import annotations

import io
import logging
import os
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape as xml_escape
from zoneinfo import ZoneInfo

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_log import SystemAuditLog
from app.services.report_service import NumberedCanvas

logger = logging.getLogger(__name__)

WIB = ZoneInfo("Asia/Jakarta")
NGINX_ACCESS_LOG = "/var/log/nginx/access.log"

_NGINX_COMBINED_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+(?P<user>\S+)\s+\[(?P<time>[^\]]+)\]\s+'
    r'"(?P<request>[^"]*)"\s+(?P<status>\d{3})\s+(?P<bytes>\S+)'
    r'(?:\s+"(?P<referer>[^"]*)"\s+"(?P<ua>[^"]*)")?'
)


_VALID_HTTP_METHODS = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "CONNECT", "TRACE"}


def parse_nginx_logs(
    start_dt: datetime,
    end_dt: datetime,
    status_filter: str | None = None,
    log_path: str = NGINX_ACCESS_LOG,
) -> list[dict[str, Any]]:
    """Read and filter Nginx combined access log lines by UTC date range and status code group."""
    if not os.path.exists(log_path):
        return []

    sf = (status_filter or "").strip().lower()
    entries: list[dict[str, Any]] = []

    try:
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                m = _NGINX_COMBINED_RE.match(line.strip())
                if not m:
                    continue
                try:
                    ts = datetime.strptime(m.group("time"), "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
                except ValueError:
                    continue

                if ts < start_dt or ts > end_dt:
                    continue

                code = int(m.group("status"))
                if sf in {"2xx_3xx", "success"} and not (200 <= code < 400):
                    continue
                elif sf == "4xx" and not (400 <= code < 500):
                    continue
                elif sf == "5xx" and not (500 <= code < 600):
                    continue
                elif sf in {"errors", "failed"} and code < 400:
                    continue

                req = m.group("request")
                parts = req.split(" ", 2)
                raw_method = parts[0].strip().upper() if len(parts) >= 1 else ""
                method = raw_method if raw_method in _VALID_HTTP_METHODS else "INVALID"
                path = parts[1] if len(parts) >= 2 else req

                entries.append({
                    "timestamp": ts,
                    "ip": m.group("ip"),
                    "method": method,
                    "path": path,
                    "status": code,
                    "bytes": m.group("bytes"),
                    "user_agent": m.group("ua") or "-",
                })
    except Exception as exc:
        logger.warning("Failed to read Nginx access log %s: %s", log_path, exc)

    entries.sort(key=lambda x: x["timestamp"], reverse=True)
    return entries


class LogExportService:
    """Export unified Audit & Security Logs (NetBackup system_audit_logs + Nginx access logs) to XLSX/PDF."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def query_audit_logs(
        self,
        start_dt: datetime,
        end_dt: datetime,
        status_filter: str | None = None,
    ) -> list[SystemAuditLog]:
        stmt = select(SystemAuditLog).where(
            SystemAuditLog.created_at >= start_dt,
            SystemAuditLog.created_at <= end_dt,
        )
        sf = (status_filter or "").strip().lower()
        if sf in {"security", "auth", "storage", "audit", "backup_job"}:
            stmt = stmt.where(SystemAuditLog.category == sf.upper())
        elif sf in {"errors", "failed"}:
            stmt = stmt.where(SystemAuditLog.severity.in_(["WARNING", "ERROR", "CRITICAL"]))
        elif sf in {"success", "2xx_3xx"}:
            stmt = stmt.where(SystemAuditLog.severity == "INFO")

        stmt = stmt.order_by(SystemAuditLog.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def _style_sheet(self, ws, title: str, subtitle: str, headers: list[str], rows: list[list[Any]]) -> None:
        header_fill = PatternFill(start_color="0F2940", end_color="0F2940", fill_type="solid")
        col_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        thin = Side(border_style="thin", color="CBD5E1")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        last_col = get_column_letter(len(headers))
        ws.merge_cells(f"A1:{last_col}1")
        ws["A1"] = title
        ws["A1"].font = Font(bold=True, size=13, color="FFFFFF")
        ws["A1"].fill = header_fill
        ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[1].height = 28

        ws.merge_cells(f"A2:{last_col}2")
        ws["A2"] = subtitle
        ws["A2"].font = Font(italic=True, size=9, color="475569")
        ws.row_dimensions[2].height = 18

        for idx, h in enumerate(headers, start=1):
            c = ws.cell(row=4, column=idx, value=h)
            c.font = Font(bold=True, size=9, color="0F172A")
            c.fill = col_fill
            c.border = border
            c.alignment = Alignment(horizontal="left", vertical="center")

        if rows:
            for r_idx, row in enumerate(rows, start=5):
                for c_idx, val in enumerate(row, start=1):
                    cell = ws.cell(row=r_idx, column=c_idx, value=val)
                    cell.border = border
                    cell.font = Font(size=9)
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        else:
            ws.merge_cells(f"A5:{last_col}5")
            c = ws.cell(row=5, column=1, value="No matching log entries in selected date range.")
            c.font = Font(italic=True, size=9, color="64748B")
            c.alignment = Alignment(horizontal="center", vertical="center")

        ws.auto_filter.ref = f"A4:{last_col}{max(4, len(rows) + 4)}"
        ws.freeze_panes = "A5"

        for idx in range(1, len(headers) + 1):
            col_letter = get_column_letter(idx)
            max_len = len(str(headers[idx - 1]))
            for row in rows[:200]:
                v = str(row[idx - 1]) if row[idx - 1] is not None else ""
                max_len = max(max_len, min(len(v), 55))
            ws.column_dimensions[col_letter].width = max(12, max_len + 3)

    def generate_excel(
        self,
        log_source: str,
        start_dt: datetime,
        end_dt: datetime,
        status: str | None = None,
        user_name: str = "Admin",
    ) -> tuple[bytes, str]:
        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        start_wib = start_dt.astimezone(WIB).strftime("%Y-%m-%d %H:%M WIB")
        end_wib = end_dt.astimezone(WIB).strftime("%Y-%m-%d %H:%M WIB")
        subtitle = f"Period: {start_wib} to {end_wib} | Filter: {status or 'all'} | Exported by: {user_name}"

        if log_source in {"all", "app"}:
            audit_rows = self.query_audit_logs(start_dt, end_dt, status)
            ws_app = wb.create_sheet("NetBackup App Logs")
            headers = ["Time (WIB)", "Category", "Severity", "Event Type", "Source IP", "User", "Endpoint", "Message"]
            data = [
                [
                    r.created_at.astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S"),
                    r.category,
                    r.severity,
                    r.event_type,
                    r.source_ip or "-",
                    r.username or "-",
                    r.endpoint or "-",
                    r.message,
                ]
                for r in audit_rows
            ]
            self._style_sheet(ws_app, "NetBackup Audit & Security Logs", subtitle, headers, data)

        if log_source in {"all", "nginx"}:
            nginx_rows = parse_nginx_logs(start_dt, end_dt, status)
            ws_nx = wb.create_sheet("Nginx Access Logs")
            headers = ["Time (WIB)", "Client IP", "Method", "Path", "Status", "Bytes", "User-Agent"]
            data = [
                [
                    r["timestamp"].astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S"),
                    r["ip"],
                    r["method"],
                    r["path"],
                    r["status"],
                    r["bytes"],
                    r["user_agent"],
                ]
                for r in nginx_rows
            ]
            self._style_sheet(ws_nx, "Nginx HTTP Access Logs", subtitle, headers, data)

        buf = io.BytesIO()
        wb.save(buf)
        s_tag = start_dt.astimezone(WIB).strftime("%Y%m%d_%H%M")
        e_tag = end_dt.astimezone(WIB).strftime("%Y%m%d_%H%M")
        filename = f"audit_security_{log_source}_{s_tag}_{e_tag}.xlsx"
        return buf.getvalue(), filename

    def _build_pie_drawing(
        self,
        title: str,
        counts: list[tuple[str, int]],
        palette: list[str],
        width: int = 380,
        height: int = 155,
    ) -> Drawing:
        d = Drawing(width, height)
        d.add(String(width / 2, height - 14, title, textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.HexColor("#0f2940")))

        non_zero = [(k, v) for k, v in counts if v > 0]
        if not non_zero:
            d.add(String(width / 2, height / 2, "No data in selected period", textAnchor="middle", fontName="Helvetica-Oblique", fontSize=8, fillColor=colors.HexColor("#64748b")))
            return d

        total = sum(v for _, v in non_zero)
        pie = Pie()
        pie.x = 24
        pie.y = 18
        pie.width = 105
        pie.height = 105
        pie.data = [v for _, v in non_zero]
        pie.labels = None
        pie.slices.strokeWidth = 0.6
        pie.slices.strokeColor = colors.white
        for i in range(len(non_zero)):
            pie.slices[i].fillColor = colors.HexColor(palette[i % len(palette)])
        d.add(pie)

        legend = Legend()
        legend.x = 148
        legend.y = height - 38
        legend.alignment = "right"
        legend.fontName = "Helvetica"
        legend.fontSize = 7.5
        legend.dx = 8
        legend.dy = 8
        legend.deltay = 12
        legend.columnMaximum = 8
        legend.colorNamePairs = [
            (
                colors.HexColor(palette[i % len(palette)]),
                f"{label}: {val} ({(val / total) * 100:.1f}%)",
            )
            for i, (label, val) in enumerate(non_zero)
        ]
        d.add(legend)
        return d

    def _build_bar_drawing(
        self,
        title: str,
        counts: list[tuple[str, int]],
        bar_color: str = "#0284c7",
        width: int = 380,
        height: int = 155,
    ) -> Drawing:
        d = Drawing(width, height)
        d.add(String(width / 2, height - 14, title, textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.HexColor("#0f2940")))

        non_zero = [(k, v) for k, v in counts if v > 0]
        if not non_zero:
            d.add(String(width / 2, height / 2, "No data in selected period", textAnchor="middle", fontName="Helvetica-Oblique", fontSize=8, fillColor=colors.HexColor("#64748b")))
            return d

        chart = VerticalBarChart()
        chart.x = 40
        chart.y = 28
        chart.width = width - 60
        chart.height = height - 58
        chart.data = [[v for _, v in non_zero]]
        chart.categoryAxis.categoryNames = [k for k, _ in non_zero]
        chart.categoryAxis.labels.fontName = "Helvetica"
        chart.categoryAxis.labels.fontSize = 7
        chart.valueAxis.valueMin = 0
        max_v = max(v for _, v in non_zero)
        chart.valueAxis.valueMax = max(1, int(max_v * 1.15) + 1)
        chart.valueAxis.labels.fontName = "Helvetica"
        chart.valueAxis.labels.fontSize = 7
        chart.bars[0].fillColor = colors.HexColor(bar_color)
        chart.bars[0].strokeColor = None
        chart.barLabelFormat = "%d"
        chart.barLabels.nudge = 6
        chart.barLabels.fontName = "Helvetica-Bold"
        chart.barLabels.fontSize = 7
        d.add(chart)
        return d

    def generate_pdf(
        self,
        log_source: str,
        start_dt: datetime,
        end_dt: datetime,
        status: str | None = None,
        user_name: str = "Admin",
    ) -> tuple[bytes, str]:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=landscape(A4),
            leftMargin=28,
            rightMargin=28,
            topMargin=42,
            bottomMargin=40,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("LogTitle", parent=styles["Heading1"], fontSize=14, textColor=colors.HexColor("#0f2940"), spaceAfter=4)
        sec_style = ParagraphStyle("LogSec", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#142b39"), spaceBefore=10, spaceAfter=4)
        sub_style = ParagraphStyle("LogSub", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#475569"), spaceAfter=8)
        cell_style = ParagraphStyle("LogCell", parent=styles["Normal"], fontSize=6.8, leading=8.5)

        start_wib = start_dt.astimezone(WIB).strftime("%Y-%m-%d %H:%M WIB")
        end_wib = end_dt.astimezone(WIB).strftime("%Y-%m-%d %H:%M WIB")

        audit_rows = self.query_audit_logs(start_dt, end_dt, status) if log_source in {"all", "app"} else []
        nginx_rows = parse_nginx_logs(start_dt, end_dt, status) if log_source in {"all", "nginx"} else []

        elements: list[Any] = [
            Paragraph("AUDIT &amp; SECURITY LOG EXPORT", title_style),
            Paragraph(
                f"Source: <b>{xml_escape(log_source.upper())}</b> | Period: {xml_escape(start_wib)} to {xml_escape(end_wib)} | Filter: {xml_escape(status or 'all')} | Exported by: {xml_escape(user_name)}",
                sub_style,
            ),
        ]

        # Summary KPI row
        kpi_cells = []
        kpi_vals = []
        if log_source in {"all", "app"}:
            warn_err = sum(1 for r in audit_rows if r.severity in {"WARNING", "ERROR", "CRITICAL"})
            kpi_cells.extend(["App Log Entries", "App Warnings / Errors"])
            kpi_vals.extend([str(len(audit_rows)), str(warn_err)])
        if log_source in {"all", "nginx"}:
            nx_err = sum(1 for r in nginx_rows if r["status"] >= 400)
            kpi_cells.extend(["Nginx Requests", "Nginx 4xx / 5xx"])
            kpi_vals.extend([str(len(nginx_rows)), str(nx_err)])
        if kpi_cells:
            col_w = [785 / len(kpi_cells)] * len(kpi_cells)
            kpi_tbl = Table([kpi_cells, kpi_vals], colWidths=col_w)
            kpi_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#334155")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7.5),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 13),
                ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#0f2940")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            elements.append(kpi_tbl)
            elements.append(Spacer(1, 8))

        # Adaptive charts based on selected log_source
        chart_rows: list[list[Drawing]] = []
        if log_source in {"all", "app"}:
            cat_counts = list(Counter(r.category for r in audit_rows).most_common())
            sev_order = ["INFO", "WARNING", "ERROR", "CRITICAL"]
            sev_map = Counter(r.severity for r in audit_rows)
            sev_counts = [(s, sev_map.get(s, 0)) for s in sev_order]
            pie_app = self._build_pie_drawing(
                "NetBackup Logs by Category",
                cat_counts,
                ["#0284c7", "#0d9488", "#d97706", "#dc2626", "#7c3aed", "#475569"],
            )
            bar_sev = self._build_bar_drawing(
                "NetBackup Logs by Severity",
                sev_counts,
                bar_color="#dc2626",
            )
            chart_rows.append([pie_app, bar_sev])

        if log_source in {"all", "nginx"}:
            status_groups = Counter()
            for r in nginx_rows:
                code = r["status"]
                if 200 <= code < 300:
                    status_groups["2xx OK"] += 1
                elif 300 <= code < 400:
                    status_groups["3xx Redirect"] += 1
                elif 400 <= code < 500:
                    status_groups["4xx Client Err"] += 1
                elif code >= 500:
                    status_groups["5xx Server Err"] += 1
            pie_nx = self._build_pie_drawing(
                "Nginx Requests by HTTP Status",
                [(k, status_groups[k]) for k in ["2xx OK", "3xx Redirect", "4xx Client Err", "5xx Server Err"]],
                ["#16a34a", "#0284c7", "#d97706", "#dc2626"],
            )
            method_counts = list(Counter(r["method"] for r in nginx_rows).most_common(6))
            bar_nx = self._build_bar_drawing(
                "Nginx Requests by HTTP Method",
                method_counts,
                bar_color="#0284c7",
            )
            chart_rows.append([pie_nx, bar_nx])

        if chart_rows:
            ct = Table(chart_rows, colWidths=[392, 392])
            ct.setStyle(TableStyle([
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            elements.append(ct)
            elements.append(Spacer(1, 10))

        def add_table(section_title: str, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> None:
            elements.append(Paragraph(f"{xml_escape(section_title)} ({len(rows)} entries)", sec_style))
            tbl_data: list[list[Any]] = [headers]
            if rows:
                for row in rows[:500]:
                    tbl_data.append([Paragraph(xml_escape(str(c)), cell_style) for c in row])
            else:
                tbl_data.append([Paragraph("No matching log entries in selected date range.", cell_style)] + [""] * (len(headers) - 1))

            t = Table(tbl_data, colWidths=col_widths, repeatRows=1)
            style_cmds = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2940")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
            if not rows:
                style_cmds.append(("SPAN", (0, 1), (-1, 1)))
            t.setStyle(TableStyle(style_cmds))
            elements.append(t)
            elements.append(Spacer(1, 10))

        if log_source in {"all", "app"}:
            add_table(
                "NetBackup Audit & Security Logs",
                ["Time (WIB)", "Category", "Severity", "Event Type", "IP", "User", "Message"],
                [
                    [
                        r.created_at.astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S"),
                        r.category,
                        r.severity,
                        r.event_type,
                        r.source_ip or "-",
                        r.username or "-",
                        r.message,
                    ]
                    for r in audit_rows
                ],
                [85, 65, 50, 120, 75, 60, 330],
            )

        if log_source in {"all", "nginx"}:
            add_table(
                "Nginx HTTP Access Logs",
                ["Time (WIB)", "Client IP", "Method", "Path", "Status", "Bytes", "User-Agent"],
                [
                    [
                        r["timestamp"].astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S"),
                        r["ip"],
                        r["method"],
                        r["path"],
                        str(r["status"]),
                        str(r["bytes"]),
                        r["user_agent"],
                    ]
                    for r in nginx_rows
                ],
                [85, 80, 45, 220, 45, 50, 260],
            )

        doc.build(elements, canvasmaker=NumberedCanvas)
        s_tag = start_dt.astimezone(WIB).strftime("%Y%m%d_%H%M")
        e_tag = end_dt.astimezone(WIB).strftime("%Y%m%d_%H%M")
        filename = f"audit_security_{log_source}_{s_tag}_{e_tag}.pdf"
        return buf.getvalue(), filename
