# Method

What was controlled, what was not, and exactly how each number in `PAPER.md` was computed.

## The measurement

A coding agent answers a question about a codebase.
Two LLM judges score the written answer on a four-dimensional rubric.
No golden answers exist: the rubric is reference-free.
The score is the sum of accuracy (0–30), completeness (0–25), traceability (0–25) and usefulness (0–20), out of 100.

The rubric, judge prompt and grounding pipeline are not ours.
They come from an existing evaluation harness, pinned to one commit, used unmodified so the totals mean what the people already reading them think they mean.
We replaced the driver — the harness under it has one system-under-test slot and cannot express a grid of peer cells — and left the scoring untouched.

## The grid

A cell is one configuration: which retrieval surface the agent had, and whether the repository was on disk.

| cell (used in this repo and in `data/`) | retrieval surface | repository on disk | native file and shell tools |
|---|---|---|---|
| `notools:nosrc` | none | no | denied |
| `notools:src` | none | yes | available, read-only |
| `hosted:nosrc` | a hosted retrieval service over MCP | no | denied |
| `hosted:src` | a hosted retrieval service over MCP | yes | available, read-only |
| `graph:nosrc` | a local knowledge-graph server over MCP | no | denied |
| `graph:src` | a local knowledge-graph server over MCP | yes | available, read-only |
| `graph+guidance:nosrc` | as `graph`, plus a written instruction sheet in the system prompt | no | denied |
| `graph+guidance:src` | as `graph`, plus a written instruction sheet in the system prompt | yes | available, read-only |

`notools:nosrc` is the degenerate control this paper is about.
`notools:src` is the baseline it is measured against.

The two retrieval surfaces are commercial products and are labelled by function only.
This paper makes no product comparison and its argument does not need one: it runs on `notools:nosrc` against `notools:src`.
The retrieval cells appear only in the floor-adjustment table, to show what the floor does to effect sizes that other people's papers would report as raw totals.

## How the blind cell was made blind

Four independent mechanisms, because one flag is not evidence.

1. **Empty working directory.** A source-absent cell runs in a fresh temporary directory outside any repository. No source, no project instructions file, no agent configuration to stumble into.
2. **Tools denied at the process boundary.** Seven native tools — file read, glob, grep, shell, and the three write tools — are passed to the CLI as denied. A denied tool cannot be talked into firing.
3. **Web access denied in every cell.** A cell that can search the web is not measuring retrieval, and a source-absent cell that can search the web is measuring nothing at all.
4. **Post-hoc verification from the event stream.** Every answer's tool-call stream is inspected after the fact. A source-absent answer that invoked a file tool is marked void.

Verified for this paper: across the 90 blind-control answers in the three headline runs, **zero tool calls of any kind were recorded and zero policy violations fired**.
The control is blind by construction and blind in the record.

Every cell also receives an identical system-prompt preamble that states the workspace honestly rather than pretending, and a fixed citation format.
The preamble is part of the harness, not the treatment.
It means a source-free cell is invited to decline rather than tricked into inventing — which makes the floor a *lower* bound on what a less scrupulously built harness would report.

## Answering model and budget

One mid-tier model from one commercial family answered every question in every headline run, at a fixed reasoning effort, with a 1200-second ceiling and a 60-turn cap.
Each question ran in a fresh session; no state carried between questions.
Thirty questions per cell.

A supplementary run used a smaller model from the same family, on two source-available cells only. It has no control cell and contributes nothing to this paper.

## Judges and grounding

Two judges score every answer, one from a Claude-family deployment and one from a GPT-family deployment, with the same prompt, the same rubric and the same evidence.
Judge names in `data/` are `judge-claude` and `judge-gpt`.
One call per judge per answer; no self-consistency sampling.

Before the judges run, a grounding pipeline — a smaller Claude-family model — extracts factual claims from the answer and verifies each against the frozen corpus snapshot, emitting one of SUPPORTED / PARTIALLY_SUPPORTED / UNSUPPORTED / UNABLE_TO_VERIFY per claim with file paths, line ranges and code snippets.

**The grounding pipeline has source access in every cell, including the blind ones**, and its report is given to both judges.
This is the single most important thing to understand about the result.
A blind answer is not judged in a vacuum: an independent checker goes and looks for evidence supporting the claims the blind answer happened to make, and hands what it finds to the judge.
The judge prompt then directs that SUPPORTED claims are positive evidence for accuracy, that UNABLE_TO_VERIFY must not reduce accuracy, and that only UNSUPPORTED claims should significantly reduce it.

Grounding is computed once per answer and shared by both judges, so the two judges' disagreement is a disagreement over identical evidence.

Two judge-prompt inputs are unpopulated in this configuration and passed as "Not available": a baseline-comparison report and a coverage-gap report. Judges see the answer, the questions, and the grounding report.

## Corpora

Both are public COBOL codebases, both mainframe, pinned to a specific revision with a snapshot tree hash so the corpus cannot move under the measurement.

