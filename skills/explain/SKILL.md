---
name: explain
description: "Rewrites the last reply or pasted text as a very short TL;DR in ISO 24495-1:2023 plain language, with the process flow and any decisions needed. Use when the user asks for a jargon-free recap, a plain-English summary, or to 'explain that simply' — typically right after a dense or technical answer. Read-only; changes no code."
---

# Explain (plain language + decisions)

## Goal

Help a **non-developer** understand **what was just said** (or what they pasted) without assuming technical background. Emphasise **how things flow**—steps, hand-offs, and choices—so they can **make a decision**.

## What to explain

1. **Default source**: The assistant’s **immediately previous message** in this chat (code blocks count as part of that message—summarise behaviour and flow, not line-by-line syntax).
2. **If the user pasted text** (or quoted a chunk): Treat **that paste** as the primary source; still use prior context only if needed to disambiguate.

If neither exists, ask them to paste what they want explained or point to the message.

## Plain language standard (ISO 24495-1:2023)

Apply the standard's four principles:

1. **Relevant**: include only what this reader needs to understand or decide. Cut the rest.
2. **Findable**: put the main point first, and any decision where it is easy to spot.
3. **Understandable**: familiar words, short sentences, active voice, one idea per sentence.
4. **Usable**: the reader can act or decide after one read.

Apply it silently; do not mention the standard in the answer.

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

## What to skip or minimise

- File paths, function names, and library names unless the user needs them to coordinate with someone else (then list them in a small “for your developer” footnote).
- Code dumps—describe **what the code achieves** in process terms instead.

## Output shape (TL;DR, in plain text, not Markdown)

Make it **as short as possible** without losing the main point, a decision, or a serious risk. Aim for under 100 words, however long the source is. Go longer only if the user asks for more detail, or if cutting would mislead.

1. **The main point** (always): one or two sentences on what is happening and why it matters.
2. **How it works** (only if the flow helps): up to three numbered lines, “when X, then Y”. Describe the process, not the implementation.
3. **Decision for you** (always): each choice in one line with its main trade-off, and your recommendation if the source supports one. If there is none, say “No decision needed.”

Leave out any optional part that adds nothing. Do not add an introduction, a recap, or a closing offer. Before sending, delete every sentence the reader would not miss.
