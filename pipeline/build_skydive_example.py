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
    ("hook", 0.0, 3.6, [("ChatGPT can now use your Mac for you.", "haydn"), ("Just by talking to it.", "haydn")]),
    ("what", 3.6, 10.4, [("On Monday, OpenAI launched Skydive", "ai"), ("inside the ChatGPT app for Mac.", "ai")]),
    ("how", 10.4, 18.0, [("It watches your screen as live video,", "ai"), ("then clicks, types and switches apps", "ai"), ("while you're still talking.", "ai")]),
    ("speed", 18.0, 25.0, [("OpenAI says it reacts up to 26 times faster.", "ai"), ("But that's reaction speed, not how long a whole job takes.", "ai")]),
    ("catch", 25.0, 32.0, [("The catch? It's Pro and Business Premium only,", "ai"), ("Mac only, and there's still no date for Pro users in the UK.", "ai")]),
    ("take", 32.0, 39.0, [("My take? I work in IT.", "haydn"), ("Before this goes anywhere near a work Mac,", "haydn"), ("I'd want to know exactly what it can see.", "haydn")]),
    ("cta", 39.0, 42.0, [("Follow for one tech story a day.", "ai")]),
]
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
    pill(ctx, "TODAY IN TECH  ·  17 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("skydive", "uk", "mac", "catch:", "take:")
            col = YEL if key else WHITE
            ctx.move_to(x, y); ctx.set_source_rgba(*col, vis * a); ctx.show_text(w)
            x += ctx.text_extents(w + " ")[4]

def mac_window(ctx, x, y, w, h, a=1):
    ctx.set_source_rgba(0.09, 0.13, 0.21, a); rrect(ctx, x, y, w, h, 26); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.14 * a); ctx.set_line_width(2); ctx.stroke()
    for i, c in enumerate([(1, .37, .34), (1, .74, .18), (.16, .79, .25)]):
        ctx.arc(x + 40 + i * 34, y + 36, 10, 0, 2 * math.pi); ctx.set_source_rgba(*c, a); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); ctx.rectangle(x, y + 70, w, 2); ctx.fill()

def cursor(ctx, x, y, s=1.0, a=1):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.move_to(0, 0); ctx.line_to(0, 52); ctx.line_to(14, 40); ctx.line_to(24, 62); ctx.line_to(33, 58)
    ctx.line_to(23, 36); ctx.line_to(40, 36); ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, a); ctx.fill_preserve(); ctx.set_source_rgba(0, 0, 0, a); ctx.set_line_width(3); ctx.stroke()
    ctx.restore()

def apps(ctx, x, y, w, t, a=1, active=-1):
    labels = ["Mail", "Docs", "Design", "Photos"]
    cols = [CYAN, (0.55, 0.45, 0.98), (0.98, 0.45, 0.6), (0.3, 0.85, 0.55)]
    gap = w / 4
    for i in range(4):
        cx = x + gap * i + gap / 2
        sc = 1.12 if i == active else 1.0
        sz = 120 * sc
        rrect(ctx, cx - sz / 2, y - sz / 2, sz, sz, 28)
        ctx.set_source_rgba(*cols[i], a * (1 if i == active else 0.75)); ctx.fill()
        text_c(ctx, labels[i], cx, y + 110, BODY, 30, WHITE, a * 0.85)
    return [x + gap * i + gap / 2 for i in range(4)]

def ripple(ctx, x, y, p, col=CYAN):
    if 0 <= p <= 1:
        ctx.arc(x, y, 20 + 70 * p, 0, 2 * math.pi); ctx.set_source_rgba(*col, 0.8 * (1 - p)); ctx.set_line_width(6); ctx.stroke()

