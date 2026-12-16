#!/usr/bin/env python3
"""Generate side-by-side Whisper predictions and CER for manifest rows."""

from __future__ import annotations

import argparse
import csv
import re
import unicodedata
from pathlib import Path
from typing import Any

import librosa
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor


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


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[\u3000\s,，.。;；:：!！?？、\-—_()（）\[\]{}『』「」\"'`]+", "", text)
    return text


def read_rows(path: Path, limit: int | None) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows[:limit] if limit is not None else rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--label-column", default="hanlo")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    processor = AutoProcessor.from_pretrained(args.model_dir)
    model = AutoModelForSpeechSeq2Seq.from_pretrained(args.model_dir, torch_dtype=dtype).to(device)
    model.eval()

    rows = read_rows(args.manifest, args.limit)
    out_rows: list[dict[str, Any]] = []

    for i, row in enumerate(rows, start=1):
        audio_path = args.dataset_root / row["audio_path"]
        reference = str(row.get(args.label_column, ""))
        audio_array, sampling_rate = librosa.load(str(audio_path), sr=16000, mono=True)
        inputs = processor.feature_extractor(
            audio_array, sampling_rate=sampling_rate, return_tensors="pt"
        ).input_features.to(device=device, dtype=dtype)
        with torch.no_grad():
            generated = model.generate(inputs, max_new_tokens=args.max_new_tokens)
        prediction = processor.tokenizer.batch_decode(generated, skip_special_tokens=True)[0].strip()

        ref_norm = normalize_text(reference)
        pred_norm = normalize_text(prediction)
        out_rows.append(
            {
                "audio_path": row["audio_path"],
                "speaker": row.get("speaker", ""),
                "duration_sec": row.get("duration_sec", ""),
                "reference": reference,
                "prediction": prediction,
                "cer": f"{cer(reference, prediction):.2f}",
                "reference_normalized": ref_norm,
                "prediction_normalized": pred_norm,
                "cer_normalized": f"{cer(ref_norm, pred_norm):.2f}",
            }
        )
        if i % 10 == 0 or i == len(rows):
            print(f"predicted {i}/{len(rows)}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(out_rows[0].keys()) if out_rows else []
    with args.out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)

    if out_rows:
        raw = sum(float(r["cer"]) for r in out_rows) / len(out_rows)
        norm = sum(float(r["cer_normalized"]) for r in out_rows) / len(out_rows)
        print(f"mean_cer={raw:.2f}")
        print(f"mean_cer_normalized={norm:.2f}")
        print(f"wrote={args.out}")


if __name__ == "__main__":
    main()
