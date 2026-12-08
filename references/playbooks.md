# Scenario playbooks

Five common deck jobs. Each one is a starting structure, not a template to copy verbatim — the `direction` block still decides the palette, the motif, and what to leave out.

Common to all five:

- Write the `direction` block first.
- One claim per slide, stated in the title.
- Run `node bin/pptx-aesthetic.js all <spec> <out.pptx> <preview>` before delivery.
- Read every rendered page. Fix what the audits flag, then fix what *you* see.

---

## 1. Course report (10–12 pages)

Audience: one teacher and classmates. They read fast and judge structure.

| # | Page | Type | Content |
|---|---|---|---|
| 1 | Cover | `cover` | Course, topic, name, student ID, date |
| 2 | Question | `statement` | The one question the report answers |
| 3 | Approach | `linework` (route) | How the work proceeded: 3–5 nodes |
| 4–6 | Findings | `chart` ×2–3 | One chart per claim; unit + source on each |
| 7 | Evidence | `editorial` | Quote, screenshot, or field note with a caption |
| 8 | Discussion | `editorial` | Two-island: what worked / what did not |
| 9 | Limits | `table` | Small table, ≤ 4×4 |
| 10 | Conclusion | `statement` | Answer the question from page 2 |
| 11 | References | `contents` or text page | Real citations |
| 12 | Thanks | `statement` | One line, not "谢谢聆听" alone |

Watch out for: 38-word slides (the most common failure), charts without units, and a "研究背景" page that is just a paragraph.

## 2. Project proposal (12–15 pages)

Audience: a reviewer who is looking for a reason to say no.

| # | Page | Type | Content |
|---|---|---|---|
| 1 | Cover | `cover` | Project name, team, date |
| 2 | Problem | `poster` | One sentence, large |
| 3 | Evidence | `chart` | The number that proves the problem |
| 4 | Insight | `statement` | The reframe |
| 5–7 | Proposal | `editorial` ×3 | Three parts, each with one visual |
| 8 | How it works | `linework` (contour or route) | Mechanism, not decoration |
| 9 | Comparison | `table` | Alternatives considered |
| 10 | Plan | `timeline` | Phases with dates |
| 11 | Resources | `chart` (bar) or `table` | Budget or effort |
| 12 | Risks | `editorial` | Two-island: risk / mitigation |
| 13 | Impact | `chart` | Expected outcome with a stated assumption |
| 14 | Ask | `statement` | The decision you want |
| 15 | Appendix | `contents` | Methodology detail |

Watch out for: a proposal with no number in it; "创新点" pages that list three nouns; and timelines with no dates.

## 3. Thesis / opening-report defense (12–18 pages, 8–12 minutes)

Audience: a committee that will ask questions. The deck is a prompt for questions, not a transcript.

| # | Page | Type | Content |
|---|---|---|---|
| 1 | Cover | `cover` | Title, name, supervisor, date |
| 2 | Roadmap | `contents` | 4–5 sections, numbered |
| 3 | Background | `statement` | Why this question matters now |
| 4 | Gap | `chart` or `table` | What existing work does not cover |
| 5 | Questions | `editorial` | 2–3 research questions, no more |
| 6 | Method | `linework` (route) | The procedure as a path |
| 7–10 | Results | `chart` ×3–4 | One claim per chart, source + unit |
| 11 | Discussion | `editorial` | What the results mean, including the inconvenient ones |
| 12 | Limits | `table` | Honest, specific |
| 13 | Next steps | `timeline` | Concrete, dated |
| 14 | References | text page | Real citations |

Watch out for: reading the slide aloud; results pages with four charts; and a "研究意义" page that could belong to any thesis.

## 4. Pitch / roadshow (10 pages)

Audience: people who will decide in the first ninety seconds.

| # | Page | Type | Content |
|---|---|---|---|
| 1 | Cover | `cover` | One-line promise |
| 2 | Problem | `statement` | The pain, in the customer's words |
| 3 | Solution | `poster` | What you do, one sentence |
| 4 | Why now | `chart` | The trend that makes this timely |
| 5 | Product | `image` (diptych) | Two images, one caption each |
| 6 | How it works | `linework` | Three steps maximum |
| 7 | Traction | `chart` | Real numbers with a source |
| 8 | Business model | `table` | Price × volume, one row each |
| 9 | Competition | `table` | 2×2 or three columns, no logo wall |
| 10 | Ask | `statement` | Amount, use of funds, milestone |

Watch out for: "market size" slides with three nested circles; a competition grid where you win every cell; and traction charts with no axis labels.

## 5. Personal résumé / portfolio (6–8 pages)

Audience: a recruiter who spends forty seconds.

| # | Page | Type | Content |
|---|---|---|---|
| 1 | Cover | `cover` | Name, role, one-line positioning |
| 2 | Profile | `editorial` | 3 lines: who you are, what you make, where you want to go |
| 3–5 | Work | `image` or `editorial` ×3 | One project per page: image, your role, the result |
| 6 | Skills | `table` | Grouped, no progress bars |
| 7 | Timeline | `timeline` | Education and experience, dated |
| 8 | Contact | `statement` | One way to reach you |

Watch out for: skill percentages (99 % Photoshop), two-column card walls, and a "自我评价" paragraph full of adjectives.

---

## Choosing between two page types

| If… | Use | Not |
|---|---|---|
| The relationship is spatial | `linework` route | a bullet list describing the route |
| The relationship is a magnitude | `chart` bar | a table with 6 numbers |
| There are more than 8 numbers | `table` | a 12-slice pie |
| The point is a sentence | `poster` | a chart with a caption |
| Two things must be compared | `editorial` two-island | two separate pages |
