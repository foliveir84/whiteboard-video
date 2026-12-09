# Third-Party Notices & Attributions

`whiteboard-video` builds on and adapts the following open-source projects:

## 1. video-explainer
- **Source:** https://github.com/petergyang/video-explainer
- **License:** MIT License
- **Attribution:** Base rendering, narration, scene staging, audio mixing, and QA pipeline scripts (`scripts/build.py`, `scripts/capture.py`, `scripts/common.py`, `scripts/media.py`, `scripts/narrate.py`, `scripts/qa.py`, `scripts/render.py`, `scripts/sfx.py`, `assets/stage.css`, `assets/stage.js`, `styles/default.json`, `styles/paper.json`) were adapted from `petergyang/video-explainer`.

## 2. HyperFrames
- **Source:** https://github.com/heygen-com/hyperframes
- **License:** Apache License 2.0
- **Attribution:** Used at runtime via `npx` / Node to compile and render HTML/GSAP compositions and run Parakeet word-level speech alignment.

## 3. Inter Font
- **Source:** https://github.com/rsms/inter
- **License:** SIL Open Font License 1.1
- **Attribution:** Bundled variable font (`fonts/InterVariable.woff2`) and full license notice (`fonts/OFL.txt`).

## 4. Patrick Hand Font
- **Source:** https://github.com/google/fonts/tree/main/ofl/patrickhand (Copyright 2011 The Patrick Hand Project Authors, Patrick Wagesreiter)
- **License:** SIL Open Font License 1.1
- **Attribution:** Bundled handwritten marker font (`fonts/PatrickHand-Regular.ttf`) for whiteboard-style labels, headings, and annotations.

## 5. Iconify & Open-Source Icon Sets
- **Source:** https://iconify.design / https://api.iconify.design
- **License:** Respective open-source licenses per icon set (e.g., OpenMoji — CC BY-SA 4.0; Noto Emoji — Apache License 2.0; Fluent Emoji Flat / Tabler Icons / Lucide / Streamline Emojis / Simple Icons / SVG Logos — MIT / CC0 / Apache 2.0).
- **Attribution:** SVG icons fetched and cached at build time via `scripts/icons.py` from public Iconify API open-source collections.
