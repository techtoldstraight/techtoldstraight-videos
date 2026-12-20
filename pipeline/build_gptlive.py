import cairocffi as cairo, math, subprocess, sys, os, numpy as np, wave

W, H, FPS = 1080, 1920, 30
BG = (0.043, 0.071, 0.125)
CYAN = (0.22, 0.74, 0.97)
YEL = (0.98, 0.80, 0.08)
WHITE = (1, 1, 1)
MUTED = (0.58, 0.64, 0.72)
RED = (0.94, 0.27, 0.27)
HEAD = "Archivo Black"
BODY = "DM Sans"
MONO = "DejaVu Sans Mono"

# scene: (name, start, end, captions[(text, speaker)])
SCENES = [
    ("hook", 0.0, 6.95, [("Stop typing to ChatGPT on your phone.", "ai"), ("Show it instead,", "ai"), ("but check one setting before you do.", "ai")]),
    ("how", 6.95, 13.35, [("Point it at a menu and it translates.", "ai"), ("Show it flat-pack furniture", "ai"), ("and it talks you through each step.", "ai")]),
    ("what", 13.35, 21.35, [("It's GPT-Live-1.2,", "ai"), ("out from OpenAI on Friday.", "ai"), ("It sees your camera or your screen while you talk.", "ai")]),
    ("detail", 21.35, 27.11, [("OpenAI admits it can still misread small print,", "ai"), ("or say you've finished a step you skipped.", "ai")]),
    ("catch", 27.11, 32.55, [("Video needs a paid plan, Plus or above.", "ai"), ("Free users get a version without it.", "ai")]),
    ("take", 32.55, 41.83, [("My take? Keep client data off screen.", "haydn"), ("And that setting: video only trains the model if you opt in,", "haydn"), ("so check your data controls.", "haydn")]),
    ("cta", 41.83, 44.4, [("Follow for one tech story a day.", "ai")]),
]
HOOK_VARIANT = os.environ.get("HOOK_VARIANT", "A")
import json
CHUNK_T = {}
if os.path.exists("out/timings.json"):
    tj = json.load(open("out/timings.json"))
    SCENES = [(n, tj["scenes"][i][0], tj["scenes"][i][1], caps) for i, (n, _, _, caps) in enumerate(SCENES)]
    CHUNK_T = {i: tj["chunks"][i] for i in range(len(SCENES))}
TOTAL = SCENES[-1][2]

