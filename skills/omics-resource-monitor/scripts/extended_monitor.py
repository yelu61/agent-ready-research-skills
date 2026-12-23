#!/usr/bin/env python3
"""Stratified collection, offline dashboards, notification plans and handoffs."""

from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Callable

import monitor_resources as core


STRATIFIED_PLAN_SCHEMA = "omics-stratified-plan/v1"
STRATIFIED_SNAPSHOT_SCHEMA = "omics-stratified-snapshot/v1"
NOTIFICATION_SCHEMA = "omics-notification-plan/v1"
HANDOFF_SCHEMA = "omics-resource-handoff/v1"
INTENTS = {"project_review", "dataset_search", "data_availability"}


def read_json(path: Path) -> dict:
    try:
        if path.stat().st_size > core.MAX_SNAPSHOT_BYTES:
            raise core.SnapshotError("JSON input exceeds the local size safety limit.")
        data = json.loads(path.read_text(encoding="utf-8"))
    except core.SnapshotError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise core.SnapshotError(f"Cannot read JSON input {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise core.SnapshotError("JSON input must contain an object.")
    return data


def validate_stratified_plan(plan: dict) -> dict:
    if plan.get("schema_version") != STRATIFIED_PLAN_SCHEMA:
        raise core.SnapshotError(f"Expected stratified plan schema {STRATIFIED_PLAN_SCHEMA}.")
    queries = plan.get("queries")
    if not isinstance(queries, list) or not queries:
        raise core.SnapshotError("A stratified plan needs a nonempty queries list.")
    known = {item["id"] for item in core.load_registry()["resources"]}
    identifiers = set()
    for index, query in enumerate(queries):
        if not isinstance(query, dict):
            raise core.SnapshotError(f"queries[{index}] must be an object.")
        query_id = query.get("id")
        if not isinstance(query_id, str) or not query_id.strip():
            raise core.SnapshotError(f"queries[{index}] needs a nonempty id.")
        if query_id in identifiers:
            raise core.SnapshotError(f"Duplicate stratified query id: {query_id}")
        identifiers.add(query_id)
        resource_id = query.get("resource_id")
        if resource_id not in known:
            raise core.SnapshotError(f"Unknown resource in stratified plan: {resource_id}")
        dimensions = query.get("dimensions")
        if not isinstance(dimensions, dict) or not dimensions:
            raise core.SnapshotError(f"Query {query_id} needs explicit dimensions.")
        for key, value in dimensions.items():
            if not isinstance(key, str) or not isinstance(value, str) or not value.strip():
                raise core.SnapshotError(f"Query {query_id} dimensions must be nonempty strings.")
        statistics = query.get("statistics")
        if not isinstance(statistics, dict):
            raise core.SnapshotError(f"Query {query_id} needs a statistics object.")
        for field in ("url", "unit", "definition", "parser"):
            if not isinstance(statistics.get(field), str) or not statistics[field].strip():
                raise core.SnapshotError(f"Query {query_id} lacks statistics.{field}.")
        if not statistics["url"].startswith("https://"):
            raise core.SnapshotError(f"Query {query_id} must use an HTTPS statistics URL.")
    return plan


def collect_stratified(
    plan: dict,
    *,
    fetch: Callable[[str, float], core.HttpPayload] = core.http_fetch,
    timeout: float = 20.0,
) -> dict:
    validate_stratified_plan(plan)
    if timeout <= 0:
        raise core.SnapshotError("Timeout must be greater than zero.")
    results = []
    for query in plan["queries"]:
        statistics = query["statistics"]
        record = {
            "id": query["id"],
            "resource_id": query["resource_id"],
            "dimensions": copy.deepcopy(query["dimensions"]),
            "metric_unit": statistics["unit"],
            "metric_definition": statistics["definition"],
        }
        try:
            payload = fetch(statistics["url"], timeout)
            value = core.parse_metric(statistics, payload.body)
        except core.CollectionError as exc:
            record.update({
                "status": "error",
                "metric": None,
                "source": {
                    "url": statistics["url"],
                    "retrieved_at": core.utc_now(),
                    "http_status": None,
                    "parser": statistics["parser"],
                    "response_sha256": None,
                },
                "error": {"code": exc.code, "message": exc.message},
            })
        else:
            record.update({
                "status": "ok",
                "metric": {
                    "value": value,
                    "unit": statistics["unit"],
                    "definition": statistics["definition"],
                },
                "source": {
                    "url": statistics["url"],
                    "retrieved_at": payload.retrieved_at,
                    "http_status": payload.status,
                    "parser": statistics["parser"],
                    "response_sha256": hashlib.sha256(payload.body).hexdigest(),
                },
                "error": None,
            })
        results.append(record)
    return {
        "schema_version": STRATIFIED_SNAPSHOT_SCHEMA,
        "generated_at": core.utc_now(),
        "queries": results,
    }


def validate_stratified_snapshot(data: dict) -> dict:
    if data.get("schema_version") != STRATIFIED_SNAPSHOT_SCHEMA:
        raise core.SnapshotError(f"Expected stratified snapshot schema {STRATIFIED_SNAPSHOT_SCHEMA}.")
    core.parse_timestamp(data.get("generated_at"), "generated_at")
    queries = data.get("queries")
    if not isinstance(queries, list):
        raise core.SnapshotError("Stratified snapshot queries must be a list.")
    identifiers = set()
    for item in queries:
        query_id = item.get("id") if isinstance(item, dict) else None
        if not isinstance(query_id, str) or not query_id:
            raise core.SnapshotError("Every stratified result needs a nonempty id.")
        if query_id in identifiers:
            raise core.SnapshotError(f"Duplicate stratified result id: {query_id}")
        identifiers.add(query_id)
        if not isinstance(item.get("dimensions"), dict):
            raise core.SnapshotError(f"Stratified result {query_id} lacks dimensions.")
        if item.get("status") == "ok":
            metric = item.get("metric")
            if not isinstance(metric, dict) or not isinstance(metric.get("value"), int):
                raise core.SnapshotError(f"Successful stratified result {query_id} lacks a metric.")
            if isinstance(metric["value"], bool) or metric["value"] < 0:
                raise core.SnapshotError(f"Stratified result {query_id} has an invalid metric.")
            if not isinstance(item.get("source"), dict):
                raise core.SnapshotError(f"Stratified result {query_id} lacks source evidence.")
        elif item.get("status") == "error":
            if item.get("metric") is not None or not isinstance(item.get("error"), dict):
                raise core.SnapshotError(f"Failed stratified result {query_id} has invalid error state.")
        else:
            raise core.SnapshotError(f"Stratified result {query_id} has invalid status.")
    return data


def timestamp_value(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def metric_signature(item: dict) -> tuple:
    metric = item.get("metric") or {}
    return (
        metric.get("unit", item.get("metric_unit")),
        metric.get("definition", item.get("metric_definition")),
    )


def trend_svg(resource_id: str, history: list[tuple[str, dict | None]], compatible: bool) -> str:
    present = [item for _, item in history if item is not None]
    missing = sum(item is None or item["status"] != "ok" for _, item in history)
    values = [
        item["metric"]["value"] for _, item in history
        if item is not None and item["status"] == "ok"
    ]
    if not compatible:
        return '<p class="warning">⚠ 口径变化，未绘制数值趋势。</p>'
    if not values:
        return '<p class="warning">⚠ 未获得可绘制的数值。</p>'
    width, height = 680, 180
    left, right, top, bottom = 58, 22, 20, 42
    plot_width = width - left - right
    low, high = min(values), max(values)
    spread = high - low

    def x(index: int) -> float:
        return left + (plot_width * index / max(1, len(history) - 1))

    def y(value: int) -> float:
        if spread == 0:
            return top + (height - top - bottom) / 2
        return top + (high - value) * (height - top - bottom) / spread

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{esc(resource_id)} 时间趋势，缺失值不插值" '
        f'data-missing="{missing}" data-points="{len(history)}">',
        f'<line class="axis" x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}"/>',
        f'<text class="axis-label" x="4" y="{y(high)+4}">{esc(high)}</text>',
        f'<text class="axis-label" x="4" y="{y(low)+4}">{esc(low)}</text>',
    ]
    for index in range(len(history) - 1):
        before = history[index][1]
        after = history[index + 1][1]
        if (
            before is not None and after is not None
            and before["status"] == "ok" and after["status"] == "ok"
        ):
            parts.append(
                f'<line class="trend" x1="{x(index):.2f}" y1="{y(before["metric"]["value"]):.2f}" '
                f'x2="{x(index+1):.2f}" y2="{y(after["metric"]["value"]):.2f}"/>'
            )
    for index, (observed_at, item) in enumerate(history):
        if item is None or item["status"] != "ok":
            parts.append(
                f'<text class="missing" x="{x(index):.2f}" y="{height-bottom-8}" text-anchor="middle">×</text>'
            )
            continue
        value = item["metric"]["value"]
        parts.append(
            f'<circle class="point" cx="{x(index):.2f}" cy="{y(value):.2f}" r="4"/>'
        )
        parts.append(
            f'<circle class="hit" cx="{x(index):.2f}" cy="{y(value):.2f}" r="12" '
            f'tabindex="0"><title>{esc(observed_at)} — {esc(value)}</title></circle>'
        )
        parts.append(
            f'<text class="date-label" x="{x(index):.2f}" y="{height-12}" text-anchor="middle">'
            f'{esc(observed_at[:10])}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def dashboard_html(snapshots: list[dict]) -> str:
    if not snapshots:
        raise core.SnapshotError("Dashboard needs at least one snapshot.")
    for data in snapshots:
        core.validate_snapshot(data)
    snapshots = sorted(snapshots, key=lambda item: timestamp_value(item["generated_at"]))
    latest = snapshots[-1]
    order = [item["id"] for item in latest["resources"]]
    known = set(order)
    for data in snapshots:
        for item in data["resources"]:
            if item["id"] not in known:
                order.append(item["id"])
                known.add(item["id"])
    maps = [{item["id"]: item for item in data["resources"]} for data in snapshots]
    latest_map = maps[-1]
    succeeded = sum(item["status"] == "ok" for item in latest["resources"])
    failed = len(latest["resources"]) - succeeded

    css = """
:root{color-scheme:light;--page:#f9f9f7;--surface:#fcfcfb;--ink:#0b0b0b;--secondary:#52514e;--muted:#898781;--grid:#e1e0d9;--axis:#c3c2b7;--series:#2a78d6;--critical:#d03b3b;--border:rgba(11,11,11,.10)}
:root[data-theme="dark"]{color-scheme:dark;--page:#0d0d0d;--surface:#1a1a19;--ink:#f0efec;--secondary:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;--series:#3987e5;--critical:#d03b3b;--border:rgba(255,255,255,.10)}
@media(prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;--page:#0d0d0d;--surface:#1a1a19;--ink:#f0efec;--secondary:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;--series:#3987e5;--critical:#d03b3b;--border:rgba(255,255,255,.10)}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.5}main{max-width:1180px;margin:auto;padding:32px 20px}h1{font-size:28px;margin:0 0 8px}h2{font-size:20px;margin:32px 0 12px}.sub{color:var(--secondary)}.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:24px 0}.kpi,.card{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:18px}.kpi .value{font-size:36px;font-weight:650}.kpi .label{color:var(--secondary)}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:16px}.card h3{margin:0;font-size:17px;overflow-wrap:anywhere}.meta{color:var(--secondary);font-size:13px}.current{font-size:30px;font-weight:650;margin:8px 0}.status-ok{color:var(--ink)}.status-error{color:var(--critical)}svg{width:100%;height:auto;overflow:visible}.axis{stroke:var(--axis);stroke-width:1}.trend{stroke:var(--series);stroke-width:2;stroke-linecap:round}.point{fill:var(--series);stroke:var(--surface);stroke-width:2}.hit{fill:transparent;cursor:pointer}.hit:focus{outline:none;stroke:var(--ink);stroke-width:2}.axis-label,.date-label{fill:var(--muted);font-size:11px;font-variant-numeric:tabular-nums}.missing{fill:var(--critical);font-size:16px}.warning{color:var(--critical)}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;border-bottom:1px solid var(--grid);padding:9px;vertical-align:top}td.num{text-align:right;font-variant-numeric:tabular-nums}.table-wrap{overflow-x:auto;background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:8px}.note{font-size:13px;color:var(--secondary)}
"""
    parts = [
        "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>公共组学资源监测仪表盘</title><style>", css, "</style></head><body><main>",
        "<h1>公共组学资源监测仪表盘</h1>",
        f'<p class="sub">最新快照：{esc(latest["generated_at"])}；历史快照：{len(snapshots)} 个。完全离线生成，无外部脚本或字体。</p>',
        '<section class="kpis" aria-label="最新采集摘要">',
        f'<div class="kpi"><div class="value">{len(latest["resources"])}</div><div class="label">最新快照资源数</div></div>',
        f'<div class="kpi"><div class="value">{succeeded}</div><div class="label">✓ 采集成功</div></div>',
        f'<div class="kpi"><div class="value">{failed}</div><div class="label">⚠ 采集失败</div></div>',
        "</section><h2>资源趋势</h2>",
        '<p class="note">每个资源使用独立纵轴；跨资源不比较绝对高度。失败或缺失显示为 ×，不插值；口径变化时不绘制趋势线。</p>',
        '<section class="grid">',
    ]
    table_rows = []
    for resource_id in order:
        history = [
            (data["generated_at"], mapping.get(resource_id))
            for data, mapping in zip(snapshots, maps)
        ]
        present = [item for _, item in history if item is not None]
        current = latest_map.get(resource_id) or present[-1]
        signatures = {metric_signature(item) for item in present if any(metric_signature(item))}
        compatible = len(signatures) <= 1
        name = current.get("name", resource_id)
        if current["status"] == "ok":
            value = str(current["metric"]["value"])
            unit = current["metric"].get("unit", "")
            status = '<span class="status-ok">✓ 成功</span>'
        else:
            value = "未获得"
            unit = current.get("metric_unit") or ""
            status = '<span class="status-error">⚠ 采集失败</span>'
        parts.extend([
            '<article class="card">',
            f"<h3>{esc(name)}</h3>",
            f'<div class="meta">{esc(resource_id)} · {esc(current.get("category") or "未分类")}</div>',
            f'<div class="current">{esc(value)}</div><div class="meta">{esc(unit)} · {status}</div>',
            trend_svg(resource_id, history, compatible),
            "</article>",
        ])
        for observed_at, item in history:
            if item is None:
                row_value, row_unit, row_status, definition = "", "", "未包含", ""
            elif item["status"] == "ok":
                row_value = str(item["metric"]["value"])
                row_unit = item["metric"].get("unit", "")
                row_status = "成功"
                definition = item["metric"].get("definition", "")
            else:
                row_value = "未获得"
                row_unit = item.get("metric_unit") or ""
                row_status = f"失败：{item['error']['code']}"
                definition = item.get("metric_definition") or ""
            table_rows.append(
                f"<tr><td>{esc(item.get('name', resource_id) if item else name)}</td>"
                f"<td>{esc(observed_at)}</td><td class=\"num\">{esc(row_value)}</td>"
                f"<td>{esc(row_unit)}</td><td>{esc(row_status)}</td><td>{esc(definition)}</td></tr>"
            )
    parts.extend([
        "</section><h2>完整数据表</h2>",
        '<div class="table-wrap"><table><thead><tr><th>资源</th><th>快照时间</th><th>数值</th><th>单位</th><th>状态</th><th>统计口径</th></tr></thead><tbody>',
        *table_rows,
        "</tbody></table></div>",
        '<p class="note">数值仅描述对应查询和统计口径；接口失败不表示零，资源方更新时间与本地快照时间分别解释。</p>',
        "</main></body></html>\n",
    ])
    return "".join(parts)


def notification_plan(old: dict, new: dict, *, include_numeric_changes: bool = False) -> dict:
    comparison = core.compare_snapshots(old, new)
    events = []
    for item in comparison["changes"]:
        kind = None
        if item["comparison"] == "not_comparable":
            kind = "metric_definition_changed"
        elif item["comparison"] == "status_changed":
            kind = "collection_status_changed"
        elif item["comparison"] == "unavailable":
            kind = "collection_unavailable"
        elif item["comparison"] == "added":
            kind = "resource_added"
        elif item["comparison"] == "removed":
            kind = "resource_removed"
        elif (
            item["comparison"] == "comparable"
            and item["change"] != 0
            and include_numeric_changes
        ):
            kind = "metric_changed"
        if kind is not None:
            events.append({
                "kind": kind,
                "resource_id": item["id"],
                "old_status": item["old_status"],
                "new_status": item["new_status"],
                "old_value": item["old_value"],
                "new_value": item["new_value"],
                "change": item["change"],
                "comparison": item["comparison"],
            })
    return {
        "schema_version": NOTIFICATION_SCHEMA,
        "generated_at": core.utc_now(),
        "old_snapshot_generated_at": old["generated_at"],
        "new_snapshot_generated_at": new["generated_at"],
        "delivery_status": "not_sent",
        "external_delivery": False,
        "numeric_changes_included": include_numeric_changes,
        "events": events,
    }


def build_handoff(data: dict, resource_ids: list[str], accessions: list[str], intent: str) -> dict:
    core.validate_snapshot(data)
    if intent not in INTENTS:
        raise core.SnapshotError(f"Unsupported handoff intent: {intent}")
    by_id = {item["id"]: item for item in data["resources"]}
    requested = list(dict.fromkeys(resource_ids))
    unknown = [item for item in requested if item not in by_id]
    if unknown:
        raise core.SnapshotError(f"Unknown resource id(s): {', '.join(unknown)}")
    if not requested:
        raise core.SnapshotError("A handoff needs at least one resource id.")
    cleaned_accessions = []
    for accession in accessions:
        if not isinstance(accession, str) or not accession.strip():
            raise core.SnapshotError("Dataset accessions must be nonempty strings.")
        if accession.strip() not in cleaned_accessions:
            cleaned_accessions.append(accession.strip())
    return {
        "schema_version": HANDOFF_SCHEMA,
        "generated_at": core.utc_now(),
        "intent": intent,
        "source_snapshot_generated_at": data["generated_at"],
        "resources": [copy.deepcopy(by_id[item]) for item in requested],
        "dataset_accessions": cleaned_accessions,
        "accession_verification": "not_checked",
        "downstream_execution": "not_started",
        "limitations": [
            "Accession existence and dataset-level access have not been checked by this handoff.",
            "A handoff does not authorize downloading, analysis, project edits or manuscript changes.",
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    stratify = subparsers.add_parser("stratify", help="Collect explicit dimensioned query plans.")
    stratify.add_argument("plan", type=Path)
    stratify.add_argument("--timeout", type=float, default=20.0)
    stratify.add_argument("--output", type=Path)
    stratify.add_argument("--force", action="store_true")

    dashboard = subparsers.add_parser("dashboard", help="Render an offline HTML dashboard from snapshots.")
    dashboard.add_argument("snapshots", type=Path, nargs="+")
    dashboard.add_argument("--output", type=Path)
    dashboard.add_argument("--force", action="store_true")

    notify = subparsers.add_parser("notify-plan", help="Build but never send a notification payload.")
    notify.add_argument("old_snapshot", type=Path)
    notify.add_argument("new_snapshot", type=Path)
    notify.add_argument("--include-numeric-changes", action="store_true")
    notify.add_argument("--output", type=Path)
    notify.add_argument("--force", action="store_true")

    handoff = subparsers.add_parser("handoff", help="Build a standard downstream handoff JSON.")
    handoff.add_argument("snapshot", type=Path)
    handoff.add_argument("--resources", required=True, help="Comma-separated resource IDs.")
    handoff.add_argument("--accession", action="append", default=[])
    handoff.add_argument("--intent", choices=sorted(INTENTS), required=True)
    handoff.add_argument("--output", type=Path)
    handoff.add_argument("--force", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "stratify":
            result = collect_stratified(read_json(args.plan), timeout=args.timeout)
            core.write_output(core.json_text(result), args.output, args.force)
            return 2 if any(item["status"] == "error" for item in result["queries"]) else 0
        if args.command == "dashboard":
            data = [core.read_snapshot(path) for path in args.snapshots]
            core.write_output(dashboard_html(data), args.output, args.force)
            return 0
        if args.command == "notify-plan":
            result = notification_plan(
                core.read_snapshot(args.old_snapshot),
                core.read_snapshot(args.new_snapshot),
                include_numeric_changes=args.include_numeric_changes,
            )
            core.write_output(core.json_text(result), args.output, args.force)
            return 0
        if args.command == "handoff":
            resources = [item.strip() for item in args.resources.split(",") if item.strip()]
            result = build_handoff(core.read_snapshot(args.snapshot), resources, args.accession, args.intent)
            core.write_output(core.json_text(result), args.output, args.force)
            return 0
    except (core.CollectionError, core.SnapshotError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
