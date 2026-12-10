# Blind base-versus-DPO comparison: run record

## Paired run results

Both models ran on the same 40 questions with the same generation settings (100 maximum new tokens per response section). The set contained 37 answerable prompts and 3 unanswerable prompts. The 40 question strings had zero exact matches against text fields in the preference records.

| Measure | Qwen base | Qwen DPO |
|---|---:|---:|
| Answer rate on answerable prompts | 37/37 (100%) | 37/37 (100%) |
| Abstention on unanswerable prompts | 3/3 (100%) | 3/3 (100%) |
| Overall abstention | 3/40 (7.5%) | 3/40 (7.5%) |

These are answer-routing and abstention checks, not a blind preference result or a factuality score. The questions were checked for exact wording overlap with preference records only; semantic overlap with training content was not ruled out. The movie records are marked synthetic.

## Blind preference score

Not scored. The evaluation runner generated a randomized A/B review sheet and a separate model key, but the sandbox's temporary folder was discarded when the run ended, so the review sheet was not retained in the project workspace. No human A/B judgments were collected. Do not report a DPO win, loss, or tie rate from this run.

To complete the preference result, rerun the paired evaluation in a normal project shell and retain `evaluation/blind_review.jsonl` and `evaluation/blind_key.json` separately. A reviewer who does not see the key should fill `winner` with `A`, `B`, or `tie` for each question and add brief notes. After judgments are complete, reveal the key and calculate the preference rate over answerable questions, reporting ties separately. Keep the three unanswerable prompts as an abstention check rather than treating identical abstentions as evidence of answer quality.

## Run conditions and limitations

- Question set: 40 total (37 answerable, 3 unanswerable); max generation length: 100 tokens per section.
- The chatbot generates four response sections for each answerable question. All sections used the same settings for both models.
- The base model loaded from the local Hugging Face cache because network access to the Hub was unavailable during the run.
- A 100-token per-section cap may truncate answers. Use the same cap for both models, and note it in the report.
- The bundled preference data and movie evidence are synthetic. These results do not establish real-world movie fact accuracy.
