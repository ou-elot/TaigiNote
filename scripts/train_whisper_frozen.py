#!/usr/bin/env python3
"""Fine-tune Whisper with most layers frozen for Hokkien/Taigi ASR labels."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import evaluate
import librosa
import torch
from transformers import (
    AutoModelForSpeechSeq2Seq,
    AutoProcessor,
    Seq2SeqTrainer,
    Seq2SeqTrainingArguments,
)


@dataclass
class DataCollatorSpeechSeq2SeqWithPadding:
    processor: Any

    def __call__(self, features: list[dict[str, Any]]) -> dict[str, torch.Tensor]:
        input_features = [{"input_features": f["input_features"]} for f in features]
        batch = self.processor.feature_extractor.pad(input_features, return_tensors="pt")

        label_features = [{"input_ids": f["labels"]} for f in features]
        labels_batch = self.processor.tokenizer.pad(label_features, return_tensors="pt")
        labels = labels_batch["input_ids"].masked_fill(labels_batch.attention_mask.ne(1), -100)

        if (labels[:, 0] == self.processor.tokenizer.bos_token_id).all().cpu().item():
            labels = labels[:, 1:]
        batch["labels"] = labels
        return batch


def freeze_for_partial_tuning(model: Any, last_decoder_layers: int, last_encoder_layers: int) -> None:
    for param in model.parameters():
        param.requires_grad = False

    if last_encoder_layers > 0:
        for layer in model.model.encoder.layers[-last_encoder_layers:]:
            for param in layer.parameters():
                param.requires_grad = True
        for param in model.model.encoder.layer_norm.parameters():
            param.requires_grad = True

    if last_decoder_layers > 0:
        for layer in model.model.decoder.layers[-last_decoder_layers:]:
            for param in layer.parameters():
                param.requires_grad = True
        for param in model.model.decoder.layer_norm.parameters():
            param.requires_grad = True

    if hasattr(model, "proj_out"):
        for param in model.proj_out.parameters():
            param.requires_grad = True


def count_trainable(model: Any) -> tuple[int, int]:
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    return trainable, total


class SpeechCsvDataset(torch.utils.data.Dataset):
    def __init__(self, csv_path: Path, dataset_root: Path, processor: Any, label_column: str):
        self.dataset_root = dataset_root
        self.processor = processor
        self.label_column = label_column
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            self.rows = [
                row for row in csv.DictReader(f)
                if str(row.get(label_column, "")).strip()
            ]

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> dict[str, Any]:
        row = self.rows[idx]
        audio_path = self.dataset_root / row["audio_path"]
        audio_array, sampling_rate = librosa.load(str(audio_path), sr=16000, mono=True)
        input_features = self.processor.feature_extractor(
            audio_array, sampling_rate=sampling_rate
        ).input_features[0]
        labels = self.processor.tokenizer(str(row[self.label_column])).input_ids
        return {"input_features": input_features, "labels": labels}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--train-csv", type=Path, required=True)
    parser.add_argument("--dev-csv", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model", default="openai/whisper-small")
    parser.add_argument("--label-column", default="hanlo")
    parser.add_argument("--last-decoder-layers", type=int, default=4)
    parser.add_argument("--last-encoder-layers", type=int, default=0)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=2)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    args = parser.parse_args()

    processor = AutoProcessor.from_pretrained(args.model, language="zh", task="transcribe")
    model = AutoModelForSpeechSeq2Seq.from_pretrained(args.model)
    model.config.use_cache = False
    model.generation_config.language = "zh"
    model.generation_config.task = "transcribe"
    model.generation_config.forced_decoder_ids = None

    freeze_for_partial_tuning(model, args.last_decoder_layers, args.last_encoder_layers)
    trainable, total = count_trainable(model)
    print(f"trainable parameters: {trainable:,}/{total:,} ({trainable / total:.2%})")

    train_dataset = SpeechCsvDataset(args.train_csv, args.dataset_root, processor, args.label_column)
    eval_dataset = SpeechCsvDataset(args.dev_csv, args.dataset_root, processor, args.label_column)
    print(f"train rows: {len(train_dataset):,}")
    print(f"dev rows: {len(eval_dataset):,}")

    cer = evaluate.load("cer")

    def compute_metrics(pred: Any) -> dict[str, float]:
        pred_ids = pred.predictions
        label_ids = pred.label_ids
        label_ids[label_ids == -100] = processor.tokenizer.pad_token_id
        pred_str = processor.tokenizer.batch_decode(pred_ids, skip_special_tokens=True)
        label_str = processor.tokenizer.batch_decode(label_ids, skip_special_tokens=True)
        return {"cer": 100 * cer.compute(predictions=pred_str, references=label_str)}

    training_args = Seq2SeqTrainingArguments(
        output_dir=str(args.output_dir),
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        max_steps=args.max_steps,
        warmup_steps=50,
        fp16=torch.cuda.is_available(),
        gradient_checkpointing=True,
        eval_strategy="steps",
        eval_steps=100,
        save_steps=100,
        save_total_limit=2,
        logging_steps=25,
        predict_with_generate=True,
        generation_max_length=128,
        load_best_model_at_end=True,
        metric_for_best_model="cer",
        greater_is_better=False,
        report_to="none",
        remove_unused_columns=False,
    )

    trainer = Seq2SeqTrainer(
        args=training_args,
        model=model,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=DataCollatorSpeechSeq2SeqWithPadding(processor=processor),
        compute_metrics=compute_metrics,
    )
    trainer.train()
    trainer.save_model(str(args.output_dir / "final"))
    processor.save_pretrained(str(args.output_dir / "final"))


if __name__ == "__main__":
    main()
