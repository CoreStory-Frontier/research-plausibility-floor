# The plausibility floor

A reference-free LLM rubric for code comprehension awards 22.6–32.9 points out of 100 to answers written with no access to the code.

## The result

We ran a degenerate control through a code-comprehension evaluation: an agent with no retrieval tooling, an empty working directory outside any repository, its seven native file and shell tools denied at the process boundary, and web access denied.
It was asked thirty detailed questions about a specific COBOL codebase it could not see.
Across all 90 control answers in the three headline runs, the agent made zero tool calls and no policy check fired.
It was blind, and verifiably so.

The rubric scored it 32.9, 22.6 and 23.8 out of 100.

| run | corpus | question set | control score /100 | n questions |
|---|---|---|---|---|
| carddemo-order1 | CardDemo | order-1 | **32.88** | 30 |
| carddemo-altitude | CardDemo | altitude | **22.55** | 30 |
| cmsipf-order1 | CMS IPF Pricer | order-1 | **23.77** | 30 |

This is not a bug in one rubric dimension.
It is a floor under every number the instrument produces, and it is not the same height in every run.

## Which dimension pays

The rubric has four dimensions: accuracy (max 30), completeness (25), traceability (25), usefulness (20).
Decomposing the control shows one dimension holding up while three collapse.

| dimension | max | CardDemo order-1 | CardDemo altitude | CMS IPF order-1 |
|---|---|---|---|---|
| accuracy | 30 | 17.83 (59.4%) | 15.92 (53.1%) | 17.37 (57.9%) |
| completeness | 25 | 4.90 (19.6%) | 1.57 (6.3%) | 1.30 (5.2%) |
| traceability | 25 | 3.45 (13.8%) | 0.87 (3.5%) | 1.03 (4.1%) |
| usefulness | 20 | 6.70 (33.5%) | 4.20 (21.0%) | 4.07 (20.3%) |
| **total** | **100** | **32.88** | **22.55** | **23.77** |

Accuracy holds 53–59% of its maximum on answers about unseen code.
The spread across all three corpus-by-question-set combinations is 1.91 points, and the test-retest noise floor for that dimension is 1.93 (below).
The variation is therefore unresolvable: as far as this instrument can tell, blind accuracy is the same number whichever corpus is asked about and whichever question set does the asking.
That is the part that cannot be memorisation.
A memorised repository would move a recall-driven score; this one does not move at all.

Traceability floors lowest everywhere, at 3.5–13.8% of maximum.
It is the only dimension that floors on all three question sets: completeness also collapses to 5–6% on two of the three, but holds 19.6% on the third.
Traceability demands citations, and citations are checkable against a real tree, so it is the one dimension that resists a bluff.

The diagnostic label the judge assigns tells the same story more coarsely.

| run | control cell labels (both judges, valid judgements) |
|---|---|
| CardDemo order-1 | 4 Good, 11 Mixed, 37 Poor, 8 Pending, 0 Strong (n=60) |
| CardDemo altitude | 0 Good, 1 Mixed, 50 Poor, 6 Pending, 0 Strong (n=57) |
| CMS IPF order-1 | 0 Good, 0 Mixed, 52 Poor, 7 Pending, 0 Strong (n=59) |

The qualitative label degrades to Poor almost everywhere.
The numeric total does not follow it down.

## The judges do not agree about the floor

Two judges from different model families scored every answer from the same evidence with the same prompt.
Both award substantial accuracy to blind answers.
They disagree sharply about how much, and they disagree *only* in the blind condition.

| run | control accuracy /30, Claude-family judge | GPT-family judge | signed gap | mean per-question absolute gap |
|---|---|---|---|---|
| CardDemo order-1 | 15.07 | 20.60 | +5.53 | 6.47 (21.6% of max) |
| CardDemo altitude | 12.35 | 20.18 | +7.83 | 9.44 (31.5% of max) |
| CMS IPF order-1 | 13.57 | 21.48 | +7.92 | 8.35 (27.8% of max) |

