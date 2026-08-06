"""Re-derive every aggregate in PAPER.md from the eval harness's score files.

Input: <harness>/runs/<run>/<timestamp>/scores/*.json plus the sibling run.json.
Output: the CSVs in data/.

Nothing here copies question text, answer text, judge prose, corpus source or
product names. Only counts and derived statistics cross into this repo. Cell
labels and judge labels are *derived* structurally — from MCP transport, workspace
state and model family — rather than tabulated against the harness's own names,
so no product or deployment identifier is stored in this repository. See
``cell_labels()``, ``judge_label()`` and ``sut_tier()``.

Three means are reported wherever a mean is reported, because they differ when
judge errors are unevenly distributed and the choice is not neutral:

* ``question_balanced`` — average the valid judgements within a question, then
  average the questions. Each question counts once. This is the harness's own
  construction and the primary statistic here.
* ``pooled`` — average every valid judgement. Over-weights questions that kept
  both judges.
* ``judge_balanced`` — average the two per-judge means. Corrects for one judge
  erroring more often than the other.

A judgement is valid only when the score file's ``judged`` flag is true and the
judgement's ``error`` field is null. An errored judge is excluded, never scored
zero. Every table carries the n it was computed from and the count excluded.

Set HARNESS to the harness checkout; defaults to a sibling directory.
"""

from __future__ import annotations

import csv
import json
import os
import statistics as stats
from collections import Counter, defaultdict

HARNESS = os.environ.get("HARNESS", os.path.join(os.path.dirname(__file__), "..", "..", "harness"))
RUNS = os.path.join(HARNESS, "runs")
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))

DIMS = (("accuracy", 30), ("completeness", 25), ("traceability", 25), ("usefulness", 20))
ALL_DIMS = list(DIMS) + [("total", 100)]
TOTAL_MAX = 100

# Neutral cell labels are *derived*, never tabulated against the harness's own
# cell names, so that no product identifier is stored in this repository. The
# label comes from three structural facts in the harness's run.json and MCP
# configs:
#
#   surface   no MCP server            -> notools
#             MCP over HTTP to a host  -> hosted
#             MCP over a local process -> graph
#   guidance  a skill file in the system prompt -> +guidance
#   source    workspace mounted -> :src,  workspace absent -> :nosrc
#
# See `cell_labels()`.
SURFACE_BY_TRANSPORT = {"http": "hosted", "process": "graph"}
CELL_ORDER = [
    "notools:nosrc",
    "notools:src",
    "hosted:nosrc",
    "hosted:src",
    "graph:nosrc",
    "graph:src",
    "graph+guidance:nosrc",
    "graph+guidance:src",
]
CONTROL = "notools:nosrc"
JUDGE_ORDER = ("judge-claude", "judge-gpt")


def sut_tier(model):
    """The answering model's size tier. Names no specific deployment."""
    m = (model or "").lower()
    if "haiku" in m or "mini" in m or "flash" in m:
        return "small"
    if "opus" in m:
        return "large"
    return "mid"


def judge_label(model):
    """Model family only. Specific deployment aliases are never recorded."""
    m = (model or "").lower()
    for family in ("claude", "gpt"):
        if family in m:
            return f"judge-{family}"
    return "judge-other"

