"""Lecture 08 quality gate. Measure changes and record the results as MLflow runs.

Usage:
    uv run --with mlflow==3.18.0 python -m app.gate                    # Run both stages and record
    uv run --with mlflow==3.18.0 python -m app.gate --name no-citations # Name the run
    uv run --with mlflow==3.18.0 python -m app.gate --repeat 3         # Measure three times
    uv run python -m app.gate --stage 0                                # No API key needed

To view recorded runs:
    uv run --with mlflow==3.18.0 mlflow server --backend-store-uri sqlite:///.cache/mlflow/mlflow.db --port 5000

Stage 0 runs unit tests and compares fingerprints without calling the LLM.
Stage 1 generates answers for regression cases and checks rules for each answer.
A failed case blocks the change. No LLM judge is used.
"""

import argparse
import hashlib
import json
import re
import statistics
import subprocess
import sys
import time
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE_CONFIG = ROOT / "data" / "eval" / "lec08_gate.json"
BASELINE = ROOT / "data" / "eval" / "lec08_baseline.json"
MLFLOW_DIR = ROOT / ".cache" / "mlflow"
EXPERIMENT = "lec08-gate"

# Match the citation supplied by the localized DB, or the plain Lecture N / PDF p.N fallback.
CITATION = re.compile('(?i)\\bLecture\\s+(?P<lecture>\\d+)\\s*[·•,:–-]?\\s*(?:(?:translated\\ PDF|Japanese\\ source|PDF)\\s*[,،:]?\\s*)?(?:p(?:age)?\\.?)\\s*(?P<page>\\d+)')
CHECK_NAMES = {'citation': 'Citation', 'searched': 'Search', 'no_search_error': 'No search error', 'expected_lecture': 'Expected lecture',
               'cited_pages_retrieved': 'Cited pages'}
# Lecture 08 implementation: further pages after a citation, e.g. "p. 51, p. 52" or "p. 51 and p. 52",
# and page ranges such as "p. 51–52". A list item must start with "p." so that other numbers are not read as pages.
PAGE_LIST = re.compile(r'\s*(?:,|;|&|and)\s*p(?:age)?\.?\s*(?P<page>\d+)', re.IGNORECASE)
PAGE_RANGE = re.compile(r'\s*[–-]\s*(?P<to>\d+)')
MAX_RANGE = 20  # A longer "range" is more likely a misread than a real citation.

# Inputs that determine an answer, mapped to the fields recorded in an MLflow run.
CATEGORIES = {
    "Model": ["model"],
    "Instructions": ["instructions_sha"],
    "Reference data": ["index_sha", "embedding_model", "rag_top_k"],
    "Tools": ["tools_sha"],
    "Evaluation set": ["eval_set", "eval_set_sha"],
}


