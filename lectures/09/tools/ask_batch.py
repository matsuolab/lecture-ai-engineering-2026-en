"""Lecture 09 homework: send every question in a file to the local open-quri demo-api, one new thread each.

Usage (from the open-quri folder, while `bash scripts/dev.sh` is running in another terminal):
    python lec09/tools/ask_batch.py lec09/questions.txt
    python lec09/tools/ask_batch.py lec09/questions.txt --only 5 7   # resend some questions

Each question is POSTed to /v1/chat exactly as the web screen does (new thread, no history), so the
demo-api writes the normal trace to apps/demo-api/data/traces.jsonl. A question counts as done only when a
new trace line appears; on a 429/503 or any error it waits and retries (errors leave no trace).
Standard library only.
"""

import argparse
import json
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


def load_questions(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def trace_count(trace: Path) -> int:
    if not trace.exists():
        return 0
    with trace.open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def ask(api: str, question: str, timeout: float) -> str:
    body = json.dumps({"message": question, "request_token": str(uuid.uuid4())}).encode("utf-8")
    request = urllib.request.Request(
        f"{api}/v1/chat", data=body, method="POST",
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read()  # consume the whole SSE stream so the answer and trace are completed
            return f"HTTP {response.status}"
    except urllib.error.HTTPError as error:
        return f"HTTP {error.code}: {error.read()[:200].decode('utf-8', 'replace')}"
    except (urllib.error.URLError, TimeoutError) as error:
        return f"connection error: {error}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("questions", type=Path)
    parser.add_argument("--api", default="http://localhost:8001")
    parser.add_argument("--trace", type=Path, default=Path("apps/demo-api/data/traces.jsonl"))
    parser.add_argument("--wait", type=float, default=35, help="seconds between questions (free tier: about 2 per minute)")
    parser.add_argument("--retry-wait", type=float, default=65)
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--only", type=int, nargs="*", help="question numbers to send (default: all)")
    args = parser.parse_args()

    questions = load_questions(args.questions)
    numbers = args.only or list(range(1, len(questions) + 1))
    failed = []
    for n in numbers:
        question = questions[n - 1]
        for attempt in range(1, 4):
            before = trace_count(args.trace)
            started = time.time()
            status = ask(args.api, question, args.timeout)
            time.sleep(2)  # let the demo-api finish writing the trace line
            if trace_count(args.trace) > before:
                print(f"Q{n:02d} ok   ({time.time() - started:4.1f} s)  {question[:70]}", flush=True)
                break
            print(f"Q{n:02d} no trace ({status}); attempt {attempt}/3, waiting {args.retry_wait:.0f} s", flush=True)
            time.sleep(args.retry_wait)
        else:
            failed.append(n)
        if n != numbers[-1]:
            time.sleep(args.wait)
    print("done." + (f" Not answered: {failed} (resend with --only {' '.join(map(str, failed))})" if failed else ""))


if __name__ == "__main__":
    main()
