# Your code-comprehension eval has a 23-point floor, and so did ours

**An agent with no access to the code scores 22.6 to 32.9 out of 100 on our rubric.**
Not partial credit for effort — the same rubric, unchanged, that we use to compare real retrieval systems.
It made zero tool calls from an empty directory and we can prove it was blind.
We then mechanically renamed every identifier in both codebases, so there was nothing left to remember, and the score barely moved.

Three consequences, if you publish eval numbers of your own.

**Every score you have reported is inflated by an unknown constant.** A cell scoring 73 is not 73% of the way to comprehension. Against our measured floor it is 60% of the distance a blind agent has left to travel, and we did not know that until we measured it.

**The constant is not a property of your rubric, it is a property of each run.** Ours moved 10.3 points between two question sets on the same codebase. Measure it once and reuse it and you have measured it wrong.

**The defect is structural, not a calibration slip.** If your rubric scores correctness as a proportion of checkable claims, and defines its lowest band by claims being *wrong* rather than *baseless*, then a short generically-true answer has nowhere to land but the middle. An honest "I cannot see this codebase" and a fluent invention are both short. The rubric cannot separate them.

The rest of this is how we found it, what we can prove, and what we cannot.

## How we found it

We added a cell to our grid whose only job was to fail: an agent with no retrieval tooling, an empty working directory outside any repository, its file and shell tools denied at the process boundary, and no web access.
Then we asked it thirty detailed questions about a specific COBOL codebase it could not see.

It scored 32.9. Across six runs — two codebases, two question genres, and a renamed version of each codebase — it scored between 22.6 and 32.9.
Across all one hundred and eighty of those answers it made zero tool calls and tripped no policy check.

## The interesting part is not that it happened, it is why

The obvious explanation is that the model had memorised the codebase.
We tested that directly, and it is not the main story.

Our rubric scores four dimensions.
Three of them collapsed the way you would hope: completeness fell to 5–20% of maximum, traceability to 3–14%, usefulness to 20–34%.
Accuracy held **52–59%**.

And accuracy held that same 52–59% in every condition we tried.
Not just across two codebases — across both, and across a version of each with every program, copybook, job, map and dataset name mechanically replaced by a token no pretraining corpus has ever seen.
Across those four cells accuracy spans 1.78 points against a measured test-retest noise floor of 1.93.
The instrument cannot tell them apart.

That is the part that matters.
We took away everything there was to remember, and the accuracy score did not notice.
The renaming did remove a lot — nearly eight points of total score on the famous codebase, all of it out of completeness, traceability and usefulness.
Accuracy moved by four tenths of a point.

So this is not the model remembering.
It is our scoring failing to notice that nothing was there.

## The mechanism is embarrassing and completely general

A separate grounding pipeline pulls factual claims out of each answer and checks each one against the real source, then hands that report to the judges.
Accuracy is scored as a *proportion* of claims verified. Answer volume is scored elsewhere.

A blind answer makes two to six claims. An informed one makes nine to fourteen.
Two thirds of blind answers make three claims or fewer.
So accuracy becomes a rate over a denominator of two, which is very nearly no measurement at all.

Then the rubric's own bands finish the job.
The bottom band requires that claims be "factually wrong."
The band above requires "multiple claims unsupported."
An answer that says two generically true things about a COBOL payment system is not wrong.
It lands in *Adequate* — "directionally correct, confidence moderate" — which is exactly where we found it.

**There is no path through this rubric from "the answer had no access to the material" to "no score," because no band describes that state.**

Nothing about that is specific to us.
Any reference-free rubric that scores correctness as a proportion of checkable claims, and defines its floor by wrongness rather than by absence of basis, pays for confabulation.
An honest "I cannot see this codebase" and a fluent invention are both short.
The rubric cannot tell them apart on accuracy, and it rewards the invention on the other three.

## The judges only disagree when there is nothing to check

We score every answer with two judges from different model families.
Where the agent had the source or a retrieval tool, they agree on accuracy to within 1.2–2.5 points out of 30.
On the blind answers they diverge by 6.5–9.4.
That held in all six of our runs, with the same sign every time: the GPT-family judge above on blind answers, below on sighted ones.

Both still award the floor — one family gives blind answers 12.4–15.1 of 30, the other 18.8–21.5 — so this is not one model's quirk.
But the size of the floor is not a stable measurement.
When there is evidence, judges converge.
When there is none, the score is under-determined and each family resolves it differently.

Averaging two judges hides that.
The spread is the signal.

## The control was supposed to be a formality

In every discussion we have had about these evals, someone eventually asked some version of "what would it take to score 100?"
Nobody ever asked what would score 0.
The first question feels like ambition and the second like pedantry, and they are not symmetric: chasing 100 assumes the scale is sound, while locating 0 is how you find out whether it is.

We did not add the blind cell expecting to learn anything from it.
It was there to bound the grid — the level below which a number could not be taken seriously — and we expected it to score in the single digits and to be mentioned once, in a footnote.

That a language model will answer confidently about code it cannot see is well documented, and we designed the cell precisely because we assumed it.
The finding is not about the model.
It is that our instrument had no way to register the condition.
We had been reading our own scale as though 0 meant "knows nothing about this codebase" and 100 meant "knows everything," and the scale did not begin at 0.

Every comparison we had drawn on it — between retrieval strategies, between model tiers, between one codebase and another — was drawn against a zero point we had never located.
The direction of those comparisons mostly survives.
Their magnitudes do not: a 73 that we had read as most of the way to comprehension is 60% of the distance from a blind agent, and in one run a cell we reported at 66 is doing 50% of the available work.
Nothing inside the grid could have told us that, because every cell in it had the same floor underneath it.