# Harness run directory -> (run id, corpus, question set, headline?, note)
RUNSPEC = {
    "carddemo-full30": ("carddemo-order1", "carddemo", "order1", True, "headline"),
    "carddemo-altitude": ("carddemo-altitude", "carddemo", "altitude", True, "headline"),
    "cmsipf-baseline": ("cmsipf-order1", "cms-ipf", "order1", True, "headline"),
    "stack-altitude": (
        "replicate-1", "carddemo", "altitude", False,
        "test-retest pair; first run; 4 cells; no control cell",
    ),
    "stack-altitude-rep": (
        "replicate-2", "carddemo", "altitude", False,
        "test-retest pair; second run; 4 cells; no control cell",
    ),
    "stack-order1": (
        "carddemo-order1-rep", "carddemo", "order1", False,
        "partial repeat of carddemo-order1; 4 cells; no control cell",
    ),
    "stack-order1-oldskill": (
        "guidance-variant", "carddemo", "order1", False,
        "guidance-text variant; 2 cells; no control cell",
    ),
    "haiku-tier": (
        "smaller-sut", "carddemo", "order1", False,
        "smaller answering model; 2 source-available cells; no control cell",
    ),
    "carddemo-weekly": (
        "legacy-mixed", "carddemo", "mixed-legacy", False,
        "excluded from headline: n=2 per cell; third question set",
    ),
    "carddemo-smoke": (
        "smoke", "carddemo", "altitude", False,
        "excluded from headline: shakedown run; n=1 per cell",
    ),
}
# Harness run directories with a run.json but zero score files. Recorded so the
# inventory accounts for every directory rather than only the scored ones.
UNSCORED = {
    "closure": ("closure-task", "carddemo", "closure", "collected but never judged: graded by a deterministic key rather than the rubric"),
    "closure-nolateral": ("closure-task-b", "carddemo", "closure", "collected but never judged: deterministic key"),
    "closure2": ("closure-task-c", "carddemo", "closure", "collected but never judged: deterministic key"),
    "closure2-nolateral": ("closure-task-d", "carddemo", "closure", "collected but never judged: deterministic key"),
    "closure3-nosrc": ("closure-task-e", "carddemo", "closure", "collected but never judged: deterministic key"),
    "closure3-nosrc-nolateral": ("closure-task-f", "carddemo", "closure", "collected but never judged: deterministic key"),
    "cmsipf-altitude": ("cmsipf-altitude", "cms-ipf", "altitude", "NEVER RUN: no artifacts and no scores; this is the cell that would cross corpus with question genre"),
}


# --------------------------------------------------------------------------
# loading
# --------------------------------------------------------------------------

def load():
    """Every judgement and every score file, with run metadata attached."""
    runs: dict[str, dict] = {}
    files: list[dict] = []
    judgements: list[dict] = []
    for run_dir in sorted(os.listdir(RUNS)):
        p = os.path.join(RUNS, run_dir)
        if not os.path.isdir(p):
            continue
        for ts in sorted(os.listdir(p)):
            scores_dir = os.path.join(p, ts, "scores")
            run_json = os.path.join(p, ts, "run.json")
            if not os.path.exists(run_json):
                continue
            names = (
                sorted(f for f in os.listdir(scores_dir) if f.endswith(".json"))
                if os.path.isdir(scores_dir)
                else []
            )
            meta = json.load(open(run_json))
            coord = meta["coordinate"]
            spec = RUNSPEC.get(run_dir)
            if spec:
                run_id, corpus, qset, headline, note = spec
            elif run_dir in UNSCORED:
                run_id, corpus, qset, note = UNSCORED[run_dir]
                headline = False
            else:
                run_id, corpus, qset, headline, note = run_dir, coord["corpus"], "?", False, "unclassified"
            if not names and run_dir not in UNSCORED:
                note = "excluded from headline: collected but never judged"
            runs.setdefault(run_id, dict(
                run_id=run_id, corpus=corpus, question_set=qset, headline=headline, note=note,
                n_cells=len(meta.get("cells", [])), n_score_files=0,
                snapshot_files=meta.get("snapshot", {}).get("file_count"),
                question_set_sha=coord["question_set_sha"],
                sut_tier=sut_tier(coord["sut_model"]),
                n_judges=len(coord.get("judges", [])),
            ))
            runs[run_id]["n_score_files"] += len(names)
            labels = cell_labels(os.path.join(p, ts), meta)
            for name in names:
                s = json.load(open(os.path.join(scores_dir, name)))
                cell = labels.get(s["cell"], "unclassified")
                g = s.get("grounding") or {}
                files.append(dict(
                    run_id=run_id, cell=cell, qid=s["question_id"], judged=bool(s["judged"]),
                    total_claims=g.get("total_claims"), supported=g.get("supported"),
                    partially=g.get("partially_supported"), unsupported=g.get("unsupported"),
                    unverifiable=g.get("unable_to_verify"),
                ))
                for j in (s.get("judgements") or []):
                    judgements.append(dict(
                        run_id=run_id, cell=cell, qid=s["question_id"],
                        judge=judge_label(j.get("judge")),
                        valid=(s["judged"] and j.get("error") is None),
                        label=j.get("diagnostic_label"), total=j.get("total"),
                        **{d: j.get(d) for d, _ in DIMS},
                    ))
    return runs, files, judgements


