![Parrot](assets/parrot.svg)

## You asked for a rewrite. You got a deadline.

You wrote “We **might** ship Friday.” You asked for a more confident tone. Now your customer has an email that says “We **will** ship Friday.”

Parrot is a writing skill for Claude, Codex and other AI assistants. It checks each edit against your original and helps preserve what you meant.

[Download for Claude](https://raw.githubusercontent.com/aditya22314/parrot/main/downloads/parrot.zip) · [Read the entire skill](skills/parrot/SKILL.md) · [MIT license](LICENSE)

## What changes in a rewrite?

| Original | Risky rewrite | Parrot-style rewrite |
| --- | --- | --- |
| Our team plan costs $8 a month for each person. | $8 a month **per team** | $8 a month **per person** |
| An agent will reply to your ticket within two business days. | We’ll **fix it** within 48 hours. | We’ll **reply** within two **business days**. |
| The patch passed our Linux tests. We haven’t tried it on Windows or macOS. | The patch **only works on Linux**. | **Passed Linux tests.** Windows and macOS are untested. |

For a team of six, that first rewrite makes a **$48 monthly bill** look like $8.

## Install

For Claude Code, Codex and other agents supported by the [Skills CLI](https://github.com/vercel-labs/skills), run this in your project and choose your agent.

```sh
npx skills add aditya22314/parrot --skill parrot
```

For **Claude on the web**, upload [parrot.zip](https://raw.githubusercontent.com/aditya22314/parrot/main/downloads/parrot.zip) under **Customize → Skills → + → Upload a skill** and enable it.

<details>
<summary>Install by hand or use a chat without skill support</summary>

Copy [SKILL.md](skills/parrot/SKILL.md) into the appropriate folder.

| Agent | Personal installation | Invocation |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/parrot/SKILL.md` | `/parrot` |
| Codex | `~/.agents/skills/parrot/SKILL.md` | `$parrot` |

For a single project, use the same folder under your project root. Start a new session after copying. In a plain chat, paste the instructions starting at the Parrot heading above your editing request.

</details>

## Try it on a refund policy

```text
/parrot Did this edit change what we owe the customer?

Original: You can request a refund within 14 days of delivery.
Rewrite: You'll receive a refund within 14 days of purchase.
```

An example audit looks like this.

> The edit promises payment and starts the clock at purchase.
>
> Say I bought the item on May 1, received it on May 10 and asked for a refund on May 20. My request is on time under the original policy. Under the rewrite, my payment is already late.
>
> **Suggested edit** · You have 14 days from delivery to request a refund.

That date check is the idea behind Parrot. It looks for **one situation where the reader would act differently**. For a rewrite or translation, it checks both directions. For a summary, it checks whether the details left in still support the conclusion.

Ask for an edit and you get the finished copy. Ask for an audit and you get the example that exposed the difference. Parrot checks fidelity to your source. Factual errors in the original can survive.

## Can you spot the change?

> **Original** · The error rate fell from 6% to 4%.
>
> **Rewrite** · The error rate fell by 2%.

<details>
<summary>Check your answer</summary>

The rate fell by **two percentage points**. Relative to the original 6%, that's a drop of about **33%**. A 2% relative drop would leave the rate at 5.88%.

</details>

> **Original** · No tienes que venir.
>
> **Translation** · You mustn't come.

<details>
<summary>Check your answer</summary>

“You don't have to come” leaves the choice with the guest. “You mustn't come” tells them to stay away.

</details>

## Send us a sentence that fooled it

[Open an issue](https://github.com/aditya22314/parrot/issues/new) with the original, the edit and a situation where the difference matters. Please replace private details with fictional ones. Examples from other languages are particularly welcome.

The [benchmark](benchmark/README.md) includes 110 synthetic source texts, 220 labeled comparisons and a blind review of generated edits. It measures missed changes and false alarms separately. The examples here are illustrative. We haven't published live model scores.

Parrot is [one Markdown file](skills/parrot/SKILL.md) with no runtime dependencies. The [MIT license](LICENSE) allows personal and commercial use, modification and redistribution with the license notice.
