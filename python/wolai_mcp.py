"""wolai_mcp — Python SDK for wolai MCP (macOS-friendly).

Reads token from env var WOLAI_MCP_TOKEN.
Use shell helper `wolai_use <profile>` (from shell/wolai.sh) to switch tokens.
"""
from __future__ import annotations

import json
import logging
import os
import random
import time
from typing import Any

import requests

WOLAI_MCP_URL = "https://api.wolai.com/v1/mcp"
DEFAULT_TIMEOUT = 30
DEFAULT_RETRY = 3

log = logging.getLogger("wolai_mcp")


class WolaiError(RuntimeError):
    """Raised when the wolai MCP API returns an error."""


def _token() -> str:
    t = os.environ.get("WOLAI_MCP_TOKEN")
    if not t:
        raise WolaiError(
            "WOLAI_MCP_TOKEN not set. "
            "Run `wolai_use <profile>` in your shell, or `export WOLAI_MCP_TOKEN=sk-...`."
        )
    return t


def invoke(tool: str, args: dict | None = None,
           timeout: int = DEFAULT_TIMEOUT,
           retry: int = DEFAULT_RETRY) -> Any:
    """Call any wolai MCP tool. Returns parsed JSON payload (the inner object).

    Args:
        tool: tool name, e.g. "list_docs", "get_page_outline"
        args: arguments dict for the tool
        timeout: request timeout in seconds
        retry: retry attempts with exponential backoff

    Raises:
        WolaiError: when the MCP returns an error after all retries.
    """
    args = args or {}
    headers = {
        "Authorization": f"Bearer {_token()}",
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json, text/event-stream",
    }
    body = {
        "jsonrpc": "2.0",
        "id": random.randint(1, 99999),
        "method": "tools/call",
        "params": {"name": tool, "arguments": args},
    }
    last_err: Exception | None = None
    for attempt in range(1, retry + 1):
        try:
            resp = requests.post(
                WOLAI_MCP_URL, headers=headers,
                data=json.dumps(body).encode("utf-8"), timeout=timeout,
            )
            data_line = next(
                (l for l in resp.text.splitlines() if l.startswith("data:")),
                None,
            )
            if not data_line:
                raise WolaiError(
                    f"SSE response missing 'data:' line. Body: {resp.text[:200]}"
                )
            payload = json.loads(data_line[len("data:"):].strip())

            # JSON-RPC level error
            if payload.get("error"):
                e = payload["error"]
                raise WolaiError(
                    f"JSON-RPC error: {e.get('message')} (code={e.get('code')})"
                )

            result = payload.get("result", {})
            if result.get("isError"):
                raise WolaiError(result["content"][0]["text"])

            text = result["content"][0]["text"]
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                # Some tools return plain strings
                return text

        except Exception as e:
            last_err = e
            log.warning(
                "[wolai-mcp] %s failed (%d/%d): %s",
                tool, attempt, retry, e,
            )
            if attempt < retry:
                time.sleep(0.5 * attempt)
    raise WolaiError(
        f"wolai MCP call '{tool}' failed after {retry} retries: {last_err}"
    )


# ----------------- Convenience wrappers -----------------

def list_docs(limit: int = 50) -> list[dict]:
    """List top-level docs visible to the current token."""
    res = invoke("list_docs", {"limit": limit})
    return res.get("data", {}).get("data", [])


def search_docs(query: str, limit: int = 10) -> list[dict]:
    """Search docs by keyword (in title)."""
    res = invoke("search_docs", {"query": query, "limit": limit})
    return res.get("data", {}).get("data", [])


def get_doc(doc_id: str) -> dict:
    """Get document metadata (title, icon, parent, page setting)."""
    return invoke("get_doc", {"doc_id": doc_id})


def get_page_outline(page_id: str) -> dict:
    """Lightweight: get headings & section structure."""
    return invoke("get_page_outline", {"page_id": page_id})


def get_section_content(page_id: str, section_id: str) -> dict:
    """Read all blocks under a single section."""
    return invoke("get_section_content", {
        "page_id": page_id, "section_id": section_id,
    })


def get_page_blocks(page_id: str) -> list[dict]:
    """Read all top-level blocks on a page (heavy — use outline first)."""
    res = invoke("get_page_blocks", {"page_id": page_id})
    return res.get("data", {}).get("data", [])


def get_block(block_id: str, include_children: bool = False) -> dict:
    """Read a single block (optionally with its direct children)."""
    return invoke("get_block", {
        "block_id": block_id,
        "include_children": include_children,
    })


def create_doc(parent_id: str, title: str) -> dict:
    """Create a new page under parent_id."""
    res = invoke("create_doc", {"parent_id": parent_id, "title": title})
    pid = res["data"]["id"]
    return {"id": pid, "url": f"https://www.wolai.com/{pid}"}


def insert_under_heading(page_id: str, target_section_id: str,
                         blocks: list[dict],
                         placement: str = "append_inside") -> dict:
    """Append/prepend blocks under a heading section."""
    return invoke("insert_under_heading", {
        "page_id": page_id,
        "target_section_id": target_section_id,
        "placement": placement,
        "blocks": blocks,
    })


def create_block(parent_id: str, blocks: list[dict]) -> dict:
    """Create one or more blocks under a parent (page or block)."""
    return invoke("create_block", {"parent_id": parent_id, "blocks": blocks})


def patch_block_content(block_id: str, patches: list[dict]) -> dict:
    """Patch a block's content (replace_all / replace_text / append etc)."""
    return invoke("patch_block_content", {
        "block_id": block_id, "patches": patches,
    })


def delete_doc(doc_id: str, forever: bool = False) -> dict:
    """Move to trash (default) or delete permanently."""
    args = {"doc_id": doc_id}
    if forever:
        args["forever"] = True
    return invoke("delete_doc", args)


__all__ = [
    "WolaiError", "invoke",
    "list_docs", "search_docs", "get_doc", "get_page_outline",
    "get_section_content", "get_page_blocks", "get_block",
    "create_doc", "insert_under_heading", "create_block",
    "patch_block_content", "delete_doc",
]
