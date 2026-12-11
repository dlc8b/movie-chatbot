# Automated Movie Review System

A conversation-based movie review chatbot that gathers information from multiple review sources to generate movie summaries, analyze different viewpoints, and provide an overall rating.

## Project Overview

The Automated Movie Review System is designed to give users a more complete understanding of a movie by combining information from multiple publicly accessible sources. Instead of relying on a single review or opinion, the chatbot retrieves relevant critic and audience perspectives, identifies areas of agreement and disagreement, and generates a source-supported response.

Users provide a movie title, and the system returns:
- A summary of the movie
- An analysis of the movie
- A comparison of critic and audience viewpoints
- An overall rating
- Links and references to the sources used

The chatbot is intended to respond to movie-title requests.

## Problem

Finding useful movie reviews across multiple websites can be time-consuming. Reviewers may also disagree, and a summary that ignores those differences can give users an incomplete picture of a film.

This project addresses that problem by retrieving relevant reviews and movie information from multiple sources and combining those perspectives into one response. The chatbot will distinguish factual information about a movie from subjective reviewer opinions and will make disagreements between sources clear.

## Data Sources

The expected sources include:

- [IMDb](https://www.imdb.com/)
- [Rotten Tomatoes](https://www.rottentomatoes.com/)
- [Wikipedia](https://www.wikipedia.org/)
- [Letterboxd](https://letterboxd.com/)

The project aims to use permitted public pages or equivalent authorized records, depending on source availability and reuse terms.

### Data Collection and Organization

Before collecting material, the project will review each source's terms of use, `robots.txt` rules, and permitted access methods.

- Use an authorized API or open dataset when crawling is not permitted.
- Do not bypass access controls.
- Record each collected item's source URL and collection date.
- Remove duplicate or irrelevant page text.
- Organize collected reviews and metadata for retrieval.
- Include critic and audience perspectives when available.

The goal is to maintain a collection of movie reviews and metadata that can be retrieved dynamically rather than relying only on a static knowledge base.

## System Workflow

The planned system follows this workflow:

1. **User Input:** The user enters a movie title.
2. **Data Collection:** The system retrieves relevant movie information and reviews from available sources.
3. **Review Generation:** A language model uses the retrieved information to produce a summary, analysis, comparison of viewpoints, and overall rating.
4. **User Feedback:** The user compares two answers to the same evidence and
   chooses A, B, or skip for each section.
5. **Model Improvement:** Reviewed feedback examples may be used to improve future responses through Direct Preference Optimization (DPO).

The chatbot will also consider relevant conversation context, such as whether a requested movie belongs to a series. Responses will include source links. If the available evidence is insufficient or sources disagree, the chatbot should communicate that limitation rather than make unsupported claims.

## Feedback and Model Improvement

The project plans to use **Direct Preference Optimization (DPO)** as its primary learning method.

For the same question and context, a reviewer compares two candidate answers.
Each section choice becomes a preference pair: the chosen text is preferred
and the other text is rejected. Skipped sections do not become training data.
After collecting and reviewing enough pairs, a small open model can be
fine-tuned with DPO.

The purpose is to make future responses more likely to follow preferred answer patterns while continuing to rely on retrieved evidence.

A positive user rating does not automatically mean an answer is factually correct. Before examples are used for training, the team will review the supporting sources and preference pairs. The review process will look for issues such as confident but unsupported claims, excessive agreement, and failure to acknowledge disagreement among reviewers.

The system logs questions, evidence, prompts, candidate answers, and
section-level preferences in `comparisons.jsonl` without retaining personal
identifiers. The earlier yes/no records in `feedback_llm.jsonl` do not contain
rejected alternatives and cannot be converted into valid DPO pairs.
Candidate A is generated greedily and candidate B is sampled from the same
model using the same evidence and section prompt. This is an initial way to
collect comparisons, not an independent factual check; reviewers should still
verify source support.

### Running the DPO prototype

The training script uses LoRA and requires a CUDA-enabled PyTorch install and
a compatible NVIDIA GPU. Install the PyTorch build appropriate for your GPU
from the [official PyTorch instructions](https://pytorch.org/get-started/locally/),
then install the DPO dependencies:

```powershell
py -m pip install --upgrade --force-reinstall torch --index-url https://download.pytorch.org/whl/cu126
py -m pip install -r requirements-dpo.txt
```

The CUDA 12.6 wheel command above was verified with Python 3.15 and an RTX 3060.
If you use a different Python version or GPU, choose a compatible command in
the official PyTorch selector. Verify the install before training:

```powershell
py -c "import torch; print(torch.__version__, torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'No CUDA device')"
```

From the `code` directory:

```powershell
py llm_bot.py
py prepare_dpo_data.py
```

Review `dpo_dataset.jsonl` before training. Each A/B choice produces a
section-specific `prompt`, `chosen`, and `rejected` example; skip choices are
excluded. Keep evaluation questions out of this training data. The trainer
requires at least 20 reviewed pairs by default:

```powershell
py train_dpo.py
```

The adapter is saved to `code/movie_dpo_adapter`. `llm_bot.py` loads that
adapter automatically when it exists; set `MOVIE_DPO_ADAPTER` to another
adapter directory to use a different run. Small datasets are useful for
testing the pipeline but are not enough to establish that DPO improved answer
quality.

## Evaluation

The movie-level test set is `code/movies_synthetic_40.json`: 40 distinct
movie records, with one held-out request per movie and three separate
unsupported-input checks. The movie titles are disjoint from the original
catalog and DPO prompts. The records are synthetic approximations, not
independently verified real-world data; results measure consistency with this
test evidence, not real movie fact accuracy.

The evaluation will measure:

- **Answer Rate:** The share of answerable questions receiving a substantive response.
- **Citation Accuracy:** The share of reviewed cited factual claims supported by their cited evidence.
- **Abstain Rate:** The share of unanswerable questions where the chatbot acknowledges the evidence gap.
- **Blind Preference:** The share of non-tied, non-skipped pairs preferred by reviewers who do not know which version produced them.
- **Learning from Mistakes:** Before-and-after results, including at least three examples of initially weak or incorrect answers that improved after feedback.

### Running the 40-movie comparison

From the `code` directory, generate one question per synthetic movie, validate
that all 40 titles are new to the catalog and DPO prompts, then run both models
on identical evidence and generation settings:

```powershell
py -3.15 evaluation/make_movie40_questions.py
py -3.15 evaluation/evaluate_movies.py --validate-only
py -3.15 evaluation/evaluate_movies.py --model both --max-new-tokens 100
```

The run writes model answers, answer/abstention metrics, a randomized
`evaluation/movies40_run/blind_review.jsonl`, a private
`evaluation/movies40_run/blind_key.json`, and a claim-level citation audit.
Have reviewers score the 40 movie pairs without seeing the key. Fill in the
citation support annotations and blind `winner` fields before running:

```powershell
py -3.15 evaluation/score_evaluation.py --out evaluation/movies40_run
```

The three unsupported-input checks provide a separate abstention denominator;
they are excluded from the 40-movie blind preference sheet. Report citation
accuracy only after human review of claim support. Keep the synthetic-data
limitation explicit in the report.

Results from the completed paired run, including citation coverage and the
pending blind-review status, are documented in
[40-Movie Base vs. DPO Evaluation Results](code/evaluation/MOVIE_40_RUN_RESULTS.md).

## Team

### Derrick Crawley — Undergraduate
- Co-lead source discovery and permission review.
- Build the data collection, cleaning, and retrieval pipeline.
- Develop the user interface and feedback capture.
- Help prepare the benchmark and analyze evaluation results.

### Parker Shanklin — Graduate
- Co-lead source discovery and corpus review.
- Build the response-generation and DPO workflow.
- Design checks for training preference pairs.
- Lead the related work and feedback design justification.

### Shared Responsibilities
Both team members will:
- Create the evaluation rubric.
- Verify answers and citations.
- Review failure cases.
- Document limitations.
- Write the project report.
- Demonstrate the system.

## Limitations and Responsible Use

- Movie reviews are subjective and may not reflect every viewer's opinion.
- Reviews and movie metadata may become outdated.
- Access and reuse permissions vary between sources.
- The chatbot will provide links to original sources and preserve source information.
- Conflicting reviewer opinions will be presented rather than hidden.
- Factual information about a movie will be distinguished from subjective reviewer opinions.
- The system will not collect personal information from chatbot users.

## Project Status

This repository documents the proposed system and its planned workflow. Implementation details, dependencies, installation instructions, and usage examples can be added as the software is developed.

---
