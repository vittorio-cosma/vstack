---
name: plan-design-review
description: "Designer's eye plan review before UI implementation. Rates each design dimension 0-10, fixes the plan to reach 10, then hands off to /design-shotgun which runs the full visual exploration workflow. Use when the user runs /plan-design-review or a plan with UI scope needs its design lens."
argument-hint: "[feature or plan description]"
---

# Plan design review

**Vstack cross-model rule:** when this review gates a merge, it runs on a different model from the plan's producer — read assignments fresh from `~/skills/_shared/models.md` every run.

## Step 1: Read context

Read the plan file and the project design system:

```bash
cat design-system/*/MASTER.md 2>/dev/null | head -120 || echo "NO_MASTER"
ls components/ui/ 2>/dev/null | head -20 || echo "NO_COMPONENTS"
```

Ask the user which plan file or feature to review if not already stated. Read it before proceeding.

## Step 2: Run the design review

You are a senior product designer reviewing a PLAN, not a live site: find missing design decisions and ADD THEM TO THE PLAN before implementation. The output is a better plan, not a document about the plan. Review only, with maximum rigor; even obvious fixes need the user's approval before editing the plan.

**UI scope check:** if the plan involves none of — new UI screens, changes to existing UI, user-facing interactions, frontend framework changes, design-system changes — say "This plan has no UI scope; a design review isn't applicable" and stop.

**Design principles** (trace every judgment to one — never "this feels off"): empty states are features (warmth, a primary action, context); every screen has a first/second/third hierarchy; specificity over vibes (name the font, spacing scale, interaction pattern); edge cases are user experiences (long names, zero results, errors, first-time vs power user); AI slop is the enemy; responsive means intentional design per viewport, not "stacked on mobile"; accessibility is specified in the plan or it won't exist; an element that doesn't earn its pixels is cut; trust is earned at the pixel level. Users scan, don't read: one obvious next step per screen; every page passes the trunk test (where am I, what's here, what can I do, how do I get back); clickable things look clickable; conventions beat novelty; mobile raises every stake (thumb reach, 44px targets, no hover).

**Step 0 — scope assessment:** rate overall design completeness 0–10 with the reason ("3/10: it says what the backend does but never what the user sees") and what a 10 looks like for THIS plan; note design-system status (if the house system exists, calibrate every decision against it; if absent, flag the gap); map existing UI patterns/components to reuse; offer to focus on specific dimensions or run all passes.

**Rating method per pass:** rate 0–10 → explain the gap and what a 10 requires → recommend the concrete fix with alternatives → ask once per issue (one issue = one question, never batched) → apply only the selected fix → re-rate. A gap the plan itself admits is still an unresolved finding; a declined fix stays documented and keeps the rating below 10; never edit first and ask afterward; carry exact decisions across passes without re-asking.

**The passes:**

