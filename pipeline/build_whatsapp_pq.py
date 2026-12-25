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
    ("hook", 0.0, 7.32, [("Why would anyone steal your WhatsApp chats", "ai"), ("before they can read them?", "ai"), ("Here's how WhatsApp is now stopping that risk for you.", "ai")]),
    ("how", 7.32, 18.14, [("You don't have to switch anything on.", "ai"), ("WhatsApp is adding a quantum-resistant lock,", "ai"), ("because some attackers save scrambled messages,", "ai"), ("hoping future quantum computers can unlock them.", "ai")]),
    ("what", 18.14, 23.38, [("Meta started the rollout on Monday,", "ai"), ("beginning with one-to-one chats on phones and the web.", "ai")]),
    ("detail", 23.38, 27.95, [("It wants its planned quantum protections", "ai"), ("finished by the end of 2027.", "ai")]),
    ("catch", 27.95, 32.82, [("The catch? Group chats aren't covered yet,", "ai"), ("and it's arriving gradually.", "ai")]),
    ("take", 32.82, 39.86, [("My take? I work in IT.", "haydn"), ("This is the best kind of security upgrade:", "haydn"), ("automatic, and early.", "haydn")]),
    ("cta", 39.86, 43.2, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  25 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("whatsapp", "quantum-resistant", "quantum", "monday", "one-to-one", "group", "take?", "early", "automatic", "steal")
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

def shield(ctx, cx, cy, s, col, a=1, tick=True):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.move_to(0, -110); ctx.curve_to(50, -80, 90, -80, 100, -80); ctx.line_to(100, 0)
    ctx.curve_to(100, 70, 40, 110, 0, 130); ctx.curve_to(-40, 110, -100, 70, -100, 0)
    ctx.line_to(-100, -80); ctx.curve_to(-90, -80, -50, -80, 0, -110); ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.fill()
    if tick:
        ctx.set_source_rgba(*BG, a); ctx.set_line_width(22); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-45, 5); ctx.line_to(-10, 45); ctx.line_to(50, -35); ctx.stroke()
    ctx.restore()

def tick_dot(ctx, cx, cy, r, a=1, col=GREEN):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, a); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.set_line_width(r * 0.3)
    ctx.move_to(cx - r * 0.45, cy); ctx.line_to(cx - r * 0.1, cy + r * 0.4); ctx.line_to(cx + r * 0.5, cy - r * 0.4); ctx.stroke()

def mini_phone(ctx, cx, cy, s, a=1, col=WHITE):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    rrect(ctx, -45, -85, 90, 170, 18); ctx.set_source_rgba(*col, a); ctx.set_line_width(8); ctx.stroke()
    rrect(ctx, -14, -76, 28, 8, 4); ctx.fill()
    ctx.restore()

WAGREEN = (0.15, 0.83, 0.40)

def padlock(ctx, cx, cy, s, col, a=1, open_=0.0):
    ctx.new_path(); ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(*col, a); ctx.set_line_width(22); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    lift = -40 * open_
    ctx.arc(0, -30 + lift, 52, math.pi, 2 * math.pi); ctx.line_to(52, -30 + lift + 10 * (1 - open_))
    ctx.move_to(-52, -30 + lift); ctx.line_to(-52, -10 + lift); ctx.stroke()
    rrect(ctx, -82, -20, 164, 130, 24); ctx.fill()
    ctx.set_source_rgba(*BG, a); ctx.arc(0, 30, 16, 0, 2 * math.pi); ctx.fill()
    rrect(ctx, -7, 34, 14, 40, 6); ctx.fill()
    ctx.restore()

def bubble(ctx, x, y, w, h, col, a=1, right=False):
    rrect(ctx, x, y, w, h, 26); ctx.set_source_rgba(*col, a); ctx.fill()
    if right:
        ctx.move_to(x + w - 30, y + h); ctx.line_to(x + w + 6, y + h + 22); ctx.line_to(x + w - 4, y + h - 20)
    else:
        ctx.move_to(x + 30, y + h); ctx.line_to(x - 6, y + h + 22); ctx.line_to(x + 4, y + h - 20)
    ctx.close_path(); ctx.fill()

