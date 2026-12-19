# JINCHEN brand files

The logo belongs to Nanjing JINCHEN Import & Export Co., Ltd. (registered in `compliance/brand.json`). Anyone working for the company may use these files. Rules for the website: AGENTS.md section 5f.

## Files

| File | What it is |
| --- | --- |
| `source/jinchen-logo-source.ai` | Designer's original (Adobe Illustrator). Edit the logo here only. |
| `source/jinchen-logo-source.svg` | SVG converted straight from the .ai file, trimmed, original colors. |
| `jinchen-logo.svg` | Full logo: the two J shapes and JINCHEN. Use on light grounds. |
| `jinchen-logo-white.svg` | Full logo in one color (white). Use on dark grounds. |
| `jinchen-mark.svg` | The two J shapes only. Use where the full logo would be too small (icons). |
| `build/split.py` | Makes the three SVGs above from the source SVG. |
| `build/icons.mjs` | Makes the favicon, the iPhone icon and the sharing images in `public/`. |

## Colors

| Name | Hex | Where |
| --- | --- | --- |
| JINCHEN blue | `#0B1784` | Logo letters and blue J; on the website also buttons, links and focus rings. |
| JINCHEN red | `#B20909` | The red J in the logo. Nowhere else. |

## Use

- Full-color logo on white or light gray only. On dark grounds use the one-color logo (`jinchen-logo-white.svg`, or `currentColor` on the website); the blue and red disappear on dark colors.
- Don't redraw, recolor, stretch, rotate, outline, add shadows or put the logo on a photo.
- Leave clear space around the logo of at least half the height of the letters.
- Smallest sizes: full logo 24 px high on screen (20 mm wide in print); the two-J mark 16 px (on a white tile, as in the favicon).

## Rebuild

```
python brand/build/split.py brand/source/jinchen-logo-source.svg brand
node brand/build/icons.mjs
```

If the designer sends a new version: replace both files in `source/` (export the SVG from Illustrator with the artboard trimmed to the artwork), run both commands, look at the results, and update `compliance/brand.json`.