def cell_labels(run_ts_dir, meta):
    """{harness cell name: neutral label} for one run, derived structurally.

    The retrieval surface is classified by MCP transport — an HTTP endpoint is a
    hosted service, a spawned command is a local process — so the surface's own
    identifier is read and discarded rather than recorded.
    """
    surface = {}
    for name in os.listdir(run_ts_dir):
        if not (name.startswith("mcp-") and name.endswith(".json")):
            continue
        for ident, conf in json.load(open(os.path.join(run_ts_dir, name)))["mcpServers"].items():
            transport = "http" if conf.get("type") == "http" or conf.get("url") else "process"
            surface[ident] = SURFACE_BY_TRANSPORT[transport]
    out = {}
    for c in meta.get("cells", []):
        head = "notools" if not c.get("mcp") else surface.get(c["mcp"], "unclassified")
        if c.get("skill"):
            head += "+guidance"
        out[c["name"]] = f"{head}:{'src' if c.get('workspace') == 'mounted' else 'nosrc'}"
    return out


def load_question_strata():
    """{run_id: {question_id: {category, difficulty}}}.

    Reads only the ``id``, ``category`` and ``difficulty`` fields of each
    question set. Question text is never read into memory and never written out.
    """
    wanted = {}
    for run_dir, spec in RUNSPEC.items():
        if not spec[3]:
            continue
        for ts in sorted(os.listdir(os.path.join(RUNS, run_dir))):
            rj = os.path.join(RUNS, run_dir, ts, "run.json")
            if os.path.exists(rj):
                wanted[spec[0]] = json.load(open(rj))["coordinate"]["question_set"]
    out = {}
    for run_id, qset in wanted.items():
        path = os.path.join(HARNESS, "vendor", qset)
        if not os.path.exists(path):
            continue
        out[run_id] = {
            q["id"]: {"category": q.get("category"), "difficulty": q.get("difficulty")}
            for q in json.load(open(path))
        }
    return out


# --------------------------------------------------------------------------
# statistics
# --------------------------------------------------------------------------

def r3(x):
    return round(x, 3) if x is not None else ""


def qbal(js, dim):
    """Question-balanced mean of ``dim`` over valid judgements, and question n."""
    per_q = defaultdict(list)
    for j in js:
        if j["valid"]:
            per_q[j["qid"]].append(j[dim])
        # a question with no valid judgement contributes nothing at all
    if not per_q:
        return None, 0
    means = [stats.fmean(v) for v in per_q.values()]
    return stats.fmean(means), len(means)


def pooled(js, dim):
    xs = [j[dim] for j in js if j["valid"]]
    return (stats.fmean(xs) if xs else None), len(xs)


def jbal(js, dim):
    ms = []
    for g in JUDGE_ORDER:
        xs = [j[dim] for j in js if j["valid"] and j["judge"] == g]
        if xs:
            ms.append(stats.fmean(xs))
    return (stats.fmean(ms) if ms else None), len(ms)


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


# --------------------------------------------------------------------------

