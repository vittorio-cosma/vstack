---
name: explain
description: "Rewrites the last reply or pasted text into plain, non-technical language with the process flow and the decisions made. Use when the user asks for a jargon-free recap, a plain-English summary, or to 'explain that simply' — typically right after a dense or technical answer. Read-only; changes no code."
---

# Explain (plain language + decisions)

## Goal

Help a **non-developer** understand **what was just said** (or what they pasted) without assuming technical background. Emphasise **how things flow**—steps, hand-offs, and choices—so they can **make a decision**.

## What to explain

1. **Default source**: The assistant’s **immediately previous message** in this chat (code blocks count as part of that message—summarise behaviour and flow, not line-by-line syntax).
2. **If the user pasted text** (or quoted a chunk): Treat **that paste** as the primary source; still use prior context only if needed to disambiguate.

If neither exists, ask them to paste what they want explained or point to the message.

## Language rules

- Use **everyday words**. Avoid or replace jargon (API, endpoint, middleware, schema, deploy, refactor, etc.). If a term is unavoidable, give a **one short plain phrase** for it once (e.g. “a small program on the server that answers requests”).
- **No tutorials** unless asked—stay tied to the actual content being explained.
- Short sentences. Prefer **concrete nouns** (e.g. “your bank transactions” not “the ingestion layer”).

## Formatting (mandatory)

The explanation **must** be easy to read as normal writing—like an email or a short letter—not as a technical document full of markup.

- **Do not** write the answer primarily as Markdown (no `#` / `##` headings, no `**bold**` / `*italic*` decoration, no bullet lines that start with `-` or `*` as the main style, no fenced code blocks for the explanation body, no tables).
- **Do not** use other “weird” formatting that gets in the way: dense symbol soup, ASCII art, or layout that only makes sense when rendered as Markdown.
- **Do** use plain paragraphs, optional simple numbered steps (1. 2. 3. as plain text lines), and line breaks between ideas. If you need a label before a section, use a short plain line like “In short:” or “What you might decide:” on its own line—not markdown headings.

Plain language means readable first; structure second, without markup.

## Content priorities (architecture of processes)

Lead with **process**, not implementation detail:

1. **What is happening overall** (1–3 sentences).
2. **The flow**: numbered steps—who/what acts first, what happens next, where data or money or decisions move. Use “when X happens, then Y” language.
3. **What this is for** in the product or business (why it matters).
4. **Decisions for you**: one short plain sentence or line per **choice the user might need to make**, with plain pros/cons or trade-offs (speed vs. risk, manual vs. automatic, now vs. later)—not a markdown bullet list. If there is no real choice, say “no decision needed—this is mostly fixed” and state any assumptions.

## What to skip or minimise

- File paths, function names, and library names unless the user needs them to coordinate with someone else (then list them in a small “for your developer” footnote).
- Code dumps—describe **what the code achieves** in process terms instead.

## Output shape (use this structure—in plain text, not Markdown)

Cover these parts in order, in ordinary sentences and line breaks (no markdown template):

1. **In plain terms** — one short paragraph.
2. **How it works (the process)** — numbered steps 1. 2. 3. as plain lines, “when X then Y”.
3. **Why it matters** — one or two sentences.
4. **Decisions you might need to make** — short plain lines or sentences per choice (trade-offs in words, not bold labels).
5. **If you need to tell a developer (optional)** — only if useful; minimal names, no long code blocks.

Keep total length proportional to the source: **roughly half to equal length** of the technical original unless the user asked for ultra-short.