1. **Information architecture** — does the plan define what the user sees first, second, third? Fix: add the hierarchy + ASCII diagram of screen structure and navigation flow. Constraint worship: if you can only show 3 things, which 3? Persuade-surfaces (landing/pricing/marketing) additionally: one primary action with nothing competing above the fold; named objections answered where they arise; proof beside each claim (supplied, never invented — unsupported claims are cut or marked `[Needs proof: …]`); a risk reversal the business really offers; an index/noindex decision.
2. **Interaction state coverage** — table per UI feature: `FEATURE | LOADING | EMPTY | ERROR | SUCCESS | PARTIAL`, each cell describing what the user SEES, not backend behavior.
3. **User journey & emotional arc** — storyboard: `STEP | USER DOES | USER FEELS | PLAN SPECIFIES?`; design the 5-second visceral, 5-minute behavioral, 5-year reflective horizons.
4. **AI slop risk** — classify the surface mode first (what the visitor's win looks like HERE, not what the product is): PERSUADE (marketing — design is the product) / OPERATE (app UI — scanability beats expression; brand lives in the details) / READ (docs — 65–75ch measure, wayfinding) / EXPERIENCE (the artifact owns the first viewport) / HYBRID (classify per section). **Hard rejections** (any hit caps this pass below 8): generic SaaS card grid as first impression; strong headline with no clear action; busy imagery behind text; sections repeating one mood statement; purposeless carousel; app UI as stacked cards instead of layout. **Slop blacklist:** purple/indigo gradients; the icon-in-circle 3-column feature grid; centered everything; uniform bubbly radii; decorative blobs/wavy dividers; emoji as design elements; colored left-border cards; "Unlock the power of…" hero copy; cookie-cutter hero→features→testimonials→pricing rhythm; system-ui as the display font. **Litmus (YES/NO with evidence):** brand unmistakable in the first screen? one strong visual anchor? scannable by headlines alone? one job per section? are cards necessary? does motion improve hierarchy? premium with decorative shadows removed? Hand checks no detector catches: themed browser surfaces (selection color, focus rings, caret — the cheapest tell a page was designed rather than assembled); one authored motion moment (ease-out from a visible default, content never hidden behind animation); shadows have offset, not halo; secondary text on color is tinted from the hue, never gray; more space above a heading than below. Calibration: if the brief left the look open and you landed in a category-guessable look ("it's about books, so cream and a serif"), start over. Fix: rewrite vague descriptions with specific decisions — "cards with icons" → what differentiates these from every template?
5. **Design system alignment** — annotate the plan with specific tokens/components, cited by path (`{colors.primary}`, `{rounded.md}`) so plan and system share one vocabulary; flag every new component against the existing vocabulary; missing specs are findings even with no design-system file.
6. **Responsive & accessibility** — intentional layout per viewport (not "stacked on mobile"); keyboard nav patterns, ARIA landmarks, 44px touch targets, contrast requirements; `body ≥16px`, contrast ≥4.5:1, labels visible when fields have content, visited-link distinction preserved.
7. **Unresolved design decisions** (decision register, unscored) — surface ambiguities that will haunt implementation: `DECISION NEEDED | IF DEFERRED, WHAT HAPPENS` ("What does the empty state look like? | Engineer ships 'No items found.'"). One question per decision with a recommendation and why; record unanswered ones as unresolved.

**Outputs of Step 2:** "NOT in scope" (explicit deferrals + rationale); "What already exists" (patterns/components to reuse); implementation tasks (each from a specific finding: `- [ ] **T1 (P1, human/CC effort)** — <component> — <title>` + Surfaced by / Files / Verify; P1 blocks ship, P2 same branch, P3 TODO); completion summary with per-pass before→after scores — **the overall score is the LOWEST rated pass**; 8+ on every pass = design-complete. Final line of the review: exactly `NO UNRESOLVED DECISIONS`, or `**UNRESOLVED DECISIONS:**` with one bullet per open item. Deferral menu per design-debt item: **A)** Add to TODOS **B)** Skip **C)** Build it now in this PR.

## Step 3: Consolidate and fix

After the review, present a consolidated list of:
- Design dimension scores (/10 each)
- Specific fixes needed to reach 10 on every dimension
- Overall readiness verdict

Ask: "Would you like to fix these issues first, or proceed to visual exploration now?"

If fixing issues → apply them to the plan, then loop back to Step 2.
If proceeding → continue to Step 4.

## Step 4: Hand off to design exploration → invoke `/design-shotgun`

When the plan is approved and the user is ready to explore visual directions:

**Use the Skill tool to invoke `/design-shotgun` now.**

`/design-shotgun` will run the full workflow from here:
- `/ui-ux-pro-max` — design intelligence for the brief
- `/digital-marketer-growth` — conversion architecture
- 4 design concepts for the user to choose from
- `/ui-build` DESIGN mode — 4 HTML prototypes
- `/shadcn-ui` — component mapping
- `/gsap-core` + `/gsap-scrolltrigger` — animation plan

## Sequencing note

Intended full workflow:
1. `/plan-design-review` (this skill) — review the plan, fix design dimensions
2. `/design-shotgun` — visual exploration + all sub-skills
3. `/ui-build` BUILD mode — implement the approved direction (called by /design-shotgun at the end)

## Rules

- Never write code from this skill. Reviews are read-only for product code; worktree bootstrap runs at **`/implement`** only.
- Do not skip the review passes (Step 2) — all seven run for every UI-scoped plan; "it's a strategy doc" is never a reason to skip.
- Always invoke `/design-shotgun` (Step 4) — do not go directly to `/ui-build`.
- Never one-shot code. Never skip the gate check in Step 3.
