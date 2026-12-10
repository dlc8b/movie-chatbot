# Citation support screen results

Run date: 2026-12-10. The audit was run on all 66 answerable baseline outputs
from the supplied starter dataset, plus 3 unanswerable prompts. Unanswerable
answers were excluded from claim-level scoring.

| Measure | Result |
|---|---:|
| Claims screened | 468 |
| Claims with an attributable citation | 318/468 (67.9%) |
| Cited claims passing the text-overlap screen | 243/318 (76.4%) |

This is an automated **support screen**, not a final semantic citation
accuracy score. It compares cited claim wording with the provided source text,
checks that stated numbers occur in that evidence, and flags claims for manual
review. Lexical overlap can miss valid paraphrases and can pass wording overlap
that does not truly entail a claim. The movie records in the ZIP are marked
synthetic, so the scores measure consistency with the bundled evidence only;
they do not validate real external sources.

## Interpretation

About one third of baseline claims had no attributable citation under the
screen's rules. Of claims assigned a citation, about one quarter did not pass
the overlap threshold and should be inspected. Use the generated review sheet
to adjudicate those claims before presenting a citation accuracy figure.

The reusable checker is [citation_accuracy.py](C:\Users\Derrick\Documents\New project\citation_accuracy.py).
It writes `citation_support_screen.json` and `citation_claim_review.jsonl` in
the evaluation output folder. The review sheet includes the exact claim,
citation IDs, evidence text, and an empty human-review field.
