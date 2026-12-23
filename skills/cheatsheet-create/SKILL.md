---
name: cheatsheet-create
description: Create a plain-English Excel cheat sheet of a company's Articles of Association and Shareholders' Agreement (or similar governance documents), faithful to the source, with flags reported separately.
---

# Cheatsheet create

Builds a quick-reference Excel cheat sheet of a company's governance documents: Articles of Association, Shareholders' Agreement, deeds of adherence, investment or subscription agreements and similar. The cheat sheet is a clear, faithful picture of what the documents SAY. It is not a status report on the company. Issues, discrepancies and analysis go in the chat reply, never in the sheet.

## Core rules (non-negotiable)

1. **Faithful, not interpretive.** Every row must be traceable to wording in a source document. Do not add:
   - calculations: percentages, totals, who can reach a threshold, dates worked out from periods ("window closed on X");
   - inferences or "in practice" statements, or anything about today ("today only X holds 25%");
   - examples or glosses that are not in the document, and paraphrases that add meaning.

   If the document says "within one year of completion (1 Jan 2020)", write that, not the end date. If it says "the aggregate amount subscribed", write that, not the number. "Procure" means "make sure", not "use their votes". When in doubt, quote the key words.
2. **No flags, breaches or company status inside the sheet.** No FLAG rows, no "never updated", no "appear to be in breach", no notes about later events such as share splits or new rounds. The header says only which documents are covered and that the sheet reports only what they say.
3. **Plain English, no legalese.** Write every row so an average person understands it without the document:
   - not "Model Articles 8(2), 9(4)... do not apply";
   - not "save insofar as varied";
   - not "Those shareholders must change the Articles to match" (unclear what it means or how).

   Say who must do what, when, and with what consequence. Test each row by asking: would someone reading only this row know exactly what it means? If the user could reply "what does this mean?", rewrite it.
4. **Concise but exhaustive.** Each row must stand on its own. Keep the qualifiers that change meaning ("in competition with", "substantially the same terms (or at all)", "except bank deposits", "prior").
5. **Use the documents' own defined terms, and never make them look like something they are not.**
   - Consent thresholds are NOT share classes. Name them as the agreement does ("Majority Consent", "Investor Majority Consent", "Founder Consent"), not with invented labels like "75% of investor shares", and say in KEY POINTS "Not a share class".
   - Use the document's term for the shares being counted: Ordinary Shares, Equity Shares, the shares held by the Investors.
   - Only list share classes the documents actually create. If a class's rights are set by a separate resolution rather than the Articles, say so and name that resolution as the source.
6. **Full document names.** Write "Shareholders' Agreement" and "Articles of Association". Never use SA, AoA, Sch, cl.
7. **Source and reference are separate columns.** SOURCE holds the document name. REF holds "Clause 13.1", "Schedule 8.4" or "Article 26.1". If a row draws on two documents, list both, one per line, in the same order in both columns.
8. **Which document rules.** If there is a conflict clause, state exactly what it says and who it binds. It usually applies only "as between the Shareholders", meaning the parties to the agreement: the original signatories plus anyone who signs a deed of adherence. Non-signatories are bound only by the Articles. Put any duty to amend the Articles in its own row: the duty as written ("shall procure" = must make sure), when it applies, and whether a deadline is set. Where the documents differ on a decision, show the rule from the prevailing document.
9. **No em dashes** anywhere: sheet or reply.

## Process

1. **Read the user's template first** if one is attached. Keep its spirit, but use the layout below unless they say otherwise.
2. **De-duplicate inputs.** Users often re-send the same files under new names. Compare by checksum (`md5sum`) and only read new ones.
3. **Extract every document in full.**
   - `pdftotext -layout` for text PDFs.
   - Scanned PDFs: `pdftoppm -r 200 -gray -png` then `tesseract`.
   - Text extraction drops words set in odd fonts (e.g. "Company's", "parties'", "Founder's" come out blank). Render the pages with gaps to images and read the missing words. Never guess them.
   - Read the whole document, including schedules (consent matters, warranties, undertakings, the deed of adherence) and the signature pages, and check page numbers for gaps.
