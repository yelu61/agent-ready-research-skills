#!/usr/bin/env python3
"""Collect, validate, report and compare public omics-resource snapshots."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import socket
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib import error, request


SKILL_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = SKILL_ROOT / "assets" / "resource-registry.json"
SNAPSHOT_SCHEMA = "omics-resource-snapshot/v1"
REPORT_SCHEMA = "omics-resource-report/v1"
COMPARISON_SCHEMA = "omics-resource-comparison/v1"
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_SNAPSHOT_BYTES = 32 * 1024 * 1024


class CollectionError(Exception):
    """An expected source or response failure with a stable machine code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class SnapshotError(ValueError):
    """A snapshot or registry does not satisfy the local data contract."""


@dataclass(frozen=True)
class HttpPayload:
    body: bytes
    status: int
    retrieved_at: str


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def load_registry() -> dict:
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SnapshotError(f"Cannot read bundled resource registry: {exc}") from exc
    if registry.get("schema_version") != "omics-resource-registry/v1":
        raise SnapshotError("Unsupported resource registry schema.")
    resources = registry.get("resources")
    if not isinstance(resources, list) or not resources:
        raise SnapshotError("Resource registry must contain a nonempty resources list.")
    identifiers = set()
    for item in resources:
        resource_id = item.get("id")
        if not isinstance(resource_id, str) or not resource_id:
            raise SnapshotError("Every registry resource needs a nonempty id.")
        if resource_id in identifiers:
            raise SnapshotError(f"Registry contains duplicate resource id: {resource_id}")
        identifiers.add(resource_id)
        statistics = item.get("statistics")
        if statistics is None:
            continue
        if not isinstance(statistics, dict):
            raise SnapshotError(f"Resource {resource_id} has invalid statistics metadata.")
        for key in ("url", "unit", "definition", "parser"):
            if not isinstance(statistics.get(key), str) or not statistics[key]:
                raise SnapshotError(f"Resource {resource_id} lacks statistics.{key}.")
        if not statistics["url"].startswith("https://"):
            raise SnapshotError(f"Resource {resource_id} must use an HTTPS endpoint.")
    for item in resources:
        for upstream in item.get("upstream_resources", []):
            if upstream not in identifiers:
                raise SnapshotError(
                    f"Resource {item['id']} references unknown upstream resource: {upstream}"
                )
    return registry


def http_fetch(url: str, timeout: float) -> HttpPayload:
    req = request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "omics-resource-monitor/0.1 (resource metadata audit)",
        },
    )
    try:
        with request.urlopen(req, timeout=timeout) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise CollectionError(
                    "response_too_large",
                    f"Response exceeds the {MAX_RESPONSE_BYTES}-byte safety limit.",
                )
            return HttpPayload(
                body=body,
                status=getattr(response, "status", 200),
                retrieved_at=utc_now(),
            )
    except error.HTTPError as exc:
        raise CollectionError("http_error", f"Resource endpoint returned HTTP {exc.code}.") from exc
    except (socket.timeout, TimeoutError) as exc:
        raise CollectionError("timeout", "Resource endpoint request timed out.") from exc
    except error.URLError as exc:
        if isinstance(exc.reason, (socket.timeout, TimeoutError)):
            raise CollectionError("timeout", "Resource endpoint request timed out.") from exc
        raise CollectionError("network_error", f"Resource endpoint network error: {exc.reason}") from exc


def nested_value(payload, path: str):
    value = payload
    for part in path.split(".") if path else []:
        if not isinstance(value, dict) or part not in value:
            raise CollectionError(
                "invalid_response", f"Response does not contain the expected path: {path}"
            )
        value = value[part]
    return value


def parse_metric(statistics: dict, body: bytes) -> int:
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise CollectionError("invalid_response", "Resource endpoint did not return valid UTF-8 JSON.") from exc
    parser = statistics["parser"]
    if parser.startswith("json_path:"):
        value = nested_value(payload, parser.removeprefix("json_path:"))
    elif parser.startswith("json_length:"):
        value = nested_value(payload, parser.removeprefix("json_length:"))
        if not isinstance(value, list):
            raise CollectionError("invalid_response", "Expected a JSON list for a length metric.")
        value = len(value)
    else:
        raise CollectionError("invalid_registry", f"Unsupported response parser: {parser}")
    if isinstance(value, bool):
        raise CollectionError("invalid_response", "Metric value must be an integer, not a boolean.")
    if isinstance(value, str) and value.isdigit():
        value = int(value)
    if not isinstance(value, int) or value < 0:
        raise CollectionError("invalid_response", "Metric value must be a nonnegative integer.")
    return value


