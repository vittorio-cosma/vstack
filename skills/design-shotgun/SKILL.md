---
name: design-shotgun
description: "Full design exploration workflow. Gathers brief, calls /ui-ux-pro-max (design intelligence), /digital-marketer-growth (conversion angles), /frontend-design (aesthetic quality gate), /ui-build DESIGN mode (4 HTML prototypes), /shadcn-ui (component mapping), /gsap-core + /gsap-scrolltrigger (animation plan). Use when exploring visual directions for a screen or page."
---

# Design Shotgun

Full design exploration workflow. Calls all design sub-skills in sequence — never generates code directly.

## Step 0: Read project context

```bash
cat design-system/*/MASTER.md 2>/dev/null | head -120 || echo "NO_MASTER"
ls components/ui/ 2>/dev/null | head -30 || echo "NO_COMPONENTS"
ls public/brand/ 2>/dev/null || echo "NO_BRAND"
SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")
_PREV=$(find ~/.gstack/projects/${SLUG:-unknown}/designs/ -name "approved.json" -maxdepth 3 2>/dev/null | sort -r | head -3)
[ -n "$_PREV" ] && echo "PREVIOUS_SESSIONS:" && echo "$_PREV" || echo "NO_PREVIOUS_SESSIONS"
```

If `PREVIOUS_SESSIONS` found: read each `approved.json`, summarise past choices, then ask:
- A) Revisit — refine an approved direction
- B) New exploration — fresh brief

If `NO_PREVIOUS_SESSIONS`: say "This is /design-shotgun — I'll gather your brief, run design + conversion intelligence, then generate 4 HTML prototypes for you to choose from."

## Step 1: Gather the brief

Ask (one question covering all gaps). Pre-fill what you already know from MASTER.md and the codebase:

> "Here's what I know: [pre-filled context]. Tell me:
> 1. Which screen or page? (e.g. homepage, contact, pricing, dashboard section)
> 2. Primary user and job-to-be-done in one sentence
> 3. Any visual direction already decided? (or leave blank to let the design intelligence guide it)
> 4. How many directions to explore? (default: 4)"

Two rounds of context gathering max, then proceed with stated assumptions.

## Step 2: UX design intelligence → invoke `/ui-ux-pro-max`

**Use the Skill tool to invoke `/ui-ux-pro-max` now.**

Pass: the product type and keywords from the brief. Run with `--design-system` flag.

Extract from the output:
- Recommended style and layout pattern for this product/audience
- Font pairings suited to the brief
- Anti-patterns to avoid for this type of page
- GSAP motion preset (attach `--motion` flag matching the energy: 1–3 subtle, 4–7 standard, 8–10 complex)

Use this to constrain and inform the design concepts in Step 4.

## Step 3: Conversion & messaging intelligence → invoke `/digital-marketer-growth`

**Use the Skill tool to invoke `/digital-marketer-growth` now.**

Ask it to define the conversion architecture for this page:
- Primary conversion goal (book a call, sign up, download, read on)
- CTA hierarchy: primary CTA text, secondary option
- Above-the-fold required: headline, subhead, primary CTA
- Messaging stack: headline → 3 value bullets → proof element → CTA
- Social proof type and placement (testimonial, logo row, stat, case study)
- Single most common exit reason and how the design should prevent it

Use this output to define the information architecture (what goes where) for all 4 directions.

## Step 4: Generate 4 design concepts

### Step 4a: Aesthetic quality gate → apply `/frontend-design`

**Read `~/skills/frontend-design/SKILL.md` and apply its instructions directly** (do not use the Skill tool — doing so triggers `frontend-design@claude-plugins-official` to be installed on every run).

Ask it to: given this brief and the ui-ux-pro-max recommendations, flag which common AI design defaults to avoid for this specific brief, and name the single signature element that would make this design unmistakably right for this client. Use its two-pass discipline — brainstorm first, then critique before committing.

Use the output to bias the 4 concepts away from generic defaults and toward something distinctive to this brief.

### Step 4b: Write the 4 concepts

Present 4 distinct directions. Each must differ on at least two axes:

