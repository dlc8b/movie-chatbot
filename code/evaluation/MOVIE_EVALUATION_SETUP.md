# Movie chatbot evaluation setup

The current movie-level evaluation uses the 40-record synthetic test corpus
`code/movies_synthetic_40.json`. Its titles are separate from the training
catalog and DPO prompts. The older `make_heldout_questions.py` starter creates
multiple phrasings for the original catalog and is not the 40-new-movie test.

## Generate and validate the 40-movie set

From the project `code` directory:

```powershell
py -3.15 evaluation/make_movie40_questions.py
py -3.15 evaluation/evaluate_movies.py --validate-only
```

This creates one answerable request per movie plus three unsupported-input
checks. The records are marked synthetic; do not present their ratings or
review text as verified real data.

## Run both models

Use the CUDA-enabled Python environment with PEFT and the trained adapter at
`movie_dpo_adapter`:

```powershell
py -3.15 evaluation/evaluate_movies.py --model both --max-new-tokens 100
```

The runner uses the same movie records and generation limit for both versions,
and writes the anonymous 40-pair review file and its separate key under
`evaluation/movies40_run`. It also reports answer routing and abstention; those
are not factuality or preference scores.

## Review citations and preference

In `citation_audit.jsonl`, review each answer's factual claims against the
included synthetic evidence. Add entries to `claim_review`:

```json
{"claim":"The film was released in 1999.","citation_present":true,"supported":true}
```

In `blind_review.jsonl`, a reviewer who has not seen `blind_key.json` fills
`winner` with A, B, or tie for each movie. After annotation, run:

```powershell
py -3.15 evaluation/score_evaluation.py --out evaluation/movies40_run
```

Keep the model key private until all ratings are final. Report denominators
and make clear that citation support was judged against synthetic, not
externally verified, data.

## Optional automated citation screen

After generation, the lexical citation screen can prepare claim-level
suggestions; it is not semantic verification:

```powershell
py -3.15 evaluation/citation_accuracy.py --questions evaluation/movies40_questions.jsonl --answers evaluation/movies40_run/model_answers.jsonl --movies movies_synthetic_40.json --out evaluation/movies40_run
```

Confirm all support decisions manually before calling them citation accuracy.
