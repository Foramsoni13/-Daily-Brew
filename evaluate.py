"""evaluate.py: run baseline and brewbuddy on eval/questions.txt, save results, print the README table.

  python evaluate.py                    run both versions (about 30 Groq calls), then report
  python evaluate.py --only brewbuddy   run one version only (e.g. after a rate-limit failure)
  python evaluate.py --report-only      no API calls: rebuild the table and review.md from saved results
  python evaluate.py --pause 6          wait N seconds between calls (helps with free-tier rate limits)

Results are saved in eval/results/. "Good answers" comes from YOUR hand scoring in eval/scores.json.
"""
import argparse, json, os, re, sys, time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
import baseline, brewbuddy

ROOT = Path(__file__).parent
QUESTIONS = ROOT / "eval" / "questions.txt"
EXPECTED = ROOT / "eval" / "expected.md"
SCORES = ROOT / "eval" / "scores.json"
RESULTS = ROOT / "eval" / "results"
VERSIONS = {"baseline": baseline.answer, "brewbuddy": brewbuddy.answer}
LABELS = {"baseline": "Baseline", "brewbuddy": "Mine (Brew Buddy)"}


def load_questions():
    return [q.strip() for q in QUESTIONS.read_text(encoding="utf-8").splitlines() if q.strip()]


def prices():
    """Price per million tokens (USD) and USD->INR, from .env. Placeholders if unset."""
    defaults = {"PRICE_IN_USD_PER_M": 0.59, "PRICE_OUT_USD_PER_M": 0.79, "USD_TO_INR": 88.0}
    out = {}
    for name, default in defaults.items():
        value = os.getenv(name)
        if value is None:
            print(f"WARNING: {name} not set in .env, using placeholder {default}", file=sys.stderr)
        out[name] = float(value) if value is not None else default
    return out["PRICE_IN_USD_PER_M"], out["PRICE_OUT_USD_PER_M"], out["USD_TO_INR"]


# ---------------------------------------------------------------- running
def run_version(name, questions, pause):
    """Run one version. Returns True if it had to stop early (3 errors in a row)."""
    fn, results, streak, aborted = VERSIONS[name], [], 0, False
    print(f"\nRunning {name} on {len(questions)} questions (model: {baseline.MODEL})")
    for i, q in enumerate(questions, 1):
        try:
            r = fn(q)
            streak = 0
            print(f"  {i:>2}/{len(questions)}  in={r['input_tokens']:<5} out={r['output_tokens']:<4} "
                  f"{r['latency_s']:>5}s  {r.get('route', 'full-kb')}")
        except Exception as e:   # keep going; the error is recorded and counted
            r = {"question": q, "answer": None, "error": f"{type(e).__name__}: {e}"}
            streak += 1
            print(f"  {i:>2}/{len(questions)}  ERROR {r['error'][:90]}")
        results.append(r)
        if streak >= 3:
            print("  3 errors in a row: stopping this version. Fix the cause, then re-run with --only.")
            aborted = True
            break
        if pause and i < len(questions):
            time.sleep(pause)
    RESULTS.mkdir(parents=True, exist_ok=True)
    # An aborted run goes to a separate file so it can never overwrite good earlier results.
    path = RESULTS / (f"results_{name}_failed.json" if aborted else f"results_{name}.json")
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  saved {path.relative_to(ROOT)}")
    return aborted


# ---------------------------------------------------------------- reporting
def summarize(results):
    ok = [r for r in results if r.get("answer") is not None]
    n = len(ok) or 1
    return {"answered": len(ok), "errors": len(results) - len(ok),
            "avg_in": sum(r["input_tokens"] for r in ok) / n,
            "avg_out": sum(r["output_tokens"] for r in ok) / n,
            "avg_latency": sum(r["latency_s"] for r in ok) / n,
            "llm_calls": sum(1 for r in ok if r["input_tokens"] > 0)}


def cost_per_1000_inr(avg_in, avg_out):
    price_in, price_out, usd_to_inr = prices()
    return (avg_in * price_in + avg_out * price_out) / 1_000_000 * 1000 * usd_to_inr


def load_scores(n, results):
    """eval/scores.json: {"baseline": [good question numbers] or null, "brewbuddy": [...] or null}."""
    if not SCORES.exists():
        return {}
    data = json.loads(SCORES.read_text(encoding="utf-8"))
    out = {}
    for name in VERSIONS:
        good = data.get(name)
        if good is None:
            continue
        if (not isinstance(good, list) or len(set(good)) != len(good)
                or any(not isinstance(i, int) or not 1 <= i <= n for i in good)):
            sys.exit(f"eval/scores.json: '{name}' must be a list of unique question numbers 1..{n}")
        errored = [i for i in good if i <= len(results[name]) and results[name][i - 1].get("answer") is None]
        if errored:
            sys.exit(f"eval/scores.json: '{name}' marks errored question(s) {errored} as good")
        out[name] = len(good)
    return out


