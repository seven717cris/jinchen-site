---
# Copy this file to src/content/products/<product-id>.md (lowercase, hyphens).
# Every claim must be something the factory can back up today (AGENTS.md section 2).
title: Product name in sentence case
category: <category-id>          # file name of a category in src/content/categories/, without .md
order: 1                         # position inside the category
summary: One or two plain sentences on what it is and what it does. Max 220 characters.
status: made-to-order            # or in-production
loadBearing: true                # false hides the "Load ratings" section
images:
  # First image is the main picture. Renders: kind render. Our own photos: kind photo (list them in compliance/photos.json).
  - src: /images/products/<product-id>/main-1600.webp
    srcset: /images/products/<product-id>/main-800.webp 800w, /images/products/<product-id>/main-1600.webp 1600w
    alt: What the picture shows, in one sentence
    kind: render
    width: 1600
    height: 1000
  # Optional second image: dimension drawing.
  - src: /drawings/<product-id>.svg
    alt: Technical illustration with the dimension letters marked
    kind: drawing
    width: 800
    height: 440
facts:                           # 2 to 7 short label/value pairs for the title block
  - label: Material
    value: Carbon steel, grade per order
  - label: Finish
    value: Hot-dip galvanized
sizeTable:
  columns:
    - key: size
      label: Size
    - key: length
      label: Length
      unit: mm
  rows:
    - size: Example
      length: 1000 to 2000
  note: Other sizes to your drawing.
ratings: []                      # only with a test report id in evidence
applications:
  - Where buyers use it
faqs:
  - q: A question buyers really ask?
    a: A short, factual answer.
seoTitle: Max 60 characters
seoDescription: Max 160 characters, plain description with the main size range and finish.
---

## How we make it

Which machines and steps, in two or three sentences.

## What to tell us when you ask for a quote

The details we need to quote this item.