| | AWS CardDemo | CMS IPF Pricer |
|---|---|---|
| what it is | Mainframe Modernization sample application published by AWS | Inpatient Psychiatric Facility PPS pricer published by the US Centers for Medicare & Medicaid Services |
| distribution | public git repository, Apache-2.0 | zip file on a public government archive page; no upstream repository |
| files in the ingest snapshot | 313 | 42 |
| non-binary text files in the tree | 304 | 43 |
| mainframe source files | 223 | 35 |
| mainframe source lines | 52,785 | 58,715 |
| composition | COBOL 44 files / 30,175 lines; copybooks 62 / 10,651; BMS maps 21 / 5,756; JCL 55 / 3,388; plus CICS definitions, IMS DBD/PSB, procs, control cards and scheduler definitions | 35 files, COBOL and its supporting listings, distributed as `.txt`; the remaining 8 files are release readmes, manifests and provenance |
| licence posture | Apache-2.0 | US Government work, generally not subject to US copyright |

Comparable in volume: 53k against 59k source lines.
Not comparable in file granularity: the government distribution packs whole programs into single large files, so 35 files against 223.
A file-count-sensitive claim would not transfer between them; nothing in `PAPER.md` is file-count-sensitive.

**Visibility is the axis that matters for the memorisation argument, and it is not measured.**
CardDemo is widely forked and appears in vendor tutorials, blog posts and conference material.
The CMS pricer is distributed as a zip on a government web page with no repository and no tutorial ecosystem; CMS stopped publishing COBOL pricers after converting them to Java, so this is the last COBOL release.
We infer from that difference in public presence that one is far more likely than the other to appear in a pretraining corpus.
We did not test training-set membership and have no way to.
The measurement is a difference in blind score; the visibility difference is the explanation, and it is an inference.

## Question sets

| | CardDemo order-1 | CardDemo altitude | CMS IPF order-1 |
|---|---|---|---|
| questions | 30 | 30 | 30 |
| difficulty | 10 easy / 10 medium / 10 hard | 10 easy / 10 medium / 10 hard | 10 easy / 10 medium / 10 hard |
| factual_accuracy | 14 | 0 | 12 |
| coverage_completeness | 7 | 8 | 6 |
| traceability | 5 | 12 | 8 |
| internal_consistency | 2 | 7 | 4 |
| audience_appropriateness | 2 | 3 | 0 |
| authored | before this study, reused | for this study | for this study, against the verified source |

"order-1" questions ask about things named literally in the source.
"altitude" questions ask about derived business concepts that have no literal form in the code.

Three things about this table are threats rather than controls.

The two order-1 sets have **different category mixes** (14 versus 12 factual-recall; 5 versus 8 traceability-category). The paper's stratified analysis conditions on category for exactly this reason.

The two order-1 sets were **authored in separate events**. Same author, same house style, but the CardDemo set pre-dates this study and was reused; the CMS set was written for it. That is not a fixed instrument across corpora.

The altitude set contains **no factual-recall questions at all**, which is why it is a different instrument and not a second sample of the same one.

Category and difficulty labels come from the question sets' own metadata. No question text was read into the analysis or written into this repository.

## Runs

Three headline runs. Every scored run in the harness is enumerated in `data/run_inventory.csv` with an inclusion flag and a reason, so nothing is silently dropped.

| run id | corpus | question set | cells | scored answers | in headline |
|---|---|---|---|---|---|
| `carddemo-order1` | CardDemo | order-1 | 8 | 240 | yes |
| `carddemo-altitude` | CardDemo | altitude | 8 | 240 | yes |
| `cmsipf-order1` | CMS IPF | order-1 | 8 | 240 | yes |
| `replicate-1` | CardDemo | altitude | 4 | 120 | no — test-retest only |
| `replicate-2` | CardDemo | altitude | 4 | 120 | no — test-retest only |
| `carddemo-order1-rep` | CardDemo | order-1 | 4 | 120 | no — no control cell |
| `guidance-variant` | CardDemo | order-1 | 2 | 60 | no — no control cell |
| `smaller-sut` | CardDemo | order-1 | 2 | 60 | no — different answering model, no control cell |
| `legacy-mixed` | CardDemo | third set | 6 | 12 | no — n=2 per cell |
| `smoke` | CardDemo | altitude | 2 | 2 | no — shakedown run, n=1 per cell |
| six `closure-task*` runs | CardDemo | closure | 1–2 | 0 | no — collected, graded by a deterministic key, never judged |
| `cmsipf-altitude` | CMS IPF | altitude | — | 0 | **never run** — this is the cell that would have crossed corpus with question genre |

The smoke run (n=1 per cell) and the legacy mixed-set run (n=2 per cell) are excluded from every headline number.
The closure runs collected answers but were graded against a deterministic must-touch key rather than the rubric, so they have no rubric scores to include.

## Exclusion rules

Two distinct failure modes, both handled as missing data and never as zero.

**`judged: false`** on a score file means the scoring stage failed for that answer entirely. One such file exists across all 1,214, in a non-headline run.