def scrambled(ctx, x, y, a=1, seed=0, n=14):
    chars = "x8#k@q%2Lz!7&mR$v9"
    s = "".join(chars[(seed * 5 + i * 7) % len(chars)] for i in range(n))
    font(ctx, MONO, 40, True); ctx.move_to(x, y); ctx.set_source_rgba(*MUTED, a); ctx.show_text(s)

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("Your WhatsApp", WHITE), ("is getting a", WHITE), ("quantum lock", YEL)]
    else:
        lines = [("Why steal chats", WHITE), ("you can't", WHITE), ("read yet?", YEL)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 530 + i * 108, HEAD, 98 if len(txt) < 15 else 88, col, 1)
    py = 860 + 8 * math.sin(lt * 2)
    phone(ctx, 330, py, 420, 540, 1)
    bubble(ctx, 370, py + 90, 250, 70, (0.2, 0.26, 0.36), 1)
    scrambled(ctx, 392, py + 138, 1, 1, 8)
    bubble(ctx, 460, py + 200, 250, 70, (0.07, 0.42, 0.25), 1, right=True)
    scrambled(ctx, 482, py + 248, 1, 3, 8)
    padlock(ctx, 540, py + 400, 0.85, WAGREEN, 1)
    pulse = 0.55 + 0.45 * math.sin(lt * 5)
    ctx.set_source_rgba(*YEL, pulse); ctx.set_line_width(6); ctx.new_path()
    ctx.arc(540, py + 405, 118, 0, 2 * math.pi); ctx.stroke()

def scene_how(ctx, lt, d):
    # 0-2s: no switch needed. Then: the lock. Then: harvest now, unlock later.
    p0 = ease(lt / 0.35)
    rrect(ctx, 150, 470, 780, 120, 60); ctx.set_source_rgba(*WAGREEN, 0.16 * p0); ctx.fill()
    tick_dot(ctx, 230, 530, 38, p0, WAGREEN)
    font(ctx, BODY, 48, True); ctx.move_to(290, 547); ctx.set_source_rgba(*WHITE, p0); ctx.show_text("Nothing to switch on")
    p1 = ease((lt - 2.2) / 0.4)
    if p1 > 0:
        padlock(ctx, 360, 790, 0.9 * back((lt - 2.2) / 0.5) if lt > 2.2 else 0.01, CYAN, p1)
        padlock(ctx, 720, 790, 0.9 * back((lt - 2.9) / 0.5) if lt > 2.9 else 0.01, YEL, ease((lt - 2.9) / 0.4))
        text_c(ctx, "today's lock", 360, 960, BODY, 38, MUTED, p1)
        text_c(ctx, "+ quantum-resistant", 720, 960, BODY, 38, YEL, ease((lt - 2.9) / 0.4), bold=True)
    p2 = ease((lt - 5.0) / 0.4)
    if p2 > 0:
        rrect(ctx, 110, 1030, 860, 340, 30); ctx.set_source_rgba(0.09, 0.13, 0.21, p2); ctx.fill()
        text_c(ctx, "SAVE NOW", 300, 1095, HEAD, 44, RED, p2)
        for k in range(3):
            scrambled(ctx, 150, 1160 + k * 56, p2 * ease((lt - 5.3 - k * 0.3) / 0.3), k + 2, 10)
        p3 = ease((lt - 7.6) / 0.4)
        ctx.set_source_rgba(*WHITE, p3); ctx.set_line_width(8)
        ctx.move_to(590, 1200); ctx.line_to(660, 1200); ctx.stroke()
        ctx.move_to(650, 1180); ctx.line_to(675, 1200); ctx.line_to(650, 1220); ctx.close_path(); ctx.fill()
        text_c(ctx, "UNLOCK", 820, 1095, HEAD, 44, YEL, p3)
        text_c(ctx, "LATER?", 820, 1150, HEAD, 44, YEL, p3)
        text_c(ctx, "future quantum", 820, 1230, BODY, 34, MUTED, p3)
        text_c(ctx, "computers", 820, 1272, BODY, 34, MUTED, p3)

