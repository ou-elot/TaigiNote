#!/usr/bin/env python3
"""Run local Whisper seq2seq model on an audio manifest."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import librosa
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, default=Path(r"C:\Users\noras\Documents\cdd203_final"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    print(f"device={device}")
    processor = AutoProcessor.from_pretrained(args.model_dir)
    model = AutoModelForSpeechSeq2Seq.from_pretrained(args.model_dir, torch_dtype=dtype).to(device)
    model.eval()

    rows = list(csv.DictReader(args.manifest.open("r", encoding="utf-8", newline="")))
    out_rows = []
    for i, row in enumerate(rows, start=1):
        raw_audio_path = Path(row["audio_path"])
        audio_path = raw_audio_path if raw_audio_path.is_absolute() else args.project_root / raw_audio_path
        audio, sr = librosa.load(str(audio_path), sr=16000, mono=True)
        inputs = processor.feature_extractor(audio, sampling_rate=sr, return_tensors="pt").input_features.to(device=device, dtype=dtype)
        with torch.no_grad():
            pred_ids = model.generate(inputs, max_new_tokens=args.max_new_tokens)
        pred = processor.tokenizer.batch_decode(pred_ids, skip_special_tokens=True)[0].strip()
        out = dict(row)
        out["prediction_hanlo"] = pred
        out_rows.append(out)
        print(f"{i}/{len(rows)} {row.get('id', '')}: {pred.encode('ascii', 'backslashreplace').decode('ascii')}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        writer.writeheader()
        writer.writerows(out_rows)
    print(f"wrote={args.out}")


if __name__ == "__main__":
    main()