def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def font(ctx, fam, size, bold=False):
    ctx.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def wrap(ctx, text, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if ctx.text_extents(t)[4] > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def text_c(ctx, text, cx, y, fam, size, col, alpha=1, maxw=940, lh=1.12, bold=False):
    font(ctx, fam, size, bold)
    lines = wrap(ctx, text, maxw)
    for i, ln in enumerate(lines):
        e = ctx.text_extents(ln)
        ctx.move_to(cx - e[4] / 2, y + i * size * lh)
        ctx.set_source_rgba(*col, alpha); ctx.show_text(ln)
    return len(lines)

def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def pill(ctx, text, cx, y, col, fg=BG, size=30, alpha=1):
    font(ctx, MONO, size, True)
    e = ctx.text_extents(text); w = e[4] + 48; h = size + 28
    rrect(ctx, cx - w / 2, y, w, h, h / 2); ctx.set_source_rgba(*col, alpha); ctx.fill()
    ctx.move_to(cx - e[4] / 2, y + h / 2 + size * 0.36); ctx.set_source_rgba(*fg, alpha); ctx.show_text(text)

def background(ctx, t):
    ctx.set_source_rgb(*BG); ctx.paint()
    g = cairo.RadialGradient(W * 0.5, 820 + 60 * math.sin(t * 0.4), 50, W * 0.5, 820, 900)
    g.add_color_stop_rgba(0, *CYAN, 0.16); g.add_color_stop_rgba(1, *CYAN, 0)
    ctx.set_source(g); ctx.paint()
    ctx.set_line_width(1); ctx.set_source_rgba(1, 1, 1, 0.045)
    off = (t * 12) % 90
    for x in range(-90, W + 90, 90):
        ctx.move_to(x + off, 0); ctx.line_to(x + off, H)
    for y in range(-90, H + 90, 90):
        ctx.move_to(0, y + off); ctx.line_to(W, y + off)
    ctx.stroke()

def chrome(ctx, t):
    # top tag and progress bar (below Instagram's top bar)
    pill(ctx, "TODAY IN TECH  ·  20 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
    ctx.set_source_rgba(1, 1, 1, 0.12); rrect(ctx, 140, 352, W - 280, 8, 4); ctx.fill()
    ctx.set_source_rgba(*CYAN, 1); rrect(ctx, 140, 352, (W - 280) * clamp(t / TOTAL), 8, 4); ctx.fill()
    # brand watermark
    font(ctx, HEAD, 30); a = "TECH TOLD "; b = "STRAIGHT"
    ea = ctx.text_extents(a); eb = ctx.text_extents(b); x0 = W / 2 - (ea[4] + eb[4]) / 2
    ctx.move_to(x0, 412); ctx.set_source_rgba(1, 1, 1, 0.6); ctx.show_text(a)
    ctx.move_to(x0 + ea[4], 412); ctx.set_source_rgba(*YEL, 0.75); ctx.show_text(b)

def captions(ctx, t, s0, s1, caps, si=None):
    n = len(caps); seg = (s1 - s0) / n
    if si in CHUNK_T:
        ch = CHUNK_T[si]; i = 0
        for j, (a0, a1) in enumerate(ch):
            if t >= a0: i = j
        lt = t - ch[i][0]; seg = max(0.3, (ch[i][1] - ch[i][0]) / 0.85)
    else:
        i = min(n - 1, int((t - s0) / seg)); lt = (t - s0 - i * seg)
    txt, who = caps[i]
    a = 1.0 if (si == 0 and i == 0) else ease(lt / 0.18)  # first caption shows on frame 0
    font(ctx, BODY, 58, True)
    lines = wrap(ctx, txt, 900)
    bh = len(lines) * 70 + 50; by = 1430
    ctx.set_source_rgba(0, 0, 0, 0.55 * a); rrect(ctx, 70, by, W - 140, bh, 28); ctx.fill()
    words_total = len(txt.split()); shown = 0
    # word-by-word reveal over 70% of the chunk
    k = clamp(lt / (seg * 0.7)) * words_total
    for li, ln in enumerate(lines):
        e = ctx.text_extents(ln); x = W / 2 - e[4] / 2; y = by + 62 + li * 70
        for w in ln.split():
            shown += 1
            vis = 1.0 if shown <= k + 0.6 else 0.28
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("chatgpt", "gpt-live-1.2", "camera", "screen", "plus", "free", "video", "take?")
            col = YEL if key else WHITE
            ctx.move_to(x, y); ctx.set_source_rgba(*col, vis * a); ctx.show_text(w)
            x += ctx.text_extents(w + " ")[4]

def phone(ctx, x, y, w, h, a=1):
    ctx.set_source_rgba(0.09, 0.13, 0.21, a); rrect(ctx, x, y, w, h, 56); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.22 * a); ctx.set_line_width(4); ctx.stroke()
    ctx.set_source_rgba(0, 0, 0, 0.5 * a); rrect(ctx, x + w / 2 - 60, y + 22, 120, 30, 15); ctx.fill()

def viewfinder(ctx, x, y, w, h, a=1, col=WHITE):
    L = 50; ctx.set_source_rgba(*col, a); ctx.set_line_width(8)
    for (cx, cy, dx, dy) in [(x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)]:
        ctx.move_to(cx + dx * L, cy); ctx.line_to(cx, cy); ctx.line_to(cx, cy + dy * L)
    ctx.stroke()

def camera_icon(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    rrect(ctx, -70, -45, 140, 100, 20); ctx.set_source_rgba(*col, a); ctx.fill()
    rrect(ctx, -30, -62, 60, 24, 8); ctx.fill()
    ctx.arc(0, 5, 30, 0, 2 * math.pi); ctx.set_source_rgba(*BG, a); ctx.fill()
    ctx.arc(0, 5, 16, 0, 2 * math.pi); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.restore()

def screen_icon(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    rrect(ctx, -60, -95, 120, 190, 22); ctx.set_source_rgba(*col, a); ctx.set_line_width(12); ctx.stroke()
    for i in range(3):
        rrect(ctx, -36, -60 + i * 40, 72 - i * 18, 18, 9); ctx.set_source_rgba(*col, a * 0.8); ctx.fill()
    ctx.restore()

def wave_bars(ctx, cx, cy, lt, a=1, n=13, col=WHITE):
    for k in range(n):
        hh = 16 + 60 * abs(math.sin(lt * 6 + k * 0.7)) * a
        ctx.set_source_rgba(*col, 0.9 * a); rrect(ctx, cx - n * 11 + k * 22, cy - hh / 2, 12, hh, 6); ctx.fill()

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("ChatGPT can", WHITE), ("now see", YEL), ("your screen.", WHITE)]
    else:
        lines = [("Stop typing.", WHITE), ("Show ChatGPT", YEL), ("instead.", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 520 + i * 108, HEAD, 98, col, 1)
    py = 840 + 8 * math.sin(lt * 2)
    phone(ctx, 330, py, 420, 560, 1)
    viewfinder(ctx, 380, py + 90, 320, 250, 1, CYAN)
    ctx.arc(420, py + 130, 10, 0, 2 * math.pi); ctx.set_source_rgba(*RED, 0.5 + 0.5 * math.sin(lt * 8)); ctx.fill()
    if HOOK_VARIANT == "B":
        screen_icon(ctx, 540, py + 215, 0.75, WHITE, 0.9)
        sy = py + 100 + (lt * 140) % 230
        ctx.set_source_rgba(*CYAN, 0.35); ctx.rectangle(385, sy, 310, 4); ctx.fill()
    else:
        camera_icon(ctx, 540, py + 218, 0.8, WHITE, 0.9)
        for r in range(2):
            for c in range(7 - r):
                ctx.set_source_rgba(1, 1, 1, 0.10); rrect(ctx, 362 + r * 24 + c * 50, py + 390 + r * 52, 40, 42, 8); ctx.fill()
        ctx.set_source_rgba(*RED, 1); ctx.set_line_width(12)
        ctx.move_to(370, py + 385); ctx.line_to(710, py + 490); ctx.stroke()
    # "check one setting" chip arrives with the words
    pill(ctx, "CHECK 1 SETTING", W / 2, py + 470 if HOOK_VARIANT == "B" else 760, YEL, size=28, alpha=ease((lt - 4.6) / 0.3) if HOOK_VARIANT == "B" else 0)

def scene_what(ctx, lt, d):
    pill(ctx, "NEW FROM OPENAI  ·  18 DEC", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 700); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 120); e = ctx.text_extents("GPT-LIVE-1.2")
    g = cairo.LinearGradient(-e[4] / 2, 0, e[4] / 2, 0)
    g.add_color_stop_rgb(0, *CYAN); g.add_color_stop_rgb(1, 0.65, 0.55, 1)
    ctx.move_to(-e[4] / 2, 40); ctx.text_path("GPT-LIVE-1.2"); ctx.set_source(g); ctx.fill()
    ctx.restore()
    text_c(ctx, "ChatGPT voice can now see", W / 2, 840, BODY, 56, WHITE, ease((lt - 0.8) / 0.4), bold=True)
    ca = back((lt - 5.3) / 0.5); sa = back((lt - 6.2) / 0.5)
    camera_icon(ctx, 340, 1060, max(0.01, ca * 1.1), CYAN, clamp(ca))
    screen_icon(ctx, 740, 1060, max(0.01, sa * 0.9), YEL, clamp(sa))
    text_c(ctx, "CAMERA", 340, 1220, MONO, 34, WHITE, clamp(ca), bold=True)
    text_c(ctx, "SCREEN", 740, 1220, MONO, 34, WHITE, clamp(sa), bold=True)
    wave_bars(ctx, W / 2, 1300, lt, ease((lt - 1.0) / 0.4) * 0.8)

def scene_how(ctx, lt, d):
    phone(ctx, 270, 450, 540, 860, ease(lt / 0.3))
    viewfinder(ctx, 320, 540, 440, 620, ease((lt - 0.2) / 0.3), CYAN)
    if lt < 2.55:
        ma = ease((lt - 0.3) / 0.4)
        ctx.set_source_rgba(0.96, 0.93, 0.85, ma); rrect(ctx, 380, 610, 320, 470, 16); ctx.fill()
        text_c(ctx, "MENÚ", 540, 690, HEAD, 52, BG, ma)
        tr = ease((lt - 1.2) / 0.5)
        items = [("Sopa del día", "Soup of the day"), ("Pollo asado", "Roast chicken"), ("Tarta de queso", "Cheesecake")]
        for i, (es, en) in enumerate(items):
            y = 790 + i * 95
            text_c(ctx, es, 540, y, BODY, 38, BG, ma * (1 - tr), bold=True)
            text_c(ctx, en, 540, y, BODY, 38, (0.05, 0.45, 0.75), ma * tr, bold=True)
        pill(ctx, "TRANSLATED", W / 2, 1180, YEL, size=28, alpha=tr)
    else:
        lt2 = lt - 2.55
        ba = ease(lt2 / 0.4)
        # flat-pack box
        ctx.set_source_rgba(0.80, 0.62, 0.40, ba); rrect(ctx, 400, 640, 280, 180, 10); ctx.fill()
        ctx.set_source_rgba(0.6, 0.45, 0.28, ba); ctx.rectangle(400, 700, 280, 14); ctx.fill()
        text_c(ctx, "FLAT-PACK", 540, 790, MONO, 30, BG, ba, bold=True)
        for i, st in enumerate(["Step 1: Panels A + B", "Step 2: Insert dowels", "Step 3: Attach doors"]):
            sa = ease((lt2 - 0.8 - i * 0.9) / 0.35)
            y = 880 + i * 95
            ctx.set_source_rgba(1, 1, 1, 0.10 * sa); rrect(ctx, 330, y, 420, 74, 18); ctx.fill()
            ctx.arc(375, y + 37, 20, 0, 2 * math.pi); ctx.set_source_rgba(0.3, 0.85, 0.55, sa); ctx.fill()
            ctx.set_source_rgba(*BG, sa); ctx.set_line_width(6)
            ctx.move_to(365, y + 37); ctx.line_to(373, y + 46); ctx.line_to(386, y + 28); ctx.stroke()
            font(ctx, BODY, 32, True); ctx.move_to(410, y + 48); ctx.set_source_rgba(1, 1, 1, sa); ctx.show_text(st)

def scene_detail(ctx, lt, d):
    text_c(ctx, "NOT PERFECT", W / 2, 580, HEAD, 110, YEL, ease(lt / 0.3))
    text_c(ctx, "(OpenAI's own warning)", W / 2, 650, BODY, 40, MUTED, ease((lt - 0.4) / 0.4))
    cards = [("Can misread", "small print", 0.3), ("May say you finished", "a step you skipped", 3.3)]
    for i, (a1, a2, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45); al = clamp(a * 1.5)
        y = 740 + i * 270
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 220, 32); ctx.fill()
        # warning triangle
        ctx.move_to(200, y + 60); ctx.line_to(250, y + 150); ctx.line_to(150, y + 150); ctx.close_path()
        ctx.set_source_rgba(*YEL, al); ctx.fill()
        font(ctx, HEAD, 56); ctx.move_to(190, y + 140); ctx.set_source_rgba(*BG, al); ctx.show_text("!")
        font(ctx, BODY, 54, True); ctx.move_to(290, y + 100); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 46); ctx.move_to(290, y + 160); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
    # magnifier over tiny text
    ma = ease((lt - 0.8) / 0.4)
    for k in range(4):
        ctx.set_source_rgba(1, 1, 1, 0.25 * ma); rrect(ctx, 380, 1290 + k * 16, 320 - k * 40, 6, 3); ctx.fill()

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 110, RED, ease(lt / 0.3))
    cards = [("Video: paid plans only", "Plus, Pro, Business, Enterprise"), ("Free & Go: no video", "they get a lighter 'Quip' model"), ("Rolling out gradually", "not everyone has it yet")]
    for i, (a1, a2) in enumerate(cards):
        a = back((lt - 0.5 - i * 1.3) / 0.45)
        y = 680 + i * 230
        ctx.save(); ctx.translate(W / 2, y + 95); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 95))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 190, 32); ctx.fill()
        ctx.arc(200, y + 95, 46, 0, 2 * math.pi); ctx.set_source_rgba(*RED, al); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, al); ctx.set_line_width(10)
        ctx.move_to(180, y + 75); ctx.line_to(220, y + 115); ctx.move_to(220, y + 75); ctx.line_to(180, y + 115); ctx.stroke()
        font(ctx, BODY, 52, True); ctx.move_to(280, y + 90); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 142); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 690, 840, 560, 36); ctx.fill()
    # part 1: client data off screen
    p1 = ease((lt - 0.3) / 0.4) * (1 - ease((lt - 3.15) / 0.3))
    if p1 > 0.01:
        screen_icon(ctx, 540, 900, 1.1, WHITE, p1)
        ctx.set_source_rgba(*RED, p1); ctx.set_line_width(14)
        ctx.arc(540, 900, 150, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(434, 794); ctx.line_to(646, 1006); ctx.stroke()
        text_c(ctx, "Client data off screen", W / 2, 1140, BODY, 50, WHITE, p1, bold=True)
    # part 2: data controls toggle
    p2 = ease((lt - 3.35) / 0.4)
    if p2 > 0.01:
        text_c(ctx, "Settings  >  Data controls", W / 2, 800, MONO, 36, MUTED, p2, bold=True)
        ctx.set_source_rgba(1, 1, 1, 0.10 * p2); rrect(ctx, 170, 860, 740, 130, 26); ctx.fill()
        font(ctx, BODY, 38, True); ctx.move_to(210, 912); ctx.set_source_rgba(1, 1, 1, p2); ctx.show_text("Include your")
        ctx.move_to(210, 958); ctx.show_text("video recordings")
        rrect(ctx, 730, 895, 130, 64, 32); ctx.set_source_rgba(*MUTED, 0.5 * p2); ctx.fill()
        ctx.arc(762, 927, 26, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, p2); ctx.fill()
        text_c(ctx, "OFF unless you opt in", W / 2, 1080, BODY, 50, YEL, ease((lt - 6.5) / 0.4), bold=True)
        text_c(ctx, "Worth a 10-second check", W / 2, 1150, BODY, 40, MUTED, ease((lt - 7.5) / 0.4))

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*CYAN); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "One tech story a day.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Explained by someone in IT.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))
    qa = ease((lt - 1.0) / 0.4)
    ctx.set_source_rgba(*YEL, 0.14 * qa); rrect(ctx, 130, 1070, 820, 130, 30); ctx.fill()
    text_c(ctx, "Would you let it see your screen?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
    text_c(ctx, "Tell me in the comments", W / 2, 1178, BODY, 34, MUTED, qa)


FUN = {n: globals()["scene_" + n] for n, *_ in SCENES}

def draw(ctx, t):
    background(ctx, t)
    for name, s0, s1, caps in SCENES:
        if s0 <= t < s1 or (name == "cta" and t >= s0):
            lt = t - s0
            ctx.save()
            # first scene is fully visible on frame 0 (it is the feed preview and the cover)
            fade = 1.0 if name == SCENES[0][0] else ease(lt / 0.25)
            ctx.push_group(); FUN[name](ctx, lt, s1 - s0); ctx.pop_group_to_source(); ctx.paint_with_alpha(fade)
            ctx.restore()
            captions(ctx, t, s0, s1, caps, [x[0] for x in SCENES].index(name))
    chrome(ctx, t)

def surface():
    return cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)

