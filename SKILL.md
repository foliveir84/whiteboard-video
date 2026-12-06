---
name: whiteboard-video
description: "Creates continuous, hand-drawn Whiteboard Crypto-style Value Videos (5-act pain-to-solution storytelling) and Explainer Videos with live SVG marker strokes, highlighter sweeps, real app screenshot cutouts (when available), Gemini TTS narration in any language, exact script-synced captions, dynamic project branding/outro, and 1080p MP4 rendering (9:16, 16:9, 1:1). Use whenever the user asks to create an explainer video, product/value video, whiteboard animation, or launch/social video from a codebase, URL, document, or idea."
---

# Whiteboard Video — Continuous Hybrid Whiteboard Engine

Standalone skill for producing clean, high-retention **Whiteboard Crypto-style videos** (`50–75s`, max `90s`) using `HyperFrames`, `GSAP`, live SVG marker strokes (`drawStroke`), highlighter sweeps (`highlightSweep`), optional real app screenshot cutouts, and **Gemini TTS** narration in the user's requested language.

All scripts run via the unified cross-platform runner:
```bash
python <SKILL_DIR>/scripts/run.py <narrate|align|render|qa|capture|media> <args...>
```
Where `<SKILL_DIR>` is the directory containing this `SKILL.md`.

---

## Phase 0 — Interactive Discovery (Mandatory Before Scripting)

Always start by confirming these **4 choices** (skip only what the user already stated explicitly):

1. **Video Purpose:**
   - **Value Video (5-Act Anti-Sales):** Awaken a hidden pain → reveal the cost/friction → "Aha!" mechanism → concrete proof → soft invite + outro. *Never sounds like a pushy ad.*
   - **Explainer Video (Didactic):** Clear step-by-step mental model of a concept, architecture, article, or workflow.
2. **Aspect Ratio:** `9:16` (`1080×1920` Reels/TikTok/Shorts), `16:9` (`1920×1080` YouTube/LinkedIn), `1:1` (`1080×1080` feed), or dual delivery (`16:9` + `9:16`).
3. **Language & Gemini Voice:** Auto-detect language/region from the prompt (e.g., European Portuguese `pt-PT`, English `en-US`/`en-GB`, Spanish, French). Offer **Gemini TTS** voices:
   - Male: `gemini:Charon` (warm/authoritative) or `gemini:Puck` (energetic)
   - Female: `gemini:Kore` (clear/expressive)
   - Or alternating voices across a multi-video series.
   - Always set `Voice style:` explicitly (e.g., for PT-PT: `"Português de Portugal (sotaque europeu de Lisboa, nunca português do Brasil). Tom natural, claro e próximo de conversa entre colegas, ritmo firme e expressivo."`).
4. **Screenshots vs. Pure Whiteboard Illustration:** Check if the topic/repo has a live URL, web UI, or runnable local app (see Phase 1).

---

## Phase 1 — Project, Screenshots & Brand Auto-Discovery

1. **Codebase / Topic Value Extraction:**
   - Read `README.md`, key business logic, or docs. Translate technical features into human stakes: *(a)* who feels the pain, *(b)* hidden cost/friction, *(c)* exact mechanism that solves it, *(d)* real numbers.
   - Never dump tech stack jargon as a selling point.
2. **Real Screenshots Check (Hybrid Mode):**
   - **If a live URL or runnable local web app exists:** Capture crisp high-DPI PNG screenshots (using `capture.py` or Playwright on an isolated temp DB copy with sensitive names/data masked) and pin them onto the whiteboard inside `.wb-clipping` frames with `.wb-tape` strips and hand-drawn marker circles/arrows pointing directly at real UI numbers/buttons.
   - **If no UI/screenshots exist (Pure Whiteboard Mode):** Design concrete, domain-specific SVG whiteboard drawings (documents, receipts, speech bubbles, medicine cartons, scales, bar charts, timelines, equations `A + B = C`) — **strictly forbidding** generic abstract spheres, blobs, or random geometric fillers.
3. **Dynamic Brand & Outro Detection:**
   - Inspect the workspace for brand name, domain/CTA, primary accent color (CSS/Tailwind config/README), and logo files (`*.png`, `*.svg`).
   - Keep the **Whiteboard Canvas fixed** (`#FAF8F4` warm paper, `#18181B` marker ink, `#FDE047` highlighter yellow, `#DC2626` coral danger, `#18181BE6` caption pill) and adapt `--wb-accent` to the project's primary brand color (default fallback: Emerald `#059669` or Teal `#0284C7`).
   - Propose the **Outro** in Gate 1 (do NOT hardcode any unrelated brand):
     - *(a)* Real project logo centered on `#FAF8F4` + domain/CTA,
     - *(b)* Hand-drawn marker emblem + project name + domain drawn live on `#FAF8F4`, or
     - *(c)* Custom user-supplied signature.