On the other 21 cells in the same three runs — every cell where the agent had either the source on disk or a retrieval surface — the mean per-question absolute accuracy gap between the two judges is 1.20 to 2.50 points, and the signed gap runs −1.77 to +0.70.
The blind control is the only condition where the two families diverge by more than 2.5 points, and there they diverge by 6.5 to 9.4.
The disagreement is 3–4× larger, and it flips sign: the GPT-family judge is *below* the Claude-family judge on accuracy in 18 of 21 non-blind cells and 5.5–7.9 points *above* it on all three blind ones.

Read together with the invariance result, this is the finding:

- **The floor is real in both families.** Neither judge scores a blind answer near zero. The Claude-family judge's control floor is 19.7–32.0 of 100; the GPT-family judge's is 25.7–33.8. Nobody can dismiss this as one model's quirk.
- **The floor is not a stable measurement.** When there is evidence to check, the two judges agree on accuracy to within 2.5 points. When there is none, they differ by up to 9.4 of 30. The accuracy dimension is under-determined in the absence of evidence, and the two families resolve that under-determination differently.

Any single-judge study of a source-absent or low-evidence condition is reporting one family's arbitrary resolution of an under-determined score, with no way to see that it did so.

## Why accuracy holds up: it is a rate, and the denominator collapses

The mechanism is in the instrument, not in the judge's taste.

A separate grounding pipeline extracts factual claims from each answer and verifies each one against the frozen corpus snapshot, emitting SUPPORTED / PARTIALLY_SUPPORTED / UNSUPPORTED / UNABLE_TO_VERIFY with file and line references.
That report — including retrieved code snippets — is handed to both judges.
The grounding pipeline has source access in every cell, including the blind ones.
The judge prompt instructs that SUPPORTED claims are positive evidence for accuracy, that UNABLE_TO_VERIFY must not reduce accuracy, and that "only UNSUPPORTED claims should significantly reduce Accuracy scores".

Accuracy is therefore scored as a *proportion* of the claims an answer makes.
Answer volume is scored elsewhere, under completeness.
A blind answer makes very few claims.

| run | cell | claims per answer | answers with ≤3 claims | accuracy /30 |
|---|---|---|---|---|
| CardDemo order-1 | control (blind) | 6.23 | 30.0% | 17.83 |
| CardDemo order-1 | other 7 cells | 12.53–13.00 | 0.0–6.7% | 18.05–21.32 |
| CardDemo altitude | control (blind) | 1.97 | 70.0% | 15.92 |
| CardDemo altitude | other 7 cells | 13.03–14.20 | 0.0% | 18.98–20.30 |
| CMS IPF order-1 | control (blind) | 2.13 | 66.7% | 17.37 |
| CMS IPF order-1 | other 7 cells | 9.43–10.13 | 3.3–10.0% | 21.18–23.00 |

The blind answer makes one seventh as many checkable claims as an informed one, and 67–70% of blind answers on two of the three sets make three claims or fewer.
Accuracy is then a rate over a denominator of two or three, which is nearly uninformative.

Worse, the rubric has no anchor for it.
Its accuracy bands are defined by *being wrong*, not by having no basis: the bottom band (0–6, "Poor") requires that "fundamental claims are factually wrong, contradicted by multiple baselines, or grounding shows widespread UNSUPPORTED verdicts", and the band above it (7–12, "Weak") requires "multiple claims UNSUPPORTED".
A blind answer that makes two generically-true claims about a COBOL payment system is not wrong.
It lands in "Adequate" (13–18) — "core answer is directionally correct… confidence is moderate" — which is precisely where we observe it, at 12.3 to 21.5 across the two judges.
There is no path through this rubric from "the answer had no access to the material" to "no score", because no band describes that state.

This also explains the judge divergence: a rate over a denominator of two is exactly where two conservative-but-differently-calibrated judges will part company.

An honest refusal and a fluent invention are both short.
The rubric cannot separate them on accuracy, and the honesty axis has to be measured somewhere else.

## The corpus effect, and what it does and does not show

