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
    ("hook", 0.0, 6.646, [("If you're with Vodafone, stop.", "ai"), ("Before you click that hack warning email,", "ai"), ("check it in the app instead.", "ai")]),
    ("how", 6.646, 16.491, [("Open the My Vodafone app,", "ai"), ("or type the website in yourself.", "ai"), ("And if anyone calls or texts about the hack,", "ai"), ("hang up and ring the number on Vodafone's own site.", "ai")]),
    ("what", 16.491, 23.094, [("Vodafone says someone got into some of its systems", "ai"), ("on 22 December.", "ai"), ("It took them offline straight away.", "ai")]),
    ("detail", 23.094, 30.939, [("Fewer than 25,000 customers were affected,", "ai"), ("out of about 30 million.", "ai"), ("What was accessed varies from person to person.", "ai")]),
    ("catch", 30.939, 37.789, [("Calls, texts and data weren't affected, and", "ai"), ("Vodafone says it has contacted", "ai"), ("everyone affected directly.", "ai")]),
    ("take", 37.789, 45.524, [("My take?", "haydn"), ("Breach news is a gift to scammers.", "haydn"), ("Treat the next \"Vodafone\" message as fake", "haydn"), ("until the app says otherwise.", "haydn")]),
    ("cta", 45.524, 48.4, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  28 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.?:'").lower() in ("vodafone", "vodafone's", "\"vodafone\"", "app", "hack", "email", "stop", "offline", "fake", "scammers", "take", "hang", "million")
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

def mail_icon(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    rrect(ctx, -80, -55, 160, 110, 14); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.set_line_width(10)
    ctx.move_to(-70, -45); ctx.line_to(0, 10); ctx.line_to(70, -45); ctx.stroke()
    ctx.restore()

def phone_icon(ctx, cx, cy, s, col, a=1):
    # handset
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s); ctx.rotate(-0.6)
    ctx.set_source_rgba(*col, a)
    rrect(ctx, -75, -22, 150, 44, 22); ctx.fill()
    rrect(ctx, -85, -10, 50, 60, 18); ctx.fill(); rrect(ctx, 35, -10, 50, 60, 18); ctx.fill()
    ctx.restore()

def cross(ctx, cx, cy, r, col, a=1):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(r * 0.26)
    k = r * 0.42
    ctx.move_to(cx - k, cy - k); ctx.line_to(cx + k, cy + k); ctx.move_to(cx + k, cy - k); ctx.line_to(cx - k, cy + k); ctx.stroke()

