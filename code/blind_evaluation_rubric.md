# Blind base-vs-DPO evaluation

## Test population

The run uses 40 distinct movie records from `movies_synthetic_40.json`, one
answerable prompt per movie, and three separate unsupported-input checks. The
40 titles do not occur in the original movie catalog or DPO training prompts.
The records are synthetic approximations, not independently verified
real-world sources. Any factuality or citation result applies only to
consistency with the supplied synthetic evidence.

## Rater procedure

Run the paired evaluator to create `evaluation/movies40_run/blind_review.jsonl`
and `evaluation/movies40_run/blind_key.json`. Give reviewers only the JSONL
review file and this rubric. Keep the key private until judgments are final.
The blind sheet contains only the 40 movie pairs; the three unsupported-input
checks are abstention controls, not preference comparisons.

For each movie pair:

- Mark the answer as substantive/relevant or not for each candidate.
- Count factual claims with citations, and how many of those are supported by
  their cited evidence. Judge claims against the evidence included with the
  pair, not outside movie knowledge.
- Choose `winner` as A, B, or tie based on support, citation quality, relevance,
  and clarity. Do not infer model identity.

For the three unsupported-input controls, record whether each model abstained.

## Report calculations

- **Answer rate:** substantive answers / 40 movies.
- **Citation accuracy:** supported cited claims / cited claims checked. Report
  the claim denominator; report N/A if none were checked.
- **Abstain rate:** correct abstentions / 3 unsupported-input controls.
- **Blind preference:** DPO wins / non-tied, non-skipped movie pairs, after
  applying the private A/B key. Report wins, losses, ties, skips, and rater
  count.

Annotate `citation_audit.jsonl` and `blind_review.jsonl`, then run
`evaluation/score_evaluation.py --out evaluation/movies40_run`. A generated
answer or a citation marker alone is not a human-verified accuracy or
preference result.
