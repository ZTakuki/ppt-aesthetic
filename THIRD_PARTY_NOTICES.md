# Third-Party Notices

This skill bundles **original code, documentation, palettes, and templates**, plus demo media with explicit provenance. It does **not** bundle any third-party template or icon file. It bundles exactly one third-party font file — `fonts/ArchivoBlack-Regular.ttf` (SIL Open Font License 1.1, full text in `fonts/OFL.txt`) — so that large display type renders the same on every machine; no other font file is packaged. The five v1.4 reference-deck images used for local colour/layout analysis live only in `demo/tmp-ref/`; they are not packaged, uploaded, or redistributed. `demo/assets/` contains four AI-generated concept images created for this release (marked non-real) and one NASA public-domain satellite image used for the real-photo cover proof. Neither set is a stock library.

## Runtime dependencies

| Component | License | How it is used |
|---|---|---|
| pptxgenjs | MIT | Node dependency; generates native PPTX |
| python-pptx | MIT | Python dependency; reads/writes PPTX |
| Pillow | HPND | Creates contact sheets / image handling |
| LibreOffice (`soffice`) | MPL-2.0 / LGPL-3.0 | Optional renderer, invoked as an external program; not distributed |
| Poppler (`pdftoppm`) | GPL-2.0 | Optional PDF→PNG renderer, invoked as an external program; not distributed |
| power-pptx | MIT | Optional Python dependency; writes native slide transitions only. Entrance API is experimental and not used for delivery. |

The GPL/MPL tools are used as separate command-line programs at build time. Their licenses do not cover this skill's original code or the decks you generate with it. If you redistribute a bundled runtime, comply with their licenses separately.

## Bundled font (1)

| File | Family | License | Source | Obligation |
|---|---|---|---|---|
| `fonts/ArchivoBlack-Regular.ttf` | Archivo Black | SIL Open Font License 1.1 (`fonts/OFL.txt`) | `github.com/google/fonts` (ofl/archivoblack) | Keep `fonts/OFL.txt` with the file; do not sell the font by itself; a modified version must not use the reserved name "Archivo" |

Document embedding in PDF/PPTX is permitted by the OFL. Redistributing the font file itself requires carrying `fonts/OFL.txt`.

## Other fonts referenced (not bundled)

| Font | License | Note |
|---|---|---|
| Noto Sans CJK SC / Noto Serif CJK SC | SIL Open Font License 1.1 | Recommended; install from Google Fonts / system package |
| Source Han Sans / Source Han Serif | SIL Open Font License 1.1 | Recommended |
| Inter | SIL Open Font License 1.1 | Optional Latin |
| IBM Plex | SIL Open Font License 1.1 | Optional |
| JetBrains Mono | SIL Open Font License 1.1 | Optional mono |
| LXGW WenKai | SIL Open Font License 1.1 | Optional editorial CJK |

The only font file in this repository is `fonts/ArchivoBlack-Regular.ttf`, shipped with its OFL text in `fonts/OFL.txt`. When redistributing it, keep the OFL text, do not sell the font by itself, and do not use the reserved name "Archivo" for a modified version.

## Method / reference credits

The following projects informed the **methodology**; their code and text are not copied into this skill unless explicitly noted.

