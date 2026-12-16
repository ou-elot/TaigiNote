# CDD203 Hokkien ASR Fine-Tuning Runbook

Project root:

```text
C:\Users\noras\Documents\cdd203_final
```

## Kept Structure

- `dataset/`: original paired Hokkien audio/transcript dataset used for fine-tuning.
- `manifests/`: train/dev/test CSV manifests generated from `dataset/`.
- `scripts/`: training and evaluation scripts for the final ASR/translation workflow.
- `models/`: final model artifacts.
- `results/`: final CSV/log evidence and Common Voice inspection metadata.
- `Hokkien_to_Mandarin_Whisper_Finetune.ipynb`: project notebook.

## Build Manifests

```powershell
python C:\Users\noras\Documents\cdd203_final\scripts\build_manifest.py `
  --dataset-root C:\Users\noras\Documents\cdd203_final\dataset `
  --out-dir C:\Users\noras\Documents\cdd203_final\manifests
```

## GPU Setup

On EC2 after copying the project folder:

```bash
cd /home/ubuntu/cdd203_final
uv venv .venv --python 3.12 --seed
. .venv/bin/activate
uv pip install --upgrade pip setuptools wheel
uv pip install -r requirements-gpu.txt
```

## Fine-Tune Hanlo ASR

```bash
python scripts/train_whisper_frozen.py \
  --dataset-root /home/ubuntu/cdd203_final/dataset \
  --train-csv manifests/manifest_train.csv \
  --dev-csv manifests/manifest_dev.csv \
  --output-dir outputs/whisper-small-frozen-hanlo \
  --model openai/whisper-small \
  --label-column hanlo \
  --last-decoder-layers 4 \
  --last-encoder-layers 0 \
  --max-steps 1000 \
  --batch-size 8 \
  --gradient-accumulation-steps 2
```

## Fine-Tune Tailo ASR

```bash
python scripts/train_whisper_frozen.py \
  --dataset-root /home/ubuntu/cdd203_final/dataset \
  --train-csv manifests/manifest_train.csv \
  --dev-csv manifests/manifest_dev.csv \
  --output-dir outputs/whisper-small-frozen-tailo-number \
  --model openai/whisper-small \
  --label-column tailo_number \
  --last-decoder-layers 4 \
  --last-encoder-layers 0 \
  --max-steps 1000 \
  --batch-size 8 \
  --gradient-accumulation-steps 2
```

## Evaluate ASR

```bash
python scripts/evaluate_whisper_predictions.py \
  --dataset-root /home/ubuntu/cdd203_final/dataset \
  --manifest manifests/manifest_dev.csv \
  --model-dir outputs/whisper-small-frozen-hanlo/final \
  --label-column hanlo \
  --out outputs/dev_predictions_hanlo_1000.csv
```

## Evaluate Mandarin Translation

```bash
python scripts/evaluate_mandarin_translation.py \
  --predictions outputs/dev_predictions_hanlo_1000.csv \
  --out outputs/dev_mandarin_eval_hanlo_1000_nothink.csv
```

## Final Result Summary

See `results/README.md` for the final metrics and interpretation.
