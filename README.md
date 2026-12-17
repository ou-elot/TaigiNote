# Taiwanese Hokkien ASR and Mandarin Transcription

## Background

After a break in World War 2, the 22-year Chinese Civil War ended with Chinese Communist Party taking control of China from the Nationalist Kuomintang (KMT) government of the Republic of China, forcing the KMT to move to the island of Taiwan in 1949. After settling in Taiwan, the KMT government enforced 38 years of martial law — a period known as the White Terror — as an emergency measure to suppress communism and maintain wartime mobilization against the CCP. During the White Terror, the KMT created a strict Mandarin movement that pushed local languages like Taiwanese Hokkien (aka Taigi) out of schools, governmnet, and media. This creates a generational gap in fluency of Hokkien. Recent Taiwan censuses shows that majority of the older population use Hokkien as their primary language, while Hokkien use drastically drops among Millennial, Generation Z, and Generation Alpha Taiwanese. This raises a potential documentation challenge when patients describe symptoms, medication use, or treatment experiences in Hokkien. This project tests whether a model, fine-tuned on paired Taiwanese Hokkien audio and transcripts, can generate draft transcriptions for human review.

![Reported Taiwanese Hokkien primary-language use by age; see the source and caveat on the slide.](docs/assets/presentation/hokkien-language-use-by-age.png)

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

The fine-tuning dataset consists of paired Taiwanese Hokkien audio recordings and transcript metadata stored in dataset/. Each manifest row links an audio file to its transcript and records associated metadata, including speaker information, duration, and assigned data split. The transcript fields provide both Hanlo and Tâi-lô forms, allowing the model’s output to be compared in either writing system; these are alternate written representations, not translations. Models that can translate between Hokkien and Mandarin such as Breeze ASR did not use public datasets. 

| Hanlo | Tâi-lô | Mandarin | English |
|---|---|---|---|
| 我欲食飯。 | Guá beh chia̍h pn̄g. | 我想吃飯。 | I want to eat. |
| 你食飽未？ | Lí chia̍h-pá--buē? | 你吃了嗎？ | Have you eaten? |
| 我欲去看醫生。 | Guá beh khì khuànn i-sing. | 我要去看醫生。 | I want to go see a doctor. |
| 今仔日真熱。 | Kin-á-ji̍t tsin jua̍h. | 今天真熱。 | It’s very hot today. |

Table 1. Examples of Hanlo and Tailo for visualization. 

The manifests/ directory contains separate training, development, and test CSVs, as well as manifest_all.csv, which lists the complete dataset. Keeping the split assignments in the manifests makes it possible to reproduce which examples were used for fine-tuning, development, and final evaluation.



## Methods

We fine-tuned Whisper-small for Taiwanese Hokkien ASR using frozen early layers and trained output heads for different transcript targets.

The main experiments were:

1. Hokkien audio to Hanlo transcription.
2. Hokkien audio to Tailo-number transcription.
3. Hanlo and Tailo transcript translation to Mandarin. 

The Mandarin-output experiments were limited by the lack of paired Hokkien-audio-to-Mandarin training labels.

## Results

The following slide illustrates character-level edits for CER; it is an example, not a model result.

![Illustrative character error rate alignment, not a model result.](docs/assets/presentation/cer-example.png)

Final result files are stored in `results/`. The main metrics are:

| Experiment | Result file | Mean normalized error |
|---|---|---:|
| Hanlo ASR | `results/hanlo/dev_predictions_hanlo_1000.csv` | 21.05 CER |
| Tailo ASR | `results/tailo/dev_predictions_tailo_number_1000.csv` | 10.70 CER |
| Hanlo ASR + Mandarin translation | `results/mandarin/dev_mandarin_eval_hanlo_1000_nothink.csv` | 39.56 Mandarin CER |
| Tailo ASR + Mandarin translation | `results/mandarin/dev_mandarin_eval_tailo_number_1000_nothink.csv` | 81.41 Mandarin CER |

Table 2. Outputs

Because the dataset itself only contained Hanlo and Tailo, Mandarin translation was done by an LLM model. 

The strongest result was Tailo transcription, with a normalized CER of 10.70 on the development set. Hanlo transcription was usable but less accurate. Mandarin transcription remained unreliable because the available public data did not provide aligned Mandarin targets. With enough time, a large enough dataset could be synthetically produced, but production of such was not feasible given the timeline of this project. The Tailo and Hanlo results show promise for a model to learn Mandarin representations of Hokkien audio if labels exist. 

## Conclusion

The project successfully produced Taiwanese Hokkien ASR models for Hokkien transcription, especially Tailo. However, direct or two-stage Mandarin transcription had high error rates. The main limitation was data availability rather than model execution: the available datasets support Hokkien transcription, but not supervised Hokkien-audio-to-Mandarin training.

## Reproducibility

See `RUNBOOK.md` for commands used to build manifests, fine-tune models, and run evaluation.

## Future Work 

Future work should focus on obtaining data with direct Hokkien audio to Mandarin labels. This could either be synthetically created, or applied for from Taiwanese Across Taiwan from the Taiwanese government. 
