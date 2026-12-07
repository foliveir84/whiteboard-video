# whiteboard-video

A standalone Agent Skill for producing **Whiteboard Crypto-style** animated videos (**Value Videos** and **Explainer Videos**) using `HyperFrames`, `GSAP`, live SVG marker strokes, highlighter sweeps, optional real app screenshot cutouts, and **Gemini TTS** voiceovers in any language.

Works out of the box with **Antigravity**, **Claude Code**, **Cursor**, **Codex**, and **OpenCode**.

---

## Features

- **Two Storytelling Modes:**
  - **Value Video (5-Act Anti-Sales):** Pain hook → hidden friction → "Aha!" mechanism → concrete proof → soft CTA.
  - **Explainer Video (Didactic):** Clear step-by-step explanation of a system, concept, codebase, or article.
- **Continuous Hybrid Whiteboard (`#FAF8F4`):**
  - Live SVG marker drawing (`drawStroke`), highlighter sweeps (`highlightSweep`), stamps (`stampSlam`), and smooth *whip-pan* camera movement across an infinite whiteboard.
  - **Smart Visual Strategy:** Automatically captures and pins real app screenshots onto the whiteboard (with hand-drawn arrows/circles over real data) when a web UI/URL exists, or builds rich domain-specific SVG whiteboard illustrations when there is no UI.
- **Gemini TTS + Exact Script Caption Alignment:**
  - Supports `gemini:Charon`, `gemini:Puck`, `gemini:Kore` with custom language/accent prompts (English, European Portuguese `pt-PT`, Spanish, etc.).
  - `align_captions.py` maps speech timestamps onto the exact `script.md` words so subtitles never contain speech-to-text typos.
- **Dynamic Branding & Outro:** Auto-detects project name, primary accent color, URL, and logo (or draws a clean whiteboard emblem).
- **Multi-Format:** Supports `9:16` (`1080×1920` Reels/TikTok/Shorts), `16:9` (`1920×1080` YouTube/LinkedIn), and `1:1` (`1080×1080` feed) with `10/10` automated QA.

---

## Prerequisites

- **Python 3.10+**
- **Node.js 22+** (includes `npx`)
- **FFmpeg** (available in `PATH`)
- **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)

---

## Installation

### 1. Clone the Skill

Choose the directory matching your AI coding agent:

- **Antigravity:**
  ```bash
  git clone https://github.com/foliveir84/whiteboard-video.git ~/.gemini/config/skills/whiteboard-video
  ```
- **Claude Code:**
  ```bash
  git clone https://github.com/foliveir84/whiteboard-video.git ~/.claude/skills/whiteboard-video
  ```
- **Codex / Cursor / OpenCode (universal `.agents` path):**
  ```bash
  git clone https://github.com/foliveir84/whiteboard-video.git ~/.agents/skills/whiteboard-video
  ```

### 2. Run Setup (One-Time)

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.gemini\config\skills\whiteboard-video\scripts\setup.ps1"
```

**macOS / Linux:**
```bash
bash ~/.agents/skills/whiteboard-video/scripts/setup.sh
```

This creates an isolated Python venv (`~/.cache/whiteboard-video/venv`), installs `numpy`, downloads `hyperframes@0.9.79`, headless Chrome, and the Parakeet word aligner.

### 3. Configure `GEMINI_API_KEY`

Get a key at [Google AI Studio](https://aistudio.google.com/apikey) and save it once:

**Windows (PowerShell):**
```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.config\whiteboard-video" | Out-Null
Set-Content -Path "$env:USERPROFILE\.config\whiteboard-video\.env" -Value "GEMINI_API_KEY=your_api_key_here"
```

**macOS / Linux:**
```bash
mkdir -p ~/.config/whiteboard-video
echo 'GEMINI_API_KEY=your_api_key_here' >> ~/.config/whiteboard-video/.env
```

---

## Usage

Simply ask your agent to use the `whiteboard-video` skill:

- **Product / Value Video (Vertical 9:16):**
  > *"Use the whiteboard-video skill to create a 9:16 vertical value video explaining the problem our SaaS solves."*
- **Concept / Architecture Explainer (16:9):**
  > *"Use whiteboard-video to explain how OAuth2 PKCE works in a 60-second 16:9 video."*
- **Multi-Video Campaign:**
  > *"Use whiteboard-video to build 5 vertical videos targeting each customer pain point, alternating male and female Gemini voices."*

### Direct CLI Commands

You can also run any pipeline stage manually with the bundled runner:

```bash
# 1. Generate Gemini TTS narration
python scripts/run.py narrate path/to/project

# 2. Align exact script.md words to audio timestamps
python scripts/run.py align path/to/project

# 3. Generate fast 8-frame preview contact sheet
python scripts/run.py render path/to/project --preview

# 4. Render final 1080p MP4
python scripts/run.py render path/to/project

# 5. Run 10-point automated QA
python scripts/run.py qa path/to/project
```

---

## Credits & Third-Party Notices

- Rendering, staging, and narration pipeline adapted from [petergyang/video-explainer](https://github.com/petergyang/video-explainer) (MIT License).
- Deterministic HTML-to-MP4 runtime powered by [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache-2.0 License).
- Bundled typography uses [Inter](fonts/OFL.txt) (SIL Open Font License 1.1).

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for full details.

---

## License

MIT — see [LICENSE](LICENSE).
