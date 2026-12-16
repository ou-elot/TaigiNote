#!/usr/bin/env python3
"""Translate Hokkien/Taigi text transcripts to Mandarin labels with an OpenAI-compatible API."""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.error
import urllib.request
from pathlib import Path


SYSTEM_PROMPT = """You translate Taiwanese Hokkien/Taigi written text into natural Mandarin Chinese.
The input may be Han-Roman Taiwanese text with Han characters, Tailo, POJ, or mixed forms.
Return only the Mandarin translation. Do not explain. Do not include Hokkien romanization."""


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def chat_completion(base_url: str, model: str, source: str, timeout: int) -> str:
    url = base_url.rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": source},
        ],
        "temperature": 0,
        "max_tokens": 256,
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return body["choices"][0]["message"]["content"].strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000")
    parser.add_argument("--model", default="Qwen/Qwen3-8B-AWQ")
    parser.add_argument("--source-column", default="hanlo")
    parser.add_argument("--out-column", default="mandarin_translation")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--sleep", type=float, default=0.0)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    rows = read_rows(args.manifest)
    if args.limit is not None:
        rows = rows[: args.limit]

    fieldnames = list(rows[0].keys()) if rows else []
    if args.out_column not in fieldnames:
        fieldnames.append(args.out_column)

    for i, row in enumerate(rows, start=1):
        if row.get(args.out_column):
            continue
        source = str(row.get(args.source_column, "")).strip()
        if not source:
            row[args.out_column] = ""
        else:
            try:
                row[args.out_column] = chat_completion(args.base_url, args.model, source, args.timeout)
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
                row[args.out_column] = ""
                write_rows(args.out, rows, fieldnames)
                raise RuntimeError(f"translation failed at row {i}: {source}") from exc
        write_rows(args.out, rows, fieldnames)
        print(f"wrote {i}/{len(rows)}")
        if args.sleep:
            time.sleep(args.sleep)


if __name__ == "__main__":
    main()