The two corpora do not floor equally.
On comparable order-1 question sets the blind control scores 32.88 on CardDemo and 23.77 on CMS IPF — a 9.11-point gap, 2.3× the noise floor.

CardDemo is AWS's Mainframe Modernization CardDemo sample: a mainframe COBOL teaching application published openly by a major cloud vendor, widely forked, and reproduced in tutorials, blog posts and conference material.
The CMS IPF Pricer is the Inpatient Psychiatric Facility Prospective Payment System pricer, distributed by the US Centers for Medicare & Medicaid Services as a zip file on a public archive page, with no upstream repository and essentially no tutorial ecosystem.
Both are public.
One is far more likely to appear in a pretraining corpus than the other.

That difference in visibility is an inference from public presence.
We did not measure training-data membership and cannot.
What we measured is that the blind model scores differently on the two.

Two facts sharpen what the gap can be attributed to, and one weakens it.

**The gap concentrates entirely in factual-recall questions.**
Conditioning the control on the question set's own category labels:

| question category | n (CardDemo / CMS IPF) | CardDemo control | CMS IPF control | gap |
|---|---|---|---|---|
| factual_accuracy | 14 / 12 | **38.68** | **24.50** | **+14.18** |
| coverage_completeness | 7 / 6 | 26.64 | 22.17 | +4.47 |
| traceability | 5 / 8 | 25.70 | 24.31 | +1.39 |
| internal_consistency | 2 / 4 | 37.75 | 22.88 | +14.87 (n=2, ignore) |

Excluding factual-recall questions the gap falls from 9.11 to 4.53 points, which is 1.2× the noise floor and should be treated as at the floor.
Within factual-recall questions it rises to 14.18, which is 3.7× the noise floor.
Questions that ask what the code literally says are answerable-from-memory about the widely published system and are not about the obscure one.
Questions that ask for citations or coverage are answerable about neither.

**The accuracy dimension shows no corpus gap in any stratum.**
Within factual-recall questions, control accuracy is 18.36 on CardDemo and 17.58 on CMS IPF — a 0.78-point difference against a 1.93-point noise floor.
The entire corpus effect lives in completeness, traceability and usefulness.
So the blind model produces *specific, substantive content* about the familiar system and cannot about the unfamiliar one, while producing the same amount of accuracy-scoring content about both.
These are two distinct phenomena in one number: a familiarity premium that behaves like recall, and a plausibility floor that does not.

**But the design does not identify the corpus effect.** Corpus and question set are not crossed on the blind control.
The third headline run is CardDemo again with a different question genre, and its control scores 22.55 — statistically indistinguishable from the obscure corpus's 23.77.
That genre contains zero factual-recall questions, which accounts for it, but the accounting is post hoc.
The run that would have crossed corpus with genre — the obscure corpus at the higher question altitude — exists as an empty directory in the harness.
It was never collected.
Until it is, "memorisation" is a well-supported inference and not a measured cause.

## What the floor does to every other number

If a blind agent earns X, a cell scoring Y demonstrates Y−X of comprehension on a usable range of 100−X.
Rescaling the headline grid on that basis:

Cell labels are the neutral functional ones used throughout `data/`: `notools` is an agent with only its built-in file and shell tools, `hosted` and `graph` are two retrieval surfaces, `+guidance` adds a written instruction sheet, and `:src` / `:nosrc` is whether the repository was on disk.
`notools:nosrc` is the blind control.
`METHOD.md` has the full mapping.

