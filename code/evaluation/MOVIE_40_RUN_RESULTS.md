# 40-Movie Base vs. DPO Evaluation Results

## Summary

Both models answered all 40 held-out movie prompts and abstained on all three
unsupported-input controls. Neither model produced attributable citations in
any of its 40 movie answers. Citation accuracy among cited claims is therefore
not measurable; citation coverage was 0%. The anonymous A/B review sheet has
been prepared, but no reviewer votes have been entered, so blind preference is
not yet measurable.

The test records are synthetic approximations. These results measure model
behavior against the bundled evidence, not factual accuracy about real movies.

## Results

| Metric | Base model | DPO model |
|---|---:|---:|
| Answer rate on answerable movie prompts | 40/40 (100%) | 40/40 (100%) |
| Correct abstention on unsupported controls | 3/3 (100%) | 3/3 (100%) |
| Overall abstentions | 3/43 (6.98%) | 3/43 (6.98%) |
| Claims screened for citation coverage | 553 | 569 |
| Claims with attributable citations | 0/553 (0%) | 0/569 (0%) |
| Citation accuracy among cited claims | N/A (0 cited claims) | N/A (0 cited claims) |
| Blind pairs with a reviewer vote | 0/40 | 0/40 |
| Blind preference result | Not yet scored | Not yet scored |

The citation counts are from an automated claim-level screen. It found no
attributable citations, so the support-rate screen is undefined. Citation
accuracy must not be reported as 0%: there were no cited claims to judge.
Manual or semantic citation accuracy was not measured.

The answer and abstention rates are evaluator routing checks based on whether
the response matches the configured abstention pattern. They do not measure
whether an answer is factually correct or useful.

## Evaluation setup

- **Dataset:** 40 distinct synthetic movie records, each with one answerable
  prompt, plus three unsupported-input controls.
- **Holdout check:** Movie titles were checked for overlap with the original
  catalog and DPO prompts.
- **Models:** `Qwen/Qwen2.5-1.5B-Instruct` base weights, compared with the same
  weights plus the project's `movie_dpo_adapter`.
- **Paired conditions:** Both models received the same movie evidence and
  generation settings; the generation cap was 100 new tokens per response
  section.
- **Blind review:** A/B labels were randomized for the 40 movie pairs and the
  model mapping is kept in a separate key. The review sheet is still
  unannotated.
- **Runtime:** Python 3.15, PyTorch 2.14.1+cu126, Transformers 5.24.0, PEFT
  0.22.0, CUDA on an NVIDIA GeForce RTX 3060.

Synthetic records, even when designed to resemble plausible real-world values,
are not independent verification. The results should not be used to claim
real-world movie-fact accuracy or that DPO improved answer quality.

## Artifacts and next steps

- `movies40_run/metrics.json` — answer and abstention counts.
- `movies40_run/citation_support_screen.json` — automated citation coverage
  screen.
- `movies40_run/model_answers.jsonl` — paired model outputs.
- `movies40_run/blind_review.jsonl` — anonymous 40-pair review sheet.
- `movies40_run/blind_key.json` — private A/B mapping; keep hidden until votes
  are final.

To complete the comparison, have a reviewer who has not seen the key fill in
the `winner` field (`A`, `B`, or `tie`) for each movie pair, then run
`py -3.15 evaluation/score_evaluation.py --out evaluation/movies40_run` from
the `code` directory. Since neither model emitted citations, citation coverage
is already 0% for this run; a follow-up run should be used to assess citation
accuracy after citation behavior is corrected.
