# Taiwanese Hokkien ASR and Mandarin Transcription

## Background

TODO: Add project background.

## Project Structure

```text
dataset/      Original paired Taiwanese Hokkien audio/transcript dataset
manifests/    Train/dev/test CSV manifests
models/       Final fine-tuned model artifacts
results/      Final result CSVs, logs, and summary
scripts/      Training and evaluation scripts
RUNBOOK.md    Reproducibility commands
```

## Dataset

The fine-tuning dataset is stored in `dataset/`. It contains paired Taiwanese Hokkien audio files and transcript metadata.

The manifest files are stored in `manifests/`:

```text
manifest_train.csv
manifest_dev.csv
manifest_test.csv
manifest_all.csv
```

The manifests include audio paths, speaker information, duration, split assignment, and transcript fields including Hanlo and Tailo forms.

We also inspected Mozilla Common Voice `nan-tw` v28.0 as a possible additional dataset. It was not used for fine-tuning because its labels are Taiwanese Hokkien Han-character text with reference romanization, not Mandarin translations. Inspection notes and split TSVs are preserved in `results/common_voice_inspection/`.

## Methods

We fine-tuned Whisper-small for Taiwanese Hokkien ASR using frozen early layers and trained output heads for different transcript targets.

The main experiments were:

1. Hokkien audio to Hanlo transcription.
2. Hokkien audio to Tailo-number transcription.
3. Two-stage Mandarin output: Hokkien ASR followed by LLM-based Hokkien-to-Mandarin translation.
4. Manual evaluation on 25 short medical-domain clips.

The Mandarin-output experiments were limited by the lack of paired Hokkien-audio-to-Mandarin training labels.

## Results

Final result files are stored in `results/`. The main metrics are:

| Experiment | Result file | Mean normalized error |
|---|---|---:|
| Hanlo ASR | `results/hanlo/dev_predictions_hanlo_1000.csv` | 21.05 CER |
| Tailo ASR | `results/tailo/dev_predictions_tailo_number_1000.csv` | 10.70 CER |
| Hanlo ASR + Mandarin translation | `results/mandarin/dev_mandarin_eval_hanlo_1000_nothink.csv` | 39.56 Mandarin CER |
| Tailo ASR + Mandarin translation | `results/mandarin/dev_mandarin_eval_tailo_number_1000_nothink.csv` | 81.41 Mandarin CER |
| Manual 25 medical clips, Hanlo ASR | `results/manual_test25/manual_test25_hanlo_predictions.csv` | 85.78 CER |
| Manual 25 medical clips, Mandarin output | `results/manual_test25/manual_test25_mandarin_outputs.csv` | 96.07 Mandarin CER |

The strongest result was Tailo transcription, with a normalized CER of 10.70 on the development set. Hanlo transcription was usable but less accurate. Mandarin transcription remained unreliable because the available public data did not provide aligned Mandarin targets.

## Conclusion

The project successfully produced Taiwanese Hokkien ASR models for Hokkien transcription, especially Tailo. However, direct or two-stage Mandarin transcription had high error rates. The main limitation was data availability rather than model execution: the available datasets support Hokkien transcription, but not supervised Hokkien-audio-to-Mandarin training.

## Reproducibility

See `RUNBOOK.md` for commands used to build manifests, fine-tune models, and run evaluation.

## Future Work