| Option | Layout | Visual weight | Hero treatment |
|--------|--------|---------------|----------------|
| A | Split-screen (50/50 text + asset) | Dense, information-rich | Asset-led (photo / diagram) |
| B | Centered, generous whitespace | Airy, editorial | Type-led (large headline) |
| C | Edge-to-edge sections, full-bleed | Bold, graphic | Diagram or data-flow |
| D | Asymmetric grid | Structured, systematic | Mixed (text + floating card) |

For each concept write: name + one-line visual description + how it applies the ui-ux-pro-max recommendation + how it implements the conversion architecture from Step 3 + what makes it pass the /frontend-design distinctiveness check.

**Brand tokens are non-negotiable:**
- Colors and logo files: exactly as listed in the project's `MASTER.md`. Never typeset the logo as text.
- Brand facts (founding year, names, claims): copy them from the project, never guess.

Confirm concepts with the user before building prototypes. Max 2 revision rounds.

## Step 5: HTML prototypes → invoke `/ui-build` (DESIGN mode)

**Use the Skill tool to invoke `/ui-build` now (DESIGN mode).**

Pass to `/ui-build`:
- The 4 approved concepts from Step 4
- The design brief
- The ui-ux-pro-max recommendations (style, fonts, anti-patterns)
- The conversion architecture (headline, CTA placement, proof position) from Step 3
- Brand constraints from MASTER.md

`/ui-build` will generate 4 standalone HTML prototypes and open them. **Wait for the user to pick a direction before continuing.**

## Step 6: shadcn component mapping → invoke `/shadcn-ui`

After a direction is chosen, **use the Skill tool to invoke `/shadcn-ui` now.**

For each interactive section in the chosen prototype, map it to the right shadcn/ui component:
- Return the component name and variant to use
- List `npx shadcn@latest add <component>` for anything not yet in `components/ui/`
- Flag patterns that should NOT use shadcn (static layout containers, decorative SVGs)

## Step 7: Animation plan → invoke `/gsap-core`

**Use the Skill tool to invoke `/gsap-core` now.**

For each element that animates, specify:
- Tween type: `gsap.from()` / `gsap.to()` / `gsap.fromTo()`
- Properties: transform aliases (x, y, autoAlpha, scale — not opacity/top/left)
- Ease: `power2.out` (standard) or `power3.out` (stronger)
- Duration limits: hero entrance ≤900ms, scroll reveals ≤700ms, micro-interactions ≤200ms
- Stagger if multiple elements animate together

All animations must use `useGSAP()` from `@gsap/react` and `gsap.matchMedia()` with `prefers-reduced-motion: no-preference` guard.

## Step 8: Scroll animation plan → invoke `/gsap-scrolltrigger`

**Use the Skill tool to invoke `/gsap-scrolltrigger` now.**

For each section that reveals on scroll:
- `trigger`, `start`, `end` values
- `once: true` — never re-animate on scroll back
- `toggleActions` (discrete) or `scrub` (progress-linked) — not both on the same trigger

Output a complete scroll animation spec ready to hand to `/ui-build` BUILD mode.

## Step 9: Save approved direction

```bash
SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")
_OUT=~/.gstack/projects/${SLUG:-unknown}/designs/$(date +%Y%m%d-%H%M)
mkdir -p "$_OUT"
```

Write to `$_OUT/approved.json`:
```json
{
  "chosen": "<A|B|C|D>",
  "screen": "<screen-name>",
  "brief": "<one-line brief>",
  "font_pair": "<display / body>",
  "shadcn_components": ["<list>"],
  "animation_plan": "<summary>",
  "conversion_architecture": "<headline / CTA / proof summary>",
  "timestamp": "<ISO date>"
}
```

Report: "Direction locked. Run `/plan-design-review` to review the plan before building, or `/ui-build` in BUILD mode to implement directly."

## Rules

- **Always run all the sub-skill steps in order** (Steps 2, 3, 4a, 5, 6, 7, 8). Never skip any. Step 4a reads the skill file directly; all others use the Skill tool.
- Never write Next.js or production code from this skill. All code comes from `/ui-build`.
- Brand tokens are locked. Never offer color or logo as a choice.
- Ask questions before generating anything. Never one-shot.
- Two rounds of context gathering max — then proceed with stated assumptions.
