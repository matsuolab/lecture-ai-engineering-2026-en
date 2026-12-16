"""Lecture 09 homework: turn traces.jsonl into a per-question table, totals, and an answers file to judge.

Usage (from the open-quri folder):
    python lec09/tools/summarize_traces.py lec09/before.jsonl --questions lec09/questions.txt --out lec09/before
    -> lec09/before_table.md (metrics) and lec09/before_answers.md (questions + answers + cited materials)

If a question was sent more than once, the LAST trace for it is used (resends after errors).
Standard library only.
"""

import argparse
import json
import statistics
from pathlib import Path


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="prefix for the two output files")
    args = parser.parse_args()

    questions = [line.strip() for line in args.questions.read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    by_question = {}
    for record in load(args.trace):
        by_question[record.get("question", "").strip()] = record  # last one wins

    rows, answers, picked = [], [], []
    for n, question in enumerate(questions, 1):
        record = by_question.get(question)
        if record is None:
            rows.append(f"| {n} | {question[:60]} | MISSING | | | | | | |")
            continue
        picked.append(record)
        calls = record.get("tool_calls", [])
        chunks = sum(len(call.get("results", [])) for call in calls)
        basis = record.get("answer_basis", {})
        answer_type = basis.get("answer_type", "undeclared") if basis.get("declared") else "undeclared"
        rejected = len(basis.get("rejected", []))
        usage = record.get("usage", {})
        rows.append(
            f"| {n} | {question[:60]} | {answer_type} | {len(calls)} | {chunks} | "
            f"{len(record.get('citations', []))} | {rejected} | {record.get('elapsed_s', 0):.1f} | "
            f"{usage.get('input_tokens', 0):,} / {usage.get('output_tokens', 0):,} |"
        )
        titles = sorted({c.get("title", "") for c in record.get("citations", [])})
        answers.append(f"## Q{n}. {question}\n\n- answer_type: {answer_type} · searches: {len(calls)} · "
                       f"chunks returned: {chunks} · cited: {', '.join(titles) or 'none'}\n\n"
                       f"{record.get('answer', '').strip()}\n\nJudgement (○/△/×): \nNote: \n")

    elapsed = [r.get("elapsed_s", 0) for r in picked]
    tin = [r.get("usage", {}).get("input_tokens", 0) for r in picked]
    tout = [r.get("usage", {}).get("output_tokens", 0) for r in picked]
    versions = sorted({(r.get("versions", {}).get("model"), r.get("versions", {}).get("system_prompt_sha256"))
                       for r in picked})
    header = ("| # | Question | answer_type | searches | chunks returned | citations | rejected IDs | "
              "seconds | tokens in / out |\n|---|---|---|---|---|---|---|---|---|")
    totals = (
        f"\n- Questions with a trace: {len(picked)} of {len(questions)}\n"
        f"- Versions (model, prompt): {versions}\n"
        f"- Seconds: total {sum(elapsed):.1f}, mean {statistics.mean(elapsed or [0]):.1f}, "
        f"median {statistics.median(elapsed or [0]):.1f}, max {max(elapsed or [0]):.1f}\n"
        f"- Input tokens: total {sum(tin):,}, mean {statistics.mean(tin or [0]):,.0f}\n"
        f"- Output tokens: total {sum(tout):,}, mean {statistics.mean(tout or [0]):,.0f}\n"
    )
    out_table = args.out.with_name(args.out.name + "_table.md")
    out_answers = args.out.with_name(args.out.name + "_answers.md")
    out_table.write_text(header + "\n" + "\n".join(rows) + "\n" + totals, encoding="utf-8")
    out_answers.write_text("\n".join(answers), encoding="utf-8")
    print(header + "\n" + "\n".join(rows) + "\n" + totals)
    print(f"Wrote {out_table} and {out_answers}")


if __name__ == "__main__":
    main()