def sha(data: bytes | str) -> str:
    """Return the first 12 characters of the SHA-256 hash."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()[:12]


def load_gate_config() -> dict:
    return json.loads(GATE_CONFIG.read_text(encoding="utf-8"))


def load_cases(config: dict) -> list[dict]:
    path = ROOT / config["eval_set"]
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_baseline() -> dict | None:
    return json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else None


# ---------------------------------------------------------------- MLflow tracking
def start_recording():
    """Initialize MLflow tracking if MLflow is installed."""
    try:
        import mlflow
    except ImportError:
        print("[run] MLflow is unavailable. This run will not be recorded. "
              "Use `uv run --with mlflow==3.18.0 python -m app.gate` to record it.")
        return None
    # Set up autologging before importing the agent so model and tool calls are traced.
    mlflow.pydantic_ai.autolog()
    MLFLOW_DIR.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{MLFLOW_DIR / 'mlflow.db'}")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        # Keep the trace artifacts alongside the SQLite tracking database.
        mlflow.create_experiment(EXPERIMENT, artifact_location=(MLFLOW_DIR / "artifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)
    return mlflow


# ---------------------------------------------------------------- Versions and fingerprints
def git_info() -> tuple[str, bool]:
    """Return the current Git commit and whether tracked changes are uncommitted."""
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
        status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
        return commit, bool(status)
    except (OSError, subprocess.CalledProcessError):
        return "unknown", False


def fingerprint(agent_module, config: dict) -> dict:
    """Fingerprint the inputs to the agent without calling the LLM."""
    from pydantic_ai.models.test import TestModel

    from app import config as app_config

    # Use TestModel to read tool names, descriptions and arguments without an API call.
    probe = TestModel(call_tools=[])
    agent_module.agent.run_sync("Tool list", model=probe)
    tools = [{"name": t.name, "description": t.description, "parameters": t.parameters_json_schema}
             for t in probe.last_model_request_parameters.function_tools]
    index = app_config.RAG_DB
    return {
        "model": app_config.MODEL,
        "instructions_sha": sha(agent_module.INSTRUCTIONS),
        "tools_sha": sha(json.dumps(tools, ensure_ascii=False, sort_keys=True)),
        "index_sha": sha(index.read_bytes()) if index.exists() else "none",
        "embedding_model": f"{app_config.EMBEDDING_MODEL} ({app_config.EMBEDDING_DIMENSIONS} dimensions)",
        "rag_top_k": app_config.RAG_TOP_K,
        "eval_set": f"{config['eval_set']} {config['eval_set_version']}",
        "eval_set_sha": sha((ROOT / config["eval_set"]).read_bytes()),
        # Lecture 08 implementation: the rule set has a version too, so runs with 4 and 5 rules are not mixed up.
        "judge": "Rule-based checks v2: 5 rules incl. cited pages (no LLM judge)",
    }


def changed_categories(current: dict, base: dict) -> list[str]:
    return [label for label, keys in CATEGORIES.items() if any(current.get(k) != base.get(k) for k in keys)]


# ---------------------------------------------------------------- Stage 0
def stage0(current: dict, baseline: dict | None) -> bool:
    print("[stage0] Run tests without calling the LLM.")
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True)
    lines = proc.stdout.strip().splitlines()
    print(f"  {lines[-1] if lines else proc.stderr.strip()[-200:]}")
    if baseline:
        changed = changed_categories(current, baseline["fingerprint"])
        if changed:
            print(f"  Changed since baseline: {', '.join(changed)}")
        else:
            print("  Changed since baseline: none")
    else:
        print("  No baseline configuration was found.")
    if proc.returncode != 0:
        print(proc.stdout[-3000:])
        return False
    return True


# ---------------------------------------------------------------- Stage 1
def _with_range(answer: str, pos: int, first: int) -> tuple[list[int], int]:
    """Return the pages starting at first, extended by a range such as "–52", and the new position."""
    match = PAGE_RANGE.match(answer, pos)
    if match and 0 < int(match["to"]) - first <= MAX_RANGE:
        return list(range(first, int(match["to"]) + 1)), match.end()
    return [first], pos


def cited_pages(answer: str) -> set[tuple[int, int]]:
    """Extract every (lecture, page) pair the answer cites.

    Handles one page ("Lecture 2 · translated PDF, p. 52"), lists ("p. 51, p. 52") and ranges ("p. 51–52").
    """
    pairs: set[tuple[int, int]] = set()
    for match in CITATION.finditer(answer):
        lecture = int(match["lecture"])
        pages, pos = _with_range(answer, match.end(), int(match["page"]))
        pairs.update((lecture, page) for page in pages)
        while (more := PAGE_LIST.match(answer, pos)):
            pages, pos = _with_range(answer, more.end(), int(more["page"]))
            pairs.update((lecture, page) for page in pages)
    return pairs


def check_answer(answer: str, called: list[str], search_errors: list[str], expect_lecture: int,
                 retrieved: set[tuple[int, int]]) -> dict:
    """Evaluate each rule without calling an LLM.

    retrieved contains pairs of (lecture, cited page) returned by search.
    """
    cited = {int(match["lecture"]) for match in CITATION.finditer(answer)}
    pages = cited_pages(answer)
    return {
        "citation": bool(cited),
        "searched": "search_materials" in called,
        "no_search_error": not search_errors,
        "expected_lecture": expect_lecture in cited,
        # Lecture 08 implementation: every cited (lecture, page) must be one that search actually returned.
        # An answer with no citation passes this rule; the "citation" rule already fails it, so one problem
        # is not counted twice.
        "cited_pages_retrieved": pages <= retrieved,
    }


def run_case(agent, case: dict, model) -> dict:
    from pydantic_ai.messages import ToolCallPart, ToolReturnPart

    started = time.perf_counter()
    result = agent.run_sync(case["question"], model=model)
    elapsed = time.perf_counter() - started
    parts = [p for m in result.all_messages() for p in m.parts]
    called = [p.tool_name for p in parts if isinstance(p, ToolCallPart)]
    search_errors = []
    retrieved = set()  # (lecture, displayed page) pairs returned by search
    for p in parts:
        if isinstance(p, ToolReturnPart) and p.tool_name == "search_materials":
            try:
                payload = json.loads(p.content)
            except (TypeError, ValueError):
                payload = {}
            if payload.get("error"):
                search_errors.append(payload["error"])
            for hit in payload.get("results", []):
                label = CITATION.search(hit.get("citation") or "")
                page = int(label["page"]) if label else hit["page"]
                retrieved.add((hit["lecture"], page))
    answer = str(result.output)
    checks = check_answer(answer, called, search_errors, case["expect_lecture"], retrieved)
    usage = result.usage
    return {
        "id": case["id"],
        "question": case["question"],
        "answer": answer,
        "checks": checks,
        "passed": all(checks.values()),
        "search_errors": search_errors,
        "retrieved": sorted(retrieved),
        "searches": called.count("search_materials"),
        "requests": usage.requests,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        # Convert the estimated Decimal cost for JSON and MLflow.
        "cost_usd": float(usage.cost) if usage.cost is not None else None,
        "latency_sec": round(elapsed, 2),
        "model_version": result.response.model_name,
    }


def run_case_with_retry(agent, case: dict, model, wait: float) -> dict:
    """Retry up to twice after a rate limit (429) or an overloaded service (503)."""
    from pydantic_ai.exceptions import ModelHTTPError

    from app.config import api_error_message

    for attempt in range(3):
        try:
            return run_case(agent, case, model)
        except ModelHTTPError as e:
            if e.status_code not in (429, 503) or attempt == 2:
                raise
            print(f"  {api_error_message(e.status_code)} (retrying after {wait:.0f} s)")
            time.sleep(wait)


def print_case(r: dict) -> None:
    marks = "  ".join(f"{CHECK_NAMES[k]} {'✓' if ok else '✗'}" for k, ok in r["checks"].items())
    verdict = "pass" if r["passed"] else "fail"
    print(f"  {r['id']:<14} {marks}  → {verdict} ({r['requests']} model responses, {r['latency_sec']:.1f} s)")
    if not r["passed"]:
        for error in r["search_errors"]:
            print(f"      Search error: {error}")
        print(f"      Answer excerpt: {r['answer'][:80].replace(chr(10), ' ')}…")


def summarize(rounds: list[list[dict]]) -> dict:
    """Summarize run metrics across all cases and repetitions."""
    flat = [r for one_round in rounds for r in one_round]

    def rate(key):
        return statistics.mean(r["checks"][key] for r in flat)

    def per_question(key):
        return statistics.mean(r[key] for r in flat)

    metrics = {
        "pass_rate": statistics.mean(r["passed"] for r in flat),
        "citation_rate": rate("citation"),
        "expected_lecture_rate": rate("expected_lecture"),
        "search_error_rate": 1 - rate("no_search_error"),
        "cited_pages_retrieved_rate": rate("cited_pages_retrieved"),  # Lecture 08 implementation
        "requests_per_question": per_question("requests"),
        "searches_per_question": per_question("searches"),
        "latency_sec": per_question("latency_sec"),
        # Include the median and maximum to show the effects of slow requests.
        "latency_sec_median": statistics.median(r["latency_sec"] for r in flat),
        "latency_sec_max": max(r["latency_sec"] for r in flat),
        "input_tokens": sum(r["input_tokens"] for r in flat),
        "output_tokens": sum(r["output_tokens"] for r in flat),
    }
    costs = [r["cost_usd"] for r in flat if r["cost_usd"] is not None]
    if costs:
        metrics["cost_usd"] = sum(costs)
    if len(rounds) > 1:
        # Record sample standard deviation across rounds.
        for key in ("pass_rate", "citation_rate"):
            per_round = [statistics.mean(r["passed"] if key == "pass_rate" else r["checks"]["citation"]
                                         for r in one_round) for one_round in rounds]
            metrics[f"{key}_std"] = statistics.stdev(per_round)
    return metrics


def print_summary(metrics: dict, baseline: dict | None) -> None:
    print("[summary]")
    labels = [("pass_rate", "pass_rate"), ("citation_rate", "citation_rate"),
              ("search_error_rate", "search_error_rate"), ("requests_per_question", "requests_per_question")]
    for key, label in labels:
        value = metrics[key]
        text = f"{value:.2f}" + (f" ± {metrics[key + '_std']:.2f}" if key + "_std" in metrics else "")
        if baseline and key in baseline.get("metrics", {}):
            base = baseline["metrics"][key]
            text += f" (baseline {base:.2f}" + (
                f" ± {baseline['metrics'][key + '_std']:.2f}" if key + "_std" in baseline["metrics"] else "") + ")"
        print(f"  {label}: {text}")
    base_latency = (baseline or {}).get("metrics", {}).get("latency_sec")
    print(f"  Latency: mean {metrics['latency_sec']:.1f} s, median {metrics['latency_sec_median']:.1f} s, "
          f"max {metrics['latency_sec_max']:.1f} s" + (f" (baseline mean {base_latency:.1f} s)" if base_latency else ""))


# ---------------------------------------------------------------- Command line
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quality gate: tests, then regression cases")
    parser.add_argument("--stage", type=int, choices=[0, 1], default=1, help="Last stage to run (default: 1)")
    parser.add_argument("--repeat", type=int, default=1, help="Regression repetitions (default: 1)")
    parser.add_argument("--name", help="MLflow run name (defaults to the commit)")
    parser.add_argument("--wait", type=float, default=30, help="Seconds to wait on a retry (default: 30)")
    parser.add_argument("--no-record", action="store_true", help="Skip MLflow tracking")
    parser.add_argument("--save-baseline", action="store_true", help="Save measurements as the baseline (instructor)")
    args = parser.parse_args(argv)

    mlflow = None if args.no_record else start_recording()
    from app import agent as agent_module  # Import after enabling MLflow autologging.

    config = load_gate_config()
    baseline = load_baseline()
    if mlflow:
        mlflow.tracing.disable()  # Exclude the tool-inspection probe from the trace.
    current = fingerprint(agent_module, config)
    if mlflow:
        mlflow.tracing.enable()
    commit, dirty = git_info()
    name = args.name or (commit + ("+uncommitted" if dirty else ""))
    print(f"[config] model {current['model']} / instructions {current['instructions_sha']} / "
          f"evaluation set {current['eval_set']} / commit {commit}{' (uncommitted changes)' if dirty else ''}")

    with (mlflow.start_run(run_name=name) if mlflow else nullcontext()):
        if mlflow:
            mlflow.log_params({**current, "git_commit": commit, "git_dirty": dirty, "repeat": args.repeat})

        if not stage0(current, baseline):
            print("[decision] Stage 0 failed. Stage 1 was skipped.")
            if mlflow:
                mlflow.set_tags({"gate": "fail", "stopped_at": "stage0"})
            return 1
        if args.stage == 0:
            print("[decision] Stage 0 passed (stage 1 was skipped).")
            if mlflow:
                mlflow.set_tags({"gate": "pass", "stopped_at": "stage0"})
            return 0

        from pydantic_ai.exceptions import ModelHTTPError

        from app.config import api_error_message

        cases = load_cases(config)
        model = agent_module.build_model()
        print(f"[stage1] Measure {len(cases)} regression cases with the LLM.")
        rounds = []
        try:
            for i in range(args.repeat):
                if args.repeat > 1:
                    print(f"  --- Round {i + 1} ---")
                one_round = []
                for case in cases:
                    r = run_case_with_retry(agent_module.agent, case, model, args.wait)
                    print_case(r)
                    one_round.append(r)
                rounds.append(one_round)
        except ModelHTTPError as e:
            print(api_error_message(e.status_code, str(e.body)[:200]))
            if mlflow:
                mlflow.set_tags({"gate": "error", "stopped_at": "stage1"})
            return 2

        metrics = summarize(rounds)
        passed = all(r["passed"] for one_round in rounds for r in one_round)
        print_summary(metrics, baseline)
        failed = sum(not r["passed"] for one_round in rounds for r in one_round)
        if passed:
            print("[decision] All regression cases passed.")
        else:
            print(f"[decision] {failed} regression cases failed. The gate stopped this change.")

        versions = sorted({r["model_version"] for one_round in rounds for r in one_round})
        if mlflow:
            mlflow.log_param("model_version", ", ".join(versions))
            mlflow.log_metrics(metrics)
            mlflow.log_dict({"fingerprint": current, "rounds": rounds}, "gate_result.json")
            mlflow.set_tags({"gate": "pass" if passed else "fail", "stopped_at": "stage1"})
            mlflow.flush_trace_async_logging()
            print(f"[run] Saved to MLflow (experiment: {EXPERIMENT} / run: {name})")
            print("  To view it, run this in a separate terminal:")
            print("  uv run --with mlflow==3.18.0 mlflow server --backend-store-uri sqlite:///.cache/mlflow/mlflow.db --port 5000")

        if args.save_baseline:
            BASELINE.write_text(json.dumps({
                "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "model_version": versions, "repeat": args.repeat,
                "fingerprint": current, "metrics": metrics,
                "japanese_reference": baseline.get("japanese_reference") if baseline else None,
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[baseline] Saved to {BASELINE.relative_to(ROOT)}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