def base_record(item: dict) -> dict:
    statistics = item.get("statistics") or {}
    return {
        "id": item["id"],
        "name": item["name"],
        "homepage": item.get("homepage"),
        "modalities": item.get("modalities", []),
        "access": item.get("access", "unknown"),
        "access_reference": item.get("access_reference"),
        "category": item.get("category"),
        "resource_kind": item.get("resource_kind"),
        "scope": item.get("scope"),
        "aliases": item.get("aliases", []),
        "upstream_resources": item.get("upstream_resources", []),
        "source_basis": item.get("source_basis"),
        "verification_status": item.get("verification_status"),
        "publication_hint": item.get("publication_hint"),
        "metric_unit": statistics.get("unit"),
        "metric_definition": statistics.get("definition"),
        "resource_updated_at": None,
    }


def collect_resource(item: dict, fetch: Callable[[str, float], HttpPayload], timeout: float) -> dict:
    record = base_record(item)
    statistics = item.get("statistics")
    if statistics is None:
        record.update({
            "status": "error",
            "metric": None,
            "source": None,
            "error": {
                "code": "collector_unavailable",
                "message": "This registry entry has no verified automatic statistics adapter.",
            },
        })
        return record
    try:
        payload = fetch(statistics["url"], timeout)
        value = parse_metric(statistics, payload.body)
    except CollectionError as exc:
        record.update({
            "status": "error",
            "metric": None,
            "source": {
                "url": statistics["url"],
                "retrieved_at": utc_now(),
                "http_status": None,
                "parser": statistics["parser"],
                "response_sha256": None,
            },
            "error": {"code": exc.code, "message": exc.message},
        })
        return record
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
    return record


def collect_snapshot(
    resources: list[dict],
    *,
    fetch: Callable[[str, float], HttpPayload] = http_fetch,
    timeout: float = 20.0,
) -> dict:
    return {
        "schema_version": SNAPSHOT_SCHEMA,
        "generated_at": utc_now(),
        "resources": [collect_resource(item, fetch, timeout) for item in resources],
    }


