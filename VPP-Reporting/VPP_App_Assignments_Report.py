#!/usr/bin/env python3
"""
vpp_app_assignments_report.py

Reports Apple Apps and Books / VPP app license assignments by app and device serial.

Uses only:
  - Apple VPP / Apps and Books API token from --token-file
  - Apple /mdm/v2/assets for license counts
  - Apple /mdm/v2/assignments for device serial assignments
  - Apple metadata lookup by adamId for app name / bundleId when available

No MDM inventory join is performed.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

APPLE_API_BASE = "https://vpp.itunes.apple.com/mdm/v2"
PUBLIC_LOOKUP_URL = "https://itunes.apple.com/lookup"
ORG_LOOKUP_URL = "https://uclient-api.itunes.apple.com/WebObjects/MZStorePlatform.woa/wa/lookup"


def read_token(token_file: str) -> str:
    token = Path(token_file).read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError(f"Token file is empty: {token_file}")
    return token


def to_int(value: Any, default: int = 0) -> int:
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def http_get_json(
    url: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 60,
    max_retries: int = 4,
) -> dict[str, Any]:
    query = urlencode(params or {}, doseq=True)
    full_url = f"{url}?{query}" if query else url
    last_error: Exception | None = None

    for attempt in range(max_retries + 1):
        request = Request(full_url, headers=headers or {}, method="GET")

        try:
            with urlopen(request, timeout=timeout) as response:
                raw_body = response.read().decode("utf-8", errors="replace")
                return json.loads(raw_body) if raw_body.strip() else {}

        except HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            status_code = error.code
            retry_after = error.headers.get("Retry-After")
            last_error = RuntimeError(
                f"HTTP {status_code} from {url}\n"
                f"query={query}\n"
                f"responseBody={body[:3000]}"
            )

            if status_code in {429, 500, 502, 503, 504} and attempt < max_retries:
                sleep_seconds = to_int(retry_after, default=min(2 ** attempt, 30))
                time.sleep(max(sleep_seconds, 1))
                continue

            raise last_error from error

        except (URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error
            if attempt < max_retries:
                time.sleep(min(2 ** attempt, 30))
                continue
            raise RuntimeError(f"Failed GET {full_url}: {error}") from error

    raise RuntimeError(f"Failed GET {full_url}: {last_error}")


def apple_get(token: str, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    return http_get_json(
        f"{APPLE_API_BASE}{path}",
        params=params,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
    )


def get_paged_collection(
    token: str,
    path: str,
    collection_key: str,
    params: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    params = dict(params or {})
    page_index = 0

    while True:
        page_params = dict(params)
        page_params["pageIndex"] = page_index

        data = apple_get(token, path, page_params)
        page_items = data.get(collection_key, [])

        if not isinstance(page_items, list):
            raise RuntimeError(f"Unexpected Apple response: {collection_key} is not a list")

        results.extend(page_items)

        # Apple responses commonly include totalPages/currentPageIndex. Some APIs use nextPageIndex.
        current_page_index = to_int(data.get("currentPageIndex"), default=page_index)
        total_pages = data.get("totalPages")
        next_page_index = data.get("nextPageIndex")

        if total_pages is not None:
            if current_page_index + 1 >= to_int(total_pages, default=1):
                break
            page_index = current_page_index + 1
            continue

        if next_page_index is not None:
            page_index = to_int(next_page_index)
            continue

        break

    return results


def chunks(values: list[str], chunk_size: int) -> list[list[str]]:
    return [values[i:i + chunk_size] for i in range(0, len(values), chunk_size)]


def first_value(source: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def lookup_public_metadata(adam_ids: list[str], country: str) -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}

    for adam_id_chunk in chunks(adam_ids, 100):
        data = http_get_json(
            PUBLIC_LOOKUP_URL,
            params={"id": ",".join(adam_id_chunk), "country": country.lower()},
            headers={"Accept": "application/json"},
        )

        for result in data.get("results", []):
            if not isinstance(result, dict):
                continue

            adam_id = first_value(result, ["trackId", "collectionId", "artistId"])
            if adam_id is None:
                continue

            app_name = first_value(result, ["trackName", "collectionName", "artistName"])
            if not app_name:
                continue

            metadata[str(adam_id)] = {
                "appName": app_name,
                "bundleId": result.get("bundleId"),
                "sellerName": first_value(result, ["sellerName", "artistName"]),
                "metadataSource": "itunesLookup",
            }

    return metadata


def find_metadata_objects(value: Any) -> list[dict[str, Any]]:
    objects: list[dict[str, Any]] = []

    if isinstance(value, dict):
        has_id = any(key in value for key in ["id", "adamId", "trackId", "itemId"])
        has_name = any(key in value for key in ["name", "title", "trackName", "displayName"])
        if has_id and has_name:
            objects.append(value)

        for nested in value.values():
            objects.extend(find_metadata_objects(nested))

    elif isinstance(value, list):
        for item in value:
            objects.extend(find_metadata_objects(item))

    return objects


def lookup_org_metadata(adam_ids: list[str], country: str, token: str) -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}

    for adam_id_chunk in chunks(adam_ids, 100):
        data = http_get_json(
            ORG_LOOKUP_URL,
            params={
                "version": "2",
                "id": ",".join(adam_id_chunk),
                "p": "mdm-lockup",
                "caller": "MDM",
                "cc": country.upper(),
            },
            headers={
                "Accept": "application/json",
                "Cookie": f"itvt={token}",
            },
        )

        for obj in find_metadata_objects(data):
            attributes = obj.get("attributes") if isinstance(obj.get("attributes"), dict) else {}
            merged = dict(obj)
            merged.update(attributes)

            adam_id = first_value(merged, ["id", "adamId", "trackId", "itemId"])
            app_name = first_value(merged, ["name", "title", "trackName", "displayName"])
            if adam_id is None or not app_name:
                continue

            metadata[str(adam_id)] = {
                "appName": app_name,
                "bundleId": first_value(merged, ["bundleId", "softwareVersionBundleId", "bundleID"]),
                "sellerName": first_value(merged, ["sellerName", "artistName", "developerName"]),
                "metadataSource": "orgLookup",
            }

    return metadata


def lookup_metadata(adam_ids: list[str], country: str, token: str, metadata_mode: str) -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}

    if metadata_mode in {"public", "both"}:
        try:
            metadata.update(lookup_public_metadata(adam_ids, country))
        except Exception as error:
            print(f"Warning: public metadata lookup failed: {error}", file=sys.stderr)

    missing_adam_ids = [adam_id for adam_id in adam_ids if adam_id not in metadata]

    if metadata_mode in {"org", "both"} and missing_adam_ids:
        try:
            metadata.update(lookup_org_metadata(missing_adam_ids, country, token))
        except Exception as error:
            print(f"Warning: organization metadata lookup failed: {error}", file=sys.stderr)

    return metadata


def normalize_asset(asset: dict[str, Any]) -> dict[str, Any]:
    return {
        "adamId": str(asset.get("adamId", "")),
        "pricingParam": str(asset.get("pricingParam") or "STDQ"),
        "assignedCount": to_int(asset.get("assignedCount")),
        "availableCount": to_int(asset.get("availableCount")),
        "totalCount": to_int(asset.get("totalCount")),
        "deviceAssignable": asset.get("deviceAssignable"),
    }


def assignment_key(assignment: dict[str, Any]) -> tuple[str, str]:
    return str(assignment.get("adamId", "")), str(assignment.get("pricingParam") or "STDQ")


def build_report(token_file: str, country: str, metadata_mode: str) -> list[dict[str, Any]]:
    token = read_token(token_file)

    raw_assets = get_paged_collection(
        token,
        "/assets",
        "assets",
        params={"productType": "App", "deviceAssignable": "true"},
    )

    assets = [
        normalize_asset(asset)
        for asset in raw_assets
        if asset.get("adamId") not in (None, "")
    ]

    adam_ids = sorted({asset["adamId"] for asset in assets})
    metadata_by_adam_id = lookup_metadata(adam_ids, country, token, metadata_mode)

    raw_assignments = get_paged_collection(token, "/assignments", "assignments", params={})

    serials_by_asset: dict[tuple[str, str], set[str]] = {}
    users_by_asset: dict[tuple[str, str], set[str]] = {}

    for assignment in raw_assignments:
        key = assignment_key(assignment)

        serial_number = assignment.get("serialNumber")
        if serial_number:
            serials_by_asset.setdefault(key, set()).add(str(serial_number))

        client_user_id = assignment.get("clientUserId")
        if client_user_id:
            users_by_asset.setdefault(key, set()).add(str(client_user_id))

    report: list[dict[str, Any]] = []

    for asset in assets:
        key = (asset["adamId"], asset["pricingParam"])
        metadata = metadata_by_adam_id.get(asset["adamId"], {})
        device_serials = sorted(serials_by_asset.get(key, set()))

        report.append({
            "appName": metadata.get("appName") or f"Unknown app name ({asset['adamId']})",
            "adamId": asset["adamId"],
            "bundleId": metadata.get("bundleId"),
            "sellerName": metadata.get("sellerName"),
            "metadataSource": metadata.get("metadataSource", "unresolved"),
            "pricingParam": asset["pricingParam"],
            "assignedCount": asset["assignedCount"],
            "availableCount": asset["availableCount"],
            "totalCount": asset["totalCount"],
            "assignedDeviceCount": len(device_serials),
            "assignedUserCount": len(users_by_asset.get(key, set())),
            "deviceSerials": device_serials,
        })

    report.sort(key=lambda item: (str(item["appName"]).lower(), item["adamId"], item["pricingParam"]))
    return report


def print_text_report(report: list[dict[str, Any]], max_serials_per_app: int | None = None) -> None:
    total_apps = len(report)
    total_used = sum(item["assignedCount"] for item in report)
    total_available = sum(item["availableCount"] for item in report)
    total_licenses = sum(item["totalCount"] for item in report)
    total_device_assignments = sum(item["assignedDeviceCount"] for item in report)
    unresolved_metadata = sum(1 for item in report if item["metadataSource"] == "unresolved")

    print("")
    print("Apple Apps and Books / VPP Assignment Report")
    print("=" * 72)
    print(f"Apps: {total_apps}")
    print(f"Licenses: {total_used} used | {total_available} available | {total_licenses} total")
    print(f"Device assignments: {total_device_assignments}")
    print(f"Unresolved app names: {unresolved_metadata}")
    print("=" * 72)

    for item in report:
        print("")
        print(item["appName"])
        print("-" * min(len(str(item["appName"])), 72))
        print(f"adamId: {item['adamId']}")
        print(f"bundleId: {item['bundleId'] or 'not returned'}")
        print(f"sellerName: {item['sellerName'] or 'not returned'}")
        print(f"pricingParam: {item['pricingParam']}")
        print(
            "licenses: "
            f"{item['assignedCount']} used | "
            f"{item['availableCount']} available | "
            f"{item['totalCount']} total"
        )
        print(f"device assignments: {item['assignedDeviceCount']}")

        if item["assignedUserCount"]:
            print(f"user assignments not shown: {item['assignedUserCount']}")

        serials = item["deviceSerials"]
        if not serials:
            print("device serials: none")
            continue

        print("device serials:")
        displayed_serials = serials if max_serials_per_app is None else serials[:max_serials_per_app]
        for serial_number in displayed_serials:
            print(f"  - {serial_number}")

        if max_serials_per_app is not None and len(serials) > max_serials_per_app:
            print(f"  ... {len(serials) - max_serials_per_app} more")


def write_json_report(report: list[dict[str, Any]], json_file: str) -> None:
    Path(json_file).write_text(json.dumps(report, indent=2), encoding="utf-8")


def write_csv_report(report: list[dict[str, Any]], csv_file: str) -> None:
    field_names = [
        "appName",
        "adamId",
        "bundleId",
        "sellerName",
        "pricingParam",
        "assignedCount",
        "availableCount",
        "totalCount",
        "assignedDeviceCount",
        "assignedUserCount",
        "deviceSerial",
        "metadataSource",
    ]

    with Path(csv_file).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=field_names)
        writer.writeheader()

        for item in report:
            serials = item["deviceSerials"] or [""]
            for serial in serials:
                writer.writerow({
                    "appName": item["appName"],
                    "adamId": item["adamId"],
                    "bundleId": item["bundleId"] or "",
                    "sellerName": item["sellerName"] or "",
                    "pricingParam": item["pricingParam"],
                    "assignedCount": item["assignedCount"],
                    "availableCount": item["availableCount"],
                    "totalCount": item["totalCount"],
                    "assignedDeviceCount": item["assignedDeviceCount"],
                    "assignedUserCount": item["assignedUserCount"],
                    "deviceSerial": serial,
                    "metadataSource": item["metadataSource"],
                })


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Report Apple Apps and Books / VPP app license assignments by device serial number."
    )
    parser.add_argument("--token-file", required=True, help="Path to your .vpptoken file")
    parser.add_argument("--country", default="US", help="App Store country code for metadata lookup. Default: US")
    parser.add_argument(
        "--metadata-mode",
        choices=["public", "org", "both"],
        default="both",
        help="Use public lookup, organization lookup, or both. Default: both",
    )
    parser.add_argument("--csv-file", help="Optional CSV output path")
    parser.add_argument("--json-file", help="Optional JSON output path")
    parser.add_argument(
        "--max-serials-per-app",
        type=int,
        default=None,
        help="Limit serials shown in terminal output only. CSV/JSON still include all serials.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        report = build_report(args.token_file, args.country, args.metadata_mode)
        print_text_report(report, args.max_serials_per_app)

        if args.csv_file:
            write_csv_report(report, args.csv_file)
            print(f"\nCSV written: {args.csv_file}")

        if args.json_file:
            write_json_report(report, args.json_file)
            print(f"JSON written: {args.json_file}")

        return 0

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
