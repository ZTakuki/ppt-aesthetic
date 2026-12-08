# Detecting your own house style

A skill that always produces warm paper, a serif title, and a hairline rule has not removed the AI look — it has replaced one default with another. This file is a check you run on *your own output*, not on the client's deck.

## Why it matters

The v1.5 demos converged on: warm paper ground, serif heading, sans body, one oxblood accent, a thin route line, and a small caps kicker. Each choice was defensible on its own. Together, across five pages and three decks, they became a signature that had nothing to do with the content.

Two of the rules in this skill actively push toward that signature (off-black on off-white, serif + sans, one accent). That is fine as a *default*, and a problem as a *habit*.

## The check

Run this on a batch of decks you produced, not on one.

1. **Palette audit.** Put the ground colours of your last five decks side by side. If more than three are within ΔE ≈ 10 of each other, you have a house ground.
2. **Type audit.** List the heading faces. More than three decks on the same pairing is a house pairing.
3. **Motif audit.** Name the repeated element in each deck (thin rule, corner label, route line, ghost number). If the same answer appears in four or more decks, it is a tic.
4. **Rhythm audit.** Compare the light/dark sequence. `dark → light ×4 → dark` in every deck is a template, not a rhythm.
5. **Title audit.** Count decks whose titles are all one sentence with a comma in the middle. Sentence titles are good; *identical* sentence shapes are not.

## What to do about it

Do not ban the house style — it may be genuinely appropriate. Instead, make it a conscious choice per deck:

| Signal | Response |
|---|---|
| Client has a brand | The brand wins. Derive the palette with `scripts/generate_palette.py --brand <hex>` and ignore the house ground. |
| Editorial / cultural subject | Warm paper and serif are legitimate. Keep them, but change the motif (a measured line, a crop mark, a folio) so the deck is not a re-skin. |
| Technical / data subject | Switch to a cooler ground, a grotesque face, tabular figures, and no route line. Let the charts carry the page. |
| Product / campaign | Use the campaign's own colours at full saturation for one or two pages; the quiet-ground rule is a default, not a law. |
| You cannot tell | Build a two-page probe in each direction and compare them side by side before committing. |

## A quick self-test

Before delivery, answer these three questions:

1. If the client's competitor received this deck with their logo swapped in, would anything look wrong?
2. Which single decision in this deck came from the *subject* rather than from this skill?
3. What did you deliberately leave out that this skill would have allowed?

If question 2 has no answer, the direction block is decoration. Rewrite it.
