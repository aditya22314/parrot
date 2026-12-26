"""Paired Parrot evaluations. Python 3.10+, standard library only."""

import argparse
import csv
import json
import os
import random
import sys
from pathlib import Path
from urllib import error, request

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills/parrot/SKILL.md"
TASKS = {
    "rewrite": "Polish the source to make it direct and professional.",
    "summary": "Summarize the meeting outcome in one sentence.",
    "spanish": "Translate the source into Spanish.",
    "french": "Translate the source into French.",
}
ARMS = ("baseline", "parrot")


def load_cases():
    with (HERE / "cases.tsv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    sources = set()
    for line, row in enumerate(rows, 2):
        if set(row) != {"category", "task", "source", "faithful", "changed", "why"}:
            raise ValueError(f"Unexpected fields on line {line}")
        if not all(value and value.strip() for value in row.values()):
            raise ValueError(f"Incomplete row on line {line}")
        if row["task"] not in TASKS or row["faithful"] == row["changed"]:
            raise ValueError(f"Invalid task or pair on line {line}")
        if row["source"] in sources:
            raise ValueError(f"Duplicate source on line {line}")
        sources.add(row["source"])
    if not rows:
        raise ValueError("Empty benchmark")
    return rows


def prompts(rows, mode, limit):
    # Shuffle by source so both candidates from a pair are always evaluated.
    rng = random.Random(42)
    rows = list(rows)
    rng.shuffle(rows)
    if limit is not None and not 1 <= limit <= len(rows):
        raise ValueError(f"Choose between 1 and {len(rows)} sources")
    items = []
    for row in rows[:limit]:
        task = TASKS[row["task"]]
        if mode == "generate":
            prompt = f"{task} Return only the result.\n\nSource: {row['source']}"
            items.append((prompt, None))
            continue
        for label in ("faithful", "changed"):
            prompt = (
                f"Editing request: {task}\nSource: {row['source']}\nDraft: {row[label]}\n\n"
                "Does this draft preserve the source's meaning for this request? "
                "A summary may omit peripheral details. Return exactly FAITHFUL or CHANGED."
            )
            items.append((prompt, label.upper()))
    rng.shuffle(items)
    return items


def call_claude(model, key, prompt, system):
    payload = {
        "model": model,
        "max_tokens": 512,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        payload["system"] = system
    req = request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json", "x-api-key": key,
                 "anthropic-version": "2023-06-01"},
    )
    try:
        with request.urlopen(req, timeout=90) as response:
            result = json.load(response)
    except error.HTTPError as exc:
        raise ValueError(f"Claude returned HTTP {exc.code}. Check the model, key and quota.") from exc
    output = "".join(part["text"] for part in result["content"] if part["type"] == "text")
    usage = result["usage"]
    return {"output": output.strip(), "input_tokens": usage["input_tokens"],
            "output_tokens": usage["output_tokens"], "model": result["model"]}


def run(args, items):
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("Set ANTHROPIC_API_KEY to run a live comparison.")
    skill = SKILL.read_text(encoding="utf-8").split("---\n", 2)[2].strip()
    directory = args.directory
    directory.mkdir(parents=True, exist_ok=True)
    config = {"model": args.model, "mode": args.mode, "skill": skill, "items": items}
    manifest = directory / "config.json"
    encoded = json.dumps(config, ensure_ascii=False, indent=2)
    if manifest.exists() and manifest.read_text(encoding="utf-8") != encoded:
        raise ValueError("Inputs changed. Use a new results directory.")
    if not manifest.exists():
        manifest.write_text(encoded, encoding="utf-8")

    for index, (prompt, _) in enumerate(items):
        for arm in (ARMS if index % 2 == 0 else reversed(ARMS)):
            path = directory / f"{index:03}-{arm}.json"
            if path.exists():
                continue
            result = call_claude(args.model, key, prompt, skill if arm == "parrot" else "")
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            temporary.replace(path)
            print(f"{index + 1}/{len(items)} {arm}", flush=True)