def scene_what(ctx, lt, d):
    pill(ctx, "META  ·  MON 21 DEC", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    text_c(ctx, "Rollout started", W / 2, 680, HEAD, 84, WHITE, ease((lt - 0.2) / 0.4))
    p = ease((lt - 1.8) / 0.4)
    # one-to-one: two people
    for i, cx in enumerate((420, 660)):
        q = ease((lt - 1.8 - i * 0.2) / 0.4)
        ctx.arc(cx, 830, 42, 0, 2 * math.pi); ctx.set_source_rgba(*WAGREEN, q); ctx.fill()
        ctx.arc(cx, 945, 70, math.pi, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(*WHITE, p); ctx.set_line_width(6)
    ctx.move_to(480, 880); ctx.line_to(600, 880); ctx.stroke()
    text_c(ctx, "One-to-one chats", W / 2, 1030, BODY, 52, YEL, p, bold=True)
    p2 = ease((lt - 2.8) / 0.4)
    if p2 > 0:
        mini_phone(ctx, 420, 1200, 0.8, p2, WHITE)
        rrect(ctx, 560, 1140, 200, 130, 14); ctx.set_source_rgba(*WHITE, p2); ctx.set_line_width(7); ctx.stroke()
        ctx.move_to(560, 1170); ctx.line_to(760, 1170); ctx.stroke()
        text_c(ctx, "phones + web", W / 2, 1360, BODY, 40, MUTED, p2)

def scene_detail(ctx, lt, d):
    text_c(ctx, "Meta's planned quantum", W / 2, 600, BODY, 50, MUTED, ease(lt / 0.3), bold=True)
    text_c(ctx, "protections finished by", W / 2, 662, BODY, 50, MUTED, ease(lt / 0.3), bold=True)
    s = back((lt - 0.6) / 0.5) if lt > 0.6 else 0.01
    ctx.save(); ctx.translate(W / 2, 960); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 260); e = ctx.text_extents("2027")
    ctx.move_to(-e[4] / 2, 90); ctx.set_source_rgb(*YEL); ctx.show_text("2027")
    ctx.restore()
    text_c(ctx, "end of", W / 2, 760, HEAD, 56, WHITE, ease((lt - 0.4) / 0.3))
    text_c(ctx, "Target, not a promise", W / 2, 1180, BODY, 42, MUTED, ease((lt - 2.0) / 0.4))

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 90, RED, ease(lt / 0.3))
    p = ease((lt - 0.8) / 0.4)
    for k, (cx, cy) in enumerate(((440, 800), (540, 760), (640, 800))):
        ctx.arc(cx, cy, 36, 0, 2 * math.pi); ctx.set_source_rgba(*MUTED, p); ctx.fill()
        ctx.arc(cx, cy + 100, 58, math.pi, 2 * math.pi); ctx.fill()
    q = ease((lt - 1.4) / 0.3)
    ctx.set_source_rgba(*RED, q); ctx.set_line_width(16); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(400, 720); ctx.line_to(680, 920); ctx.move_to(680, 720); ctx.line_to(400, 920); ctx.stroke()
    text_c(ctx, "Group chats: not yet", W / 2, 1020, BODY, 54, WHITE, q, bold=True)
    r = ease((lt - 2.7) / 0.4)
    if r > 0:
        rrect(ctx, 240, 1110, 600, 26, 13); ctx.set_source_rgba(1, 1, 1, 0.12 * r); ctx.fill()
        rrect(ctx, 240, 1110, 600 * clamp((lt - 2.7) / 2.0) * 0.45, 26, 13); ctx.set_source_rgba(*CYAN, r); ctx.fill()
        text_c(ctx, "Arriving gradually", W / 2, 1210, BODY, 44, MUTED, r)

def scene_take(ctx, lt, d):
    pill(ctx, "MY TAKE  ·  I WORK IN IT", W / 2, 470, YEL, size=30, alpha=ease(lt / 0.3))
    s = back((lt - 0.4) / 0.5) if lt > 0.4 else 0.01
    shield(ctx, W / 2, 800, 1.3 * max(s, .01), WAGREEN, ease((lt - 0.4) / 0.3))
    p1 = ease((lt - 2.3) / 0.4)
    text_c(ctx, "Best kind of upgrade", W / 2, 1060, HEAD, 62, WHITE, p1)
    p2 = ease((lt - 5.0) / 0.4)
    text_c(ctx, "Automatic. Early.", W / 2, 1160, BODY, 56, YEL, p2, bold=True)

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
    text_c(ctx, "Should group chats be next?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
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
