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
    ("hook", 0.0, 7.98, [("Lost your driving licence before a night out?", "ai"), ("In 2027 it can live on your phone,", "ai"), ("but nobody can check it by looking.", "ai")]),
    ("how", 7.98, 16.30, [("It'll sit in the GOV.UK Wallet app.", "ai"), ("And pubs in England and Wales can already accept digital proof of age,", "ai"), ("if they choose to.", "ai")]),
    ("what", 16.30, 21.79, [("On 9 December, the government and the DVLA", "ai"), ("tested it with identity-checking firms.", "ai")]),
    ("detail", 21.79, 28.08, [("Only firms on an official register can verify it,", "ai"), ("so a bouncer glancing at your screen won't count.", "ai")]),
    ("catch", 28.08, 33.38, [("The catch? There's no exact date yet,", "ai"), ("and you can still use the plastic card.", "ai")]),
    ("take", 33.38, 39.28, [("My take? Your licence is only as safe as your phone.", "haydn"), ("Set a strong passcode now.", "haydn")]),
    ("cta", 39.28, 42.6, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  22 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("phone,", "phone", "gov.uk", "dvla", "register", "passcode", "take?", "catch?", "licence", "plastic", "looking")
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

GREEN = (0.3, 0.85, 0.55)

def licence_card(ctx, x, y, w, h, a=1):
    # generic illustrated licence card: no real design, logo or flag
    ctx.set_source_rgba(0.93, 0.80, 0.86, a); rrect(ctx, x, y, w, h, 22); ctx.fill()
    ctx.set_source_rgba(0.80, 0.55, 0.68, a); rrect(ctx, x, y, w, h * 0.2, 22); ctx.fill()
    ctx.rectangle(x, y + h * 0.12, w, h * 0.08); ctx.fill()
    font(ctx, HEAD, h * 0.09); ctx.set_source_rgba(1, 1, 1, a)
    ctx.move_to(x + w * 0.06, y + h * 0.14); ctx.show_text("DRIVING LICENCE")
    # photo silhouette
    px, py, pw, ph = x + w * 0.06, y + h * 0.28, w * 0.28, h * 0.6
    ctx.set_source_rgba(0.75, 0.80, 0.88, a); rrect(ctx, px, py, pw, ph, 10); ctx.fill()
    ctx.set_source_rgba(0.45, 0.52, 0.62, a)
    ctx.arc(px + pw / 2, py + ph * 0.38, pw * 0.22, 0, 2 * math.pi); ctx.fill()
    ctx.arc(px + pw / 2, py + ph * 1.02, pw * 0.42, math.pi, 2 * math.pi); ctx.fill()
    # text lines
    for i in range(4):
        ctx.set_source_rgba(0.35, 0.28, 0.40, 0.55 * a)
        rrect(ctx, x + w * 0.40, y + h * (0.32 + i * 0.14), w * (0.5 - i * 0.07), h * 0.06, 4); ctx.fill()

def eye_cross(ctx, cx, cy, s, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_line_width(12); ctx.set_source_rgba(1, 1, 1, a)
    ctx.move_to(-90, 0); ctx.curve_to(-40, -60, 40, -60, 90, 0); ctx.curve_to(40, 60, -40, 60, -90, 0); ctx.stroke()
    ctx.arc(0, 0, 24, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*RED, a); ctx.set_line_width(14); ctx.move_to(-80, -70); ctx.line_to(80, 70); ctx.stroke()
    ctx.restore()

def tick(ctx, cx, cy, r, a=1):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(*GREEN, a); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.set_line_width(r * 0.28)
    ctx.move_to(cx - r * 0.45, cy); ctx.line_to(cx - r * 0.1, cy + r * 0.38); ctx.line_to(cx + r * 0.5, cy - r * 0.4); ctx.stroke()

def pint(ctx, cx, cy, s, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.move_to(-60, -100); ctx.line_to(60, -100); ctx.line_to(45, 110); ctx.line_to(-45, 110); ctx.close_path()
    ctx.set_source_rgba(0.95, 0.70, 0.20, a); ctx.fill()
    ctx.move_to(-62, -100); ctx.line_to(62, -100); ctx.line_to(58, -60); ctx.line_to(-58, -60); ctx.close_path()
    ctx.set_source_rgba(1, 0.98, 0.92, a); ctx.fill()
    ctx.restore()

def padlock(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(*col, a); ctx.set_line_width(22)
    ctx.arc(0, -40, 55, math.pi, 2 * math.pi); ctx.stroke()
    rrect(ctx, -85, -40, 170, 140, 22); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.arc(0, 15, 16, 0, 2 * math.pi); ctx.fill(); ctx.rectangle(-6, 15, 12, 40); ctx.fill()
    ctx.restore()

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("2027: your licence", WHITE), ("goes digital.", YEL), ("There's a catch.", WHITE)]
    else:
        lines = [("Your licence", WHITE), ("on your phone", YEL), ("in 2027.", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 520 + i * 108, HEAD, 92, col, 1)
    py = 840 + 8 * math.sin(lt * 2)
    phone(ctx, 330, py, 420, 560, 1)
    licence_card(ctx, 360, py + 110, 360, 230, 1)
    # wallet-style stacked cards behind
    for k in range(2):
        ctx.set_source_rgba(1, 1, 1, 0.10); rrect(ctx, 360, py + 360 + k * 50, 360, 40, 10); ctx.fill()
    if HOOK_VARIANT == "B":
        eye_cross(ctx, W / 2, py + 500, 0.55, 1)
    else:
        # "can't check by looking" chip arrives with the words
        pill(ctx, "CAN'T CHECK IT BY LOOKING", W / 2, py + 470, YEL, size=28, alpha=ease((lt - 5.8) / 0.3))

def scene_how(ctx, lt, d):
    split = 2.75
    if lt < split:
        a = ease(lt / 0.3)
        phone(ctx, 300, 470, 480, 800, a)
        text_c(ctx, "GOV.UK Wallet", W / 2, 590, BODY, 50, WHITE, a, bold=True)
        text_c(ctx, "(illustration)", W / 2, 640, BODY, 30, MUTED, a)
        ca = back((lt - 0.3) / 0.5)
        ctx.save(); ctx.translate(W / 2, 830); s = max(0.01, clamp(ca, 0, 1.2)); ctx.scale(s, s); ctx.translate(-W / 2, -830)
        licence_card(ctx, 345, 720, 390, 250, clamp(ca))
        ctx.restore()
        for k in range(2):
            ctx.set_source_rgba(1, 1, 1, 0.10 * a); rrect(ctx, 345, 1000 + k * 70, 390, 54, 12); ctx.fill()
    else:
        l2 = lt - split
        pa = back(l2 / 0.5)
        pint(ctx, 330, 860, max(0.01, clamp(pa, 0, 1.2) * 1.5), clamp(pa))
        # phone showing proof of age
        fa = ease((l2 - 0.4) / 0.4)
        phone(ctx, 560, 640, 360, 520, fa)
        text_c(ctx, "PROOF OF AGE", 740, 760, MONO, 30, WHITE, fa, bold=True)
        tick(ctx, 740, 880, 70, ease((l2 - 1.4) / 0.3))
        text_c(ctx, "18+", 740, 1040, HEAD, 90, YEL, ease((l2 - 1.4) / 0.3))
        text_c(ctx, "England & Wales", W / 2, 1270, BODY, 52, WHITE, ease((l2 - 0.6) / 0.4), bold=True)
        pill(ctx, "VENUE'S CHOICE", W / 2, 1310, YEL, size=28, alpha=ease((l2 - 4.2) / 0.3))

def scene_what(ctx, lt, d):
    pill(ctx, "TESTED  ·  9 DEC", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 680); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 120); e = ctx.text_extents("GDS + DVLA")
    g = cairo.LinearGradient(-e[4] / 2, 0, e[4] / 2, 0)
    g.add_color_stop_rgb(0, *CYAN); g.add_color_stop_rgb(1, 0.65, 0.55, 1)
    ctx.move_to(-e[4] / 2, 40); ctx.text_path("GDS + DVLA"); ctx.set_source(g); ctx.fill()
    ctx.restore()
    text_c(ctx, "Government Digital Service", W / 2, 810, BODY, 40, MUTED, ease((lt - 0.5) / 0.4))
    for i in range(3):
        a = back((lt - 2.9 - i * 0.35) / 0.45); al = clamp(a)
        cx = 270 + i * 270
        ctx.set_source_rgba(1, 1, 1, 0.10 * al); rrect(ctx, cx - 100, 920, 200, 220, 26); ctx.fill()
        # building icon
        ctx.set_source_rgba(1, 1, 1, 0.85 * al)
        ctx.move_to(cx - 60, 990); ctx.line_to(cx, 950); ctx.line_to(cx + 60, 990); ctx.close_path(); ctx.fill()
        for k in range(3): ctx.rectangle(cx - 50 + k * 40, 1000, 20, 70); ctx.fill()
        ctx.rectangle(cx - 65, 1075, 130, 14); ctx.fill()
        tick(ctx, cx + 70, 940, 26, al)
    text_c(ctx, "Identity-checking firms", W / 2, 1220, BODY, 50, WHITE, ease((lt - 3.0) / 0.4), bold=True)
    text_c(ctx, "Test licences and dummy data only", W / 2, 1290, BODY, 38, MUTED, ease((lt - 3.6) / 0.4))

def scene_detail(ctx, lt, d):
    text_c(ctx, "REGISTERED", W / 2, 560, HEAD, 110, YEL, ease(lt / 0.3))
    text_c(ctx, "CHECKERS ONLY", W / 2, 670, HEAD, 90, WHITE, ease((lt - 0.2) / 0.3))
    split = 3.0
    a1 = ease((lt - 0.4) / 0.4) * (1 - ease((lt - split) / 0.3))
    if a1 > 0.01:
        licence_card(ctx, 140, 800, 330, 210, a1)
        ctx.set_source_rgba(*CYAN, a1); ctx.set_line_width(8)
        ctx.move_to(500, 905); ctx.line_to(600, 905); ctx.stroke()
        ctx.move_to(585, 885); ctx.line_to(605, 905); ctx.line_to(585, 925); ctx.stroke()
        phone(ctx, 640, 760, 280, 400, a1)
        text_c(ctx, "VERIFIED", 780, 900, MONO, 30, WHITE, a1, bold=True)
        tick(ctx, 780, 1000, 50, ease((lt - 1.3) / 0.3) * a1)
        text_c(ctx, "via an approved checking service", W / 2, 1240, BODY, 40, MUTED, a1)
    a2 = ease((lt - split - 0.1) / 0.4)
    if a2 > 0.01:
        eye_cross(ctx, W / 2, 950, 1.3, a2)
        text_c(ctx, "A glance at your screen", W / 2, 1170, BODY, 54, WHITE, a2, bold=True)
        text_c(ctx, "won't count", W / 2, 1240, BODY, 54, RED, a2, bold=True)

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 110, RED, ease(lt / 0.3))
    cards = [("No exact date yet", "GDS just says 'next year'", 0.3, RED), ("Plastic card still works", "England, Scotland and Wales", 2.7, GREEN)]
    for i, (a1, a2, t0, col) in enumerate(cards):
        a = back((lt - t0) / 0.45)
        y = 700 + i * 260
        ctx.save(); ctx.translate(W / 2, y + 100); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 100))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 200, 32); ctx.fill()
        if col == RED:
            ctx.arc(200, y + 100, 46, 0, 2 * math.pi); ctx.set_source_rgba(*RED, al); ctx.fill()
            ctx.set_source_rgba(1, 1, 1, al); ctx.set_line_width(8)
            ctx.arc(200, y + 100, 28, 0, 2 * math.pi); ctx.stroke()
            ctx.move_to(200, y + 100); ctx.line_to(200, y + 82); ctx.move_to(200, y + 100); ctx.line_to(214, y + 108); ctx.stroke()
        else:
            tick(ctx, 200, y + 100, 46, al)
        font(ctx, BODY, 52, True); ctx.move_to(280, y + 95); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 147); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()
    text_c(ctx, "Using the digital one is your choice", W / 2, 1290, BODY, 40, MUTED, ease((lt - 3.4) / 0.4))

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 690, 840, 560, 36); ctx.fill()
    split = 3.6
    p1 = ease((lt - 0.3) / 0.4) * (1 - ease((lt - split) / 0.3))
    if p1 > 0.01:
        phone(ctx, 420, 740, 240, 360, p1)
        padlock(ctx, 540, 920, 0.7, YEL, p1)
        text_c(ctx, "Licence safe = phone safe", W / 2, 1180, BODY, 50, WHITE, p1, bold=True)
    p2 = ease((lt - split - 0.1) / 0.4)
    if p2 > 0.01:
        text_c(ctx, "Settings  >  Passcode", W / 2, 800, MONO, 36, MUTED, p2, bold=True)
        n = int(clamp((lt - split - 0.3) / 1.2) * 6 + 0.001)
        for k in range(6):
            ctx.arc(330 + k * 84, 930, 26, 0, 2 * math.pi)
            ctx.set_source_rgba(*(YEL if k < n else (1, 1, 1)), p2 if k < n else 0.25 * p2); ctx.fill()
        text_c(ctx, "Set a strong passcode now", W / 2, 1100, BODY, 52, YEL, p2, bold=True)
        text_c(ctx, "Not 123456. Not your birthday.", W / 2, 1170, BODY, 40, MUTED, ease((lt - split - 0.8) / 0.4))

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*CYAN); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "One tech story a day.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Explained by someone in IT.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))
    qa = ease((lt - 1.0) / 0.4)
    ctx.set_source_rgba(*YEL, 0.14 * qa); rrect(ctx, 110, 1060, 860, 150, 30); ctx.fill()
    text_c(ctx, "Phone or plastic at the pub?", W / 2, 1125, BODY, 48, WHITE, qa, bold=True)
    text_c(ctx, "Tell me in the comments", W / 2, 1180, BODY, 34, MUTED, qa)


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
    for t0 in (0.3, 2.7): add(st["catch"] + t0, thud(), 0.9)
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
