#!/usr/bin/env python3
"""Build paired manifests for the CDD203 Taiwanese/Hokkien audio dataset."""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path


FIELDS = [
    "audio_path",
    "json_path",
    "clip_id",
    "speaker",
    "split",
    "duration_sec",
    "hanlo",
    "tailo",
    "tailo_number",
    "poj",
    "gender",
    "age",
    "accent",
    "recording_environment",
]


def normalize_audio_stem(path: Path) -> str:
    stem = path.stem
    if stem.endswith("-03"):
        stem = stem[:-3]
    if stem.endswith("-03(1)"):
        stem = stem[:-6]
    return stem


def find_pairs(root: Path) -> list[tuple[Path, Path]]:
    wavs: dict[tuple[str, str], Path] = {}
    jsons: dict[tuple[str, str], Path] = {}

    for wav in root.rglob("*.wav"):
        speaker = wav.parent.name
        wavs[(speaker, normalize_audio_stem(wav))] = wav

    for js in root.rglob("*.json"):
        speaker = js.parent.name
        jsons[(speaker, js.stem)] = js

    pairs = []
    missing_json = []
    for key, wav in sorted(wavs.items()):
        js = jsons.get(key)
        if js is None:
            missing_json.append(wav)
            continue
        pairs.append((wav, js))

    missing_wav = [js for key, js in sorted(jsons.items()) if key not in wavs]
    if missing_json or missing_wav:
        raise SystemExit(
            f"Unpaired files: {len(missing_json)} wav without json, "
            f"{len(missing_wav)} json without wav"
        )
    return pairs


def row_for_pair(wav: Path, js: Path, dataset_root: Path, split: str) -> dict[str, str]:
    with js.open("r", encoding="utf-8") as f:
        meta = json.load(f)

    return {
        "audio_path": wav.relative_to(dataset_root).as_posix(),
        "json_path": js.relative_to(dataset_root).as_posix(),
        "clip_id": meta.get("句編號", js.stem),
        "speaker": meta.get("發音人", wav.parent.name),
        "split": split,
        "duration_sec": meta.get("音檔長度", ""),
        "hanlo": meta.get("漢羅台文", ""),
        "tailo": meta.get("台羅", ""),
        "tailo_number": meta.get("台羅數字調", ""),
        "poj": meta.get("白話字", ""),
        "gender": meta.get("性別", ""),
        "age": meta.get("年齡", ""),
        "accent": meta.get("腔調", ""),
        "recording_environment": meta.get("錄音環境", ""),
    }


def assign_splits(pairs: list[tuple[Path, Path]], seed: int) -> dict[tuple[Path, Path], str]:
    by_speaker: dict[str, list[tuple[Path, Path]]] = {}
    for wav, js in pairs:
        speaker = wav.parent.name
        by_speaker.setdefault(speaker, []).append((wav, js))

    rng = random.Random(seed)
    assignments: dict[tuple[Path, Path], str] = {}
    for speaker_pairs in by_speaker.values():
        rng.shuffle(speaker_pairs)
        n = len(speaker_pairs)
        dev_n = max(1, round(n * 0.1))
        test_n = max(1, round(n * 0.1))
        for i, pair in enumerate(speaker_pairs):
            if i < dev_n:
                split = "dev"
            elif i < dev_n + test_n:
                split = "test"
            else:
                split = "train"
            assignments[pair] = split
    return assignments


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=206)
    args = parser.parse_args()

    dataset_root = args.dataset_root.resolve()
    pairs = find_pairs(dataset_root)
    splits = assign_splits(pairs, args.seed)
    rows = [row_for_pair(wav, js, dataset_root, splits[(wav, js)]) for wav, js in pairs]

    write_csv(args.out_dir / "manifest_all.csv", rows)
    for split in ("train", "dev", "test"):
        write_csv(args.out_dir / f"manifest_{split}.csv", [r for r in rows if r["split"] == split])

    print(f"paired clips: {len(rows)}")
    print(f"train: {sum(r['split'] == 'train' for r in rows)}")
    print(f"dev: {sum(r['split'] == 'dev' for r in rows)}")
    print(f"test: {sum(r['split'] == 'test' for r in rows)}")


if __name__ == "__main__":
    main()