def scene_hook(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "ChatGPT can now", W / 2, 520, HEAD, 92, WHITE, a)
    text_c(ctx, "use your Mac", W / 2, 625, HEAD, 92, YEL, ease((lt - 0.25) / 0.4))
    text_c(ctx, "for you.", W / 2, 730, HEAD, 92, WHITE, ease((lt - 0.5) / 0.4))
    wy = 820 + 60 * (1 - ease((lt - 0.3) / 0.6))
    mac_window(ctx, 130, wy, 820, 480, ease((lt - 0.3) / 0.5))
    xs = apps(ctx, 150, wy + 220, 780, lt, ease((lt - 0.5) / 0.5), active=int(lt * 1.6) % 4)
    i = int(lt * 1.6) % 4; f = (lt * 1.6) % 1
    px = xs[i - 1] if i > 0 else xs[3]; tx = xs[i]
    cx = px + (tx - px) * ease(f / 0.6)
    cursor(ctx, cx + 20, wy + 240, 1.2, ease((lt - 0.6) / 0.3))
    ripple(ctx, tx, wy + 220, (f - 0.6) / 0.4)

def scene_what(ctx, lt, d):
    pill(ctx, "NEW FROM OPENAI", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 190); e = ctx.text_extents("SKYDIVE")
    g = cairo.LinearGradient(-e[4] / 2, 0, e[4] / 2, 0)
    g.add_color_stop_rgb(0, *CYAN); g.add_color_stop_rgb(1, 0.65, 0.55, 1)
    ctx.move_to(-e[4] / 2, 60); ctx.text_path("SKYDIVE"); ctx.set_source(g); ctx.fill()
    ctx.restore()
    text_c(ctx, "Inside the ChatGPT app for Mac", W / 2, 940, BODY, 56, WHITE, ease((lt - 0.8) / 0.4), bold=True)
    # mini laptop
    la = ease((lt - 1.2) / 0.5); ly = 1040 + 40 * (1 - la)
    ctx.set_source_rgba(0.09, 0.13, 0.21, la); rrect(ctx, 300, ly, 480, 290, 18); ctx.fill()
    ctx.set_source_rgba(*CYAN, 0.25 * la); rrect(ctx, 322, ly + 22, 436, 246, 10); ctx.fill()
    ctx.set_source_rgba(0.6, 0.66, 0.75, la); rrect(ctx, 240, ly + 290, 600, 22, 10); ctx.fill()
    # voice wave
    for k in range(13):
        hh = 18 + 70 * abs(math.sin(lt * 6 + k * 0.7)) * la
        ctx.set_source_rgba(1, 1, 1, 0.9 * la); rrect(ctx, 398 + k * 22, ly + 145 - hh / 2, 12, hh, 6); ctx.fill()
    pill(ctx, "LAUNCHED 14 DEC 2026", W / 2, 1360 - 0, (1, 1, 1), size=26, alpha=ease((lt - 2.0) / 0.4) * 0)

def scene_how(ctx, lt, d):
    mac_window(ctx, 100, 470, 880, 640, ease(lt / 0.4))
    # LIVE badge
    la = ease((lt - 0.3) / 0.3)
    ctx.set_source_rgba(*RED, la); rrect(ctx, 770, 495, 180, 52, 26); ctx.fill()
    ctx.arc(800, 521, 9, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, la * (0.5 + 0.5 * math.sin(lt * 8))); ctx.fill()
    font(ctx, MONO, 26, True); ctx.move_to(820, 530); ctx.set_source_rgba(1, 1, 1, la); ctx.show_text("LIVE")
    # scanning line = live video
    sy = 560 + (lt * 260) % 520
    ctx.set_source_rgba(*CYAN, 0.25 * la); ctx.rectangle(100, sy, 880, 4); ctx.fill()
    step = int(lt / 1.6) % 4; f = (lt / 1.6) % 1
    xs = apps(ctx, 130, 700, 820, lt, ease((lt - 0.2) / 0.4), active=step)
    # typing field
    ta = ease((lt - 2.4) / 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.08 * ta); rrect(ctx, 160, 900, 760, 90, 20); ctx.fill()
    msg = "Make a clock in Illustrator"
    nchar = int(clamp((lt - 2.6) / 2.0) * len(msg))
    font(ctx, BODY, 40); ctx.move_to(190, 958); ctx.set_source_rgba(1, 1, 1, ta); ctx.show_text(msg[:nchar] + ("|" if int(lt * 3) % 2 else ""))
    px = xs[step - 1] if step > 0 else xs[0]; tx = xs[step]
    cursor(ctx, px + (tx - px) * ease(f / 0.5) + 20, 720, 1.2, ease((lt - 0.4) / 0.3))
    ripple(ctx, tx, 700, (f - 0.5) / 0.4)
    labels = ["CLICKS", "TYPES", "SWITCHES APPS"]
    for i, lb in enumerate(labels):
        aa = ease((lt - 1.2 - i * 1.4) / 0.35)
        pill(ctx, lb, W / 2 + (i - 1) * 300, 1180, YEL if i == 2 else CYAN, size=28, alpha=aa)

