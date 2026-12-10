# Movie chatbot evaluation setup

These helper scripts are designed for the movie-chatbot-main/code folder in
the ZIP. Copy evaluate_movies.py, make_heldout_questions.py, and
score_evaluation.py into that folder after extracting the archive.

## Create questions

From the code folder run:

```powershell
python make_heldout_questions.py
```

This creates question phrasings that are separate from the preference pairs.
Review and edit them before running. Keep these questions out of
comparisons.jsonl and dpo_dataset.jsonl. Check that they have not been used in
earlier prompting or training. The provided movie records are marked
synthetic; do not present their ratings or review text as verified real data.

The runner requires at least 40 questions, both answerable and unanswerable
items, and unique IDs. Use actual held out questions from your project if the
generated starters are not appropriate.

## Run base and DPO

Install the packages listed in requirements-dpo.txt and ensure the trained
adapter is at movie_dpo_adapter. Run from the code folder:

```powershell
python evaluate_movies.py --model both --questions heldout_questions.jsonl --out evaluation
```

The archived requirements specify PEFT 0.22 or newer. This machine now has
PEFT 0.22.0 installed beside Python 3.12, PyTorch 2.11.0+cu128, and
Transformers 5.24.0. To install it in another Python environment, use:

```powershell
python -m pip install peft==0.22.0
python -c "import peft, transformers, torch; print(peft.__version__, transformers.__version__, torch.__version__)"
```

The base and DPO models run in separate processes so the first is released
before the second is loaded. The base runner skips the adapter in memory; it
does not modify llm_bot.py. The first run may download the base model.

The script writes model answers, initial metrics, blind_review.jsonl,
blind_key.json, and citation_audit.jsonl under evaluation. Keep blind_key.json
private until the blind judgments are complete. Have a reviewer who does not
know which answer is which fill winner with A, B, or tie and add brief notes.

## Score citations and preference

In citation_audit.jsonl, inspect each answer's factual claims against the
actual cited evidence. For each claim, add an object to claim_review:

```json
{"claim":"The film was released in 1999.","citation_present":true,"supported":true}
```

Use supported=true only when the cited source entails that claim. A claim with
no citation should have citation_present=false; it counts against citation
coverage. Then run:

```powershell
python score_evaluation.py --out evaluation
```

This writes evaluation/scored_report.json with citation accuracy (support
among cited claims), citation coverage (cited claims among all claims), answer
rate, abstention on unanswerable questions, overall abstention, and blind
preference rates. Report denominators as well as percentages. Review the
answerable/unanswerable labels and claim judgments before using these numbers.

Use --model baseline, --model base, or --model dpo for separate runs. The
blind comparison sheet is generated only when both base and DPO are run.

After model answers exist, run the automated citation support screen:

```powershell
python citation_accuracy.py --questions heldout_questions.jsonl --answers evaluation/model_answers.jsonl --movies movies.json --out evaluation
```

This reports citation coverage and a lexical support screen, then writes a
claim-level review sheet with the cited evidence. It does not prove semantic
entailment; human reviewers should confirm the claims that pass or fail the
screen before calling the result citation accuracy.
