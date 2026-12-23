---
name: ui-review
description: "Keep-building UI chain for ongoing development after a visual direction has been established via /design-shotgun. Use for any new screen, section, or element that extends an existing design system. Skips brief-gathering and HTML prototypes — reads approved.json + MASTER.md as baseline, runs targeted UX/consistency checks, maps components, then goes straight to /ui-build BUILD mode."
---

# UI Review

Lightweight build chain for extending established UI. The visual direction is already decided — this skill enforces consistency and quality without re-exploring.

**When to use:** Any new screen, section, or element added after `/design-shotgun` has run.
**When NOT to use:** Starting a genuinely new visual territory → use `/design-shotgun` instead.

---

## Step 0: Load context — gate on established direction

```bash
SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")
SLUG="${SLUG:-unknown}"
_APPROVED=$(find ~/.gstack/projects/$SLUG/designs/ -name "approved.json" -maxdepth 3 2>/dev/null | sort -r | head -1)
[ -n "$_APPROVED" ] && echo "DIRECTION: $_APPROVED" || echo "NO_DIRECTION"
cat design-system/*/MASTER.md 2>/dev/null | head -80 || echo "NO_MASTER"
ls components/ui/ 2>/dev/null | head -30 || echo "NO_COMPONENTS"
```

If `NO_DIRECTION` or `NO_MASTER`: stop and say — "No established direction found. Run `/design-shotgun` first to choose a visual direction, then come back here to keep building."

If found: read `$_APPROVED` and summarise the chosen direction in one line (option, font, key decisions).

---

## Step 1: One focused question

Ask once — no second round:

> "Based on [direction summary], what are we adding?
> 1. What is it? (screen / section / component — be specific: e.g. 'approval inbox page', 'pricing table section', 'notification badge')
> 2. Job-to-be-done in one sentence
> 3. Does it animate? (yes / no / maybe)"

Answer 3 with "no" if the user is unsure — animation is added only when it serves the element.

---

## Step 2: Targeted UX query → invoke `/ui-ux-pro-max`

**Use the Skill tool to invoke `/ui-ux-pro-max` now.**

Do NOT use `--design-system` — the design system already exists. Run a targeted `--domain` query matched to what's being built:

| Element type | Domain query |
|---|---|
| Page / full screen | `--domain ux` — layout, hierarchy, empty states, loading |
| Data table / list | `--domain ux` — density, sort, empty state, pagination |
| Form / input | `--domain ux` — validation, labels, error placement |
| Chart / data viz | `--domain chart` — chart type, legend, accessible colours |
| Navigation | `--domain ux` — nav hierarchy, predictable back, deep links |
| Animation | `--domain gsap` — motion preset matched to the element's energy level |
| Icon usage | `--domain icons` — outline vs filled, sizing, SVG vs icon set |

Extract: the 2–3 rules most relevant to what's being built. Ignore everything else.

---

## Step 3: Consistency gate → apply `/frontend-design`

**Read `~/skills/frontend-design/SKILL.md` and apply its instructions directly** (do not use the Skill tool — doing so triggers `frontend-design@claude-plugins-official` to be installed on every run).

The question is different here. Do not re-explore. Ask it:

> "We are extending an existing design: [one-line direction summary from approved.json]. We are adding [element description from Step 1]. Does this new element fit the established direction, or is it diverging? Name one thing that would make it feel consistent and one thing that would make it feel out of place."

Use the output to constrain Step 5 — what to avoid, what to lean into.

---

## Step 4: Component mapping → invoke `/shadcn-ui`

**Use the Skill tool to invoke `/shadcn-ui` now.**

For each interactive part of the element:
- Check what's already installed: `ls components/ui/`
- Map to the right shadcn component + variant
- List only the `npx shadcn@latest add <component>` calls that are actually missing
- Flag any patterns that should NOT use shadcn (static containers, decorative elements)

---

## Step 5 (conditional): Animation plan

Only run if the user said yes (or maybe) to animation in Step 1.

If animating on load / entrance → **invoke `/gsap-core`.**
If animating on scroll / reveal → **invoke `/gsap-scrolltrigger`.**
If both → invoke both, in that order.

For static elements: skip this step entirely.

Animation rules (non-negotiable):
- `useGSAP()` from `@gsap/react` — never `useEffect` for GSAP
- `gsap.matchMedia()` with `prefers-reduced-motion: no-preference` guard — always
- `once: true` on every ScrollTrigger entrance
- Duration limits: hero entrance ≤900ms, scroll reveals ≤700ms, micro-interactions ≤200ms

---

## Step 6: Build → invoke `/ui-build` (BUILD mode)

**Use the Skill tool to invoke `/ui-build` now (BUILD mode).**

Pass:
- The element description from Step 1
- The UX rules from Step 2 (2–3 targeted rules)
- The consistency constraints from Step 3 (fit / avoid)
- The shadcn component list from Step 4
- The animation spec from Step 5 (if applicable)
- Brand constraints: read from MASTER.md (tokens, logo paths, brand facts)

`/ui-build` will present a build plan before writing any code. Do not skip the plan confirmation step.

---

## Rules

- **Never run `--design-system`** on `/ui-ux-pro-max` — the system already exists. Targeted `--domain` queries only.
- **Never generate HTML prototypes** — BUILD mode only. Direction is already chosen.
- **Gate on approved.json + MASTER.md** — if neither exists, redirect to `/design-shotgun`.
- **One question round** — ask once in Step 1, then proceed. No second brief-gathering round.
- **Skip Steps 4 and 5 selectively** — `/shadcn-ui` only for interactive elements, GSAP steps only if animating.
- **Always present a build plan** before `/ui-build` writes any code. Never one-shot code.
- **Brand tokens are locked** — use the ones in `MASTER.md`. Never offer as a choice.
