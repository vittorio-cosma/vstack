---
name: ai-slop-review
description: Audits existing content in the codebase for AI filler phrases, buzzwords, and detectable AI writing patterns. Presents each finding one by one with full paragraph context, asks what to do (delete / keep / rewrite), and applies the change immediately. Use when the user says "review for AI slop", "audit the site", "scan for AI phrases", "find slop", "check for AI writing", "clean up AI language", or any variation of wanting to detect and remove AI-sounding copy from existing files.
---

# AI Slop Review

Scans the codebase for AI filler phrases and presents each finding interactively.
Works as a complement to `/ai-slop-write` — that skill governs new writing; this one cleans up existing content.

## Step 1 — Scan

Fork a subagent to search the codebase. **If the project's `CLAUDE.md` (or equivalent repo instructions) names which paths hold public-facing prose and which to exclude, use those globs — they override the defaults below.** This matters for non-webapp repos: a novel or docs project has its prose in `canon/`, `worldbuilding/`, `*.md` docs, and READMEs, not in `app/`. Otherwise default to:
- `app/**/*.tsx` and `app/**/*.ts` — page and component copy
- `content/**/*.mdx` and `content/**/*.md` — blog posts and landing pages
- `lib/**/*.ts` — any hardcoded copy strings

**What to look for** — phrases from `~/skills/ai-slop-write/references/banned-words.md`, plus these high-priority patterns that appear most often in website copy:

| Pattern | Why it's a flag |
|---|---|
| seamless / seamlessly | Top AI tell in marketing copy |
| robust (outside engineering) | Padding that says nothing |
| leverage (as verb) | Corporate filler |
| empower / empowering | Same |
| "The result is…" | AI closing formula |
| "Everything below is why…" | Pure filler bridge |
| "At its core…" | AI opener |
| "In today's [adjective] world/landscape…" | AI opener |
| "It's not just about X; it's about Y" | AI contrast formula |
| "We believe that…" | Weak assertion opener |
| "Dedicated to…" / "Committed to…" | Mission-statement boilerplate |
| "Designed to…" | Product-copy filler |
| game-changer / game-changing | Banned |
| paradigm shift | Banned |
| cutting-edge / groundbreaking | Banned |
| revolutionize / revolution (metaphorical) | Banned |
| "forefront of…" | PR boilerplate |
| "navigate the complexities…" | Banned figurative |
| "igniting a revolution" | Banned |
| "level the playing field" | Cliché |
| "data-driven" (as empty descriptor) | Overused |
| "actionable insights" | Empty |
| "unlock the power of…" | Banned |
| "streamline your…" | Banned |
| "tailor(ed) to your (unique) needs" | Banned |
| "comprehensive suite" | Banned |
| "competitive edge / competitive advantage" | Empty |

### Structural AI patterns (go beyond phrase matching)

These don't show up as exact strings but are equally strong AI tells. The subagent must read for these too:

**1. Standalone impact sentence (marketing slogan dropped into prose)**
A very short sentence (≤8 words) that follows a longer explanation and declares a punchy conclusion about the reader's situation. e.g. "You stay the bottleneck." / "This is the gap." / "The rest is noise." These read as marketing slogans, not prose. They should be deleted or merged into the surrounding sentence. Flag any isolated declarative sentence that is doing summary work the preceding text already did.

**2. "It's not A, it's B" overuse (binary contrast formula)**
The construct `"X is not A, it's B"` is fine once. More than once in the same article or section is an AI tell — it starts to feel like a writing tic. Count occurrences per article. Flag if it appears more than once, or if any single instance reads as a slogan rather than an earned point. Suggest rewording to prose ("X is not A — it's really just B" → "X reads as A but functions as B").

**3. Stark A/B closing contrast (punchline structure)**
Two sentences structured as: "The [people] who do X [positive outcome]. The [people] who don't [negative outcome]." This is a common AI closing punchline — punchy but overused and reads as a marketing stunt. Flag when it closes a section or article. Suggest softening with connective tissue: "The [people] who do this, will [outcome]. But the ones who don't, will [outcome]." — the commas and "But" turn a slogan into a sentence.

**4. Paratactic drumming (ad-copy cadence)**
Three or more short declarative sentences in a row at similar lengths, with no connective tissue between them: *"The launch was quiet. The team was small. Nobody had planned for growth."* Each hit lands at the same weight and spacing; it reads like ad copy, not prose. The tell survives punctuation — a semicolon joining two equal-length, equal-weight clauses is still symmetric and still reads as machine. Flag any run of three or more sentences under ~12 words with no subordinate or relative clause. Suggest merging with a conjunction or relative clause that carries the logical relationship between the thoughts.

