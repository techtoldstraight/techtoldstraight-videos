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
    ("hook", 0.0, 7.55, [("Before you wear your new Meta glasses,", "ai"), ("know why a court banned their sale,", "ai"), ("and the one thing you should never risk.", "ai")]),
    ("how", 7.55, 14.19, [("Never film people without telling them.", "ai"), ("Meta says a white light shows", "ai"), ("when the glasses are recording.", "ai")]),
    ("what", 14.19, 21.71, [("On Christmas Eve, a court in Amsterdam", "ai"), ("banned Meta from selling its camera glasses", "ai"), ("in the Netherlands, after privacy groups sued.", "ai")]),
    ("detail", 21.71, 30.27, [("The court said they're plausibly used", "ai"), ("to film people unnoticed.", "ai"), ("If Meta ignores it, fines hit", "ai"), ("€100,000 a day.", "ai")]),
    ("catch", 30.27, 34.65, [("It's the Netherlands only, not the UK,", "ai"), ("and Meta says it will appeal.", "ai")]),
    ("take", 34.65, 40.66, [("My take? Ask before you film,", "haydn"), ("and never wear them into a meeting", "haydn"), ("with client data on screen.", "haydn")]),
    ("cta", 40.66, 44.0, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  26 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("meta", "banned", "never", "white", "light", "netherlands", "appeal", "uk", "camera", "take?", "€100,000")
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

def glasses(ctx, cx, cy, s, a=1, light=0.0, col=(0.10, 0.10, 0.12)):
    # generic camera glasses (no logo): two lenses, bridge, arms, a camera dot and a capture light
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(*col, a)
    rrect(ctx, -300, -95, 260, 190, 70); ctx.fill()
    rrect(ctx, 40, -95, 260, 190, 70); ctx.fill()
    ctx.rectangle(-60, -70, 120, 34); ctx.fill()
    ctx.rectangle(-345, -80, 60, 30); ctx.fill(); ctx.rectangle(285, -80, 60, 30); ctx.fill()
    # lenses
    ctx.set_source_rgba(0.25, 0.42, 0.62, 0.85 * a); rrect(ctx, -282, -77, 224, 154, 58); ctx.fill()
    ctx.set_source_rgba(0.25, 0.42, 0.62, 0.85 * a); rrect(ctx, 58, -77, 224, 154, 58); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.18 * a); ctx.move_to(-250, -50); ctx.line_to(-180, -50); ctx.line_to(-240, 40); ctx.close_path(); ctx.fill()
    ctx.move_to(90, -50); ctx.line_to(160, -50); ctx.line_to(100, 40); ctx.close_path(); ctx.fill()
    # camera (left corner) and capture light (right corner)
    ctx.arc(-318, -64, 16, 0, 2 * math.pi); ctx.set_source_rgba(0.02, 0.02, 0.03, a); ctx.fill()
    ctx.arc(-318, -64, 7, 0, 2 * math.pi); ctx.set_source_rgba(0.3, 0.45, 0.7, a); ctx.fill()
    if light > 0:
        g = cairo.RadialGradient(318, -64, 2, 318, -64, 60)
        g.add_color_stop_rgba(0, 1, 1, 1, light * a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g); ctx.arc(318, -64, 60, 0, 2 * math.pi); ctx.fill()
    ctx.arc(318, -64, 10, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, (0.25 + 0.75 * light) * a); ctx.fill()
    ctx.restore()

def stamp(ctx, text, cx, cy, s, col, a=1, rot=-0.12):
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(s, s)
    font(ctx, HEAD, 96); e = ctx.text_extents(text)
    w = e[4] + 70; h = 150
    ctx.set_line_width(10); ctx.set_source_rgba(*col, a); rrect(ctx, -w / 2, -h / 2, w, h, 18); ctx.stroke()
    ctx.move_to(-e[4] / 2, 34); ctx.show_text(text)
    ctx.restore()