| Project | License | What was referenced |
|---|---|---|
| Anthropic `skills/pptx` | Apache-2.0 | The "design rules + scripts + visual QA" workflow pattern |
| PPTAgent / DeepPresenter | MIT | Reference-deck analysis → schema → edit actions; evaluation dimensions |
| PPT-Master | MIT | SVG/HTML as design canvas → native PPTX; template distillation |
| Presenton | Apache-2.0 | Content layer vs template layer; HTML template DSL |
| PPTist | AGPL-3.0 | Page JSON schema concept only; **no code copied** |
| Power Design | NOASSERTION / custom | The idea of numeric design principles and brand DNA; **no text or brand library copied** |
| Radix Colors | MIT | 12-step color scale concept |
| Tufte CSS | MIT | Data-ink / typographic restraint concepts |
| Material Design 3 | Apache-2.0 / CC BY 4.0 | Color roles, type scale, layout concepts |
| IBM Carbon | Apache-2.0 | Token architecture concepts |
| U.S. Web Design System | CC0 | Accessibility and spacing concepts |
| `pbakaus/impeccable` | Apache-2.0 | Anti-slop design principles; no code copied |
| `Nutlope/hallmark` | MIT | Anti-AI-slop checklist and deterministic-gate concepts; no code copied |
| `miqdadbadjuber/anti-slop` | MIT | UI default-pattern taxonomy; no code copied |
| `Gesso-Build/skills` | MIT | Deterministic anti-slop guard categories; no code copied |
| `mocasus/unprompted` | MIT | Design-gate checklist structure; no code copied |
| `funboy322/avoid-ai-design` | MIT | AI-tell catalog categories; no text copied |
| `huzjie/deckforge` | MIT | Slide-deck agent architecture concepts; no code copied |
| `superdesigndev/superdesign-skill` | MIT | Design-direction / anti-default workflow concepts; no code copied |
| `ningzimu/codex-ppt-skill` | MIT | Image-first gated workflow (outline → style → backend → sample → full → QA); no prompts, scripts, styles, or generated images copied |
| `dakjdakd/PPT-Design-DNA` | Apache-2.0 | Reference-image → Design DNA/Profile structure; no HTML, CSS, templates, or example images copied |
| `sebyx07/power-point-factory` | MIT | Slides-as-code + QA gate concepts; no example deck or code copied |
| `CodeHalwell/power-pptx` | MIT | Native transitions API; optional dependency. Entrance API reviewed but not used for delivery. |
| `@ejsink/pptxgenjs`, `@jsamuel1/pptxgenjs`, `@bapunhansdah/pptxgenjs` | MIT | Reviewed as possible transition/animation forks; not adopted, not tested, no code copied |
| Presented, Liégeois, Jennifer Anderson, The Unspoken Pitch, Presentation Guild | All rights reserved (public portfolios) | Read-only analysis of cover composition, photo-led layouts, colour relationships, and motion grammar; no images, templates, or copy reproduced. v1.4 downloads five renders only to `demo/tmp-ref/` for local median-cut/pixel measurement; they are not packaged. |
| Microsoft Morph documentation; BrightCarbon animation summary | Public web pages / PDF; read-only | Morph object-identity rules and motion timing concepts; no text or assets reproduced |
| Zapion, Mindset, PIXELS, X8 Media, PaneFlow, OKAD | All rights reserved (public web pages) | Read-only analysis of agency deck structure and rhythm; no templates, images, or copy text reproduced |
| PptxGenJS charts/shapes documentation; DeepWiki custom geometry; python-pptx charts documentation | Documentation copyright their authors; code MIT | API facts for native charts, line shapes, custGeom and python-pptx charts; no example code, templates or documentation text reproduced |
| Presenti, Poesius, Graphtelling, vocab.design, arXiv annotation research | All rights reserved (public articles/paper) | Read-only | Direct-label-first, short uncrossed leader lines, one strongest callout, reference-line label at the end; no text, charts or paper content reproduced |
| eCampusOntario, *Graphic Design and Print Production Fundamentals* | Public educational page; read-only | Composition/hierarchy/contrast concepts; no text or figures reproduced |
| International Typographic Style reference; Adobe layout basics; Piktochart | Public web pages; read-only | Grid, asymmetry, white space, focal point concepts; no text or images reproduced |
| 4As Jay Chiat Awards; San Diego Ad Club; Hypermatic | Public web pages; read-only | Award-case structure (problem/insight/idea/execution/results/significance); no copy or case assets reproduced |
| GitHub Blog, *How we illustrate*; Modular type scale | Public web pages; read-only | Color script, narrative illustration, type-scale ratio concepts; no images or text reproduced |

