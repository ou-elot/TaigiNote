# CDD203 Fine-Tuning Results

This folder keeps the final evidence from the fine-tuning/evaluation runs.

## Main Results

| Experiment | File | Mean normalized error |
|---|---|---:|
| Hanlo ASR, Whisper-small frozen fine-tune | `hanlo/dev_predictions_hanlo_1000.csv` | 21.05 CER |
| Tailo ASR, Whisper-small frozen fine-tune | `tailo/dev_predictions_tailo_number_1000.csv` | 10.70 CER |
| Hanlo ASR + Qwen Mandarin translation | `mandarin/dev_mandarin_eval_hanlo_1000_nothink.csv` | 39.56 Mandarin CER |
| Tailo ASR + Qwen Mandarin translation | `mandarin/dev_mandarin_eval_tailo_number_1000_nothink.csv` | 81.41 Mandarin CER |
| Manual 25 medical clips, Hanlo ASR | `manual_test25/manual_test25_hanlo_predictions.csv` | 85.78 CER |
| Manual 25 medical clips, Mandarin output | `manual_test25/manual_test25_mandarin_outputs.csv` | 96.07 Mandarin CER |

## Interpretation

The fine-tuned models learned Hokkien transcription, especially Tailo. Mandarin output remained unreliable because the available public training data did not provide aligned Hokkien-audio-to-Mandarin targets.

## Common Voice Inspection

`common_voice_inspection` preserves the metadata inspected from Common Voice `nan-tw` v28.0. The corpus has official train/dev/test splits, but the labels are Hokkien Han-character text with reference romanization, not Mandarin translations.
