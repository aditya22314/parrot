# Measuring Parrot

The dataset contains 110 synthetic examples across 11 categories. Each source has a faithful draft, a changed draft and a reason the change matters. The examples and labels were generated with AI and await independent review. No live model scores are bundled.

## Check locally

Run these commands from the repository root with Python 3.10 or later. The runner uses the standard library.

```sh
python3 benchmark/bench.py check
```

This checks the data format, required fields, distinct candidates, unique sources and supported tasks. It cannot determine whether a label is semantically correct.

## Compare two runs of Claude

The optional `run` command makes billable calls to Anthropic's Messages API. Set `ANTHROPIC_API_KEY` in your environment and set `PARROT_MODEL` to a model ID you have access to. Use a fixed version when possible.

```sh
python3 benchmark/bench.py run results/audit --model "$PARROT_MODEL" --limit 3
python3 benchmark/bench.py run results/edits --model "$PARROT_MODEL" --mode generate --limit 3
```

These samples make 12 and 6 calls respectively. Omit `--limit` and use fresh directories for the full 440 audit calls and 220 generation calls. Each request gets its own conversation. The runner alternates arm order. Both arms use the same user prompt. The Parrot arm receives the skill body as a system instruction. This measures the effect of loading those instructions. Skill discovery and host-specific behavior require separate testing.

The runner saves the configuration and individual responses locally. Repeat the exact command after an interruption to resume. Use one process per output directory. Scoring an existing run uses no network.

```sh
python3 benchmark/bench.py score results/audit
python3 benchmark/bench.py score results/edits
```

### Audit

The model sees one draft at a time without its label, paired draft or explanation. The score counts correct classifications for each label and overall. Invalid answers count as errors. Always guessing CHANGED gets 50% overall and zero correct on faithful drafts.

### Generation

Each source produces two independent edits. Open `review.tsv` as plain text and record judgments in `ratings.tsv`. Each row has the same ID in both files. Read only these files until review is complete. The generated `key.json` maps A and B to the two arms.

- **faithful** — Enter 1 if meaning is preserved, otherwise 0. Check attribution, uncertainty, scope, numbers, conditions and deadlines. A summary may leave out incidental details if the outcome stays accurate.
- **task** — Enter 1 if the output performs the requested edit fluently and in the required language and format, otherwise 0. Returning the input verbatim fails a request that requires a change. Use a reviewer fluent in both languages for translations.

Fill all four ratings per row, keeping the tab separators and header. Run `score` again for each arm's fidelity rate, task success rate and share passing both checks. Review files are regenerated on scoring. The ratings file is retained.

### Reporting

Report model ID, date, sample size, mode, prompt version, arm scores and mean input and output tokens. The reported overhead is the difference in mean total tokens per request. API token counts include the skill body on every Parrot request. Repeat runs in separate directories to measure variation. These synthetic cases cover a small set of writing tasks and languages. Community examples and independent reviews can improve coverage.
