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
    ("hook", 0.0, 10.48, [("Before you pay for Notepad's AI,", "ai"), ("know this: on ordinary Windows 11 PCs", "ai"), ("it wants Microsoft 365,", "ai"), ("but two Paint tools are still free.", "ai")]),
    ("how", 10.48, 18.09, [("Generative Erase and Remove Background", "ai"), ("still work without signing in.", "ai"), ("Don't want AI?", "ai"), ("Turn it off in Notepad's settings.", "ai")]),
    ("what", 18.09, 26.71, [("Windows Latest found Notepad's", "ai"), ("Write, Rewrite and Summarize", "ai"), ("now ask you to sign in, then to pay.", "ai"), ("Paint's Image Creator too.", "ai")]),
    ("detail", 26.71, 34.79, [("Microsoft 365 Personal and Family", "ai"), ("include 60 AI credits a month.", "ai"), ("Microsoft hasn't formally announced the change.", "ai")]),
    ("catch", 34.79, 41.19, [("Copilot+ PCs can run Notepad's writing tools", "ai"), ("on the device,", "ai"), ("and Notepad itself stays free.", "ai")]),
    ("take", 41.19, 45.92, [("My take?", "haydn"), ("Don't paste work documents", "haydn"), ("into a personal AI account anyway.", "haydn")]),
    ("cta", 45.92, 48.7, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  27 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.?:'").lower() in ("notepad", "notepad's", "paint", "free", "pay", "pay.", "microsoft", "copilot+", "off", "take", "rewrite", "generative", "erase")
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

def window(ctx, x, y, w, h, title, a=1):
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, x, y, w, h, 24); ctx.fill()
    ctx.set_source_rgba(0.85, 0.87, 0.91, a); rrect(ctx, x, y, w, 70, 24); ctx.fill(); ctx.rectangle(x, y + 40, w, 30); ctx.fill()
    font(ctx, BODY, 30, True); ctx.move_to(x + 30, y + 46); ctx.set_source_rgba(0.15, 0.17, 0.22, a); ctx.show_text(title)
    for k, c in enumerate([(0.94, 0.27, 0.27), (0.98, 0.75, 0.1), (0.3, 0.8, 0.45)]):
        ctx.arc(x + w - 40 - k * 40, y + 35, 11, 0, 2 * math.pi); ctx.set_source_rgba(*c, a); ctx.fill()

