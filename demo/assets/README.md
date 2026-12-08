# Demo Image Provenance

This folder contains **four AI-generated concept images** for the 8-page
image-led demo, plus **one real NASA public-domain satellite image** for the
single-page real-photo cover proof. They are not a stock library.

## AI concept images (4)

Generated for this release with an AI image model on 2026-12-04. They are
**concept images, not real photographs**, and must not be presented as evidence
of a real campaign, client, person, place, or result.

| File | Prompt summary | Status |
|---|---|---|
| `night-run-cover.jpg` | 16:9 cinematic editorial photo, empty city street after rain, orange streetlights, two distant runners, negative space upper left, no text/logos | AI concept |
| `night-run-shoes.jpg` | 16:9 close-up of worn running shoes on wet asphalt at night, orange reflection, shallow depth of field, no brands | AI concept |
| `night-run-route.jpg` | 16:9 empty street corner at night after rain, painted route line curving across wet asphalt, orange streetlight, no people | AI concept |
| `night-run-crosswalk.jpg` | 16:9 high-angle empty crosswalk at night after rain, zebra stripes reflecting orange/teal, no people | AI concept |

## Real photo (1)

| File | Source | License / credit | Status |
|---|---|---|---|
| `nasa-south-america-night.jpg` | NASA Earth Observatory, Suomi NPP VIIRS day-night band, acquired 2012-07-20; downloaded 2026-12-04 from `https://images.nasa.gov/details/GSFC_20171208_Archive_e001637` | NASA Media Usage Guidelines / public domain; credit “NASA Earth Observatory / Suomi NPP VIIRS” | Real satellite image; cropped to 16:9 and resized to 1600×900 for the demo |

This is a real satellite image, not an AI image. It is used to prove that the
image-led cover pipeline accepts a `public-domain` source with a credit and a
source URL. NASA does not endorse this skill or any derivative deck; do not use
NASA logos or imply endorsement.

## Use boundary

- These images exist only to demonstrate the image-led layouts, text-over-image
  contrast checks, and the `audit_image.py` workflow.
- Do not sell, redistribute, or package the AI concept images as a stock library.
- Do not use the AI concept images as real event photography, testimonial
  evidence, news imagery, or proof of a client result.
- For a client deck, replace the AI concept images with client-owned,
  commissioned, or clearly licensed photography. Record the license/contract and
  credit in the deck spec and in `LICENSES.md`.
- The NASA image is credited in the slide and in `THIRD_PARTY_NOTICES.md`;
  re-check the NASA media guidelines before commercial use and never use the
  NASA logo/insignia.

## Why they are in the zip

The demo PPTX must remain reproducible after unzip. Without the images, the
image-led demo would show placeholders instead of the actual layout. The
provenance and the "not evidence" constraint travel with the files.