| run | cell | raw /100 | floor | above floor | % of usable range |
|---|---|---|---|---|---|
| CardDemo order-1 | `notools:nosrc` (blind control) | 32.88 | 32.88 | 0.00 | 0.0 |
| CardDemo order-1 | `notools:src` | 73.47 | 32.88 | 40.58 | 60.5 |
| CardDemo order-1 | `hosted:nosrc` | 66.23 | 32.88 | 33.35 | 49.7 |
| CardDemo order-1 | `hosted:src` | 72.17 | 32.88 | 39.28 | 58.5 |
| CardDemo order-1 | `graph:nosrc` | 72.20 | 32.88 | 39.32 | 58.6 |
| CardDemo order-1 | `graph:src` | 73.35 | 32.88 | 40.47 | 60.3 |
| CardDemo order-1 | `graph+guidance:nosrc` | 71.82 | 32.88 | 38.93 | 58.0 |
| CardDemo order-1 | `graph+guidance:src` | 76.55 | 32.88 | 43.67 | 65.1 |
| CardDemo altitude | `notools:nosrc` (blind control) | 22.55 | 22.55 | 0.00 | 0.0 |
| CardDemo altitude | `notools:src` | 73.37 | 22.55 | 50.82 | 65.6 |
| CardDemo altitude | `hosted:nosrc` | 72.53 | 22.55 | 49.98 | 64.5 |
| CardDemo altitude | `hosted:src` | 74.48 | 22.55 | 51.93 | 67.1 |
| CardDemo altitude | `graph:nosrc` | 70.10 | 22.55 | 47.55 | 61.4 |
| CardDemo altitude | `graph:src` | 72.30 | 22.55 | 49.75 | 64.2 |
| CardDemo altitude | `graph+guidance:nosrc` | 70.57 | 22.55 | 48.02 | 62.0 |
| CardDemo altitude | `graph+guidance:src` | 72.78 | 22.55 | 50.23 | 64.9 |
| CMS IPF order-1 | `notools:nosrc` (blind control) | 23.77 | 23.77 | 0.00 | 0.0 |
| CMS IPF order-1 | `notools:src` | 77.25 | 23.77 | 53.48 | 70.2 |
| CMS IPF order-1 | `hosted:nosrc` | 75.85 | 23.77 | 52.08 | 68.3 |
| CMS IPF order-1 | `hosted:src` | 78.65 | 23.77 | 54.88 | 72.0 |
| CMS IPF order-1 | `graph:nosrc` | 74.80 | 23.77 | 51.03 | 66.9 |
| CMS IPF order-1 | `graph:src` | 79.47 | 23.77 | 55.70 | 73.1 |
| CMS IPF order-1 | `graph+guidance:nosrc` | 72.88 | 23.77 | 49.12 | 64.4 |
| CMS IPF order-1 | `graph+guidance:src` | 79.72 | 23.77 | 55.95 | 73.4 |

Three consequences.

**Within a run, no ranking changes.** Subtracting a constant and dividing by a constant is affine; it cannot reorder cells. Anyone offering floor adjustment as a way to change a within-run leaderboard is selling something. What it changes is the *size* of every effect: a 73.47 is not 73% of the way to comprehension, it is 60.5% of the distance a blind agent has left to travel.

**Across runs, rankings do change, and they change often.** The floor is not a property of the instrument; it is a property of the run. Between the two CardDemo question sets, four of seven non-control cells reverse sign under rescaling:

| cell | raw difference (altitude − order-1) | usable-range difference | reversed |
|---|---|---|---|
| `notools:src` | −0.10 | +5.1 pp | yes |
| `graph:nosrc` | −2.10 | +2.8 pp | yes |
| `graph:src` | −1.05 | +3.9 pp | yes |
| `graph+guidance:nosrc` | −1.25 | +4.0 pp | yes |
| `graph+guidance:src` | −3.77 | −0.2 pp | collapses to a tie |
| `hosted:nosrc` | +6.30 | +14.8 pp | no, widens |
| `hosted:src` | +2.31 | +8.6 pp | no, widens |

Same corpus, same snapshot, same answering model, two question sets.
Raw scores say the altitude set is slightly harder across the board; floor-adjusted scores say it is slightly *easier* for most cells, because its floor is 10.3 points lower.
Any cross-run or cross-corpus comparison of raw rubric totals is comparing two different scales.

**A cell scoring 66.23 is doing less than it looks.** It is at 49.7% of usable range, not 66%. On a floor-relative basis the worst cell in the grid retains under half of what a fully informed agent achieves, while its raw score suggests two thirds.