def lock(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(*col, a); ctx.set_line_width(16)
    ctx.arc(0, -30, 42, math.pi, 0); ctx.stroke()
    rrect(ctx, -65, -30, 130, 105, 18); ctx.fill()
    ctx.arc(0, 15, 14, 0, 2 * math.pi); ctx.set_source_rgba(*BG, a); ctx.fill()
    ctx.restore()

def tick(ctx, cx, cy, r, col, a=1):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.set_line_width(r * 0.28)
    ctx.move_to(cx - r * 0.45, cy); ctx.line_to(cx - r * 0.1, cy + r * 0.38); ctx.line_to(cx + r * 0.5, cy - r * 0.38); ctx.stroke()

GREEN = (0.30, 0.85, 0.55)

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("Pay for", WHITE), ("Notepad's AI?", YEL), ("Read this first.", WHITE)]
    else:
        lines = [("Notepad's AI", WHITE), ("now wants", YEL), ("Microsoft 365", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 520 + i * 108, HEAD, 96, col, 1)
    py = 800 + 6 * math.sin(lt * 2)
    window(ctx, 150, py, 780, 420, "Untitled - Notepad")
    for k in range(4):
        ctx.set_source_rgba(0.6, 0.63, 0.7, 1); rrect(ctx, 190, py + 110 + k * 44, 560 - k * 90, 16, 8); ctx.fill()
    # Rewrite button
    ctx.set_source_rgba(*CYAN, 1); rrect(ctx, 650, py + 95, 240, 66, 33); ctx.fill()
    font(ctx, BODY, 32, True); ctx.move_to(712, py + 139); ctx.set_source_rgba(*BG, 1); ctx.show_text("Rewrite")
    # paywall dialog
    ctx.set_source_rgba(*BG, 0.96); rrect(ctx, 300, py + 230, 480, 160, 26); ctx.fill_preserve()
    ctx.set_source_rgba(*YEL, 1); ctx.set_line_width(4); ctx.stroke()
    lock(ctx, 375, py + 312, 0.55, YEL, 1)
    font(ctx, BODY, 34, True); ctx.move_to(430, py + 300); ctx.set_source_rgba(1, 1, 1, 1); ctx.show_text("Subscription")
    ctx.move_to(430, py + 342); ctx.show_text("required")
    pul = 0.85 + 0.15 * math.sin(lt * 5)
    font(ctx, BODY, 26, True); ctx.move_to(630, py + 345); ctx.set_source_rgba(*CYAN, pul); ctx.show_text("View plans")
    # payoff chip, on screen from frame 0
    pill(ctx, "2 PAINT TOOLS STILL FREE", W / 2, py + 455, GREEN, size=34, alpha=1)

def scene_how(ctx, lt, d):
    if lt < 4.2:
        window(ctx, 150, 470, 780, 300, "Paint", ease(lt / 0.3))
        # canvas with a shape being erased
        a = ease(lt / 0.3)
        ctx.set_source_rgba(0.55, 0.75, 0.95, a); rrect(ctx, 190, 560, 700, 180, 12); ctx.fill()
        er = clamp((lt - 0.4) / 1.5)
        ctx.arc(420, 650, 60, 0, 2 * math.pi); ctx.set_source_rgba(0.95, 0.5, 0.2, a * (1 - er)); ctx.fill()
        ctx.arc(660, 650, 60, 0, 2 * math.pi); ctx.set_source_rgba(0.3, 0.55, 0.3, a); ctx.fill()
        for i, (t1, t2) in enumerate([("Generative Erase", "no sign-in needed"), ("Remove Background", "no sign-in needed")]):
            ca = back((lt - 0.3 - i * 0.9) / 0.45); al = clamp(ca * 1.5)
            y = 830 + i * 210
            ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 180, 32); ctx.fill()
            tick(ctx, 200, y + 90, 46, GREEN, al)
            font(ctx, BODY, 54, True); ctx.move_to(280, y + 85); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(t1)
            font(ctx, BODY, 38); ctx.move_to(280, y + 140); ctx.set_source_rgba(*MUTED, al); ctx.show_text(t2)
        pill(ctx, "FREE", W / 2, 1270, GREEN, size=36, alpha=ease((lt - 2.0) / 0.3))
    else:
        l2 = lt - 4.2; a = ease(l2 / 0.3)
        text_c(ctx, "Don't want AI?", W / 2, 600, HEAD, 90, YEL, a)
        text_c(ctx, "Notepad  >  Settings", W / 2, 720, MONO, 40, MUTED, a, bold=True)
        ctx.set_source_rgba(1, 1, 1, 0.10 * a); rrect(ctx, 150, 790, 780, 160, 30); ctx.fill()
        font(ctx, BODY, 50, True); ctx.move_to(200, 888); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("AI features")
        k = ease((l2 - 1.0) / 0.4)
        on = (CYAN[0] * (1 - k) + MUTED[0] * k, CYAN[1] * (1 - k) + MUTED[1] * k, CYAN[2] * (1 - k) + MUTED[2] * k)
        rrect(ctx, 740, 835, 150, 74, 37); ctx.set_source_rgba(*on, a); ctx.fill()
        ctx.arc(853 - 76 * k, 872, 30, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()
        text_c(ctx, "OFF", W / 2, 1080, HEAD, 110, WHITE, ease((l2 - 1.3) / 0.3))

def scene_what(ctx, lt, d):
    pill(ctx, "REPORTED BY WINDOWS LATEST  ·  22 DEC", W / 2, 470, CYAN, size=28, alpha=ease(lt / 0.3))
    for i, f in enumerate(["Write", "Rewrite", "Summarize"]):
        a = back((lt - 0.3 - i * 0.6) / 0.4); al = clamp(a * 1.5)
        x = 140 + i * 280
        ctx.set_source_rgba(1, 1, 1, 0.10 * al); rrect(ctx, x, 580, 250, 100, 26); ctx.fill()
        text_c(ctx, f, x + 125, 645, BODY, 42, WHITE, al, maxw=240, bold=True)
    steps = [("1", "Sign in", CYAN, 3.9), ("2", "Pay", YEL, 5.9)]
    for i, (n, s, col, t0) in enumerate(steps):
        a = back((lt - t0) / 0.45); al = clamp(a * 1.5)
        y = 760 + i * 200
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 190, y, 700, 160, 32); ctx.fill()
        ctx.arc(290, y + 80, 50, 0, 2 * math.pi); ctx.set_source_rgba(*col, al); ctx.fill()
        text_c(ctx, n, 290, y + 102, HEAD, 60, BG, al)
        font(ctx, HEAD, 70); ctx.move_to(380, y + 106); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(s)
    if True:
        a = ease((lt - 6.6) / 0.4)
        ctx.set_source_rgba(*RED, 0.18 * a); rrect(ctx, 190, 1190, 700, 110, 28); ctx.fill()
        text_c(ctx, "+ Paint's Image Creator", W / 2, 1262, BODY, 46, WHITE, a, bold=True)

