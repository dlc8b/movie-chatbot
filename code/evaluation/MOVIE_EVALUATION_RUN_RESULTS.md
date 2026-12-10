# Movie evaluation run

Run date: 2026-12-10

The scripts were run against the movie data in the supplied ZIP. The held out
starter set contained 69 questions: 66 answerable and 3 unanswerable. For the
base model run, the first 37 answerable questions and all 3 unanswerable ones
were used (40 total).

| Model | Questions | Answer rate on answerable | Abstained on unanswerable | Overall abstention |
|---|---:|---:|---:|---:|
| Rule based baseline | 69 | 66/66 (100%) | 3/3 (100%) | 3/69 (4.35%) |
| Qwen base model | 40 | 37/37 (100%) | 3/3 (100%) | 3/40 (7.5%) |

These are routing/abstention measures, not factual correctness measures. The
answer rate is high because each answerable prompt includes a title from the
bot's own movie list and the unanswerable prompts do not. The dataset records
are marked synthetic in the source ZIP.

## Still outstanding

- Citation accuracy has not been scored. It requires checking each answer's
  cited source against each factual claim; counting citation markers is not
  enough.
- The blind base-versus-DPO comparison is still incomplete. PEFT 0.22.0 is
  now installed and imports with Python 3.12, PyTorch 2.11.0+cu128,
  Transformers 5.24.0, and CUDA available. A 43-question base batch completed,
  but the managed shell blocked the worker from saving its answers to the
  workspace, so DPO and blind review were not run.
- Run the paired base/DPO evaluation in a normal project shell where Python
  can write the output folder. Use identical questions and settings for both;
  keep the blind key private until scoring.

The baseline evaluator needed null source URLs normalized to empty strings to
avoid a type error in the starter baseline code. The evaluation runner includes
that workaround; the ZIP's original baseline file was not modified.