def email_card(ctx, x, y, w, a=1):
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, x, y, w, 300, 30); ctx.fill()
    mail_icon(ctx, x + 85, y + 80, 0.55, (0.15, 0.17, 0.22), a)
    font(ctx, BODY, 30, True); ctx.move_to(x + 150, y + 70); ctx.set_source_rgba(0.15, 0.17, 0.22, a); ctx.show_text("From: \"Vodafone\"")
    font(ctx, BODY, 28); ctx.move_to(x + 150, y + 108); ctx.set_source_rgba(0.35, 0.38, 0.45, a); ctx.show_text("Cyber incident: your account")
    for k in range(2):
        ctx.set_source_rgba(0.7, 0.73, 0.78, a); rrect(ctx, x + 50, y + 150 + k * 34, w - 140 - k * 120, 14, 7); ctx.fill()
    # link button
    ctx.set_source_rgba(0.85, 0.2, 0.2, a); rrect(ctx, x + 50, y + 222, 300, 56, 28); ctx.fill()
    font(ctx, BODY, 28, True); ctx.move_to(x + 95, y + 260); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("Click here now")

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("With Vodafone?", WHITE), ("Don't click", YEL), ("that email", WHITE)]
    else:
        lines = [("Vodafone hack", WHITE), ("email? Check", YEL), ("the app first", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 520 + i * 108, HEAD, 96, col, 1)
    py = 790 + 6 * math.sin(lt * 2)
    email_card(ctx, 120, py, 640)
    cross(ctx, 470, py + 250, 44, RED, 1)
    # the safe route: the app, ticked
    ax, ay = 800, py + 60
    ctx.set_source_rgba(*CYAN, 1); rrect(ctx, ax, ay, 170, 170, 40); ctx.fill()
    font(ctx, HEAD, 44); e = ctx.text_extents("APP"); ctx.move_to(ax + 85 - e[4] / 2, ay + 105); ctx.set_source_rgba(*BG, 1); ctx.show_text("APP")
    pul = 1 + 0.04 * math.sin(lt * 5)
    tick(ctx, ax + 160, ay + 165, 40 * pul, GREEN, 1)
    # payoff chip, on screen from frame 0
    pill(ctx, "OPEN THE APP INSTEAD", W / 2, py + 380, GREEN, size=36, alpha=1)

def scene_how(ctx, lt, d):
    if lt < 3.85:
        text_c(ctx, "DO THIS", W / 2, 560, HEAD, 100, GREEN, ease(lt / 0.3))
        for i, (t1, t2) in enumerate([("Open the My Vodafone app", "not a link in an email"), ("Or type the website in", "yourself, in the browser")]):
            ca = back((lt - 0.1 - i * 1.7) / 0.45); al = clamp(ca * 1.5)
            y = 680 + i * 230
            ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 90, y, 900, 190, 32); ctx.fill()
            tick(ctx, 180, y + 95, 46, GREEN, al)
            font(ctx, BODY, 50, True); ctx.move_to(260, y + 90); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(t1)
            font(ctx, BODY, 38); ctx.move_to(260, y + 142); ctx.set_source_rgba(*MUTED, al); ctx.show_text(t2)
        # address bar
        ba = ease((lt - 2.2) / 0.4)
        ctx.set_source_rgba(1, 1, 1, 0.12 * ba); rrect(ctx, 140, 1180, 800, 90, 45); ctx.fill()
        typed = "vodafone.co.uk"[:int(clamp((lt - 2.4) / 1.2) * 14)]
        font(ctx, MONO, 40, True); ctx.move_to(200, 1238); ctx.set_source_rgba(1, 1, 1, ba); ctx.show_text(typed + ("|" if int(lt * 3) % 2 else ""))
    else:
        l2 = lt - 3.85; a = ease(l2 / 0.3)
        text_c(ctx, "Call or text", W / 2, 570, HEAD, 90, YEL, a)
        text_c(ctx, "about the hack?", W / 2, 670, HEAD, 90, YEL, a)
        # incoming call card
        ring = math.sin(l2 * 14) * 4 * (1 - clamp((l2 - 2.5) / 0.3))
        ctx.save(); ctx.translate(ring, 0)
        ctx.set_source_rgba(1, 1, 1, 0.10 * a); rrect(ctx, 150, 760, 780, 220, 36); ctx.fill()
        font(ctx, BODY, 46, True); ctx.move_to(210, 850); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("Unknown caller")
        font(ctx, BODY, 34); ctx.move_to(210, 905); ctx.set_source_rgba(*MUTED, a); ctx.show_text("\"It's about the Vodafone hack...\"")
        ctx.restore()
        h = ease((l2 - 2.4) / 0.4)
        ctx.arc(W / 2, 1110, 75, 0, 2 * math.pi); ctx.set_source_rgba(*RED, h); ctx.fill()
        phone_icon(ctx, W / 2, 1110, 0.55, WHITE, h)
        text_c(ctx, "HANG UP", W / 2, 1245, HEAD, 64, WHITE, h)
        r = ease((l2 - 4.2) / 0.4)
        ctx.set_source_rgba(*GREEN, 0.16 * r); rrect(ctx, 130, 1290, 820, 100, 30); ctx.fill()
        text_c(ctx, "Ring the number on Vodafone's own site", W / 2, 1355, BODY, 38, WHITE, r, bold=True)

def scene_what(ctx, lt, d):
    pill(ctx, "VODAFONE STATEMENT  ·  27 DEC", W / 2, 470, CYAN, size=28, alpha=ease(lt / 0.3))
    # calendar
    ca = back((lt - 0.3) / 0.5); al = clamp(ca * 1.5)
    ctx.save(); ctx.translate(W / 2, 760); s = max(0.01, 0.7 + 0.3 * clamp(ca, 0, 1.2)); ctx.scale(s, s)
    ctx.set_source_rgba(1, 1, 1, al); rrect(ctx, -170, -150, 340, 300, 30); ctx.fill()
    ctx.set_source_rgba(*RED, al); rrect(ctx, -170, -150, 340, 90, 30); ctx.fill(); ctx.rectangle(-170, -90, 340, 30); ctx.fill()
    font(ctx, MONO, 44, True); e = ctx.text_extents("DEC"); ctx.move_to(-e[4] / 2, -88); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text("DEC")
    font(ctx, HEAD, 150); e = ctx.text_extents("22"); ctx.move_to(-e[4] / 2, 110); ctx.set_source_rgba(*BG, al); ctx.show_text("22")
    ctx.restore()
    text_c(ctx, "Someone got into some of its systems", W / 2, 990, BODY, 44, WHITE, ease((lt - 1.0) / 0.4), bold=True)
    # servers going offline
    for i in range(3):
        y = 1050 + i * 0
        x = 200 + i * 240
        a = ease((lt - 1.4 - i * 0.2) / 0.4)
        off = ease((lt - 4.6 - i * 0.15) / 0.3)
        ctx.set_source_rgba(1, 1, 1, 0.10 * a); rrect(ctx, x, y, 200, 220, 20); ctx.fill()
        for k in range(3):
            ctx.set_source_rgba(1, 1, 1, 0.18 * a); rrect(ctx, x + 20, y + 25 + k * 62, 160, 44, 10); ctx.fill()
            col = (GREEN[0] * (1 - off) + RED[0] * off, GREEN[1] * (1 - off) + RED[1] * off, GREEN[2] * (1 - off) + RED[2] * off)
            ctx.arc(x + 155, y + 47 + k * 62, 9, 0, 2 * math.pi); ctx.set_source_rgba(*col, a); ctx.fill()
    pill(ctx, "TAKEN OFFLINE", W / 2, 1300, RED, fg=WHITE, size=36, alpha=ease((lt - 4.8) / 0.3))

