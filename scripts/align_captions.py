"""Align speech timestamps onto exact script.md tokens for clean multilingual captions & emphasis.

Usage:
  python align_captions.py <project_dir>
"""

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from common import parse_script, project_paths
from narrate import write_transcript


def _norm(tok: str) -> str:
    return re.sub(r"[^\w]+", "", tok.lower())


def align_scene_tokens(script_tokens: list[str], p_words: list[dict], t0: float, t1: float) -> list[dict]:
    if not script_tokens:
        return []
    if not p_words:
        a, b = t0 + 0.08, max(t0 + 0.28, t1 - 0.15)
        weights = [max(2, len(t)) for t in script_tokens]
        total_w = sum(weights)
        cur = a
        out = []
        for tok, w in zip(script_tokens, weights):
            dt = (b - a) * (w / total_w)
            out.append({"text": tok, "start": round(cur, 3), "end": round(cur + dt * 0.9, 3)})
            cur += dt
        return out

    if len(p_words) > 2 and p_words[-1]["start"] - p_words[-2]["end"] > 0.35 and p_words[-1]["end"] >= t1 - 0.25:
        if _norm(p_words[-1]["text"]) != _norm(script_tokens[-1]):
            p_words = p_words[:-1]

    s_norm = [_norm(t) for t in script_tokens]
    p_norm = [_norm(w["text"]) for w in p_words]

    sm = difflib.SequenceMatcher(None, s_norm, p_norm, autojunk=False)
    out: list[dict] = [None] * len(script_tokens)  # type: ignore

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                pw = p_words[j1 + k]
                out[i1 + k] = {
                    "text": script_tokens[i1 + k],
                    "start": round(pw["start"], 3),
                    "end": round(max(pw["start"] + 0.05, pw["end"]), 3),
                }
        elif tag == "replace":
            span_start = p_words[j1]["start"]
            span_end = p_words[j2 - 1]["end"]
            span_dur = max(0.08 * (i2 - i1), span_end - span_start)
            sub_toks = script_tokens[i1:i2]
            weights = [max(2, len(t)) for t in sub_toks]
            total_w = sum(weights)
            cur = span_start
            for idx, (tok, w) in enumerate(zip(sub_toks, weights)):
                dt = span_dur * (w / total_w)
                out[i1 + idx] = {
                    "text": tok,
                    "start": round(cur, 3),
                    "end": round(max(cur + 0.05, cur + dt * 0.94), 3),
                }
                cur += dt
        elif tag == "delete":
            prev_t = p_words[j1 - 1]["end"] if j1 > 0 else (t0 + 0.06)
            next_t = p_words[j1]["start"] if j1 < len(p_words) else min(t1 - 0.12, prev_t + 0.35 * (i2 - i1))
            if next_t <= prev_t + 0.05:
                next_t = min(t1 - 0.05, prev_t + 0.25 * (i2 - i1))
            sub_toks = script_tokens[i1:i2]
            weights = [max(2, len(t)) for t in sub_toks]
            total_w = sum(weights)
            cur = prev_t
            for idx, (tok, w) in enumerate(zip(sub_toks, weights)):
                dt = max(0.06, (next_t - prev_t) * (w / total_w))
                out[i1 + idx] = {
                    "text": tok,
                    "start": round(cur, 3),
                    "end": round(max(cur + 0.05, cur + dt * 0.92), 3),
                }
                cur += dt

    prev_end = t0
    for item in out:
        s = max(prev_end, min(t1 - 0.08, item["start"]))
        e = max(s + 0.06, min(t1 - 0.02, item["end"]))
        item["start"] = round(s, 3)
        item["end"] = round(e, 3)
        prev_end = e
    return out


def align_project(project_dir: str) -> None:
    paths = project_paths(project_dir)
    script = parse_script(paths["script"])
    raw_words = json.loads(Path(paths["words"]).read_text(encoding="utf-8"))

    all_clean: list[dict] = []
    for sc in script["scenes"]:
        sid = sc["id"]
        text = script["narration"].get(sid, "").strip()
        if not text:
            continue
        t0, t1 = float(sc["start"]), float(sc["end"])
        clean_text = text.replace(" — ", ", ")
        tokens = [t for t in clean_text.split() if t]
        scene_pw = [w for w in raw_words if t0 - 0.02 <= 0.5 * (w["start"] + w["end"]) < t1 + 0.02]
        all_clean.extend(align_scene_tokens(tokens, scene_pw, t0, t1))

    Path(paths["words"]).write_text(json.dumps(all_clean, ensure_ascii=False, indent=1), encoding="utf-8")
    total_dur = float(script["scenes"][-1]["end"])
    write_transcript(paths["transcript"], total_dur, script["scenes"], script["narration"], all_clean)
    print(f"Aligned {len(all_clean)} exact script words -> {paths['words']}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Align speech timestamps onto exact script.md tokens.")
    ap.add_argument("project", help="Project folder containing script.md and work/words.json")
    args = ap.parse_args()
    align_project(args.project)


if __name__ == "__main__":
    main()