def still(t, path):
    s = surface(); ctx = cairo.Context(s); draw(ctx, t); s.write_to_png(path)

def render_scene(i):
    name, s0, s1, _ = SCENES[i]
    n = int(round((s1 - s0) * FPS))
    out = f"out/scene{i}.mp4"; tmp = f"out/scene{i}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    s = surface(); ctx = cairo.Context(s)
    for f in range(n):
        draw(ctx, s0 + f / FPS); s.flush()
        p.stdin.write(bytes(s.get_data()))
    p.stdin.close(); p.wait()
    if p.returncode == 0: os.replace(tmp, out)

# ---- sound effects (synthesised, ours to use) ----
SR = 48000
def sfx():
    out = np.zeros(int(TOTAL * SR) + SR)
    rng = np.random.default_rng(1)
    def add(t, sig, g):
        i = int(t * SR); out[i:i + len(sig)] += sig[:len(out) - i] * g
    def whoosh(d=0.45):
        n = int(d * SR); x = rng.standard_normal(n)
        env = np.sin(np.linspace(0, np.pi, n)) ** 2
        # simple moving low-pass that sweeps
        y = np.convolve(x, np.ones(40) / 40, mode="same")
        return y * env
    def click():
        n = int(0.03 * SR); return rng.standard_normal(n) * np.exp(-np.linspace(0, 12, n))
    def thud():
        n = int(0.25 * SR); tt = np.linspace(0, 0.25, n)
        return np.sin(2 * np.pi * (110 - 200 * tt) * tt) * np.exp(-tt * 18)
    def rise(d=1.6):
        n = int(d * SR); tt = np.linspace(0, d, n)
        return np.sin(2 * np.pi * (300 * tt + 250 * tt ** 2)) * np.minimum(1, tt * 4) * np.exp(-(tt - d) ** 2 * 0) * 0.5 * (1 - tt / d * 0.3)
    for name, s0, s1, _ in SCENES:
        add(max(0, s0 - 0.15), whoosh(), 0.5)
    st = {n: s0 for n, s0, s1, _ in SCENES}; en = {n: s1 for n, s0, s1, _ in SCENES}
    k = 0
    while 0.6 + k / 1.6 + 0.375 < en["hook"]: add(0.6 + k / 1.6 + 0.375, click(), 0.6); k += 1
    k = 0
    while st["how"] + k * 1.6 + 0.8 < en["how"]: add(st["how"] + k * 1.6 + 0.8, click(), 0.6); k += 1
    add(st["detail"] + 0.2, rise(), 0.25)
    for i in range(3): add(st["catch"] + 0.7 + i * 1.3, thud(), 0.9)
    out = out / max(1e-9, np.abs(out).max()) * 0.5
    with wave.open("out/sfx.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    if sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]): still(t, f"out/still_{t:05.1f}.png")
    elif sys.argv[1] == "scene":
        render_scene(int(sys.argv[2]))
    elif sys.argv[1] == "sfx":
        sfx()
