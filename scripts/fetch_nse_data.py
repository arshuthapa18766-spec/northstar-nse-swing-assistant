#!/usr/bin/env python3
"""Fetch a read-only public NSE snapshot through its official MCP endpoint."""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ENDPOINT = "https://mcp.nseindia.in/cmmkt/mcp"
CLIENT_INFO = {"name": "northstar-market-snapshot", "version": "1.0.0"}


def post(payload: dict, timeout: int = 25) -> dict:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    request = Request(
        ENDPOINT,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "NorthstarEducationalDashboard/1.0",
        },
    )
    with urlopen(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        for line in raw.splitlines():
            if line.startswith("data:"):
                try:
                    return json.loads(line[5:].strip())
                except json.JSONDecodeError:
                    continue
    raise RuntimeError("NSE MCP returned an unreadable response")


def call_tool(name: str, arguments: dict, request_id: int) -> dict:
    response = post({
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    })
    if "error" in response:
        raise RuntimeError(f"NSE MCP error: {response['error']}")
    result = response.get("result", {})
    if result.get("isError"):
        raise RuntimeError(f"NSE tool {name} returned an error")
    for item in result.get("content", []):
        if item.get("type") == "text":
            try:
                return json.loads(item.get("text", ""))
            except json.JSONDecodeError:
                continue
    raise RuntimeError(f"NSE tool {name} returned no JSON data")


def fetch_with_retry(name: str, arguments: dict, request_id: int) -> dict:
    last_error = None
    for attempt in range(3):
        try:
            return call_tool(name, arguments, request_id)
        except (HTTPError, URLError, TimeoutError, RuntimeError) as error:
            last_error = error
            if attempt < 2:
                time.sleep(attempt + 1)
    raise RuntimeError(f"Could not fetch {name}: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/live.json", help="output JSON path")
    args = parser.parse_args()

    try:
        initialized = post({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": CLIENT_INFO,
            },
        })
        if "error" in initialized:
            raise RuntimeError(f"NSE MCP initialization failed: {initialized['error']}")

        market_wrap = fetch_with_retry("cm_get_market_wrap", {}, 2)
        market_movers = fetch_with_retry(
            "nse_get_market_movers", {"indexName": "", "limit": 50}, 3
        )
        snapshot = {
            "provider": "NSE India CM Market MCP",
            "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "refreshNote": "Snapshot refreshes about every five minutes when GitHub Actions runs on schedule.",
            "dataNote": "NSE data may be delayed by 1–3 minutes. Informational and educational use only; not investment advice or a trading signal.",
            "marketWrap": market_wrap,
            "marketMovers": market_movers,
        }
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"Wrote NSE snapshot to {output}")
        return 0
    except (HTTPError, URLError, TimeoutError, RuntimeError, OSError) as error:
        print(f"NSE snapshot refresh failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
