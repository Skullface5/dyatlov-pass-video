#!/usr/bin/env python3
"""Build karaoke .ass captions for the Dyatlov shorts (one part per chapter).

Method (same as part 2): the DISPLAY text comes from the narration script
(sentences.json — correct spelling/casing); the TIMING comes from Groq Whisper
word timestamps of the actual master audio (groq_full.json, absolute seconds).
The two are aligned with difflib, gaps interpolated, tokens grouped into
<=24-char / <=6-word caption rows, emitted as ASS karaoke (\\k).

Each part opens with the previous chapter's closing line(s) as a recap hook,
then the spoken chapter title, then the chapter body.

usage: build_caps.py [part ...]   (default: 3 4 5)
"""
import json, re, difflib, sys, os

BASE = os.path.dirname(os.path.abspath(__file__))
SENT = os.environ.get("SENT", "/home/Alucard/Projects/vintage-dossier/02-videos/dyatlov-pass/vo/sentences.json")
FULL = os.environ.get("GROQ_FULL", "/home/Alucard/.hermes/cache/scratch/dya2/groq_full.json")

data = json.load(open(SENT))
ch = data["chapters"]
full = json.load(open(FULL))

TITLES = {
    3: "Chapter 3. The Escape.",
    4: "Chapter 4. The Ravine.",
    5: "Chapter 5. What Really Happened.",
}
# part -> (cut start, cut duration, chapter index (0-based) of the body, recap hook lines)
PARTS = {
    3: (129.20, 99.55, 2, [ch[1]["sentences"][-1]["text"]]),
    4: (225.05, 68.65, 3, [s["text"] for s in ch[2]["sentences"][-2:]]),
    5: (290.20, 120.65, 4, [ch[3]["sentences"][-1]["text"]]),
}


def norm(w):
    w = w.lower().replace("—", " ").replace("-", " ")
    return re.sub(r"[^a-z0-9 ]", "", w).strip()


def pieces(w):
    return [p for p in norm(w).split() if p]


def ts(x):
    x = max(0.0, float(x))
    h = int(x // 3600); m = int((x % 3600) // 60); s = x % 60
    return "%d:%02d:%05.2f" % (h, m, s)


HDR = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
       "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
       "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
       "MarginL, MarginR, MarginV, Encoding\n"
       "Style: Cap,DejaVu Sans Mono,62,&H00D2E6EF,&H00554F45,&H00151210,&H78000000,-1,0,0,0,100,100,0,0,1,5,3,2,70,70,330,1\n\n"
       "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")


def build(part):
    ss, t, ci, hooks = PARTS[part]
    display_txt = " ".join(hooks + [TITLES[part]] + [s["text"] for s in ch[ci]["sentences"]])
    display = display_txt.split()

    asr = [(x["start"] - ss, x["end"] - ss, x["word"])
           for x in full["words"] if ss - 0.15 <= x["start"] <= ss + t + 0.05]
    asr = [(a, b, w) for a, b, w in asr if norm(w)]

    disp = [{"text": w, "pieces": pieces(w) or [norm(w)]} for w in display]
    flat = [(p, i) for i, d in enumerate(disp) for p in d["pieces"]]
    asr_norm = [norm(w[2]) for w in asr]
    seq_disp = [p for p, _ in flat]

    sm = difflib.SequenceMatcher(None, seq_disp, asr_norm, autojunk=False)
    times = [None] * len(flat)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = (asr[j1 + k][0], asr[j1 + k][1])

    n = len(flat)
    last_end = asr[0][0]
    i = 0
    while i < n:
        if times[i] is not None:
            last_end = times[i][1]; i += 1; continue
        j = i
        while j < n and times[j] is None:
            j += 1
        nxt = times[j][0] if j < n else asr[-1][1] + 0.5
        span = max(0.15, nxt - last_end)
        cnt = j - i
        for k in range(cnt):
            times[i + k] = (last_end + span * k / cnt, last_end + span * (k + 1) / cnt)
        last_end = nxt; i = j

    toks = []
    for i, d in enumerate(disp):
        idx = [k for k, (p, o) in enumerate(flat) if o == i]
        s = times[idx[0]][0]; e = times[idx[-1]][1]
        toks.append((s, e, d["text"]))
    for i in range(1, len(toks)):
        if toks[i][0] < toks[i - 1][0]:
            toks[i] = (toks[i - 1][0], max(toks[i][1], toks[i - 1][1] + 0.05), toks[i][2])

    groups, cur, clen = [], [], 0
    for tk in toks:
        add = len(tk[2]) + (1 if cur else 0)
        if cur and (clen + add > 24 or len(cur) >= 6):
            groups.append(cur); cur, clen, add = [], 0, len(tk[2])
        cur.append(tk); clen += add
    if cur:
        groups.append(cur)

    out = [HDR]
    for i, g in enumerate(groups):
        start = g[0][0]
        end = groups[i + 1][0][0] if i + 1 < len(groups) else min(t, g[-1][1] + 0.45)
        if end - start < 0.35:
            end = start + 0.35
        segs = []
        for j, w in enumerate(g):
            nxt = g[j + 1][0] if j + 1 < len(g) else w[1]
            dur = max(0.05, nxt - w[0])
            segs.append("{\\k%d}%s " % (max(1, round(dur * 100)), w[2].upper()))
        out.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,%s\n" % (ts(start), ts(end), "".join(segs).rstrip()))

    path = os.path.join(BASE, "captions_p%d.ass" % part)
    open(path, "w").write("".join(out))
    print("part %d -> %s  (ss=%.2f t=%.2f)  lines=%d words=%d asr=%d" % (part, os.path.basename(path), ss, t, len(groups), len(toks), len(asr)))
    for g in groups[:4]:
        print("   %6.2f  %s" % (g[0][0], " ".join(w[2] for w in g)))
    print("    ...")
    for g in groups[-3:]:
        print("   %6.2f  %s" % (g[0][0], " ".join(w[2] for w in g)))


if __name__ == "__main__":
    parts = [int(a) for a in sys.argv[1:]] or [3, 4, 5]
    for p in parts:
        build(p)
