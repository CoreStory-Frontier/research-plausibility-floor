# Your code-comprehension eval has a 23-point floor, and so did ours

**An agent with no access to the code scores 22.6 to 32.9 out of 100 on our rubric.**
Not partial credit for effort — the same rubric, unchanged, that we use to compare real retrieval systems.
It made zero tool calls from an empty directory and we can prove it was blind.

Three consequences, if you publish eval numbers of your own.

**Every score you have reported is inflated by an unknown constant.** A cell scoring 73 is not 73% of the way to comprehension. Against our measured floor it is 60% of the distance a blind agent has left to travel, and we did not know that until we measured it.

**The constant is not a property of your rubric, it is a property of each run.** Ours moved 10.3 points between two question sets on the same codebase. Measure it once and reuse it and you have measured it wrong.

**The defect is structural, not a calibration slip.** If your rubric scores correctness as a proportion of checkable claims, and defines its lowest band by claims being *wrong* rather than *baseless*, then a short generically-true answer has nowhere to land but the middle. An honest "I cannot see this codebase" and a fluent invention are both short. The rubric cannot separate them.

The rest of this is how we found it, what we can prove, and what we cannot.

## How we found it

We added a cell to our grid whose only job was to fail: an agent with no retrieval tooling, an empty working directory outside any repository, its file and shell tools denied at the process boundary, and no web access.
Then we asked it thirty detailed questions about a specific COBOL codebase it could not see.

It scored 32.9. On two other question sets, 22.6 and 23.8.
Across all ninety of those answers it made zero tool calls and tripped no policy check.

## The interesting part is not that it happened, it is why

The obvious explanation is that the model had memorised the codebase.
We tested that, and it is not the main story.

Our rubric scores four dimensions.
Three of them collapsed the way you would hope: completeness fell to 5–20% of maximum, traceability to 4–14%, usefulness to 20–34%.
Accuracy held **53–59%**.

And accuracy held the *same* 53–59% whichever codebase we asked about.
Within the questions that ask what the code literally says, blind accuracy was 18.36 on the famous codebase and 17.58 on the obscure one — a 0.78-point difference against a measured test-retest noise floor of 1.93.
The instrument cannot tell those apart.

A memorised repository would move a recall-driven score.
This one does not move at all.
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

Both still award the floor — one family gives blind answers 12.3–15.1 of 30, the other 20.2–21.5 — so this is not one model's quirk.
But the size of the floor is not a stable measurement.
When there is evidence, judges converge.
When there is none, the score is under-determined and each family resolves it differently.

Averaging two judges hides that.
The spread is the signal.

## The control was supposed to be a formality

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

## What we cannot prove

We can prove the floor. We cannot prove why it is taller on one codebase than another.

The blind agent scored 9.1 points higher on AWS's public CardDemo sample — widely forked, reproduced in tutorials — than on a Medicare pricer distributed as a zip file with no repository and no tutorial ecosystem.
That gap concentrates almost entirely in questions asking what the code literally says, where it reaches 14.2 points.
Memorisation is the explanation we find most plausible.

It is not established, and our design does not identify it.
We never measured training-set membership and cannot.
Worse, the same codebase scored 22.6 on a different question set — indistinguishable from the obscure one — so variation between our own question sets is larger than the gap between corpora.
Conditioning on question category rescues the result, but that conditioning was chosen after seeing the data.
The run that would have settled it exists in our harness as an empty directory.

So we are running three more cells, and we wrote down what we expect before starting them.

The first is the missing run: the obscure codebase at the question altitude that was only ever asked of the familiar one, which crosses corpus with question genre and makes the corpus effect identifiable rather than inferred.

The other two are a direct test of memorisation.
We took each codebase and mechanically renamed every program, copybook, job, map and dataset name to a novel token of the same shape — same length, same hyphen positions, same digit slots — and applied the same substitutions to the questions.
Structure, line counts, difficulty and question premises are unchanged; only the names differ, and the names are now ones no pretraining corpus has seen.
Mainframe and COBOL vocabulary is deliberately untouched, because several questions are about it: renaming that would change what is being asked rather than which system is being asked about.
Domain knowledge therefore remains available to the model, and remains a confound we have named rather than removed.

**The prediction, recorded before the runs.**
If the 9.1-point premium is recall of a widely published codebase, the blind score on the renamed familiar corpus should fall toward the obscure corpus's 23.8.
If it holds near 32.9, the premium is not recall of identifiers and we are wrong about the mechanism.
Either way the accuracy dimension should not move, because it was already invariant across corpora — that is the floor, and the floor is not what memorisation explains.

All three will land in the paper whichever way they come out.

## What we would ask of anyone publishing eval numbers

**Run the degenerate control.** It costs one cell. Without it, a reported 73 might be forty points of comprehension or fifty-three, and no reader can tell which.

**Report the floor per run, not once.** Ours moved 10.3 points between two question sets on the same codebase. A floor measured once and reused is a floor measured wrong.

**Use two judge families for any low-evidence condition, and publish the spread.** The divergence tells you the score is under-determined. The mean destroys that.

**Print claim volume next to any proportion-scored dimension.** An answer with two claims and an answer with fourteen are not on the same scale.

**Score refusal as an outcome, not as a low score.** Right now the honest answer loses to the confident invention. That is a scoring choice, not a fact about the models.

## Why we are publishing against ourselves

We build code-intelligence tooling and we sell on evidence, which means the quality of our measurement is the quality of our claims.
An instrument with a 23-to-33-point floor was overstating every result we had, including the flattering ones.
We would rather find that ourselves than have a customer find it.

The full paper, every threat to validity we could name, and the aggregate data behind every table are in [PAPER.md](PAPER.md), with the derivation and exclusion rules in [METHOD.md](METHOD.md) and the tables in [`data/`](data/).
We withhold the question sets, and only those: publishing them would put them in the next pretraining corpus and destroy their value for measuring exactly this effect.

We make no claim in any of it about which retrieval configuration is better.
That was not this study's design, and the numbers will not carry it.
