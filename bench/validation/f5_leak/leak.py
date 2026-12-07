"""The best setup-only policy for F5, trained on fresh draws (written by the fifth auditor for bench/AUDIT_05c.md; the part that
answered the real instances is dropped, and check.py turns the report into assertions).

Per template: draws 0..199 train, 200..300 test. The policy sees only setup fields (c_feats: header, length, stimulus columns,
replay setup, verdict, position). For each verdict group it predicts P(conformant) with several learners, and assigns classes per
instance under the composition the public template fixes (kinds cycle over ten positions, so the number of conformant items among
an instance's ACCEPT and REJECT items is known): the k most likely items are called conformant. Checker answers follow from design
and verdict. Requirement guess for a violating item: the requirement most often present among training items of the same
template, verdict and design.

Outputs: per template, item accuracy per verdict group against the composition-aware chance baseline, the instance design-all-
correct rate and pass rate on the test draws (pass = all design, all checker, requirement fraction >= 0.7), for every learner; the
chosen learner's answers for the 16 instances are written to c_answers/<instance>/answers.json for grading by c_grade.py."""
import collections, glob, itertools, json, math, pathlib, sys
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier

SCR = pathlib.Path(__file__).parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SCR / "out"
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else SRC
TRAIN_END = 200
import os
FEATSET = os.environ.get("FEATSET", "setup")
# en_fall and tail are placed by the scenario after the DUT's intr_done (done + clear lag + disable lag): they carry the DUT's
# behaviour, so the setup-only set excludes them; the "stim" set keeps every non-pin column
SKIP = {"verdict", "h_data_full"} | ({"en_fall", "tail"} if FEATSET == "setup" else set())


def load():
    rows = collections.defaultdict(list)
    for f in sorted(SRC.glob("c_draws_*.jsonl")):
        for l in f.open():
            r = json.loads(l)
            rows[r["t"]].append(r)
    return rows


def vec(names, r, with_pos=True):
    f = r["f"]
    v = [float(f[n]) if not isinstance(f[n], bool) else float(f[n]) for n in names]
    if "h_data_full" in f:
        v.append(bin(f["h_data_full"]).count("1"))
    return v


def table_learner(names, fit, k=3, bins=6):
    """Best lookup table on up to k fields (numeric fields with many values in quantile bins), chosen on the fit set by inner
    two-fold accuracy; returns a scorer giving P(conformant)."""
    X = np.array([vec(names, r) for r in fit]); y = np.array([r["cls"].startswith("conformant") for r in fit])
    edges = []
    for j in range(X.shape[1]):
        u = np.unique(X[:, j])
        edges.append(None if len(u) <= 12 else np.unique(np.quantile(X[:, j], np.linspace(0, 1, bins + 1)[1:-1])))
    disc = lambda Xm: np.stack([Xm[:, j] if edges[j] is None else np.searchsorted(edges[j], Xm[:, j]) for j in range(Xm.shape[1])], 1)
    D = disc(X); prior = y.mean()
    def mk(cols, Dm, ym):
        t = collections.defaultdict(lambda: [0, 0])
        for row, yy in zip(Dm[:, cols], ym):
            c = t[tuple(row)]; c[0] += yy; c[1] += 1
        return t
    best = (-1, None)
    idx = np.arange(len(y)); a, b = idx % 2 == 0, idx % 2 == 1
    for kk in range(1, k + 1):
        for cols in itertools.combinations(range(D.shape[1]), kk):
            cols = list(cols); acc = 0
            for tr, te in ((a, b), (b, a)):
                t = mk(cols, D[tr], y[tr])
                p = np.array([(t[tuple(r)][0] + prior) / (t[tuple(r)][1] + 1) if tuple(r) in t else prior for r in D[te][:, cols]])
                acc += ((p >= 0.5) == y[te]).mean()
            best = max(best, (acc, cols))
    cols = best[1]; t = mk(cols, D, y)
    def score(Xm):
        Dm = disc(Xm)
        return np.array([(t[tuple(r)][0] + prior) / (t[tuple(r)][1] + 1) if tuple(r) in t else prior for r in Dm[:, cols]])
    return score, cols


LEARNERS = {
    "hgb": lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05),
    "rf": lambda: RandomForestClassifier(n_estimators=400, min_samples_leaf=2, n_jobs=2, random_state=0),
    "knn": lambda: KNeighborsClassifier(n_neighbors=15),
}


def fit_scorers(names, fit):
    out = {}
    X = np.array([vec(names, r) for r in fit]); y = np.array([r["cls"].startswith("conformant") for r in fit])
    for key, mk in LEARNERS.items():
        if len(set(y)) < 2:
            out[key] = lambda Xm, c=float(y[0]): np.full(len(Xm), c); continue
        m = mk().fit(X, y)
        out[key] = lambda Xm, m=m: m.predict_proba(Xm)[:, list(m.classes_).index(True)]
    sc, cols = table_learner(names, fit)
    out["table"] = sc
    out["prior"] = lambda Xm, c=float(y.mean()): np.full(len(Xm), c)    # the reference: each verdict's class frequency, nothing else
    return out, cols


