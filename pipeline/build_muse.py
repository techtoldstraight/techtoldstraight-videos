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
    ("hook", 0.0, 6.79, [("Stop. Before you chat to Meta's Muse AI,", "ai"), ("here's which setting to turn off, and why.", "ai")]),
    ("how", 6.79, 16.95, [("Mention a ski trip to Muse,", "ai"), ("and that interest can be shared with Instagram and Facebook.", "ai"), ("To stop it: Settings, Connectors, Interests, off.", "ai")]),
    ("what", 16.95, 21.35, [("Meta announced it on 18 December.", "ai"), ("It's called Interests.", "ai")]),
    ("detail", 21.35, 30.47, [("It's on by default for new Muse users", "ai"), ("with a Facebook or Instagram profile.", "ai"), ("Meta says it won't be used for ads before 31 March.", "ai")]),
    ("catch", 30.47, 38.55, [("The catch?", "ai"), ("Switching it off stops future sharing,", "ai"), ("not what's already shared.", "ai"), ("And Meta hasn't confirmed the UK.", "ai")]),
    ("take", 38.55, 43.59, [("My take?", "haydn"), ("Treat chatbots from ad companies", "haydn"), ("like a postcard, not a diary.", "haydn")]),
    ("cta", 43.59, 46.37, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  21 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("muse", "interests", "interests,", "instagram", "facebook", "off", "uk", "take?", "default", "postcard")
            col = YEL if key else WHITE
            ctx.move_to(x, y); ctx.set_source_rgba(*col, vis * a); ctx.show_text(w)
            x += ctx.text_extents(w + " ")[4]

def phone(ctx, x, y, w, h, a=1):
    ctx.set_source_rgba(0.09, 0.13, 0.21, a); rrect(ctx, x, y, w, h, 56); ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.22 * a); ctx.set_line_width(4); ctx.stroke()
    ctx.set_source_rgba(0, 0, 0, 0.5 * a); rrect(ctx, x + w / 2 - 60, y + 22, 120, 30, 15); ctx.fill()

def bubble(ctx, x, y, w, h, col, a=1, tail_right=False):
    rrect(ctx, x, y, w, h, 30); ctx.set_source_rgba(*col, a); ctx.fill()
    tx = x + w - 40 if tail_right else x + 40
    ctx.move_to(tx - 18, y + h - 2); ctx.line_to(tx + (24 if tail_right else -24), y + h + 26); ctx.line_to(tx + 18, y + h - 2)
    ctx.close_path(); ctx.fill()

def toggle(ctx, cx, cy, on, a=1, s=1.0):
    w, h = 150 * s, 80 * s
    col = (0.3, 0.85, 0.55) if on > 0.5 else (0.45, 0.5, 0.58)
    rrect(ctx, cx - w / 2, cy - h / 2, w, h, h / 2); ctx.set_source_rgba(*col, a); ctx.fill()
    kx = cx - w / 2 + h / 2 + (w - h) * clamp(on)
    ctx.arc(kx, cy, h / 2 - 8 * s, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()

def feed_card(ctx, x, y, w, h, label, a=1, col=CYAN):
    # generic social feed tile (no real logos)
    ctx.set_source_rgba(1, 1, 1, 0.10 * a); rrect(ctx, x, y, w, h, 24); ctx.fill()
    g = cairo.LinearGradient(x, y, x + w, y + h)
    g.add_color_stop_rgba(0, *col, 0.55 * a); g.add_color_stop_rgba(1, 0.65, 0.55, 1, 0.45 * a)
    rrect(ctx, x + 16, y + 16, w - 32, h - 90, 16); ctx.set_source(g); ctx.fill()
    # play triangle
    cx, cy = x + w / 2, y + 16 + (h - 90) / 2
    ctx.move_to(cx - 18, cy - 24); ctx.line_to(cx + 24, cy); ctx.line_to(cx - 18, cy + 24); ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.9 * a); ctx.fill()
    font(ctx, BODY, 32, True); e = ctx.text_extents(label)
    ctx.move_to(x + w / 2 - e[4] / 2, y + h - 30); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(label)