**A non-null `error` on a judgement** means that judge's call failed — a truncated tool-use block, a schema violation, an upstream 500, a missing key. The judge produced no score. Scoring it zero would fabricate a data point and would fabricate it in the direction of the paper's argument, so it is excluded.

Across all runs, 78 of the 2,426 recorded judgements are excluded, plus the one score file that produced no judgements at all (2,428 were expected).
Across the three headline runs, 35 of 1,440 are excluded — **4 from the Claude-family judge and 31 from the GPT-family judge** — and no headline score file is unjudged.

That 8:1 skew is a real limitation, and it is not uniform across cells: the worst-affected cell lost 7 of 30 GPT-family judgements.
`data/exclusions.csv` gives the count per cell per judge.
In every headline cell, all 30 questions retain at least one valid judgement, so no question drops out of a question-balanced mean.

## Three mean constructions, and which one is primary

They differ whenever exclusions are uneven, and the choice is not neutral, so all three are in `data/cell_dimension.csv`.

**`mean_question_balanced`** — average the valid judgements within a question, then average the questions. Each question counts once regardless of how many judges survived. **This is the primary statistic in `PAPER.md`**, and it is the harness's own construction.

**`mean_pooled`** — average every valid judgement. Over-weights questions that kept both judges.

**`mean_judge_balanced`** — average the two per-judge means. Corrects for one judge erroring more than the other, but lets a judge with fewer surviving questions count equally.

For the headline control cells the three agree to within 0.16 points (0.000, 0.151, 0.140 across the three runs), so nothing in the paper turns on the choice.
Per-judge figures are per-judge question-balanced means and appear in `data/cell_judge_dimension.csv` with their own n.

## Test-retest

The noise floor is measured by running the same binary against the same questions on the same corpus snapshot twice, with nothing changed between runs, over four cells (`graph:src`, `graph:nosrc`, `graph+guidance:src`, `graph+guidance:nosrc`).

The headline figure of **3.88 points on the total** is the range of four cell-mean shifts that should all have been zero: −2.47, +1.03, −1.23, +1.42.
Per-dimension ranges are in `data/test_retest.csv`, computed the same way, along with a stricter paired construction that matches on (question, judge) and keeps only pairs valid in both runs.
At the level of a single (question, judge) pair, mean absolute test-retest movement on the total is 4.96 points.

**The replicate does not include the blind control cell.**
The floor's own run-to-run variance is therefore unmeasured, and the reported floor heights carry an unknown variance we assume is comparable.
This is the single cheapest gap to close in any follow-up.

## What was held fixed and what was not

Held fixed within a run: corpus revision and snapshot tree hash, question set, answering model, reasoning effort, time ceiling, turn cap, judge pair, judge prompt, grounding model, rubric, session isolation.

Varied deliberately: retrieval surface, source availability.

Not held fixed across runs: question set (three sets), corpus (two), and therefore the floor.

Not controlled at all: question authorship (one author), judge count (two, one call each), answering-model family (one), answering-model tier in the headline (one), language (COBOL only), domain (mainframe only), session warmth (cold only), task type (comprehension only, no code change).

## Reproducing the derivation

`analysis/derive.py` reads the harness's `runs/*/*/scores/*.json` and `run.json` files and writes every CSV in `data/`.
Set `HARNESS` to the harness checkout; it defaults to a sibling directory.

It reads no answer text, no judge prose, no corpus source and no question text.
Cell and judge names are mapped to the neutral labels in this document on the way out; the harness-internal names never reach an output file.

As an end-to-end check, the script reproduces all 24 headline cell totals as published by the harness's own reporting, to within 0.06 points on every cell.
That validates the loader, the exclusion rules and the question-balanced mean against an independent implementation of the same statistic.

## Files in `data/`

| file | one row per | what it is for |
|---|---|---|
| `run_inventory.csv` | run | every run in the harness, with inclusion flag and reason |
| `cell_dimension.csv` | run × cell × dimension | the three mean constructions, n, sd |
| `cell_judge_dimension.csv` | run × cell × judge × dimension | the per-judge split, with per-judge n and exclusions |
| `exclusions.csv` | run × cell | judgements expected, valid, excluded, split by judge |
| `diagnostic_labels.csv` | run × cell × judge × label | the judge's qualitative verdict counts |
| `grounding.csv` | run × cell | claim volume and verification-status shares |
| `accuracy_vs_claim_volume.csv` | run × cell | the mechanism: claim volume beside accuracy |
| `floor_adjusted.csv` | run × cell | raw total, floor, above-floor, % of usable range |
| `floor_adjusted_by_judge.csv` | run × cell × judge | the same, per judge, since the floor differs by judge |
| `judge_agreement.csv` | run × cell × dimension | per-question signed and absolute inter-judge difference |
| `test_retest.csv` | cell × dimension × construction | the noise floor, both constructions |
| `control_by_question_stratum.csv` | run × stratum | the control conditioned on question category and difficulty |
| `question_set_composition.csv` | run × axis × label | question-set composition, for comparability |