def gavel(ctx, cx, cy, s, col, a=1, swing=0.0):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(*col, a); rrect(ctx, -110, 120, 220, 34, 10); ctx.fill()
    ctx.save(); ctx.translate(40, 60); ctx.rotate(-0.7 + swing)
    rrect(ctx, -12, -190, 24, 200, 10); ctx.fill()
    rrect(ctx, -80, -250, 160, 80, 16); ctx.fill()
    ctx.restore(); ctx.restore()

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("A court just", WHITE), ("stopped Meta", YEL), ("selling these", WHITE)]
    else:
        lines = [("Meta glasses", WHITE), ("BANNED", RED), ("from sale", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 530 + i * 112, HEAD, 120 if txt == "BANNED" else 96, col, 1)
    pill(ctx, "IN THE NETHERLANDS", W / 2, 800, CYAN, size=30)
    gy = 1110 + 8 * math.sin(lt * 2)
    glasses(ctx, W / 2, gy, 1.15, 1, light=0.55 + 0.45 * math.sin(lt * 5), col=(0.85, 0.86, 0.9))
    if HOOK_VARIANT == "A":
        stamp(ctx, "NO SALE", W / 2, gy + 10, 1.0, RED, 0.92)
    else:
        font(ctx, MONO, 30, True); ctx.move_to(W / 2 + 230, gy - 150); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.show_text("REC?")
        ctx.set_source_rgba(1, 1, 1, 0.6); ctx.set_line_width(4); ctx.move_to(W / 2 + 300, gy - 140); ctx.line_to(W / 2 + 366, gy - 82); ctx.stroke()

def scene_how(ctx, lt, d):
    a = ease(lt / 0.3)
    text_c(ctx, "NEVER", W / 2, 590, HEAD, 150, RED, a)
    text_c(ctx, "film people without", W / 2, 690, BODY, 60, WHITE, ease((lt - 0.3) / 0.3), bold=True)
    text_c(ctx, "telling them", W / 2, 760, BODY, 60, WHITE, ease((lt - 0.5) / 0.3), bold=True)
    p = ease((lt - 2.4) / 0.4)
    light = 0.0 if lt < 3.4 else 0.6 + 0.4 * math.sin((lt - 3.4) * 6)
    glasses(ctx, W / 2, 1010, 1.05, p, light=light, col=(0.85, 0.86, 0.9))
    la = ease((lt - 3.4) / 0.4)
    if la > 0:
        ctx.set_source_rgba(1, 1, 1, 0.8 * la); ctx.set_line_width(4)
        ctx.move_to(W / 2 + 335, 935); ctx.line_to(W / 2 + 335, 860); ctx.line_to(W / 2 + 150, 860); ctx.stroke()
        font(ctx, MONO, 32, True); ctx.move_to(W / 2 - 40, 848); ctx.set_source_rgba(1, 1, 1, la); ctx.show_text("WHITE LIGHT")
    ra = ease((lt - 4.6) / 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.08 * ra); rrect(ctx, 170, 1180, 740, 120, 30); ctx.fill()
    ctx.arc(250, 1240, 18, 0, 2 * math.pi); ctx.set_source_rgba(*RED, ra * (0.5 + 0.5 * math.sin(lt * 8))); ctx.fill()
    font(ctx, BODY, 46, True); ctx.move_to(295, 1256); ctx.set_source_rgba(1, 1, 1, ra); ctx.show_text("= recording, Meta says")

def scene_what(ctx, lt, d):
    pill(ctx, "AMSTERDAM COURT  ·  24 DEC", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    sw = 0.0 if lt < 0.9 else 0.5 * math.exp(-(lt - 0.9) * 5) * math.cos((lt - 0.9) * 18)
    gavel(ctx, W / 2, 760, 1.0, YEL, ease((lt - 0.2) / 0.3), swing=sw)
    sa = back((lt - 2.3) / 0.5)
    if lt > 2.3:
        ctx.save(); ctx.translate(W / 2, 1040); ctx.scale(max(0.01, sa), max(0.01, sa))
        ctx.set_source_rgba(1, 1, 1, 0.08); rrect(ctx, -390, -80, 780, 160, 34); ctx.fill()
        font(ctx, HEAD, 64); e = ctx.text_extents("SALE BANNED")
        ctx.move_to(-e[4] / 2, 24); ctx.set_source_rgb(*RED); ctx.show_text("SALE BANNED")
        ctx.restore()
    text_c(ctx, "Meta camera glasses, Netherlands", W / 2, 1180, BODY, 44, WHITE, ease((lt - 3.0) / 0.4), bold=True)
    text_c(ctx, "Case brought by privacy groups", W / 2, 1260, BODY, 40, MUTED, ease((lt - 4.6) / 0.4))

def scene_detail(ctx, lt, d):
    a = ease(lt / 0.3)
    ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, 110, 470, 860, 330, 34); ctx.fill()
    font(ctx, HEAD, 120); ctx.move_to(150, 590); ctx.set_source_rgba(*YEL, a); ctx.show_text("\u201c")
    text_c(ctx, "Plausibly used to", W / 2, 620, BODY, 56, WHITE, a, bold=True)
    text_c(ctx, "record others unnoticed", W / 2, 690, BODY, 56, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "the court's finding", W / 2, 760, BODY, 34, MUTED, ease((lt - 0.8) / 0.4))
    p = ease((lt - 4.0) / 0.4)
    if p > 0:
        text_c(ctx, "IF META IGNORES IT", W / 2, 900, MONO, 36, MUTED, p, bold=True)
        n = int(100000 * ease((lt - 5.9) / 1.2)) if lt > 5.9 else 0
        s = back((lt - 5.9) / 0.5) if lt > 5.9 else 0.6
        ctx.save(); ctx.translate(W / 2, 1050); ctx.scale(max(s, 0.01), max(s, 0.01))
        font(ctx, HEAD, 140); txt = "\u20ac{:,}".format(n); e = ctx.text_extents(txt)
        ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgba(*RED, p); ctx.show_text(txt)
        ctx.restore()
        text_c(ctx, "a day", W / 2, 1180, HEAD, 70, WHITE, p)
        text_c(ctx, "up to \u20ac10m in total", W / 2, 1260, BODY, 40, MUTED, ease((lt - 7.0) / 0.4))

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 110, RED, ease(lt / 0.3))
    cards = [("Netherlands only", "not the UK"), ("Meta will appeal", "it calls it an \u2018incorrect assessment\u2019")]
    for i, (a1, a2) in enumerate(cards):
        a = back((lt - 0.3 - i * 2.2) / 0.45)
        y = 700 + i * 250
        ctx.save(); ctx.translate(W / 2, y + 95); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 95))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 200, 32); ctx.fill()
        ctx.arc(200, y + 100, 46, 0, 2 * math.pi); ctx.set_source_rgba(*(CYAN if i == 0 else YEL), al); ctx.fill()
        font(ctx, HEAD, 54); ctx.move_to(184 if i == 0 else 186, y + 120); ctx.set_source_rgba(*BG, al); ctx.show_text("!" if i else "i")
        font(ctx, BODY, 54, True); ctx.move_to(280, y + 95); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 34); ctx.move_to(280, y + 148); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    pill(ctx, "MY TAKE  ·  I WORK IN IT", W / 2, 470, YEL, size=30, alpha=ease(lt / 0.3))
    p1 = ease((lt - 0.6) / 0.4) * (1 - ease((lt - 2.3) / 0.3))
    if p1 > 0.01:
        ctx.set_source_rgba(1, 1, 1, 0.10 * p1); rrect(ctx, 220, 640, 640, 300, 60); ctx.fill()
        ctx.move_to(330, 930); ctx.line_to(300, 1010); ctx.line_to(420, 935); ctx.close_path(); ctx.fill()
        text_c(ctx, "\u201cOK if I", W / 2, 770, HEAD, 76, WHITE, p1)
        text_c(ctx, "film this?\u201d", W / 2, 860, HEAD, 76, YEL, p1)
        text_c(ctx, "Ask before you film", W / 2, 1140, BODY, 54, WHITE, p1, bold=True)
    p2 = ease((lt - 2.5) / 0.4)
    if p2 > 0.01:
        screen_icon(ctx, 400, 860, 1.0, WHITE, p2)
        glasses(ctx, 700, 860, 0.45, p2, light=0.8, col=(0.85, 0.86, 0.9))
        ctx.set_source_rgba(*RED, p2); ctx.set_line_width(14)
        ctx.arc(550, 860, 260, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(366, 676); ctx.line_to(734, 1044); ctx.stroke()
        text_c(ctx, "Not near client data", W / 2, 1220, BODY, 54, WHITE, ease((lt - 3.0) / 0.4), bold=True)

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
    text_c(ctx, "Should the UK do the same?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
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