def scene_detail(ctx, lt, d):
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 300); e = ctx.text_extents("60")
    ctx.move_to(-e[4] / 2, 100); ctx.set_source_rgb(*YEL); ctx.show_text("60")
    ctx.restore()
    text_c(ctx, "AI credits a month", W / 2, 940, BODY, 62, WHITE, ease((lt - 1.5) / 0.4), bold=True)
    text_c(ctx, "with Microsoft 365 Personal or Family", W / 2, 1010, BODY, 40, MUTED, ease((lt - 1.8) / 0.4))
    a = back((lt - 5.2) / 0.45); al = clamp(a * 1.5)
    ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, 1100, 860, 200, 32); ctx.fill()
    ctx.move_to(200, 1150); ctx.line_to(250, 1240); ctx.line_to(150, 1240); ctx.close_path()
    ctx.set_source_rgba(*YEL, al); ctx.fill()
    font(ctx, HEAD, 56); ctx.move_to(190, 1230); ctx.set_source_rgba(*BG, al); ctx.show_text("!")
    font(ctx, BODY, 48, True); ctx.move_to(290, 1190); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text("No formal announcement")
    font(ctx, BODY, 38); ctx.move_to(290, 1248); ctx.set_source_rgba(*MUTED, al); ctx.show_text("from Microsoft yet")

def scene_catch(ctx, lt, d):
    text_c(ctx, "STILL FREE", W / 2, 560, HEAD, 110, GREEN, ease(lt / 0.3))
    cards = [("Copilot+ PCs", "writing tools run on the device"), ("Notepad itself", "the plain text editor"), ("Paint's Erase tools", "no sign-in needed")]
    for i, (a1, a2) in enumerate(cards):
        a = back((lt - 0.4 - i * 1.6) / 0.45)
        y = 680 + i * 230
        ctx.save(); ctx.translate(W / 2, y + 95); sc = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(sc, sc); ctx.translate(-W / 2, -(y + 95))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 190, 32); ctx.fill()
        tick(ctx, 200, y + 95, 46, GREEN, al)
        font(ctx, BODY, 52, True); ctx.move_to(280, y + 90); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 142); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 690, 840, 560, 36); ctx.fill()
    p = ease((lt - 0.6) / 0.4)
    # work document
    ctx.set_source_rgba(1, 1, 1, p); rrect(ctx, 230, 780, 200, 260, 16); ctx.fill()
    for k in range(5):
        ctx.set_source_rgba(*MUTED, p); rrect(ctx, 260, 830 + k * 38, 140 - (k % 2) * 40, 12, 6); ctx.fill()
    text_c(ctx, "WORK", 330, 1080, MONO, 34, WHITE, p, bold=True)
    # personal AI account
    ctx.arc(750, 910, 110, 0, 2 * math.pi); ctx.set_source_rgba(*CYAN, 0.25 * p); ctx.fill()
    ctx.arc(750, 870, 38, 0, 2 * math.pi); ctx.set_source_rgba(*CYAN, p); ctx.fill()
    ctx.arc(750, 990, 70, math.pi, 0); ctx.fill()
    text_c(ctx, "PERSONAL AI", 750, 1080, MONO, 34, WHITE, p, bold=True)
    x = ease((lt - 1.4) / 0.4)
    ctx.set_source_rgba(*RED, x); ctx.set_line_width(16)
    ctx.move_to(470, 910); ctx.line_to(470 + 140 * x, 910); ctx.stroke()
    ctx.arc(540, 910, 52, 0, 2 * math.pi); ctx.set_source_rgba(*RED, x); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, x); ctx.set_line_width(10)
    ctx.move_to(520, 890); ctx.line_to(560, 930); ctx.move_to(560, 890); ctx.line_to(520, 930); ctx.stroke()
    text_c(ctx, "Keep them apart", W / 2, 1180, BODY, 52, YEL, ease((lt - 2.2) / 0.4), bold=True)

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
    text_c(ctx, "Would you pay for Notepad's AI?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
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

