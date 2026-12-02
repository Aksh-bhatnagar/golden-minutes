"""Live extraction eval: runs the real conversation logic against the real model API.

    python -m evals.eval_extraction --min-accuracy 0.9 --out evals/results/extraction.json

Needs GROQ_API_KEY and spends API calls, so it runs on demand / on a schedule,
not on every push. Exits 1 if accuracy falls below the threshold.
"""
import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from app.models.report import FraudReport
from app.services.conversation import process_conversation_answer
from evals.scenarios import SCENARIOS, SKIP, matches


async def run(scenario):
    report, current, history = FraudReport(), "fraud_type", []
    lang, times, turns = scenario["lang"], [], 0
    result = None

    while current and turns < 20:
        said = scenario["answers"].get(current, SKIP[lang])

        for _ in range(2):
            started = perf_counter()
            try:
                result = await process_conversation_answer(
                    report=report, transcript=said, current_field=current,
                    language=lang, conversation_history=history[-4:],
                )
                break
            except RuntimeError:
                await asyncio.sleep(20)  # rate limit: wait and retry once
        else:
            raise RuntimeError("model unavailable")

        times.append(perf_counter() - started)
        turns += 1
        report, current = result["report"], result["current_field"]
        history += [{"role": "user", "content": said},
                    {"role": "assistant", "content": result["response"]}]

        if result["action"] in ("confirm", "handoff"):
            break
        await asyncio.sleep(1.5)  # pace requests to avoid 429s

    return report, turns, times


async def main(args) -> int:
    ok = total = perfect = 0
    all_turns, all_times, misses = [], [], []

    for s in SCENARIOS:
        report, turns, times = await run(s)
        data = report.model_dump()
        right = [f for f, w in s["expect"].items() if matches(data.get(f), w)]
        ok, total = ok + len(right), total + len(s["expect"])
        perfect += len(right) == len(s["expect"])
        all_turns.append(turns)
        all_times += times
        misses += [f"{s['name']}: {f} wanted {w!r}, got {data.get(f)!r}"
                   for f, w in s["expect"].items() if f not in right]
        print(f"{s['name']}: {len(right)}/{len(s['expect'])} fields, {turns} turns")

    all_times.sort()
    pick = lambda q: all_times[round(q * (len(all_times) - 1))]  # noqa: E731
    accuracy = ok / total

    summary = {
        "scenarios": len(SCENARIOS), "fields": total, "field_accuracy": round(accuracy, 4),
        "fully_correct_reports": f"{perfect}/{len(SCENARIOS)}",
        "avg_turns": round(sum(all_turns) / len(all_turns), 2),
        "turn_p50_s": round(pick(0.5), 2), "turn_p95_s": round(pick(0.95), 2),
        "misses": misses,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(summary, indent=2, ensure_ascii=False))

    return 0 if accuracy >= args.min_accuracy else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-accuracy", type=float, default=0.0)
    parser.add_argument("--out", default="")
    raise SystemExit(asyncio.run(main(parser.parse_args())))