def parse_timestamp(value, label: str) -> None:
    if not isinstance(value, str):
        raise SnapshotError(f"{label} must be an ISO-8601 string.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SnapshotError(f"{label} is not a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise SnapshotError(f"{label} must include a timezone.")


def validate_snapshot(data: dict) -> dict:
    if not isinstance(data, dict) or data.get("schema_version") != SNAPSHOT_SCHEMA:
        raise SnapshotError(f"Expected snapshot schema {SNAPSHOT_SCHEMA}.")
    parse_timestamp(data.get("generated_at"), "generated_at")
    resources = data.get("resources")
    if not isinstance(resources, list):
        raise SnapshotError("Snapshot resources must be a list.")
    identifiers = set()
    for index, item in enumerate(resources):
        label = f"resources[{index}]"
        if not isinstance(item, dict):
            raise SnapshotError(f"{label} must be an object.")
        resource_id = item.get("id")
        if not isinstance(resource_id, str) or not resource_id:
            raise SnapshotError(f"{label} needs a nonempty id.")
        if resource_id in identifiers:
            raise SnapshotError(f"Snapshot contains duplicate resource id: {resource_id}")
        identifiers.add(resource_id)
        status = item.get("status")
        if status not in {"ok", "error"}:
            raise SnapshotError(f"Resource {resource_id} has invalid status {status!r}.")
        source = item.get("source")
        if source is not None:
            if not isinstance(source, dict) or not isinstance(source.get("url"), str):
                raise SnapshotError(f"Resource {resource_id} has an invalid source record.")
            parse_timestamp(source.get("retrieved_at"), f"{resource_id}.source.retrieved_at")
        if status == "ok":
            metric = item.get("metric")
            if not isinstance(metric, dict):
                raise SnapshotError(f"Successful resource {resource_id} needs a metric.")
            value = metric.get("value")
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise SnapshotError(f"Resource {resource_id} metric must be a nonnegative integer.")
            if source is None:
                raise SnapshotError(f"Successful resource {resource_id} needs source evidence.")
            if item.get("error") is not None:
                raise SnapshotError(f"Successful resource {resource_id} cannot contain an error.")
        else:
            if item.get("metric") is not None:
                raise SnapshotError(f"Failed resource {resource_id} must not contain a metric value.")
            detail = item.get("error")
            if (
                not isinstance(detail, dict)
                or not isinstance(detail.get("code"), str)
                or not isinstance(detail.get("message"), str)
            ):
                raise SnapshotError(f"Failed resource {resource_id} needs an error detail.")
    return data


def read_snapshot(path: Path) -> dict:
    try:
        if path.stat().st_size > MAX_SNAPSHOT_BYTES:
            raise SnapshotError("Snapshot exceeds the local size safety limit.")
        data = json.loads(path.read_text(encoding="utf-8"))
    except SnapshotError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SnapshotError(f"Cannot read snapshot {path}: {exc}") from exc
    return validate_snapshot(data)


def report_object(data: dict) -> dict:
    resources = data["resources"]
    return {
        "schema_version": REPORT_SCHEMA,
        "generated_at": utc_now(),
        "snapshot_generated_at": data["generated_at"],
        "summary": {
            "total": len(resources),
            "succeeded": sum(item["status"] == "ok" for item in resources),
            "failed": sum(item["status"] == "error" for item in resources),
        },
        "resources": resources,
    }


def markdown_escape(value) -> str:
    if value is None:
        return ""
    return str(value).replace("|", "\\|").replace("\n", " ")


def report_markdown(data: dict) -> str:
    report = report_object(data)
    lines = [
        "# 公共组学数据资源监测报告",
        "",
        f"- 快照时间：{data['generated_at']}",
        f"- 报告生成时间：{report['generated_at']}",
        f"- 采集结果：{report['summary']['succeeded']} 成功，{report['summary']['failed']} 失败",
        "",
        "| 资源 | 访问级别 | 组学类型 | 指标单位 | 数值 | 接口状态 |",
        "| --- | --- | --- | --- | ---: | --- |",
    ]
    for item in data["resources"]:
        value = item["metric"]["value"] if item["status"] == "ok" else "未获得"
        status = "成功" if item["status"] == "ok" else f"采集失败：{item['error']['code']}"
        lines.append(
            "| {name} | {access} | {modalities} | {unit} | {value} | {status} |".format(
                name=markdown_escape(item.get("name", item["id"])),
                access=markdown_escape(item.get("access", "unknown")),
                modalities=markdown_escape(", ".join(item.get("modalities", []))),
                unit=markdown_escape(item.get("metric_unit", "")),
                value=value,
                status=markdown_escape(status),
            )
        )
    lines.extend([
        "",
        "## 统计口径与来源",
        "",
        "不同资源的单位和统计口径不可直接相加；接口失败不表示资源数量为零。",
        "资源方内容更新时间与本次本地核验时间是不同字段，未由接口提供时不作推断。",
        "",
    ])
    for item in data["resources"]:
        metric = item.get("metric") or {}
        unit = metric.get("unit", item.get("metric_unit", ""))
        definition = metric.get("definition", item.get("metric_definition", "")) or "未定义自动统计指标"
        source = item.get("source") or {}
        lines.append(f"### {item.get('name', item['id'])}")
        lines.append("")
        lines.append(f"- 类别：{item.get('category') or '未记录'}；资源类型：{item.get('resource_kind') or '未记录'}")
        lines.append(f"- 范围：{item.get('scope') or '未记录'}")
        lines.append(f"- 核验状态：{item.get('verification_status') or '未记录'}")
        lines.append(f"- 定义：{definition}（单位：{unit or '未标明'}）")
        lines.append(f"- 资源主页：{item.get('homepage') or '未记录'}")
        lines.append(f"- 访问说明：{item.get('access_reference') or '未记录'}")
        lines.append(f"- 统计查询：{source.get('url', '未记录')}")
        lines.append(f"- 响应 SHA-256：{source.get('response_sha256') or '未获得'}")
        if item["status"] == "error":
            lines.append(f"- 失败原因：{item['error']['message']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def report_csv(data: dict) -> str:
    output = io.StringIO(newline="")
    fields = [
        "resource_id", "name", "homepage", "modalities", "access", "access_reference",
        "category", "resource_kind", "scope", "upstream_resources", "source_basis",
        "verification_status", "status", "metric_value", "metric_unit", "metric_definition",
        "source_url", "retrieved_at", "http_status", "response_sha256", "resource_updated_at",
        "error_code", "error_message",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for item in data["resources"]:
        metric = item.get("metric") or {}
        source = item.get("source") or {}
        detail = item.get("error") or {}
        writer.writerow({
            "resource_id": item["id"],
            "name": item.get("name", ""),
            "homepage": item.get("homepage", ""),
            "modalities": ";".join(item.get("modalities", [])),
            "access": item.get("access", ""),
            "access_reference": item.get("access_reference", ""),
            "category": item.get("category") or "",
            "resource_kind": item.get("resource_kind") or "",
            "scope": item.get("scope") or "",
            "upstream_resources": ";".join(item.get("upstream_resources", [])),
            "source_basis": item.get("source_basis") or "",
            "verification_status": item.get("verification_status") or "",
            "status": item["status"],
            "metric_value": metric.get("value", ""),
            "metric_unit": metric.get("unit", item.get("metric_unit", "")),
            "metric_definition": metric.get("definition", item.get("metric_definition", "")),
            "source_url": source.get("url", ""),
            "retrieved_at": source.get("retrieved_at", ""),
            "http_status": source.get("http_status") or "",
            "response_sha256": source.get("response_sha256") or "",
            "resource_updated_at": item.get("resource_updated_at") or "",
            "error_code": detail.get("code", ""),
            "error_message": detail.get("message", ""),
        })
    return output.getvalue()


def compare_snapshots(old: dict, new: dict) -> dict:
    validate_snapshot(old)
    validate_snapshot(new)
    old_items = {item["id"]: item for item in old["resources"]}
    new_items = {item["id"]: item for item in new["resources"]}
    order = list(old_items) + [key for key in new_items if key not in old_items]
    changes = []
    summary = {
        "added": 0, "removed": 0, "comparable": 0, "changed": 0,
        "not_comparable": 0, "status_changed": 0, "unavailable": 0,
    }
    for resource_id in order:
        before = old_items.get(resource_id)
        after = new_items.get(resource_id)
        shown = after or before
        change = {
            "id": resource_id,
            "name": shown.get("name", resource_id),
            "old_status": before["status"] if before else None,
            "new_status": after["status"] if after else None,
            "old_value": before["metric"]["value"] if before and before["status"] == "ok" else None,
            "new_value": after["metric"]["value"] if after and after["status"] == "ok" else None,
            "change": None,
        }
        if before is None:
            comparison = "added"
        elif after is None:
            comparison = "removed"
        elif before["status"] != "ok" or after["status"] != "ok":
            comparison = "status_changed" if before["status"] != after["status"] else "unavailable"
        else:
            old_metric = before["metric"]
            new_metric = after["metric"]
            if old_metric.get("unit") != new_metric.get("unit") or old_metric.get("definition") != new_metric.get("definition"):
                comparison = "not_comparable"
            else:
                comparison = "comparable"
                change["change"] = new_metric["value"] - old_metric["value"]
                change["unit"] = new_metric.get("unit", "")
        change["comparison"] = comparison
        summary[comparison] += 1
        if comparison == "comparable" and change["change"] != 0:
            summary["changed"] += 1
        changes.append(change)
    return {
        "schema_version": COMPARISON_SCHEMA,
        "generated_at": utc_now(),
        "old_snapshot_generated_at": old["generated_at"],
        "new_snapshot_generated_at": new["generated_at"],
        "summary": summary,
        "changes": changes,
    }


def comparison_csv(comparison: dict) -> str:
    output = io.StringIO(newline="")
    fields = ["resource_id", "name", "comparison", "old_status", "new_status", "old_value", "new_value", "change", "unit"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for item in comparison["changes"]:
        writer.writerow({
            "resource_id": item["id"],
            "name": item["name"],
            "comparison": item["comparison"],
            "old_status": item["old_status"],
            "new_status": item["new_status"],
            "old_value": "" if item["old_value"] is None else item["old_value"],
            "new_value": "" if item["new_value"] is None else item["new_value"],
            "change": "" if item["change"] is None else item["change"],
            "unit": item.get("unit", ""),
        })
    return output.getvalue()


def comparison_markdown(comparison: dict) -> str:
    labels = {
        "added": "新增", "removed": "移除", "comparable": "可比",
        "not_comparable": "口径变化，不可直接比较", "status_changed": "状态变化",
        "unavailable": "两次均未同时获得有效值",
    }
    lines = [
        "# 公共组学资源快照差异",
        "",
        f"- 旧快照：{comparison['old_snapshot_generated_at']}",
        f"- 新快照：{comparison['new_snapshot_generated_at']}",
        "",
        "| 资源 | 比较状态 | 旧值 | 新值 | 变化 | 单位 |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for item in comparison["changes"]:
        lines.append("| {name} | {comparison} | {old} | {new} | {change} | {unit} |".format(
            name=markdown_escape(item["name"]),
            comparison=labels[item["comparison"]],
            old="未获得" if item["old_value"] is None else item["old_value"],
            new="未获得" if item["new_value"] is None else item["new_value"],
            change="不可计算" if item["change"] is None else item["change"],
            unit=markdown_escape(item.get("unit", "")),
        ))
    lines.extend(["", "只有状态和统计口径均一致时才计算数值差；缺失或失败不按零处理。", ""])
    return "\n".join(lines)


def json_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def write_output(text: str, output: Path | None, force: bool = False) -> None:
    if output is None:
        sys.stdout.write(text)
        return
    if output.exists() and not force:
        raise OSError(f"Output already exists: {output}; use --force to replace it.")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_name = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="", dir=output.parent,
            prefix=f".{output.name}.", suffix=".tmp", delete=False,
        ) as handle:
            handle.write(text)
            temporary_name = handle.name
        os.replace(temporary_name, output)
    finally:
        if temporary_name is not None and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def selected_resources(registry: dict, value: str) -> list[dict]:
    requested = [item.strip() for item in value.split(",") if item.strip()]
    by_id = {item["id"]: item for item in registry["resources"]}
    unknown = [item for item in requested if item not in by_id]
    if unknown:
        raise SnapshotError(f"Unknown resource id(s): {', '.join(unknown)}")
    if not requested:
        raise SnapshotError("Select at least one resource id.")
    return [by_id[item] for item in requested]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    collect = subparsers.add_parser("collect", help="Collect a new source-attributed JSON snapshot.")
    collect.add_argument("--resources", default="geo,sra,biostudies,gdc,pride,metabolights")
    collect.add_argument("--timeout", type=float, default=20.0)
    collect.add_argument("--output", type=Path)
    collect.add_argument("--force", action="store_true")

    report = subparsers.add_parser("report", help="Render a snapshot without network access.")
    report.add_argument("snapshot", type=Path)
    report.add_argument("--format", choices=("markdown", "csv", "json"), default="markdown")
    report.add_argument("--output", type=Path)
    report.add_argument("--force", action="store_true")

    compare = subparsers.add_parser("compare", help="Compare two snapshots without network access.")
    compare.add_argument("old_snapshot", type=Path)
    compare.add_argument("new_snapshot", type=Path)
    compare.add_argument("--format", choices=("markdown", "csv", "json"), default="markdown")
    compare.add_argument("--output", type=Path)
    compare.add_argument("--force", action="store_true")

    validate = subparsers.add_parser("validate", help="Validate a snapshot without network access.")
    validate.add_argument("snapshot", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "collect":
            if args.timeout <= 0:
                raise SnapshotError("Timeout must be greater than zero.")
            resources = selected_resources(load_registry(), args.resources)
            data = collect_snapshot(resources, timeout=args.timeout)
            write_output(json_text(data), args.output, args.force)
            return 2 if any(item["status"] == "error" for item in data["resources"]) else 0
        if args.command == "report":
            data = read_snapshot(args.snapshot)
            if args.format == "json":
                text = json_text(report_object(data))
            elif args.format == "csv":
                text = report_csv(data)
            else:
                text = report_markdown(data)
            write_output(text, args.output, args.force)
            return 0
        if args.command == "compare":
            comparison = compare_snapshots(
                read_snapshot(args.old_snapshot), read_snapshot(args.new_snapshot)
            )
            if args.format == "json":
                text = json_text(comparison)
            elif args.format == "csv":
                text = comparison_csv(comparison)
            else:
                text = comparison_markdown(comparison)
            write_output(text, args.output, args.force)
            return 0
        if args.command == "validate":
            data = read_snapshot(args.snapshot)
            sys.stdout.write(json_text({
                "schema_version": "omics-resource-validation/v1",
                "valid": True,
                "resources": len(data["resources"]),
            }))
            return 0
    except (CollectionError, SnapshotError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
