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
    ("hook", 0.0, 4.0, [("Got a text saying a £900 payment needs confirming?", "ai"), ("Don't call that number.", "ai")]),
    ("what", 4.0, 8.0, [("Trading Standards warned this week about fake texts", "ai"), ("pretending to be from Nationwide.", "ai")]),
    ("how", 8.0, 15.0, [("The text says a transaction for £944 needs confirming,", "ai"), ("and gives you a number to call.", "ai"), ("But that number belongs to the scammers.", "ai")]),
    ("trick", 15.0, 22.0, [("On the phone, a fake fraud team asks for your card details,", "ai"), ("your PIN, or your security codes.", "ai"), ("Some will tell you to move your savings to a safe account.", "ai")]),
    ("tell", 22.0, 29.0, [("Here's the tell.", "ai"), ("A real bank will never ask for your PIN,", "ai"), ("and will never ask you to move money to keep it safe.", "ai")]),
    ("do", 29.0, 38.0, [("So don't call the number in the text.", "ai"), ("Check your banking app, or call the number on the back of your card.", "ai"), ("And forward the text to 7726.", "ai")]),
    ("cta", 38.0, 41.0, [("Follow for the latest scams, told straight.", "ai")]),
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
    g.add_color_stop_rgba(0, *RED, 0.13); g.add_color_stop_rgba(1, *RED, 0)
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
    pill(ctx, "SCAM ALERT  ·  17 DEC", W / 2, 262, RED, fg=WHITE, size=26, alpha=0.95)
    ctx.set_source_rgba(1, 1, 1, 0.12); rrect(ctx, 140, 352, W - 280, 8, 4); ctx.fill()
    ctx.set_source_rgba(*RED, 1); rrect(ctx, 140, 352, (W - 280) * clamp(t / TOTAL), 8, 4); ctx.fill()
    # brand watermark
    font(ctx, HEAD, 30); a = "SCAMS TOLD "; b = "STRAIGHT"
    ea = ctx.text_extents(a); eb = ctx.text_extents(b); x0 = W / 2 - (ea[4] + eb[4]) / 2
    ctx.move_to(x0, 412); ctx.set_source_rgba(1, 1, 1, 0.6); ctx.show_text(a)
    ctx.move_to(x0 + ea[4], 412); ctx.set_source_rgba(*RED, 0.85); ctx.show_text(b)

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
            key = any(c.isdigit() for c in w) or w.strip(",.?'").lower() in ("pin", "never", "scammers", "fake")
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


def phone(ctx, x, y, w, h, a=1):
    ctx.set_source_rgba(0.06, 0.08, 0.13, a); rrect(ctx, x, y, w, h, 56); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.25 * a); ctx.set_line_width(4); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.15 * a); rrect(ctx, x + w / 2 - 70, y + 22, 140, 30, 15); ctx.fill()

def bubble(ctx, x, y, w, lines, a=1, size=36):
    h = 40 + len(lines) * size * 1.3
    ctx.set_source_rgba(0.20, 0.24, 0.31, a); rrect(ctx, x, y, w, h, 30); ctx.fill()
    for i, ln in enumerate(lines):
        font(ctx, BODY, size, i == 0); ctx.move_to(x + 30, y + 30 + size + i * size * 1.3)
        ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(ln)
    return h

def scene_hook(ctx, lt, d):
    pa = ease(lt / 0.4)
    phone(ctx, 200, 470, 680, 760, pa)
    text_c(ctx, "Messages  ·  now", W / 2, 580, BODY, 30, MUTED, pa)
    ba = ease((lt - 0.4) / 0.4)
    ctx.save(); ctx.translate(0, 30 * (1 - ba))
    bubble(ctx, 240, 630, 600, ["BANK ALERT:", "Transaction for £944.82", "requires confirmation.", "If this wasn't you, call", "0XXX XXX XXXX"], ba)
    ctx.restore()
    s = back((lt - 4.0) / 0.5)
    if lt > 4.0:
        ctx.save(); ctx.translate(W / 2, 1110); ctx.rotate(-0.06); ctx.scale(max(s, .01), max(s, .01))
        font(ctx, HEAD, 96); e = ctx.text_extents("DON'T CALL")
        rrect(ctx, -e[4] / 2 - 40, -95, e[4] + 80, 130, 24); ctx.set_source_rgb(*RED); ctx.fill()
        ctx.move_to(-e[4] / 2, 0); ctx.set_source_rgb(1, 1, 1); ctx.show_text("DON'T CALL")
        ctx.restore()

def scene_what(ctx, lt, d):
    a = ease(lt / 0.4)
    pill(ctx, "TRADING STANDARDS WARNING", W / 2, 560, YEL, fg=BG, size=34, alpha=a)
    text_c(ctx, "Fake texts", W / 2, 790, HEAD, 120, WHITE, ease((lt - 0.8) / 0.4))
    text_c(ctx, "pretending to be", W / 2, 900, BODY, 64, MUTED, ease((lt - 2.8) / 0.4), bold=True)
    text_c(ctx, "Nationwide", W / 2, 1040, HEAD, 120, RED, ease((lt - 3.4) / 0.4))
    text_c(ctx, "Warning issued 11 December", W / 2, 1170, BODY, 40, MUTED, ease((lt - 4.2) / 0.4))