def write_review(questions, results):
    expected = {}
    for line in EXPECTED.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)$", line)
        if m:
            expected[int(m.group(1))] = m.group(2)
    out = ["# Review sheet (generated by evaluate.py)", "",
           "Judge each answer against its expected line. Then list the numbers of the GOOD answers in",
           "`eval/scores.json`, e.g. `{\"baseline\": [1, 2, 4], \"brewbuddy\": [1, 2, 3, 4]}`, and run",
           "`python evaluate.py --report-only`.", ""]
    for i, q in enumerate(questions, 1):
        out += [f"## {i}. {q}", "", f"**Expected:** {expected.get(i, '(no expected line found)')}", ""]
        for name in VERSIONS:
            rs = results[name]
            r = rs[i - 1] if i <= len(rs) else None
            if r is None:
                out += [f"**{LABELS[name]}:** (no result)", ""]
            elif r.get("answer") is None:
                out += [f"**{LABELS[name]}:** ERROR {r.get('error')}", ""]
            else:
                meta = f"{r['input_tokens']} in / {r['output_tokens']} out, {r['latency_s']}s"
                if "route" in r:
                    meta += f", route={r['route']}, kb={r['retrieved']}"
                out += [f"**{LABELS[name]}** ({meta}):", "", f"> " + r["answer"].replace("\n", "\n> "), ""]
    (RESULTS / "review.md").write_text("\n".join(out), encoding="utf-8")


def report(questions):
    n = len(questions)
    results, summ = {}, {}
    for name in VERSIONS:
        path = RESULTS / f"results_{name}.json"
        if not path.exists():
            sys.exit(f"Missing {path.relative_to(ROOT)}. Run: python evaluate.py")
        results[name] = json.loads(path.read_text(encoding="utf-8"))
        if len(results[name]) != n:
            print(f"WARNING: {name} has {len(results[name])} results but questions.txt has {n}. "
                  f"Re-run it.", file=sys.stderr)
        summ[name] = summarize(results[name])
    scores = load_scores(n, results)
    write_review(questions, results)

    print("\n| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) "
          f"| Avg latency (s) | Good answers (out of {n}) |")
    print("|---|---|---|---|---|---|")
    for name in VERSIONS:
        s = summ[name]
        good = f"{scores[name]}/{n}" if name in scores else "not scored yet"
        print(f"| {LABELS[name]} | {s['avg_in']:,.0f} | {s['avg_out']:,.0f} | "
              f"₹{cost_per_1000_inr(s['avg_in'], s['avg_out']):,.2f} | {s['avg_latency']:.2f} | {good} |")

    price_in, price_out, usd_to_inr = prices()
    print(f"\nModel: {baseline.MODEL} (same for both versions), temperature=0, max_tokens=400")
    print(f"Cost per 1,000 questions (₹) = (avg input tokens × ${price_in}/M + avg output tokens × "
          f"${price_out}/M) ÷ 1,000,000 × 1,000 × {usd_to_inr} ₹/$   (prices from .env: verify them)")
    b, m = summ["baseline"], summ["brewbuddy"]
    for name, s in summ.items():
        print(f"{LABELS[name]}: {s['llm_calls']}/{s['answered']} answered questions used the LLM"
              + (f", {s['errors']} ERRORS (excluded from averages)" if s["errors"] else ""))
    if b["answered"] and m["answered"] and b["avg_in"]:
        bc, mc = cost_per_1000_inr(b["avg_in"], b["avg_out"]), cost_per_1000_inr(m["avg_in"], m["avg_out"])
        print(f"Mine vs baseline: input tokens {100 * (m['avg_in'] / b['avg_in'] - 1):+.0f}%, "
              f"cost {100 * (mc / bc - 1):+.0f}%, latency {100 * (m['avg_latency'] / max(b['avg_latency'], 1e-9) - 1):+.0f}%")
    print("Caveats: baseline latency excludes KB loading (as in the starter code); mine includes retrieval. "
          "Free-tier rate-limit retries can inflate latency. Shortcut answers count as 0 tokens.")
    print(f"Review sheet written: eval/results/review.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=list(VERSIONS), help="run just one version")
    ap.add_argument("--report-only", action="store_true", help="no API calls; rebuild table and review.md")
    ap.add_argument("--pause", type=float, default=0, help="seconds to wait between API calls")
    args = ap.parse_args()
    os.chdir(ROOT)   # baseline.load_kb() reads kb/* relative to the current folder
    questions = load_questions()
    if not args.report_only:
        if not os.getenv("GROQ_API_KEY"):
            sys.exit("GROQ_API_KEY is not set. Copy .env.example to .env and add your key.")
        stopped = [n for n in ([args.only] if args.only else list(VERSIONS))
                   if run_version(n, questions, args.pause)]
        if stopped:
            sys.exit(f"Stopped early for: {', '.join(stopped)}. Earlier results were left untouched; "
                     f"no report was produced.")
    report(questions)


if __name__ == "__main__":
    main()
