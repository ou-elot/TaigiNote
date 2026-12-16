#!/usr/bin/env python3
"""Translate Hanlo reference/prediction pairs to Mandarin and compare them."""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
import unicodedata
import urllib.request
from pathlib import Path


SYSTEM_PROMPT = """You translate Taiwanese Hokkien/Taigi written text into natural Mandarin Chinese.
The input may be Han-Roman Taiwanese text with Han characters, Tailo, POJ, or mixed forms.
Return only one Mandarin translation. Do not explain. Do not include Hokkien romanization."""


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[,，.。;；:：!！?？、\-—_()（）\[\]{}『』「」《》\"'`]+", "", text)
    return text


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def cer(reference: str, prediction: str) -> float:
    if not reference:
        return 0.0 if not prediction else 100.0
    return 100.0 * edit_distance(reference, prediction) / len(reference)


def strip_thinking(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()
    return text.strip().strip('"').strip()


def translate(base_url: str, model: str, text: str, timeout: int, retries: int) -> str:
    if not text.strip():
        return ""
    url = base_url.rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "temperature": 0,
        "max_tokens": 128,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return strip_thinking(body["choices"][0]["message"]["content"])
        except Exception:
            if attempt >= retries:
                raise
            time.sleep(2 * (attempt + 1))
    return ""


def write_rows(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--model", default="Qwen/Qwen3-8B-AWQ")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args()

    with args.predictions.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if args.limit is not None:
        rows = rows[: args.limit]

    out_rows: list[dict[str, str]] = []
    fieldnames = [
        "audio_path", "reference_hanlo", "prediction_hanlo",
        "reference_mandarin", "prediction_mandarin",
        "mandarin_cer", "mandarin_cer_normalized",
        "hanlo_cer", "hanlo_cer_normalized",
    ]

    for i, row in enumerate(rows, start=1):
        reference_hanlo = row["reference"]
        prediction_hanlo = row["prediction"]
        reference_mandarin = translate(args.base_url, args.model, reference_hanlo, args.timeout, args.retries)
        prediction_mandarin = translate(args.base_url, args.model, prediction_hanlo, args.timeout, args.retries)
        ref_norm = normalize_text(reference_mandarin)
        pred_norm = normalize_text(prediction_mandarin)
        out_rows.append(
            {
                "audio_path": row["audio_path"],
                "reference_hanlo": reference_hanlo,
                "prediction_hanlo": prediction_hanlo,
                "reference_mandarin": reference_mandarin,
                "prediction_mandarin": prediction_mandarin,
                "mandarin_cer": f"{cer(reference_mandarin, prediction_mandarin):.2f}",
                "mandarin_cer_normalized": f"{cer(ref_norm, pred_norm):.2f}",
                "hanlo_cer": row.get("cer", ""),
                "hanlo_cer_normalized": row.get("cer_normalized", ""),
            }
        )
        write_rows(args.out, out_rows, fieldnames)
        if i % 10 == 0 or i == len(rows):
            print(f"translated {i}/{len(rows)}")

    mean_raw = sum(float(r["mandarin_cer"]) for r in out_rows) / len(out_rows)
    mean_norm = sum(float(r["mandarin_cer_normalized"]) for r in out_rows) / len(out_rows)
    print(f"mean_mandarin_cer={mean_raw:.2f}")
    print(f"mean_mandarin_cer_normalized={mean_norm:.2f}")
    print(f"wrote={args.out}")


if __name__ == "__main__":
    main()
