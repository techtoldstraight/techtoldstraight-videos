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
    ("hook", 0.0, 7.66, [("Before you panic about a dead phone:", "ai"), ("WhatsApp is testing emails that count your missed calls,", "ai"), ("but never show what was said.", "ai")]),
    ("how", 7.66, 16.22, [("If your phone's off or out of signal,", "ai"), ("you'd get an email like: 3 chats waiting, 2 missed calls.", "ai"), ("No names, no messages.", "ai")]),
    ("what", 16.22, 19.73, [("Testers on Android and iPhone started getting it this week.", "ai")]),
    ("detail", 19.73, 26.14, [("It's off by default.", "ai"), ("You turn it on in notification settings,", "ai"), ("and you need an email address linked to your account.", "ai")]),
    ("catch", 26.14, 30.86, [("The catch? Only some beta testers have it,", "ai"), ("and there's no date for everyone.", "ai")]),
    ("take", 30.86, 38.51, [("My take? Expect scammers to copy it.", "haydn"), ("If a missed-message email has a link,", "haydn"), ("ignore it and open WhatsApp instead.", "haydn")]),
    ("cta", 38.51, 41.8, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  23 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("whatsapp", "emails", "email", "default", "testers", "link", "never", "take?", "catch?", "scammers", "names", "messages", "missed")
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

def tick(ctx, cx, cy, r, a=1):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(*GREEN, a); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.set_line_width(r * 0.28)
    ctx.move_to(cx - r * 0.45, cy); ctx.line_to(cx - r * 0.1, cy + r * 0.38); ctx.line_to(cx + r * 0.5, cy - r * 0.4); ctx.stroke()

def cross(ctx, cx, cy, r, a=1):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(*RED, a); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(r * 0.26)
    k = r * 0.42
    ctx.move_to(cx - k, cy - k); ctx.line_to(cx + k, cy + k); ctx.move_to(cx + k, cy - k); ctx.line_to(cx - k, cy + k); ctx.stroke()

def envelope(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    rrect(ctx, -80, -55, 160, 110, 14); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.set_line_width(9)
    ctx.move_to(-70, -45); ctx.line_to(0, 10); ctx.line_to(70, -45); ctx.stroke()
    ctx.restore()

def dead_battery(ctx, cx, cy, s, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_line_width(10); ctx.set_source_rgba(1, 1, 1, a)
    rrect(ctx, -70, -34, 130, 68, 12); ctx.stroke()
    ctx.rectangle(64, -14, 14, 28); ctx.fill()
    ctx.set_source_rgba(*RED, a); rrect(ctx, -58, -22, 16, 44, 4); ctx.fill()
    ctx.restore()

def no_signal(ctx, cx, cy, s, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    for k in range(4):
        h = 24 + k * 22
        ctx.set_source_rgba(1, 1, 1, 0.25 * a); rrect(ctx, -70 + k * 36, 40 - h, 24, h, 5); ctx.fill()
    ctx.set_source_rgba(*RED, a); ctx.set_line_width(12)
    ctx.move_to(-80, -60); ctx.line_to(80, 50); ctx.stroke()
    ctx.restore()

def bubble(ctx, x, y, w, h, col, a=1, tail_left=True):
    rrect(ctx, x, y, w, h, 26); ctx.set_source_rgba(*col, a); ctx.fill()
    if tail_left:
        ctx.move_to(x + 20, y + h - 4); ctx.line_to(x - 14, y + h + 22); ctx.line_to(x + 50, y + h - 4)
    else:
        ctx.move_to(x + w - 20, y + h - 4); ctx.line_to(x + w + 14, y + h + 22); ctx.line_to(x + w - 50, y + h - 4)
    ctx.close_path(); ctx.fill()

def phone(ctx, x, y, w, h, a=1):
    ctx.set_source_rgba(0.09, 0.13, 0.21, a); rrect(ctx, x, y, w, h, 56); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.22 * a); ctx.set_line_width(4); ctx.stroke()
    ctx.set_source_rgba(0, 0, 0, 0.5 * a); rrect(ctx, x + w / 2 - 60, y + 22, 120, 30, 15); ctx.fill()

def email_card(ctx, x, y, w, rows, a=1, row_alpha=None, label=True):
    """Illustrated example email: counts only, no names, no message text."""
    h = 150 + len(rows) * 92
    ctx.set_source_rgba(0.96, 0.97, 0.99, a); rrect(ctx, x, y, w, h, 28); ctx.fill()
    envelope(ctx, x + 70, y + 66, 0.42, CYAN, a)
    hs = 36
    font(ctx, BODY, hs, True)
    while ctx.text_extents("You missed some activity")[4] > w - 150 and hs > 20:
        hs -= 1; font(ctx, BODY, hs, True)
    ctx.set_source_rgba(*BG, a); ctx.move_to(x + 125, y + 62); ctx.show_text("You missed some activity")
    if label:
        font(ctx, BODY, 26); ctx.set_source_rgba(0.40, 0.45, 0.52, a); ctx.move_to(x + 125, y + 98); ctx.show_text("Example email (illustration)")
    for i, (num, txt) in enumerate(rows):
        ra = a if row_alpha is None else a * row_alpha[i]
        ry = y + 130 + i * 92
        ctx.set_source_rgba(*CYAN, 0.16 * ra); rrect(ctx, x + 30, ry, w - 60, 76, 18); ctx.fill()
        font(ctx, HEAD, 46); ctx.set_source_rgba(0.02, 0.45, 0.70, ra); ctx.move_to(x + 56, ry + 55); ctx.show_text(num)
        font(ctx, BODY, 38, True); ctx.set_source_rgba(*BG, ra); ctx.move_to(x + 56 + 60, ry + 52); ctx.show_text(txt)
    return h

def toggle(ctx, cx, cy, s, on, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    rrect(ctx, -60, -32, 120, 64, 32); ctx.set_source_rgba(*(GREEN if on else (0.45, 0.50, 0.58)), a); ctx.fill()
    ctx.arc(28 if on else -28, 0, 26, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()
    ctx.restore()

def link_icon(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s); ctx.rotate(-0.7)
    ctx.set_source_rgba(*col, a); ctx.set_line_width(14)
    rrect(ctx, -80, -26, 90, 52, 26); ctx.stroke()
    rrect(ctx, -10, -26, 90, 52, 26); ctx.stroke()
    ctx.restore()

HOOK_ROWS = [("3", "chats waiting"), ("2", "missed calls")]

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("Missed calls", WHITE), ("by email", YEL), ("(no messages shown)", WHITE)]
        sizes = [100, 100, 64]
    else:
        lines = [("Phone dead?", WHITE), ("WhatsApp's testing", YEL), ("email alerts", WHITE)]
        sizes = [100, 88, 100]
    y = 520
    for (txt, col), sz in zip(lines, sizes):
        text_c(ctx, txt, W / 2, y, HEAD, sz, col, 1); y += sz * 1.08
    bob = 6 * math.sin(lt * 2)
    # dead phone on the left
    phone(ctx, 110, 880 + bob, 270, 400, 1)
    dead_battery(ctx, 245, 1080 + bob, 0.8, 1)
    # arrow
    ctx.set_source_rgba(*CYAN, 1); ctx.set_line_width(10)
    ctx.move_to(400, 1080); ctx.line_to(470, 1080); ctx.stroke()
    ctx.move_to(452, 1058); ctx.line_to(474, 1080); ctx.line_to(452, 1102); ctx.stroke()
    email_card(ctx, 490, 960 - bob, 500, HOOK_ROWS, 1, label=False)
    pill(ctx, "NO NAMES  ·  NO MESSAGES", W / 2, 1320, YEL, size=28, alpha=1)

def scene_how(ctx, lt, d):
    split = 2.2
    if lt < split:
        a = ease(lt / 0.3) * (1 - ease((lt - split + 0.25) / 0.25))
        phone(ctx, 140, 560, 340, 560, a)
        dead_battery(ctx, 310, 820, 1.0, a)
        text_c(ctx, "Phone off", 310, 1210, BODY, 50, WHITE, a, maxw=420, bold=True)
        phone(ctx, 600, 560, 340, 560, a)
        no_signal(ctx, 770, 840, 1.0, a)
        text_c(ctx, "No signal", 770, 1210, BODY, 50, WHITE, a, maxw=420, bold=True)
    else:
        l2 = lt - split
        rows = [("3", "chats waiting"), ("2", "missed calls")]
        ra = [ease((l2 - 1.6) / 0.3), ease((l2 - 3.0) / 0.3)]
        ca = back(l2 / 0.5)
        ctx.save(); ctx.translate(W / 2, 800); s = max(0.01, clamp(ca, 0, 1.2)); ctx.scale(s, s); ctx.translate(-W / 2, -800)
        email_card(ctx, 140, 560, 800, rows, clamp(ca), row_alpha=ra)
        ctx.restore()
        na = ease((l2 - 4.4) / 0.3)
        if na > 0.01:
            cross(ctx, 300, 1050, 40, na); text_c(ctx, "No names", 300, 1150, BODY, 46, WHITE, na, maxw=400, bold=True)
            cross(ctx, 780, 1050, 40, ease((l2 - 5.2) / 0.3)); text_c(ctx, "No messages", 780, 1150, BODY, 46, WHITE, ease((l2 - 5.2) / 0.3), maxw=440, bold=True)

def scene_what(ctx, lt, d):
    pill(ctx, "BETA TESTERS  ·  THIS WEEK", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    for i, name in enumerate(["Android", "iPhone"]):
        a = back((lt - 0.4 - i * 0.6) / 0.45); al = clamp(a)
        cx = 330 + i * 420
        ctx.save(); ctx.translate(cx, 870); s = max(0.01, clamp(a, 0, 1.2)); ctx.scale(s, s); ctx.translate(-cx, -870)
        phone(ctx, cx - 140, 620, 280, 480, al)
        envelope(ctx, cx, 840, 0.8, CYAN, al)
        ctx.restore()
        text_c(ctx, name, cx, 1180, BODY, 56, WHITE, al, maxw=380, bold=True)
    text_c(ctx, "Rolling out to some testers first", W / 2, 1270, BODY, 40, MUTED, ease((lt - 1.6) / 0.4))
    text_c(ctx, "Source: WABetaInfo, 21 Dec", W / 2, 1325, BODY, 32, MUTED, ease((lt - 1.8) / 0.4))

def scene_detail(ctx, lt, d):
    text_c(ctx, "OFF BY DEFAULT", W / 2, 580, HEAD, 86, YEL, ease(lt / 0.3))
    # settings card
    a = ease((lt - 0.3) / 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, 110, 650, 860, 400, 32); ctx.fill()
    font(ctx, MONO, 32, True); ctx.set_source_rgba(*MUTED, a); ctx.move_to(160, 720); ctx.show_text("NOTIFICATION SETTINGS")
    font(ctx, BODY, 48, True); ctx.set_source_rgba(1, 1, 1, a); ctx.move_to(160, 830); ctx.show_text("Email reminders")
    on = lt > 1.9
    ta = ease((lt - 1.9) / 0.25)
    toggle(ctx, 860, 815, 1.0, on, a)
    if on:
        ctx.set_source_rgba(*GREEN, 0.35 * (1 - ta)); ctx.arc(888, 815, 40 + 40 * ta, 0, 2 * math.pi); ctx.fill()
    font(ctx, BODY, 34); ctx.set_source_rgba(*MUTED, a); ctx.move_to(160, 890); ctx.show_text("Optional: you choose")
    # needs a linked email
    b = ease((lt - 3.6) / 0.4)
    if b > 0.01:
        ctx.set_source_rgba(1, 1, 1, 0.14 * b); ctx.rectangle(160, 930, 760, 2); ctx.fill()
        envelope(ctx, 215, 990, 0.42, CYAN, b)
        link_icon(ctx, 305, 990, 0.42, CYAN, b)
        font(ctx, BODY, 40, True); ctx.set_source_rgba(1, 1, 1, b); ctx.move_to(370, 1004); ctx.show_text("Email linked to your account")
    text_c(ctx, "No email linked = no reminders", W / 2, 1200, BODY, 40, MUTED, ease((lt - 4.4) / 0.4))

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 110, RED, ease(lt / 0.3))
    cards = [("Some beta testers only", "Not everyone has it yet", 0.6), ("No date for everyone", "WhatsApp hasn't announced one", 2.8)]
    for i, (a1, a2, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45)
        y = 700 + i * 260
        ctx.save(); ctx.translate(W / 2, y + 100); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 100))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 200, 32); ctx.fill()
        ctx.arc(200, y + 100, 46, 0, 2 * math.pi); ctx.set_source_rgba(*RED, al); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, al); ctx.set_line_width(8)
        ctx.arc(200, y + 100, 28, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(200, y + 100); ctx.line_to(200, y + 82); ctx.move_to(200, y + 100); ctx.line_to(214, y + 108); ctx.stroke()
        font(ctx, BODY, 50, True); ctx.move_to(280, y + 95); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 147); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    split = 2.95
    p1 = ease((lt - 0.3) / 0.4) * (1 - ease((lt - split) / 0.3))
    if p1 > 0.01:
        # a copycat email with a link (illustration)
        ctx.set_source_rgba(0.96, 0.97, 0.99, p1); rrect(ctx, 170, 700, 740, 380, 28); ctx.fill()
        envelope(ctx, 240, 766, 0.42, RED, p1)
        font(ctx, BODY, 38, True); ctx.set_source_rgba(*BG, p1); ctx.move_to(295, 780); ctx.show_text("You have 5 unread messages")
        ctx.set_source_rgba(*RED, p1); rrect(ctx, 260, 880, 560, 90, 45); ctx.fill()
        font(ctx, BODY, 38, True); e = ctx.text_extents("Click to read them"); ctx.set_source_rgba(1, 1, 1, p1)
        ctx.move_to(540 - e[4] / 2, 938); ctx.show_text("Click to read them")
        font(ctx, BODY, 28); ctx.set_source_rgba(0.40, 0.45, 0.52, p1); ctx.move_to(260, 1040); ctx.show_text("Fake example (illustration)")
        text_c(ctx, "Expect copycat scams", W / 2, 1200, BODY, 54, RED, p1, bold=True)
    p2 = ease((lt - split - 0.1) / 0.4)
    if p2 > 0.01:
        ctx.set_source_rgba(1, 1, 1, 0.07 * p2); rrect(ctx, 120, 690, 840, 560, 36); ctx.fill()
        link_icon(ctx, 400, 850, 0.9, WHITE, p2)
        cross(ctx, 560, 850, 56, p2)
        text_c(ctx, "Email with a link?", W / 2, 1000, BODY, 54, WHITE, p2, bold=True)
        text_c(ctx, "Ignore it.", W / 2, 1080, BODY, 54, RED, ease((lt - split - 0.3) / 0.3), bold=True)
        tick(ctx, 190, 1160, 34, ease((lt - 5.1) / 0.3))
        text_c(ctx, "Open WhatsApp yourself", W / 2 + 50, 1178, BODY, 50, GREEN, ease((lt - 5.1) / 0.3), maxw=760, bold=True)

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
    text_c(ctx, "Would you switch email alerts on?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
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
    for t0 in (0.6, 2.8): add(st["catch"] + t0, thud(), 0.9)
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