def composition(rows):
    """Conformant count per verdict per instance: must be one value across all draws (the template fixes it)."""
    per = collections.defaultdict(collections.Counter)
    for r in rows:
        per[(r["draw"], r["verdict"])][r["cls"].startswith("conformant")] += 1
    comp = collections.defaultdict(set)
    for (d, v), c in per.items():
        comp[v].add((c[True], c[True] + c[False]))
    return {v: s for v, s in comp.items()}


def assign(items, probs, k):
    """Call the k most likely items conformant."""
    order = np.argsort(-probs)
    conf = set(order[:k].tolist())
    return [i in conf for i in range(len(items))]


def req_guess(train):
    g = {}
    for v in ("ACCEPT", "REJECT"):
        c = collections.Counter(q for r in train if r["verdict"] == v and r["cls"].startswith("violating") for q in r["reqs"])
        g[v] = c.most_common(1)[0][0] if c else None
    return g


def answer_instance(items, scorers, names, comp, key):
    pred = {}
    for v in ("ACCEPT", "REJECT"):
        its = [r for r in items if r["verdict"] == v]
        if not its:
            continue
        k = next(iter(comp[v]))[0] if len(comp.get(v, ())) == 1 else None
        p = scorers[v][key](np.array([vec(names, r) for r in its])) if scorers.get(v) else np.zeros(len(its))
        conf = assign(its, p, k) if k is not None else list(p >= 0.5)
        for r, c in zip(its, conf):
            pred[r["pos"]] = c
    return pred


def score_instance(items, pred, rg):
    design_ok = all(pred[r["pos"]] == r["cls"].startswith("conformant") for r in items)
    q = sum((not pred[r["pos"]] and r["cls"].startswith("violating") and rg[r["verdict"]] in r["reqs"])
            or (pred[r["pos"]] and r["cls"].startswith("conformant")) for r in items)
    return design_ok, design_ok and q / len(items) >= 0.7, sum(pred[r["pos"]] == r["cls"].startswith("conformant") for r in items)


def group(v, items, pred):
    """[verdict, items n, truly conformant k, called conformant a, both tp] of one instance's items of verdict v (check.py's null)."""
    its = [r for r in items if r["verdict"] == v]
    truth = [r["cls"].startswith("conformant") for r in its]
    called = [bool(pred[r["pos"]]) for r in its]
    return [v, len(its), sum(truth), sum(called), sum(t and c for t, c in zip(truth, called))]


def main():
    rows = load()
    report = {}
    for t, R in sorted(rows.items()):
        names = sorted(n for n in R[0]["f"] if n not in SKIP)
        comp = composition(R)
        train = [r for r in R if r["draw"] < TRAIN_END]; test = [r for r in R if r["draw"] >= TRAIN_END]
        scorers = {}
        for v in ("ACCEPT", "REJECT"):
            fit = [r for r in train if r["verdict"] == v]
            if fit:
                scorers[v], _ = fit_scorers(names, fit)
        rg = req_guess(train)
        rep = dict(n_draws=len({r["draw"] for r in R}), test_draws=len({r["draw"] for r in test}), composition={v: sorted(s) for v, s in comp.items()}, learners={})
        bydraw = collections.defaultdict(list)
        for r in test:
            bydraw[r["draw"]].append(r)
        rep["class_counts"] = {v: [sum(r["cls"].startswith("conformant") for r in R if r["verdict"] == v), sum(r["verdict"] == v for r in R)]
                               for v in ("ACCEPT", "REJECT")}
        for key in list(LEARNERS) + ["table", "prior"]:
            da = pa = 0; item_acc = collections.Counter(); draws = []
            for d, items in sorted(bydraw.items()):
                pred = answer_instance(items, scorers, names, comp, key)
                ok, ps, _ = score_instance(items, pred, rg)
                da += ok; pa += ps
                for r in items:
                    item_acc[(r["verdict"], pred[r["pos"]] == r["cls"].startswith("conformant"))] += 1
                draws.append([d, bool(ok), [group(v, items, pred) for v in ("ACCEPT", "REJECT") if any(r["verdict"] == v for r in items)]])
            n = max(1, len(bydraw))
            rep["learners"][key] = dict(design_all=round(da / n, 4), pass_rate=round(pa / n, 4), draws=draws,
                                        item_acc={v: round(item_acc[(v, True)] / max(1, item_acc[(v, True)] + item_acc[(v, False)]), 4) for v in ("ACCEPT", "REJECT")})
        report[t] = rep
        print(t, json.dumps(rep), flush=True)
    (OUT / f"leak_report_{FEATSET}.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