def scene_speed(ctx, lt, d):
    p = ease((lt - 0.2) / 1.6)
    n = 1 + 25 * p
    font(ctx, HEAD, 300); s = f"{int(round(n))}×"; e = ctx.text_extents(s)
    ctx.move_to(W / 2 - e[4] / 2, 800); ctx.set_source_rgb(*YEL); ctx.show_text(s)
    text_c(ctx, "faster reactions", W / 2, 900, BODY, 56, WHITE, ease((lt - 1.0) / 0.4), bold=True)
    text_c(ctx, "(OpenAI's own figure)", W / 2, 965, BODY, 40, MUTED, ease((lt - 1.3) / 0.4))
    for i, (lab, v) in enumerate([("Default", 17), ("Fastest", 26)]):
        ba = ease((lt - 2.0 - i * 0.5) / 0.6)
        y = 1060 + i * 110
        font(ctx, BODY, 40, True); ctx.move_to(130, y + 44); ctx.set_source_rgba(1, 1, 1, ba); ctx.show_text(lab)
        ctx.set_source_rgba(1, 1, 1, 0.1 * ba); rrect(ctx, 330, y, 620, 60, 30); ctx.fill()
        ctx.set_source_rgba(*(CYAN if i == 0 else YEL), ba); rrect(ctx, 330, y, max(60, 620 * v / 26 * ba), 60, 30); ctx.fill()
        font(ctx, MONO, 32, True); ctx.move_to(350, y + 42); ctx.set_source_rgba(*BG, ba); ctx.show_text(f"{v}×")

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 110, RED, ease(lt / 0.3))
    cards = [("Pro & Business Premium", "only"), ("Mac only", "Windows 'soon'"), ("UK Pro: no date yet", "Europe too")]
    for i, (a1, a2) in enumerate(cards):
        a = back((lt - 0.5 - i * 1.3) / 0.45)
        y = 680 + i * 230
        ctx.save(); ctx.translate(W / 2, y + 95); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 95))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 190, 32); ctx.fill()
        ctx.arc(200, y + 95, 46, 0, 2 * math.pi); ctx.set_source_rgba(*RED, al); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, al); ctx.set_line_width(10)
        ctx.move_to(180, y + 75); ctx.line_to(220, y + 115); ctx.move_to(220, y + 75); ctx.line_to(180, y + 115); ctx.stroke()
        font(ctx, BODY, 54, True); ctx.move_to(280, y + 90); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 38); ctx.move_to(280, y + 142); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 620, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 720, 840, 470, 36); ctx.fill()
    ma = ease((lt - 0.4) / 0.4)
    ctx.save(); ctx.translate(540, 880)
    ctx.move_to(-150, 0); ctx.curve_to(-60, -110, 60, -110, 150, 0); ctx.curve_to(60, 110, -60, 110, -150, 0); ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, ma); ctx.set_line_width(10); ctx.stroke()
    ctx.arc(0, 0, 46, 0, 2 * math.pi); ctx.set_source_rgba(*CYAN, ma); ctx.fill()
    ctx.arc(0, 0, 18, 0, 2 * math.pi); ctx.set_source_rgba(*BG, ma); ctx.fill()
    ctx.restore()
    text_c(ctx, "What can it actually see?", W / 2, 1080, BODY, 50, WHITE, ma, bold=True)
    text_c(ctx, "Ask before it touches a work Mac", W / 2, 1140, BODY, 38, MUTED, ease((lt - 0.9) / 0.4))

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*CYAN); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "One tech story a day.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Explained by someone in IT.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))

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
    add(st["speed"] + 0.2, rise(), 0.25)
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