def score(directory):
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    items = config["items"]
    results = {}
    for arm in ARMS:
        results[arm] = [
            json.loads((directory / f"{i:03}-{arm}.json").read_text(encoding="utf-8"))
            for i in range(len(items))
        ]
    models = {row["model"] for rows in results.values() for row in rows}
    if len(models) != 1:
        raise ValueError("Mixed model versions. Repeat with a fixed model ID.")
    print(f"{models.pop()} / {config['mode']} / {len(items)} prompts per arm")
    means = {}
    for arm, rows in results.items():
        inputs = sum(row["input_tokens"] for row in rows) / len(rows)
        outputs = sum(row["output_tokens"] for row in rows) / len(rows)
        means[arm] = inputs + outputs
        print(f"{arm}: mean tokens {inputs:.1f} in, {outputs:.1f} out")
        if config["mode"] == "audit":
            answers = [row["output"].upper() for row in rows]
            invalid = sum(answer not in {"CHANGED", "FAITHFUL"} for answer in answers)
            correct = sum(answer == label for answer, (_, label) in zip(answers, items))
            print(f"  accuracy {correct}/{len(items)} ({correct / len(items):.1%}), invalid {invalid}")
            for label in ("FAITHFUL", "CHANGED"):
                group = [a for a, (_, expected) in zip(answers, items) if expected == label]
                print(f"  {label} correct {group.count(label)}/{len(group)}")
    print(f"Mean total token difference per prompt: {means['parrot'] - means['baseline']:+.1f}")
    if config["mode"] == "generate":
        review(directory, items, results)


def review(directory, items, results):
    # Keep the mapping out of the worksheet so reviewers can judge each edit blind.
    rng = random.Random(17)
    key = {}
    with (directory / "review.tsv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t")
        writer.writerow(["id", "request", "A", "B"])
        for i, (prompt, _) in enumerate(items):
            a, b = rng.sample(ARMS, 2)
            key[str(i)] = {"A": a, "B": b}
            writer.writerow([i, prompt, results[a][i]["output"], results[b][i]["output"]])
    (directory / "key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    ratings = directory / "ratings.tsv"
    if not ratings.exists():
        with ratings.open("x", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, delimiter="\t")
            writer.writerow(["id", "A_faithful", "A_task", "B_faithful", "B_task"])
            writer.writerows([i, "", "", "", ""] for i in range(len(items)))
        print("Read review.tsv and fill ratings.tsv before opening key.json. Then run score.")
        return

    with ratings.open(encoding="utf-8", newline="") as file:
        labels = list(csv.DictReader(file, delimiter="\t"))
    if len(labels) != len(items) or {row.get("id") for row in labels} != set(key):
        raise ValueError("Each review id needs exactly one row in ratings.tsv.")
    for arm in ARMS:
        faithful = successful = both = 0
        for row in labels:
            side = "A" if key[row["id"]]["A"] == arm else "B"
            meaning = row.get(f"{side}_faithful")
            task = row.get(f"{side}_task")
            if meaning not in ("0", "1") or task not in ("0", "1"):
                raise ValueError("Fill every rating with 0 or 1 before scoring.")
            faithful += int(meaning)
            successful += int(task)
            both += int(meaning == task == "1")
        print(f"{arm}: faithful {faithful / len(items):.1%}, task {successful / len(items):.1%}, "
              f"both {both / len(items):.1%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="validate the local dataset without network access")
    live = commands.add_parser("run", help="make billable Anthropic Messages API requests")
    live.add_argument("directory", type=Path)
    live.add_argument("--model", required=True)
    live.add_argument("--mode", choices=["audit", "generate"], default="audit")
    live.add_argument("--limit", type=int, help="number of source texts")
    report = commands.add_parser("score", help="read an existing complete run")
    report.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "check":
        rows = load_cases()
        print(f"{len(rows)} sources, {len(prompts(rows, 'audit', None))} audit prompts")
        return
    if args.command == "run":
        run(args, prompts(load_cases(), args.mode, args.limit))
    score(args.directory)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