4. **If several copies of a document exist** (e.g. the solicitor's version and the Companies House filing), compare them word by word, e.g. paragraph n-gram coverage both ways. Report differences such as missing pages or blank exhibits in chat.
5. **Build the sheet** (structure below).
6. **Independent verification.** Spawn a subagent with the extracted texts and the xlsx. Ask it to check every row against the source: references, numbers, periods, names, who does what, and any qualifier dropped or added. Also ask it to list material provisions that are missing. Fix everything it finds before sending.
7. **Scan the final sheet with code** for banned content: `SA`, `AoA`, `Sch `, the em dash character, `%` figures with decimals, "Today", "in practice", "FLAG", "breach", and invented threshold labels.
8. **Deliver** the xlsx with SendUserFile. Put the flags in the chat reply.

## Sheet structure

- **Title row:** "<Company> Ltd: Articles and Shareholders' Agreement".
- **Two note rows:**
  - the source documents with their dates, and which one prevails and for whom (per the conflict clause);
  - "This sheet reports only what these two documents say."
- **Column header row** (dark fill, white bold text, frozen): TOPIC | SOURCE | REF | QUORUM | BODY | MAIN RULES.
  - QUORUM: the approval needed, using the defined consent names ("Majority Consent", "Investor Majority Consent", "Founder Consent", "Special resolution (75% of votes)", "2 directors", "All directors").
  - BODY: who acts or approves (Shareholders, Investors, Board, Directors, Founders, Company, a named investor).
- **Sections** (light shaded band, bold), in this order:
  1. KEY POINTS:
     - which document rules and whom it binds;
     - the duty to amend the Articles (its own row);
     - parties (signatories, plus anyone added by deed of adherence, with the deed as the source);
     - shareholdings exactly as listed in the documents, with no totals or percentages;
     - each consent type with its defined name, "Not a share class", and its definition.
  2. WHO DECIDES WHAT: one row per decision (issue shares/options, option plan, share capital changes, share rights, dividends, directors, Articles, name, borrowing, security, guarantees, loans, hires, litigation, related-party deals, IP, investments, M&A, business nature, business plan, sale/IPO, wind-up, insolvency, amending or ending the agreement). Each row gives the consent needed and exactly what the decision covers, including amounts and exceptions.
  3. BOARD: number of directors, quorum and what happens if it isn't met, voting and casting vote, written resolutions, conflicts, alternates, losing office, observers, insurance and indemnity, borrowing powers.
  4. SHAREHOLDER MEETINGS: votes per share, requisitioned meetings, quorum, polls.
  5. NEW SHARES: approvals, pre-emption mechanics and periods, how to waive it, exemptions, tax elections, restrictions on use of funds.
  6. SELLING SHARES: founder lock-in, deed of adherence, pre-emption on transfer, price and valuation, sales to outsiders, board-approved and family transfers, consequences of breach, compulsory transfers.
  7. EXIT: stated aim, drag-along, tag-along, distribution of proceeds, investor warranties, duty to disclose offers, IPO terms.
  8. FOUNDERS: leaver rules as written (who, period, good/bad leaver outcomes), no-claim clause, restrictive covenants with all their limbs, IP, business undertakings, warranties (claim period as written, caps, thresholds).
  9. INFORMATION FOR INVESTORS: accounts, other information, confidentiality.
- **Formatting:**
  - Calibri 12; topic column bold; wrap text; thin light-grey row borders; no gridlines.
  - Freeze panes below the header and to the right of TOPIC.
  - Landscape A4, fit to width, header repeated on each printed page.
  - Suggested widths: A 34, B 24, C 20, D 24, E 20, F 110.

## What goes in the chat reply (not the sheet)

Keep the reply short and scannable, and say you are not a lawyer where legal judgement is involved. Report:

- **Conflicts between the documents:** decision by decision, which document says what. If asked, show them side by side with exact quotes.
- **Internal inconsistencies and drafting errors:** wrong cross-references, numbering, wrong dates, orphan defined terms, contradictory clauses.
- **Governance risks that are genuinely non-standard:** e.g. deadlock with no casting vote, quorum fallbacks that let one person act alone, consent vetoes concentrated in one small holder. Do NOT flag customary founder terms (2-year covenants, IP assignment, no-claim clauses, warranty caps). The user considers these standard.
- **Obligations apparently not met:** e.g. a duty to amend the Articles. Quote the clause and say it should be confirmed by the company's solicitors.
- **Gaps that suggest missing documents:** e.g. filings, cap-table holders or observers not covered by the agreements in hand. List the documents to request.

When the user supplies a cap table, resolutions or Companies House filings, reconcile them against the documents in the chat reply (share counts, splits, allotments, consent timing, dates). Build a timeline if asked. Never put any of this into the cheat sheet.

## Related requests that often follow

- **Message to the founder or CEO:** draft it in the user's own email voice, scoped to the two documents, with clear asks. Note any point that may land better on a call.
- **Investor data room:** an investment data room should paint a clear picture, not a legal due-diligence dump.
  - Legal folder at the first stage: certificate of incorporation (the certificate page only, not the full incorporation pack with superseded Articles), current Articles, Shareholders' Agreement, any deeds of adherence that explain cap table holders, and the cap table.
  - Resolutions, filings, convertible loan agreements and registers are kept ready for confirmatory due diligence after a term sheet.
  - Name files consistently with the document's own date, not the filing date.