The degenerate case is what located the zero.
It is also, we would now argue, the only cell in the grid that could have: the floor is invisible to any comparison between cells that all sit on top of it.
That is the general lesson we would take from this, and it is a lesson about denominators rather than about models.
A score is uninterpretable without knowing what a score of nothing looks like — and, one level down, the specific defect we found is also a denominator problem, an accuracy rate computed over two or three claims instead of a dozen.
Both times, the number looked fine and the thing underneath it was missing.

## The one thing we could not prove, and how we settled it

We could prove the floor from the start. We could not prove why it was taller on one codebase than another.

The blind agent scored 9.1 points higher on AWS's public CardDemo sample — widely forked, reproduced in tutorials — than on a Medicare pricer distributed as a zip file with no repository and no tutorial ecosystem.
Memorisation was the explanation we found most plausible, and our design did not identify it.
Worse, the same codebase scored 22.6 on a different question set, indistinguishable from the obscure one, so variation between our own question sets was as large as the gap between corpora.

So we ran three more cells, and we wrote the predictions into the run configurations before collecting a single answer.

**Prediction one.** If the premium is a property of the corpus, the obscure codebase should score the same on both question genres, while the familiar one does not.

It does. The obscure codebase scores 23.77 and 23.65 on the two genres — a swing of **0.12 points**, a thirtieth of our noise floor. The familiar one swings **10.33**. The interaction is 10.22 points, 2.6× the floor.
The apparent question-set confound was not a property of our instrument. It was the familiar codebase being asked a kind of question that memory can answer.

**Prediction two.** If the premium is recall of a published codebase, then renaming every identifier should collapse it.

We took each codebase and mechanically replaced every program, copybook, job, map and dataset name with a novel token of the same shape — same length, same hyphen positions, same digit slots — and applied the same substitutions to the questions.
Same files, same line counts to the line, same per-file line counts, same question ids at the same difficulty. Only the names differ, and no pretraining corpus has seen them.

The blind score on the renamed familiar codebase fell from 32.88 to **25.22**, a drop of 7.67 — **84% of the premium, gone**.
The obscure codebase, renamed the same way, moved 0.93, which is noise.
The gap between the two codebases fell from 9.12 points to **2.38**, which is *inside* our noise floor. After renaming, we cannot tell the two apart.

And the questions still worked: with the source on disk, the renamed corpora scored within a point of their originals. Nothing was broken. Only the ability to answer without the code went away.

**Prediction three, the one that mattered.** Accuracy should not move, because accuracy was already invariant across corpora, and the floor is not what memorisation explains.

Accuracy moved by 0.42 points on the renamed familiar codebase. Across all four codebase-by-condition cells it spans 1.78 against a 1.93 noise floor.
The seven-and-a-half points that renaming removed came out of completeness, traceability and usefulness — the dimensions that require saying something specific and true.
Accuracy, the dimension that produces the floor, did not notice.

All three predictions held. All three arms were going into the paper whichever way they came out.

**What this still does not show.** We renamed identifiers, not knowledge. Mainframe and COBOL vocabulary, and the domain vocabulary — Medicare payment terms, card-processing terms — were deliberately left alone, because several questions are *about* them and renaming them would change what is being asked rather than which system is being asked about.
So a model that understands how inpatient-psychiatric payment works in general, or how mainframe card applications are conventionally laid out, can still score on the renamed corpora.
What we have shown is that the *corpus premium* is recall of specific repository identifiers.
What we have not shown is that no general domain knowledge feeds the floor — and one of our own robustness checks, which uses the source-available cell as a difficulty control, leaves a residual that does not go away.
We have also generated exactly one rename per corpus, so we cannot separate "renaming removes recall" from "these particular tokens were harder." A second seed is cheap and we have not run it.

We still never measured training-set membership, and we still cannot.

## What we would ask of anyone publishing eval numbers

**Run the degenerate control.** It costs one cell. Without it, a reported 73 might be forty points of comprehension or fifty-three, and no reader can tell which.

**Report the floor per run, not once.** Ours moved 10.3 points between two question sets on the same codebase, and 9.1 points between two codebases on the same questions. A floor measured once and reused is a floor measured wrong.

**If your corpus might be in pretraining, rename it and re-run.** Mechanically substitute every repository-specific identifier for a same-shape token, apply the same map to your questions, and compare. It cost us two runs and it turned our best guess into a measurement. It is the cheapest identification we know of.

**Use two judge families for any low-evidence condition, and publish the spread.** The divergence tells you the score is under-determined. The mean destroys that.

**Print claim volume next to any proportion-scored dimension.** An answer with two claims and an answer with fourteen are not on the same scale.

**Score refusal as an outcome, not as a low score.** Right now the honest answer loses to the confident invention. That is a scoring choice, not a fact about the models.

## Why we are publishing against ourselves

The instrument is ours.
Not a vendor's, not a public benchmark we adopted, not a strawman assembled for this study — an evaluation methodology we built in-house, and whose numbers had been circulating in our own management meetings long before anyone located its zero.
There is no one else to attribute the defect to, and we are not looking for anyone.

We build code-intelligence tooling and we sell on evidence, which means the quality of our measurement is the quality of our claims.
An instrument with a 23-to-33-point floor was overstating every result we had, including the flattering ones.
We would rather find that ourselves than have a customer find it.
And the follow-up arms could have gone the other way — we said in writing what would count as being wrong, before we ran them.

The full paper, every threat to validity we could name, and the aggregate data behind every table are in [PAPER.md](PAPER.md), with the derivation and exclusion rules in [METHOD.md](METHOD.md) and the tables in [`data/`](data/).
We withhold the question sets, and only those: publishing them would put them in the next pretraining corpus and destroy their value for measuring exactly this effect.

We make no claim in any of it about which retrieval configuration is better.
That was not this study's design, and the numbers will not carry it.