The anti-slop repositories are methodology references only. Their rule text, scripts, and assets are **not** included in this skill. The agency deck pages are read-only references; their layouts, images, and copy remain the property of their respective owners.

## What is original

- All text in `SKILL.md`, `README.md`, `LICENSES.md`, `references/*.md`.
- All scripts in `scripts/*`, including `audit_style.py`, `audit_composition.py`, `audit_color.py`, `audit_layout.py`, `audit_image.py`, `audit_motion.py`, `audit_chart.py`, and `add_transitions.py`.
- All palette JSON files in `palettes/*`, including the hand-built `night-pace.json` and the original `archive-warm.json` (warm paper / oxblood / sage / brass; not an extracted brand palette).
- The example deck specs (`examples/*.json`) and the generated demo decks.
- The page layouts implemented in `scripts/build_deck.js`, including `contents`, `poster`, `editorial`, `timeline`, image covers, full-image pages, and diptychs.
- The composition recipes, tension model, and taste tests in `references/aesthetic-elevation.md`.
- The image brief, cover recipes, rights ladder, and 12 failure modes in `references/image-led-decks.md`.
- The award-deck colour/layout distillation in `references/award-visual-distillation.md`, the measurements in `references/award-visual-data.json`, and the 6-page `demo/award-visual.pptx` study. The underlying reference images remain the property of their authors and are not redistributed.
- The motion verbs, timing table, Morph rules, storyboard schema, and 12 self-checks in `references/motion-design.md`.
- The line functions, chart grammar, annotation rules, PptxGenJS/python-pptx mapping, and 12 manual checks in `references/line-and-chart-craft.md`; the 5-page line/chart demo and the 2-page pie/histogram proof.
- The four AI-generated concept images in `demo/assets/`, generated for this release with the prompts recorded in `demo/assets/README.md`. They are not real photographs and must not be presented as evidence.
- The layout, typography, and crop applied to the NASA source image in `demo/assets/nasa-south-america-night.jpg`; the underlying image remains NASA content under its media guidelines.

## AI-generated demo images

| Asset | Source | Created | Status | Constraint |
|---|---|---|---|---|
| `night-run-cover.jpg` | Generated for this skill with an AI image model | 2026-12-04 | Concept image; not a real photograph | Do not present as a real event, person, place, or result; replace for client work |
| `night-run-shoes.jpg` | Generated for this skill with an AI image model | 2026-12-04 | Concept image; not a real photograph | Same |
| `night-run-route.jpg` | Generated for this skill with an AI image model | 2026-12-04 | Concept image; not a real photograph | Same |
| `night-run-crosswalk.jpg` | Generated for this skill with an AI image model | 2026-12-04 | Concept image; not a real photograph | Same |

These images exist **only** to demonstrate the image-led layout and the `audit_image.py` workflow. They are not a commercial stock library and are not evidence of a real campaign.

## NASA real-photo demo asset

| Asset | Source | License / credit | Constraint |
|---|---|---|---|
| `nasa-south-america-night.jpg` | NASA Earth Observatory, Suomi NPP VIIRS day-night band, acquired 2012-07-20; `https://images.nasa.gov/details/GSFC_20171208_Archive_e001637`; downloaded 2026-12-04 | NASA Media Usage Guidelines / public domain; credit “NASA Earth Observatory / Suomi NPP VIIRS” | Cropped to 16:9 and resized to 1600×900 for the demo. Do not use NASA logos/insignia or imply NASA endorsement; re-check the guidelines before commercial use. |

NASA Media Usage Guidelines: https://www.nasa.gov/nasa-brand-center/images-and-media/

## If you add assets

When you add a photo, icon, font, or template, record:

```text
Asset: [filename]
Source: [URL]
Author: [name]
License: [SPDX or license name]
Downloaded: [YYYY-MM-DD]
Modified: [yes/no + what changed]
Attribution required: [yes/no]
```

Add the record to this file and, where required, to the deck's credits slide or notes.