---

## Phase 2 — Gate 1 (Mandatory Script & Visual Approval)

**STOP** before creating `graphics/whiteboard.html` and present a concise table with:
1. Scene-by-scene narration (`s01`..`sN` + silent `outro`) in the target language.
2. Whiteboard visual plan per scene (exact hand-drawn SVG elements, equations, and which real screenshots appear where).
3. Selected accent color, Gemini voice, aspect ratio, and outro design.

Proceed only after user approval.

---

## Phase 3 — Whiteboard Production Pipeline

### 1. Project Layout & `style.json`
Create `<project>/` with `graphics/`, `media/`, `captures/`, and copy `styles/whiteboard.json` to `<project>/style.json` (overriding `theme.accent` if the project uses a custom brand accent):
- `caption_y` is `1240` for `9:16` (safe above Reels/TikTok/Shorts UI), `965` for `16:9`, `960` for `1:1`.
- Caption pill: `#18181BE6` dark graphite box, `#FFFFFF` text, `#FDE047` yellow highlighter `emphasis`.

### 2. `script.md` Contract
```markdown
# script.md: <slug>

Mode: motion
Aspect: 9:16
Audience: general
Voice: gemini:Kore
Voice style: <exact language/accent delivery prompt>
Captions: on
Music: synth:minimal
Music level: -21
Sound effects: subtle
```
Point every scene (`s01`..`sN` and `outro`) to `graphic: graphics/whiteboard.html` so `build.py` merges the entire film into **one continuous panning whiteboard**.

### 3. Gemini TTS + Exact Script Caption Alignment
1. Synthesize voiceover (requires `GEMINI_API_KEY` in env or `~/.config/whiteboard-video/.env`):
   ```bash
   python <SKILL_DIR>/scripts/run.py narrate "<project>"
   ```
   *(If `GEMINI_API_KEY` is missing, stop and instruct the user to get a key at `https://aistudio.google.com/apikey` and save it to `~/.config/whiteboard-video/.env`.)*
2. **Mandatory Caption Cleanup:** Run `align` immediately after `narrate` so Parakeet timestamps map onto the **exact** words from `script.md` (zero speech-to-text typos on non-English words or brand names, and 100% `## Emphasis` matching):
   ```bash
   python <SKILL_DIR>/scripts/run.py align "<project>"
   ```

### 4. Continuous Whiteboard (`graphics/whiteboard.html`)
Use `assets/whiteboard-template.html` as the base:
- **No hand graphic:** Animate pure live marker strokes via `stage.drawStroke(...)`, yellow marker sweeps via `stage.highlightSweep(...)`, stamp slams via `stage.stampSlam(...)`, and pop-ins via `stage.popIn(...)`.
- **Opening Frame Rule (`t=0.0`):** Keep the opening headline visible from `t=0` (animate strokes/stamps starting at `t=0.05s`) so frame 0 is never blank white.
- **Pacing Rule:** Trigger a fresh visual beat every `2–3s` synced with `stage.cue(sceneId, word, fallback)`.
- **Whip-Pan Zones:** Space zones along X (`1800px` apart for `9:16`, `2600px` for `16:9`) and transition with `stage.whipTo(S.start, { x, y: 0, scale: 1.0, dur: 0.50 })`.
- **Caption Safe Zone (`9:16`):** Keep all zone art within `x ∈ [-460, +460]` and `y ∈ [-660, +240]` inside `#cam` (clears `y=1240` captions cleanly). Mark every container/SVG outside viewport bounds with `data-layout-allow-overflow`.

---

## Phase 4 — Gate 2 (`--preview`) & Final 1080p Render + QA (`10/10`)

1. Generate the 8-frame contact sheet (`work/preview/contact.jpg`):
   ```bash
   python <SKILL_DIR>/scripts/run.py render "<project>" --preview
   ```
2. **Gate 2 (Mandatory):** Inspect `work/preview/contact.jpg` visually. Verify frame 0 is populated, zero text wraps unexpectedly or clips at edges, real screenshot crops & hand-drawn circles/arrows align accurately, captions stay clear of drawings, and the whiteboard outro is crisp. Present `contact.jpg` to the user for confirmation before final 1080p rendering.
3. Render final 1080p MP4 & verify `10/10` QA:
   ```bash
   python <SKILL_DIR>/scripts/run.py render "<project>"
   python <SKILL_DIR>/scripts/run.py qa "<project>"
   ```
4. Confirm `10/10` checks (`errors=0`, loudness `-15 to -13 LUFS`, `motion_liveliness >= 65%`, zero black gaps) and deliver clickable links to `renders/<slug>-v1.mp4`, `work/qa/report.md`, and `script.md`.