def node(ctx, cx, cy, label, sub, col, a):
    ctx.arc(cx, cy, 95, 0, 2 * math.pi); ctx.set_source_rgba(*col, 0.2 * a); ctx.fill()
    ctx.arc(cx, cy, 95, 0, 2 * math.pi); ctx.set_source_rgba(*col, a); ctx.set_line_width(6); ctx.stroke()
    text_c(ctx, label, cx, cy + 16, HEAD, 44, WHITE, a)
    text_c(ctx, sub, cx, cy + 150, BODY, 34, MUTED, a, maxw=300)

def arrow(ctx, x0, x1, y, p, col):
    if p <= 0: return
    xe = x0 + (x1 - x0) * p
    ctx.set_source_rgba(*col, 0.9); ctx.set_line_width(8); ctx.move_to(x0, y); ctx.line_to(xe, y); ctx.stroke()
    if p > 0.9:
        ctx.move_to(xe, y); ctx.line_to(xe - 26, y - 18); ctx.line_to(xe - 26, y + 18); ctx.close_path(); ctx.fill()

def scene_how(ctx, lt, d):
    text_c(ctx, "HOW IT WORKS", W / 2, 600, HEAD, 80, WHITE, ease(lt / 0.4))
    y = 860
    node(ctx, 190, y, "TEXT", "'£944 needs confirming'", CYAN, ease((lt - 0.4) / 0.4))
    arrow(ctx, 295, 435, y, ease((lt - 4.0) / 0.6), MUTED)
    node(ctx, 540, y, "CALL", "the number in the text", YEL, ease((lt - 4.6) / 0.4))
    arrow(ctx, 645, 785, y, ease((lt - 6.0) / 0.6), MUTED)
    node(ctx, 890, y, "SCAM", "it's the scammers' line", RED, ease((lt - 6.6) / 0.4))

def scene_trick(ctx, lt, d):
    text_c(ctx, "THEY'LL ASK FOR", W / 2, 600, HEAD, 78, RED, ease(lt / 0.4))
    items = [("Card details", 2.6), ("Your PIN", 3.7), ("Security codes", 4.7), ("Move savings to a \"safe account\"", 6.0)]
    for i, (txt, t0) in enumerate(items):
        a = ease((lt - t0) / 0.35); y = 680 + i * 150
        if a <= 0: continue
        ctx.save(); ctx.translate(60 * (1 - a), 0)
        ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, 110, y, 860, 120, 28); ctx.fill()
        ctx.arc(185, y + 60, 32, 0, 2 * math.pi); ctx.set_source_rgba(*RED, a); ctx.fill()
        font(ctx, HEAD, 40); ctx.move_to(172, y + 75); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("!")
        font(ctx, BODY, 44 if i < 3 else 38, True); ctx.move_to(250, y + 76); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(txt)
        ctx.restore()

def scene_tell(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 640); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 150); e = ctx.text_extents("THE TELL")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*YEL); ctx.show_text("THE TELL")
    ctx.restore()
    for i, (a1, a2, t0) in enumerate([("Never asks for your PIN", "A real bank, by phone or text", 1.2), ("Never says 'move your money'", "There is no \"safe account\"", 3.8)]):
        a = ease((lt - t0) / 0.4); y = 760 + i * 230
        ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, 110, y, 860, 190, 32); ctx.fill()
        ctx.arc(200, y + 95, 46, 0, 2 * math.pi); ctx.set_source_rgba(0.3, 0.85, 0.55, a); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(10)
        ctx.move_to(178, y + 97); ctx.line_to(195, y + 115); ctx.line_to(225, y + 78); ctx.stroke()
        font(ctx, BODY, 41, True); ctx.move_to(280, y + 90); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 142); ctx.set_source_rgba(*MUTED, a); ctx.show_text(a2)

def scene_do(ctx, lt, d):
    text_c(ctx, "WHAT TO DO", W / 2, 600, HEAD, 90, WHITE, ease(lt / 0.4))
    items = [("Don't call the number in the text", 0.3), ("Check your banking app", 2.5), ("Or call the number on your card", 4.0), ("Forward the text to 7726", 6.0)]
    for i, (txt, t0) in enumerate(items):
        a = ease((lt - t0) / 0.35); y = 680 + i * 150
        if a <= 0: continue
        ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, 110, y, 860, 120, 28); ctx.fill()
        font(ctx, HEAD, 44); ctx.move_to(160, y + 78); ctx.set_source_rgba(*(RED if i == 0 else YEL), a); ctx.show_text(str(i + 1))
        font(ctx, BODY, 42, True); ctx.move_to(230, y + 76); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(txt)

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*RED); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "The latest scams.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Told straight.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))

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
    add(st["hook"] + 0.45, click(), 0.7); add(st["hook"] + 4.05, thud(), 0.9)
    for t0 in (0.4, 4.6, 6.6): add(st["how"] + t0, click(), 0.6)
    for t0 in (2.6, 3.7, 4.7, 6.0): add(st["trick"] + t0, thud(), 0.8)
    add(st["tell"] + 0.1, rise(), 0.25)
    for t0 in (0.2, 2.5, 4.0, 6.0): add(st["do"] + t0, click(), 0.6)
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