def main():
    os.makedirs(OUT, exist_ok=True)
    runs, files, judgements = load()

    by_cell = defaultdict(list)
    for j in judgements:
        by_cell[(j["run_id"], j["cell"])].append(j)
    files_by = defaultdict(list)
    for f in files:
        files_by[(f["run_id"], f["cell"])].append(f)

    def cellsort(key):
        run_id, cell = key
        return (not runs[run_id]["headline"], run_id,
                CELL_ORDER.index(cell) if cell in CELL_ORDER else 99)

    keys = sorted(by_cell, key=cellsort)
    headline = [r for r in runs if runs[r]["headline"]]

    def rmeta(run_id):
        r = runs[run_id]
        return [r["corpus"], r["question_set"], run_id]

    # ---- run inventory ------------------------------------------------
    write(
        "run_inventory.csv",
        ["run_id", "corpus", "question_set", "question_set_sha", "sut_tier", "n_cells",
         "n_score_files", "n_judges", "snapshot_files", "in_headline", "note"],
        [[r["run_id"], r["corpus"], r["question_set"], r["question_set_sha"], r["sut_tier"],
          r["n_cells"], r["n_score_files"], r["n_judges"], r["snapshot_files"],
          int(r["headline"]), r["note"]]
         for r in sorted(runs.values(), key=lambda r: (not r["headline"], r["run_id"]))],
    )

    # ---- per (run, cell, judge, dimension) ----------------------------
    rows = []
    for run_id, cell in keys:
        for judge in JUDGE_ORDER:
            js = [j for j in by_cell[(run_id, cell)] if j["judge"] == judge]
            valid = [j for j in js if j["valid"]]
            for dim, mx in ALL_DIMS:
                xs = [j[dim] for j in valid]
                rows.append(rmeta(run_id) + [
                    cell, judge, dim, mx, len(xs),
                    r3(stats.fmean(xs)) if xs else "",
                    r3(stats.stdev(xs)) if len(xs) > 1 else "",
                    round(stats.fmean(xs) / mx * 100, 1) if xs else "",
                    len(js) - len(valid),
                ])
    write("cell_judge_dimension.csv",
          ["corpus", "question_set", "run_id", "cell", "judge", "dimension", "dimension_max",
           "n", "mean", "sd", "pct_of_max", "excluded_judgements"], rows)

    # ---- per (run, cell, dimension), three means ----------------------
    rows = []
    for run_id, cell in keys:
        js = by_cell[(run_id, cell)]
        for dim, mx in ALL_DIMS:
            q, nq = qbal(js, dim)
            p, npj = pooled(js, dim)
            b, _ = jbal(js, dim)
            xs = [j[dim] for j in js if j["valid"]]
            rows.append(rmeta(run_id) + [
                cell, dim, mx, nq, npj, r3(q), r3(p), r3(b),
                r3(stats.stdev(xs)) if len(xs) > 1 else "",
                round(q / mx * 100, 1) if q is not None else "",
            ])
    write("cell_dimension.csv",
          ["corpus", "question_set", "run_id", "cell", "dimension", "dimension_max",
           "n_questions", "n_judgements", "mean_question_balanced", "mean_pooled",
           "mean_judge_balanced", "sd_judgements", "pct_of_max_question_balanced"], rows)

    # ---- exclusions ledger -------------------------------------------
    rows = []
    for run_id, cell in keys:
        js = by_cell[(run_id, cell)]
        fs = files_by[(run_id, cell)]
        rows.append(rmeta(run_id) + [
            cell, len(fs), sum(1 for f in fs if not f["judged"]), 2 * len(fs),
            sum(1 for j in js if j["valid"]), sum(1 for j in js if not j["valid"]),
            sum(1 for j in js if not j["valid"] and j["judge"] == "judge-claude"),
            sum(1 for j in js if not j["valid"] and j["judge"] == "judge-gpt"),
            len({j["qid"] for j in js if j["valid"]}),
        ])
    write("exclusions.csv",
          ["corpus", "question_set", "run_id", "cell", "score_files", "score_files_unjudged",
           "judgements_expected", "judgements_valid", "judgements_excluded",
           "excluded_judge_claude", "excluded_judge_gpt", "questions_with_a_valid_judgement"], rows)

    # ---- diagnostic labels -------------------------------------------
    rows = []
    for run_id, cell in keys:
        for judge in JUDGE_ORDER:
            js = [j for j in by_cell[(run_id, cell)] if j["judge"] == judge and j["valid"]]
            c = Counter(j["label"] for j in js)
            for label in ("Strong", "Good", "Mixed", "Poor", "Pending SME/Docs"):
                rows.append(rmeta(run_id) + [cell, judge, label, c.get(label, 0), len(js)])
    write("diagnostic_labels.csv",
          ["corpus", "question_set", "run_id", "cell", "judge", "label", "count", "n_valid"], rows)

    # ---- grounding ----------------------------------------------------
    rows = []
    for run_id, cell in keys:
        fs = [f for f in files_by[(run_id, cell)] if f["total_claims"] is not None]
        tot = sum(f["total_claims"] for f in fs)
        share = lambda k: round(sum(f[k] for f in fs) / tot, 4) if tot else ""
        rows.append(rmeta(run_id) + [
            cell, len(fs), r3(stats.fmean([f["total_claims"] for f in fs])) if fs else "", tot,
            share("supported"), share("partially"), share("unsupported"), share("unverifiable"),
        ])
    write("grounding.csv",
          ["corpus", "question_set", "run_id", "cell", "n_answers", "mean_claims_per_answer",
           "total_claims", "share_supported", "share_partially_supported",
           "share_unsupported", "share_unable_to_verify"], rows)

    # ---- floor-adjusted cell totals ----------------------------------
    # Within a run, floor adjustment is affine and therefore cannot reorder
    # cells. It exists to make effect sizes and cross-run comparisons honest.
    rows = []
    for run_id in sorted(headline):
        floor, _ = qbal(by_cell[(run_id, CONTROL)], "total")
        for cell in CELL_ORDER:
            js = by_cell.get((run_id, cell))
            if not js:
                continue
            raw, nq = qbal(js, "total")
            rows.append(rmeta(run_id) + [
                cell, nq, round(raw, 2), round(floor, 2), round(raw - floor, 2),
                round((raw - floor) / (TOTAL_MAX - floor) * 100, 1),
            ])
    write("floor_adjusted.csv",
          ["corpus", "question_set", "run_id", "cell", "n_questions", "mean_total_raw",
           "control_floor", "above_floor", "pct_of_usable_range"], rows)

    # ---- floor-adjusted, per judge ------------------------------------
    rows = []
    for run_id in sorted(headline):
        for judge in JUDGE_ORDER:
            ctrl = [j for j in by_cell[(run_id, CONTROL)] if j["judge"] == judge]
            floor, _ = qbal(ctrl, "total")
            for cell in CELL_ORDER:
                js = [j for j in by_cell.get((run_id, cell), []) if j["judge"] == judge]
                if not js:
                    continue
                raw, nq = qbal(js, "total")
                rows.append(rmeta(run_id) + [
                    cell, judge, nq, round(raw, 2), round(floor, 2), round(raw - floor, 2),
                    round((raw - floor) / (TOTAL_MAX - floor) * 100, 1),
                ])
    write("floor_adjusted_by_judge.csv",
          ["corpus", "question_set", "run_id", "cell", "judge", "n_questions", "mean_total_raw",
           "control_floor", "above_floor", "pct_of_usable_range"], rows)

    # ---- test-retest --------------------------------------------------
    # Two constructions. `cell_mean_shift` is the coarse one the harness
    # publishes: independent question-balanced cell means, differenced. `paired`
    # matches on (question, judge) and keeps only pairs valid in both runs.
    rows = []
    shifts, paired_abs = [], []
    for cell in CELL_ORDER:
        a = by_cell.get(("replicate-1", cell), [])
        b = by_cell.get(("replicate-2", cell), [])
        if not a or not b:
            continue
        ma, na = qbal(a, "total")
        mb, nb = qbal(b, "total")
        shifts.append(mb - ma)
        rows.append([cell, "total", "cell_mean_shift", na, nb, r3(mb - ma), r3(abs(mb - ma)), ""])
        av = {(j["qid"], j["judge"]): j for j in a if j["valid"]}
        bv = {(j["qid"], j["judge"]): j for j in b if j["valid"]}
        shared = sorted(set(av) & set(bv))
        for dim, mx in ALL_DIMS:
            d = [bv[k][dim] - av[k][dim] for k in shared]
            rows.append([cell, dim, "paired", len(d), len(d), r3(stats.fmean(d)),
                         r3(stats.fmean([abs(x) for x in d])),
                         r3(stats.stdev(d)) if len(d) > 1 else ""])
            if dim == "total":
                paired_abs += [abs(x) for x in d]
    rows.append(["ALL_CELLS", "total", "cell_mean_shift_range", len(shifts), len(shifts),
                 "", r3(max(shifts) - min(shifts)), ""])
    rows.append(["ALL_CELLS", "total", "cell_mean_shift_mean_abs", len(shifts), len(shifts),
                 "", r3(stats.fmean([abs(x) for x in shifts])), ""])
    rows.append(["ALL_CELLS", "total", "paired", len(paired_abs), len(paired_abs), "",
                 r3(stats.fmean(paired_abs)), r3(stats.stdev(paired_abs))])
    write("test_retest.csv",
          ["cell", "dimension", "construction", "n_run1", "n_run2", "mean_signed_delta",
           "mean_absolute_delta", "sd_delta"], rows)

    # ---- inter-judge agreement, per question -------------------------
    rows = []
    for run_id, cell in keys:
        byq = defaultdict(dict)
        for j in by_cell[(run_id, cell)]:
            if j["valid"]:
                byq[j["qid"]][j["judge"]] = j
        pairs = [q for q, dd in byq.items() if len(dd) == 2]
        for dim, mx in ALL_DIMS:
            d = [byq[q]["judge-gpt"][dim] - byq[q]["judge-claude"][dim] for q in pairs]
            if not d:
                continue
            rows.append(rmeta(run_id) + [
                cell, dim, mx, len(d), r3(stats.fmean(d)),
                r3(stats.fmean([abs(x) for x in d])),
                r3(stats.stdev(d)) if len(d) > 1 else "",
                round(stats.fmean([abs(x) for x in d]) / mx * 100, 1),
            ])
    write("judge_agreement.csv",
          ["corpus", "question_set", "run_id", "cell", "dimension", "dimension_max", "n_paired",
           "mean_gpt_minus_claude", "mean_absolute_difference", "sd_difference",
           "mean_abs_difference_pct_of_max"], rows)

    # ---- control-cell accuracy vs claim volume -----------------------
    # The mechanism check: accuracy is a rate over the claims an answer makes,
    # and a blind answer makes very few.
    rows = []
    for run_id in sorted(headline):
        for cell in CELL_ORDER:
            fs = {f["qid"]: f for f in files_by.get((run_id, cell), [])
                  if f["total_claims"] is not None}
            js = by_cell.get((run_id, cell), [])
            if not js:
                continue
            acc, _ = qbal(js, "accuracy")
            byq = defaultdict(list)
            for j in js:
                if j["valid"]:
                    byq[j["qid"]].append(j["accuracy"])
            few = [q for q, f in fs.items() if f["total_claims"] <= 3]
            hi = sum(1 for j in js if j["valid"] and j["accuracy"] >= 20)
            nv = sum(1 for j in js if j["valid"])
            rows.append(rmeta(run_id) + [
                cell, len(fs),
                r3(stats.fmean([f["total_claims"] for f in fs.values()])) if fs else "",
                len(few), round(len(few) / len(fs) * 100, 1) if fs else "",
                r3(acc), hi, nv, round(hi / nv * 100, 1) if nv else "",
            ])
    write("accuracy_vs_claim_volume.csv",
          ["corpus", "question_set", "run_id", "cell", "n_answers", "mean_claims_per_answer",
           "answers_with_le_3_claims", "pct_answers_with_le_3_claims",
           "mean_accuracy_question_balanced", "judgements_accuracy_ge_20",
           "n_valid_judgements", "pct_judgements_accuracy_ge_20"], rows)

    # ---- control cell stratified by question category and difficulty --
    # The identification check. The cross-corpus gap in the control cell is
    # only interpretable as corpus familiarity if it survives conditioning on
    # what the questions ask for. Only the question set's `category` and
    # `difficulty` labels are read; no question text is read or written.
    strata = load_question_strata()
    rows = []
    for run_id in sorted(headline):
        qs = strata.get(run_id)
        if not qs:
            continue
        for axis in ("category", "difficulty"):
            groups = defaultdict(list)
            for j in by_cell[(run_id, CONTROL)]:
                lab = qs.get(j["qid"], {}).get(axis)
                if lab:
                    groups[lab].append(j)
            for lab in sorted(groups):
                m, nq = qbal(groups[lab], "total")
                a, _ = qbal(groups[lab], "accuracy")
                rows.append(rmeta(run_id) + [
                    CONTROL, axis, lab, nq, r3(m), r3(a),
                ])
    write("control_by_question_stratum.csv",
          ["corpus", "question_set", "run_id", "cell", "stratum_axis", "stratum",
           "n_questions", "mean_total_question_balanced",
           "mean_accuracy_question_balanced"], rows)

    # ---- question-set descriptors -------------------------------------
    rows = []
    for run_id in sorted(strata):
        qs = strata[run_id]
        cats = Counter(v["category"] for v in qs.values())
        difs = Counter(v["difficulty"] for v in qs.values())
        for axis, c in (("category", cats), ("difficulty", difs)):
            for lab, n in sorted(c.items()):
                rows.append([runs[run_id]["corpus"], runs[run_id]["question_set"], run_id,
                             len(qs), axis, lab, n])
    write("question_set_composition.csv",
          ["corpus", "question_set", "run_id", "n_questions", "axis", "label", "count"], rows)

    print("\nscore files:", len(files), " judgements:", len(judgements),
          " valid:", sum(1 for j in judgements if j["valid"]),
          " excluded:", sum(1 for j in judgements if not j["valid"]))


if __name__ == "__main__":
    main()