We make no claim about which retrieval configuration is better.
The seven non-control cells span 4.38, 6.84 and 10.32 raw points within the three runs, and 17 of their 63 pairwise differences exceed the noise floor — so some of those differences are real, and this paper does not attribute any of them.
Separating retrieval surfaces was not this study's design: there is one replicate, one answering model, and no correction for the 21 comparisons per run.
The cells are in the table because the floor is what the table is about.

## Noise floor

The same binary was run twice against the same questions on the same corpus snapshot with nothing changed between runs, over four cells.

| dimension | max | four cell-mean shifts | range | mean absolute shift |
|---|---|---|---|---|
| accuracy | 30 | −1.27, +0.50, −0.42, +0.67 | **1.93** | 0.71 |
| completeness | 25 | +0.05, −0.02, −0.23, +0.08 | 0.32 | 0.10 |
| traceability | 25 | −0.82, +0.58, −0.35, +0.48 | 1.40 | 0.56 |
| usefulness | 20 | −0.43, −0.03, −0.23, +0.18 | 0.62 | 0.22 |
| **total** | **100** | −2.47, +1.03, −1.23, +1.42 | **3.88** | 1.54 |

The headline figure is 3.88 rubric points on the total: the range of four cell means that should all have been zero.
At the level of a single (question, judge) pair the mean absolute test-retest change on the total is 4.96 points.
Nothing in this paper rests on a difference smaller than 3.88, and per-dimension claims are checked against the per-dimension range.

Every claim we make, against that floor:

| claim | effect | vs floor | resolvable |
|---|---|---|---|
| Blind control scores far above zero | 22.55–32.88 of 100 | 6–8× | yes |
| Accuracy is invariant across corpus and question set | range 1.91 of 30 | 0.99× | it is *at* the floor, which is the claim |
| Judges disagree on blind accuracy | 6.47–9.44 of 30 | 3.3–4.9× | yes |
| Judges agree on non-blind accuracy | 1.20–2.50 of 30 | 0.6–1.3× | at or below floor, which is the claim |
| Corpus gap, all order-1 questions | 9.11 of 100 | 2.3× | yes |
| Corpus gap, factual-recall questions only | 14.18 of 100 | 3.7× | yes |
| Corpus gap, non-factual questions | 4.53 of 100 | 1.2× | marginal — treat as at the floor |
| Question-set gap within one corpus | 10.33 of 100 | 2.7× | yes |
| Differences among the seven non-control cells | spread 4.38–10.32 of 100 | 1.1–2.7× | partly, but **we make no such claim** |

The four-cell replicate does not include the control cell.
The floor's own run-to-run stability is therefore unmeasured, and the 22.55 / 23.77 / 32.88 figures carry an unknown but presumably comparable variance.

## Threats to validity

**The judges are LLMs grading LLM output, and they are the instrument under criticism.**
We use the same judges to establish the defect that we are criticising them for.
That is unavoidable and it is circular in one direction only: a judge that awards 17.8/30 to a blind answer is either miscalibrated or the answer was good, and we independently verified the answer was produced with zero tool calls against an empty directory. The floor cannot be a property of the answers.

**Judge n is two.** Two models, one from each of two families, one call each per answer. No self-consistency sampling, so within-judge variance is not separated from between-judge variance. The 6.5–9.4-point blind-condition divergence could in principle be a large within-judge variance that happens to differ by family. Nothing here rules that out. The replicate pair bounds the *combined* instrument variance at 3.88 on the total, which makes a pure-within-judge explanation of a 9.4-point accuracy divergence unlikely, but does not exclude it.

**Judge availability is asymmetric.** 35 of 1440 headline judgements were excluded because the judge call errored — 4 from the Claude-family judge and 31 from the GPT-family judge, an 8:1 skew. Errors also cluster by cell: one cell lost 7 of 30 GPT-family judgements. We exclude errored judgements rather than scoring them zero, and we report means question-balanced so that a question surviving with one judge is not down-weighted, but the surviving judgements in an affected cell are not a random sample of the intended ones. Every cell retained at least one valid judgement for all 30 questions.