def arrow(ctx, x0, y0, x1, y1, a=1, col=YEL):
    ctx.set_source_rgba(*col, a); ctx.set_line_width(10)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    ang = math.atan2(y1 - y0, x1 - x0)
    ctx.move_to(x1, y1)
    ctx.line_to(x1 - 30 * math.cos(ang - 0.5), y1 - 30 * math.sin(ang - 0.5))
    ctx.line_to(x1 - 30 * math.cos(ang + 0.5), y1 - 30 * math.sin(ang + 0.5))
    ctx.close_path(); ctx.fill()

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("Muse AI user?", WHITE), ("Turn this", YEL), ("OFF.", WHITE)]
    else:
        lines = [("Meta's AI chats", WHITE), ("can now shape", YEL), ("your feed.", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 540 + i * 108, HEAD, 92 if i == 0 else 98, col, 1)
    if HOOK_VARIANT == "B":
        # settings card with the Interests toggle, ON, waiting to be switched off
        y = 900 + 6 * math.sin(lt * 2)
        ctx.set_source_rgba(1, 1, 1, 0.09); rrect(ctx, 150, y, 780, 400, 40); ctx.fill()
        text_c(ctx, "Settings  >  Connectors", W / 2, y + 80, MONO, 36, MUTED, 1, bold=True)
        ctx.set_source_rgba(1, 1, 1, 0.12); rrect(ctx, 200, y + 140, 680, 190, 30); ctx.fill()
        font(ctx, HEAD, 60); ctx.move_to(240, y + 230); ctx.set_source_rgba(1, 1, 1, 1); ctx.show_text("Interests")
        font(ctx, BODY, 30); ctx.move_to(240, y + 280); ctx.set_source_rgba(*MUTED, 1); ctx.show_text("Shares with Instagram")
        ctx.move_to(240, y + 316); ctx.show_text("and Facebook")
        toggle(ctx, 790, y + 215, 1.0, 1, 1.0)
        # pulsing ring around the toggle
        p = 0.5 + 0.5 * math.sin(lt * 5)
        ctx.set_source_rgba(*YEL, 0.5 + 0.5 * p); ctx.set_line_width(6)
        rrect(ctx, 700, y + 160, 180, 110, 55); ctx.stroke()
    else:
        y = 900 + 6 * math.sin(lt * 2)
        # chat bubbles on the left
        bubble(ctx, 110, y, 380, 110, CYAN, 1, tail_right=True)
        font(ctx, BODY, 38, True); ctx.move_to(140, y + 68); ctx.set_source_rgba(*BG, 1); ctx.show_text("Ski trip ideas?")
        bubble(ctx, 110, y + 160, 380, 110, (1, 1, 1), 0.85)
        font(ctx, BODY, 38, True); ctx.move_to(140, y + 228); ctx.set_source_rgba(*BG, 1); ctx.show_text("Here are five...")
        text_c(ctx, "MUSE CHAT", 300, y + 350, MONO, 30, MUTED, 1, bold=True)
        arrow(ctx, 510, y + 140, 600, y + 140, 1)
        # feed tiles on the right
        feed_card(ctx, 630, y - 40, 330, 360, "Ski reels", 1)
        text_c(ctx, "YOUR FEED", 795, y + 350, MONO, 30, MUTED, 1, bold=True)

def scene_how(ctx, lt, d):
    # part 1: chat -> interest shared (0 - 5.3s); part 2: settings path and toggle off
    if lt < 5.2:
        a = ease(lt / 0.3)
        phone(ctx, 140, 470, 420, 760, a)
        bubble(ctx, 180, 580, 340, 150, CYAN, a, tail_right=True)
        font(ctx, BODY, 36, True); ctx.set_source_rgba(*BG, a)
        ctx.move_to(205, 640); ctx.show_text("Planning a ski")
        ctx.move_to(205, 690); ctx.show_text("trip in March")
        ia = back((lt - 1.4) / 0.5)
        pill(ctx, "INTEREST: SKIING", 350, 800, YEL, size=26, alpha=clamp(ia))
        sa = ease((lt - 1.9) / 0.5)
        arrow(ctx, 560, 830, 640, 830, sa)
        for i, lab in enumerate(["Instagram", "Facebook"]):
            ca = back((lt - 2.2 - i * 0.6) / 0.45)
            if ca > 0.01:
                feed_card(ctx, 660, 520 + i * 400, 300, 340, lab, clamp(ca), col=CYAN if i == 0 else YEL)
    else:
        l2 = lt - 5.2
        a = ease(l2 / 0.3)
        text_c(ctx, "HOW TO STOP IT", W / 2, 560, HEAD, 90, YEL, a)
        steps = [("Settings", 0.3), ("Connectors", 1.8), ("Interests", 3.0)]
        for i, (s, t0) in enumerate(steps):
            sa = back((l2 - t0) / 0.4); al = clamp(sa * 1.5)
            y = 650 + i * 150
            ctx.set_source_rgba(1, 1, 1, 0.09 * al); rrect(ctx, 170, y, 740, 120, 28); ctx.fill()
            ctx.arc(240, y + 60, 34, 0, 2 * math.pi); ctx.set_source_rgba(*CYAN, al); ctx.fill()
            font(ctx, HEAD, 40); ctx.move_to(228, y + 75); ctx.set_source_rgba(*BG, al); ctx.show_text(str(i + 1))
            font(ctx, BODY, 52, True); ctx.move_to(310, y + 78); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(s)
            if i == 2:
                on = 1 - ease((l2 - 4.0) / 0.35)
                toggle(ctx, 800, y + 60, on, al, 0.8)
        oa = ease((l2 - 4.2) / 0.3)
        text_c(ctx, "OFF", W / 2, 1220, HEAD, 120, (0.3, 0.85, 0.55), oa)

def scene_what(ctx, lt, d):
    pill(ctx, "NEW FROM META  ·  18 DEC", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 700); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 130); e = ctx.text_extents("INTERESTS")
    g = cairo.LinearGradient(-e[4] / 2, 0, e[4] / 2, 0)
    g.add_color_stop_rgb(0, *CYAN); g.add_color_stop_rgb(1, 0.65, 0.55, 1)
    ctx.move_to(-e[4] / 2, 45); ctx.text_path("INTERESTS"); ctx.set_source(g); ctx.fill()
    ctx.restore()
    text_c(ctx, "A summary of what you chat about", W / 2, 840, BODY, 50, WHITE, ease((lt - 0.6) / 0.4), bold=True)
    ca = ease((lt - 1.2) / 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.08 * ca); rrect(ctx, 240, 900, 600, 380, 32); ctx.fill()
    text_c(ctx, "YOUR INTERESTS", W / 2, 965, MONO, 32, MUTED, ca, bold=True)
    for i, it in enumerate(["Skiing", "Cooking", "Running"]):
        ia = ease((lt - 1.6 - i * 0.45) / 0.3)
        y = 1000 + i * 85
        ctx.set_source_rgba(1, 1, 1, 0.10 * ia); rrect(ctx, 290, y, 500, 66, 18); ctx.fill()
        ctx.arc(330, y + 33, 12, 0, 2 * math.pi); ctx.set_source_rgba(*YEL, ia); ctx.fill()
        font(ctx, BODY, 38, True); ctx.move_to(365, y + 46); ctx.set_source_rgba(1, 1, 1, ia); ctx.show_text(it)
    text_c(ctx, "(examples)", W / 2, 1320, BODY, 32, MUTED, ca)