**5. Empty restatement dressed as revelation**
A short, grave declaration that only repeats a point the passage already made: *"and that is the thing about change."* It mimics a payoff line and carries no new information. Flag any standalone sentence whose content is already established in the sentences above it. Suggest cutting the echo, or replacing it with a concrete consequence the reader hasn't seen yet.

**6. Throat-clearing bridge**
A sentence that announces upcoming content instead of delivering it: *"so it's worth knowing what this involves,"* *"there's a bit to unpack here,"* *"a few things come with that."* Pure filler sitting between two real sentences. Flag it and suggest deleting the bridge so the real content runs straight on.

**7. Word-soup causal clause**
A *because / which is why / so that* clause built from abstract nouns that explains nothing: *"The structure matters just as much, because it's what gives all of it meaning."* It has the shape of reasoning and no content. Flag any causal clause where neither side names something concrete; suggest rewriting so both sides are picturable, or cutting the clause entirely.

**8. Broken parallelism in a coordinated list**
Items joined by "and" or "or" that don't share a grammatical form: *"run the app on a server, as a service or inside a container"* ("as a service" and "inside a container" don't match the stem). Reads as a syntax slip, not prose. Flag it and suggest matching the forms so each member completes the stem on its own.

The subagent must return for each finding:
- File path and line number
- The **full surrounding paragraph** (not just the matching sentence) — minimum 3 sentences of context
- A short label for the flagged phrase

## Step 2 — Present findings one by one

For each finding, show the user:
1. The file and location (e.g. `content/blog/2024/foo.mdx:42`)
2. The full paragraph with the flagged phrase **in context**
3. A question with exactly two or three options:
   - **Delete it** — with a preview of what the text looks like without it
   - **Keep it** — when the phrase is specific enough to survive
   - **Rewrite it** — when neither delete nor keep is right; propose 3 alternative rewrites (labelled A / B / C), let the user pick one, then apply it immediately

Never show more than one finding at a time. Wait for the answer before moving to the next.

## Step 3 — Apply immediately

As soon as the user answers:
- **Delete**: make the edit, confirm in one line, move to the next finding
- **Keep**: acknowledge, move to the next finding
- **Rewrite**: present 3 alternatives (A / B / C); when the user picks one, apply it with `Edit`, confirm in one line, move on

Use `Edit` (not `Write`) to apply changes. Never batch edits — one at a time, in sync with the user's decisions.

### Fidelity — a rewrite must not invent or distort

This is the step where slop gets replaced by new wording, so it's also where fabrication sneaks in. Every one of the 3 alternatives you offer must obey these, no exceptions:

- **Never add content.** A rewrite cuts, merges, reorders, and plains-up wording. It never introduces a claim the original didn't make — no new parenthetical, no example, no clarifying gloss. Adding *"(this is caching, not storage; the original is gone…)"* to a sentence that never said it is fabrication even when it's true and fits well. If the text is unclear and you can't fix it without adding meaning, say so in the finding and let the user supply the fix.
- **Never soften an absolute.** If the source says *everyone, always, never, no one, every,* keep it exactly. Do not drift it to "almost everyone," "most," "nearly always," "roughly," "often." The universal is often load-bearing — the one exception may be the main case or the whole point — so changing it is both a meaning change and an error you can't justify.
- **Preserve proper nouns and canonical terms verbatim.** Don't rename a thing or swap a canonical term for a synonym in the name of smoother prose. A "workspace" stays a "workspace".
- **When unsure, cut rather than invent.** Deleting slop is always safe. Inventing to fill the hole it leaves is never safe. If a clause says nothing and you can't replace it truthfully, the honest rewrite is the shorter one.

## Rules

- Always show the full paragraph, not just the offending sentence. Seeing one sentence without context leads to wrong decisions.
- If the same phrase appears in multiple files, treat each occurrence as a separate finding — the user may decide differently per context.
- Skip code logic, variable names, comments, and import statements — only flag user-visible copy.
- Blog posts from 2020–2022 often have an older voice. Flag them but note the year so the user can calibrate.
- Always generate the 3 rewrite alternatives yourself — never ask the user to supply the replacement text.
- Don't batch the scan and the review. Scan first (fork a subagent), wait for results, then start the one-by-one review.
- When all findings are done, give a short summary: how many found, how many deleted, how many rewritten, how many kept.