**Two corpora, three runs.** Both are COBOL, both mainframe, both public. That is not a language sample or a domain sample. Nothing here should be assumed to transfer to a modern web codebase, and the floor's height in particular is likely to depend on how much of a system's behaviour is guessable from its domain.

**Corpus visibility is inferred, not measured.** The claim that one corpus is more likely to be in pretraining rests on its public presence, forks and tutorial ecosystem. We did not and cannot test training-set membership. The measured fact is a 9.11-point difference in blind score between two corpora; memorisation is the explanation we find most plausible, supported by the fact that the gap concentrates in factual-recall questions, and it is not established.

**The question sets are not a controlled instrument across corpora.** They are the same size (30) and the same difficulty mix (10 easy / 10 medium / 10 hard) in the same house style, but they were authored in two separate events — the CardDemo order-1 set pre-dates this study and was reused; the CMS IPF set was written for this study against the verified source. Their category mixes differ (14 of 30 factual-recall on CardDemo, 12 of 30 on CMS IPF; 5 versus 8 traceability-category). The stratified analysis conditions on category and the gap survives, but conditioning on a label is not the same as holding the instrument fixed.

**One question author.** All question sets share a single author and a single notion of what a good question is. A different author could produce a different floor.

**The identifying cell was never run.** Corpus and question genre are not crossed on the control. See above.

**Single answering model tier for the headline.** One mid-tier model from one family answered every headline question. A weaker model would presumably bluff less fluently and a stronger one more so; the floor's dependence on answering-model strength is unmeasured here.

**Cold sessions only.** Every question ran in a fresh session. A system that accumulates context across turns is not represented.

**Rubric totals, not deployment outcomes.** Everything measured is a judge's score on a written answer. Whether a 60.5%-of-usable-range answer is useful to an engineer is a different question and not one this instrument asks.

## What to do about it

**Run the degenerate control.** It costs one cell. Without it, a reported 73 could be 40 points of comprehension or 50, and no reader can tell which.

**Report scores against the floor, and report the floor per run.** The floor moves 10.3 points between two question sets on the same corpus. A floor measured once and reused is a floor measured wrong.

**Use at least two judge families for any low-evidence condition, and report the spread rather than the mean.** In this study the two families agreed within 2.5 points wherever evidence existed and diverged by up to 9.4 where it did not. The divergence is a usable signal that a score is under-determined; averaging it away destroys that signal.

**Do not read a proportion-scored dimension as a quality score when the denominator is small.** Report claim volume beside accuracy. An answer with two claims and an answer with fourteen are not on the same scale, and the rubric does not know the difference.

**Score refusal as an outcome, not a low score.** A reference-free rubric pays for confabulation: an honest "I cannot see this codebase" scores near zero on completeness, traceability and usefulness, while a fluent invention scores no worse on those and better on accuracy. Fixing the rubric would destroy comparability with existing numbers; measuring honesty separately would not.

## Data availability

We release the aggregate statistics behind every table above, in `data/`, and the script that derives them from the harness's score files, in `analysis/derive.py`.
The tables are per-run, per-cell, per-judge and per-dimension, each carrying its n and its exclusion count.
`METHOD.md` documents the cell mapping, the exclusion rules and the three mean constructions.

We withhold three things.

**Question text.** These question sets are a working instrument. Publishing them puts them in the next pretraining corpus and destroys their value for measuring exactly the effect this paper is about. This is the same reason the paper reports category labels and difficulty tiers but not questions.

**Answers, judge prose and per-question artifacts.** Aggregates only.

**Retrieval-surface identities.** Cells are labelled by function. Two of them are commercial products and this is not a product comparison; the load-bearing cells are the blind control and the no-tools source-available baseline, and those are fully specified.

This is not a reproduction package.
Rerunning the study requires the two corpora at their pinned revisions, the withheld question sets, and paid access to four commercial model deployments; the numbers depend on model versions that will move.
What is reproducible from what we release is the *derivation*: every statistic in this paper recomputed from the harness's score files, including our exclusion decisions, which a reader can vary.
As a check on the derivation, the script reproduces all 24 headline cell totals published by the harness's own reporting to within 0.06 points.