def scene_detail(ctx, lt, d):
    a1 = back(lt / 0.45); al1 = clamp(a1 * 1.5)
    ctx.set_source_rgba(1, 1, 1, 0.08 * al1); rrect(ctx, 110, 500, 860, 330, 36); ctx.fill()
    text_c(ctx, "ON BY DEFAULT", W / 2, 600, HEAD, 82, YEL, al1)
    toggle(ctx, W / 2, 680, 1.0, al1, 0.8)
    text_c(ctx, "for new Muse users with a", W / 2, 765, BODY, 40, WHITE, al1)
    text_c(ctx, "Facebook or Instagram profile", W / 2, 812, BODY, 40, WHITE, al1, bold=True)
    a2 = back((lt - 5.0) / 0.45); al2 = clamp(a2 * 1.5)
    if al2 > 0.01:
        # calendar
        cx, cy = W / 2, 1060
        ctx.set_source_rgba(1, 1, 1, 0.95 * al2); rrect(ctx, cx - 130, cy - 120, 260, 250, 28); ctx.fill()
        ctx.set_source_rgba(*RED, al2); rrect(ctx, cx - 130, cy - 120, 260, 70, 28); ctx.fill()
        ctx.rectangle(cx - 130, cy - 80, 260, 30); ctx.fill()
        text_c(ctx, "MARCH", cx, cy - 68, MONO, 34, WHITE, al2, bold=True)
        text_c(ctx, "31", cx, cy + 80, HEAD, 120, BG, al2)
        text_c(ctx, "Ads: not before 31 March", W / 2, 1260, BODY, 52, WHITE, al2, bold=True)
        text_c(ctx, "(Meta's own promise)", W / 2, 1320, BODY, 36, MUTED, al2)

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 110, RED, ease(lt / 0.3))
    cards = [("Off stops future sharing", "not what's already shared", 0.9), ("UK not confirmed", "Meta says 'most regions'", 5.1)]
    for i, (a1, a2, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45)
        y = 700 + i * 260
        ctx.save(); ctx.translate(W / 2, y + 95); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 95))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 190, 32); ctx.fill()
        ctx.arc(200, y + 95, 46, 0, 2 * math.pi); ctx.set_source_rgba(*RED, al); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, al); ctx.set_line_width(10)
        ctx.move_to(180, y + 75); ctx.line_to(220, y + 115); ctx.move_to(220, y + 75); ctx.line_to(180, y + 115); ctx.stroke()
        font(ctx, BODY, 50, True); ctx.move_to(280, y + 90); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 142); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    # postcard (readable by anyone) vs diary (locked)
    pa = back((lt - 1.0) / 0.5); pal = clamp(pa * 1.5)
    ctx.save(); ctx.translate(320, 930); ctx.rotate(-0.06)
    ctx.set_source_rgba(0.96, 0.93, 0.85, pal); rrect(ctx, -190, -130, 380, 260, 14); ctx.fill()
    ctx.set_source_rgba(*BG, 0.6 * pal); ctx.set_line_width(4); ctx.move_to(10, -100); ctx.line_to(10, 100); ctx.stroke()
    for k in range(4):
        ctx.set_source_rgba(*BG, 0.35 * pal); rrect(ctx, -160, -80 + k * 45, 150, 10, 5); ctx.fill()
        rrect(ctx, 40, -20 + k * 35, 120, 8, 4); ctx.fill()
    ctx.set_source_rgba(*RED, 0.8 * pal); rrect(ctx, 110, -110, 60, 70, 6); ctx.fill()
    ctx.restore()
    text_c(ctx, "POSTCARD", 320, 1140, MONO, 38, (0.3, 0.85, 0.55), pal, bold=True)
    text_c(ctx, "assume it's read", 320, 1195, BODY, 36, WHITE, pal)
    da = back((lt - 2.4) / 0.5); dal = clamp(da * 1.5)
    ctx.set_source_rgba(0.45, 0.25, 0.20, dal); rrect(ctx, 640, 790, 280, 300, 18); ctx.fill()
    ctx.set_source_rgba(*YEL, dal); ctx.set_line_width(10); ctx.arc(780, 900, 34, math.pi, 2 * math.pi); ctx.stroke()
    rrect(ctx, 735, 900, 90, 80, 12); ctx.fill()
    ctx.set_source_rgba(*RED, dal); ctx.set_line_width(14)
    ctx.move_to(640, 790); ctx.line_to(920, 1090); ctx.stroke()
    text_c(ctx, "NOT A DIARY", 780, 1140, MONO, 38, RED, dal, bold=True)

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
    text_c(ctx, "Would you switch Interests off?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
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
    for dt in (0.9, 5.1): add(st["catch"] + dt, thud(), 0.9)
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