def scene_detail(ctx, lt, d):
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 740); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 185); e = ctx.text_extents("<25,000")
    ctx.move_to(-e[4] / 2, 75); ctx.set_source_rgb(*YEL); ctx.show_text("<25,000")
    ctx.restore()
    text_c(ctx, "customers affected", W / 2, 900, BODY, 62, WHITE, ease((lt - 1.2) / 0.4), bold=True)
    text_c(ctx, "out of about 30 million", W / 2, 975, BODY, 48, MUTED, ease((lt - 3.2) / 0.4))
    a = back((lt - 5.2) / 0.45); al = clamp(a * 1.5)
    ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, 1080, 860, 200, 32); ctx.fill()
    for k in range(3):
        ctx.arc(200 + (k % 2) * 40, 1150 + k * 30, 22, 0, 2 * math.pi); ctx.set_source_rgba(*CYAN, al * (1 - k * 0.25)); ctx.fill()
    font(ctx, BODY, 48, True); ctx.move_to(290, 1170); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text("What was accessed")
    font(ctx, BODY, 38); ctx.move_to(290, 1228); ctx.set_source_rgba(*MUTED, al); ctx.show_text("varies from person to person")

def scene_catch(ctx, lt, d):
    text_c(ctx, "NOT AFFECTED", W / 2, 560, HEAD, 104, GREEN, ease(lt / 0.3))
    for i, t in enumerate(["Calls", "Texts", "Data"]):
        a = back((lt - 0.3 - i * 0.5) / 0.4); al = clamp(a * 1.5)
        x = 120 + i * 290
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, x, 640, 260, 200, 30); ctx.fill()
        tick(ctx, x + 130, 705, 38, GREEN, al)
        text_c(ctx, t, x + 130, 805, BODY, 46, WHITE, al, maxw=240, bold=True)
    a = back((lt - 3.3) / 0.45); al = clamp(a * 1.5)
    ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, 920, 860, 220, 32); ctx.fill()
    mail_icon(ctx, 220, 1030, 0.6, CYAN, al)
    font(ctx, BODY, 46, True); ctx.move_to(310, 1015); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text("Affected customers")
    font(ctx, BODY, 40); ctx.move_to(310, 1072); ctx.set_source_rgba(*MUTED, al); ctx.show_text("contacted directly, says Vodafone")

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 690, 840, 560, 36); ctx.fill()
    p = ease((lt - 0.8) / 0.4)
    # breach news -> scammers
    ctx.set_source_rgba(1, 1, 1, p); rrect(ctx, 200, 780, 250, 170, 16); ctx.fill()
    font(ctx, HEAD, 34); ctx.move_to(225, 830); ctx.set_source_rgba(*RED, p); ctx.show_text("BREACH")
    for k in range(3):
        ctx.set_source_rgba(*MUTED, p); rrect(ctx, 225, 860 + k * 26, 190 - k * 40, 10, 5); ctx.fill()
    ctx.set_source_rgba(*YEL, p); ctx.set_line_width(12)
    ctx.move_to(480, 865); ctx.line_to(600, 865); ctx.stroke()
    ctx.move_to(600, 840); ctx.line_to(630, 865); ctx.line_to(600, 890); ctx.close_path(); ctx.fill()
    mail_icon(ctx, 760, 865, 0.9, WHITE, p)
    # FAKE stamp
    st = back((lt - 3.6) / 0.35); sa = clamp(st * 1.5)
    ctx.save(); ctx.translate(W / 2, 1100); ctx.rotate(-0.12); sc = max(0.01, 1.6 - 0.6 * clamp(st, 0, 1)); ctx.scale(sc, sc)
    ctx.set_source_rgba(*RED, sa); ctx.set_line_width(10); rrect(ctx, -300, -80, 600, 150, 20); ctx.stroke()
    font(ctx, HEAD, 64); e = ctx.text_extents("FAKE UNTIL"); ctx.move_to(-e[4] / 2, -10); ctx.show_text("FAKE UNTIL")
    font(ctx, BODY, 40, True); e = ctx.text_extents("the app says otherwise"); ctx.move_to(-e[4] / 2, 45); ctx.show_text("the app says otherwise")
    ctx.restore()

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*CYAN); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "One tech story a day.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Explained by someone in IT.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))
    qa = ease((lt - 1.0) / 0.4)
    ctx.set_source_rgba(*YEL, 0.14 * qa); rrect(ctx, 110, 1070, 860, 130, 30); ctx.fill()
    text_c(ctx, "Had a 'Vodafone' message this week?", W / 2, 1125, BODY, 44, WHITE, qa, bold=True)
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
    for i in range(2): add(st["how"] + 0.1 + i * 1.7, click(), 0.6)
    add(st["how"] + 3.85 + 2.4, thud(), 0.9)
    add(st["what"] + 4.8, thud(), 0.8)
    add(st["detail"] + 0.2, rise(), 0.25)
    for i in range(3): add(st["catch"] + 0.3 + i * 0.5, click(), 0.6)
    add(st["take"] + 3.6, thud(), 0.9)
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

