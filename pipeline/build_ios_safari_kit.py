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
    ("hook", 0.0, 7.99, [("Before you open another website on your iPhone,", "ai"), ("check it's on iOS 27.3.1.", "ai"), ("Here's why.", "ai")]),
    ("how", 7.99, 17.99, [("Go to Settings, General, Software Update.", "ai"), ("On older versions of iOS 27,", "ai"), ("just opening a hacked site can be enough to attack your phone.", "ai")]),
    ("what", 17.99, 27.99, [("Security firm iVerify says attack code for a Safari bug", "ai"), ("went public on 27 December,", "ai"), ("and was live on websites about 14 hours later.", "ai")]),
    ("detail", 27.99, 37.55, [("It tries to grab Safari cookies,", "ai"), ("which could let someone into your accounts without your password.", "ai"), ("But it's unreliable,", "ai"), ("and no stolen data has been seen yet.", "ai")]),
    ("catch", 37.55, 45.59, [("The catch?", "ai"), ("It's only been seen on a handful of sites,", "ai"), ("and updating won't show if you were already hit.", "ai"), ("So check your accounts.", "ai")]),
    ("take", 45.59, 52.07, [("My take?", "haydn"), ("Attacks now land hours after a bug goes public.", "haydn"), ("Turn on automatic updates.", "haydn")]),
    ("cta", 52.07, 54.93, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  2 JAN", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.?:'\"").lower() in ("iphone", "ios", "settings", "general", "software", "update", "older", "hacked", "attack", "public", "live", "hours", "cookies", "accounts", "password", "unreliable", "stolen", "catch", "handful", "already", "hit", "check", "take", "automatic", "updates")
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

DARK = (0.15, 0.17, 0.22)
GREY = (0.35, 0.38, 0.45)

def inbox_card(ctx, x, y, w, label, a=1):
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, x, y, w, 120, 26); ctx.fill()
    mail_icon(ctx, x + 70, y + 60, 0.42, DARK, a)
    font(ctx, BODY, 40, True); ctx.move_to(x + 130, y + 74); ctx.set_source_rgba(*DARK, a); ctx.show_text(label)

def arrow(ctx, x0, y0, x1, y1, col, a=1, w=12):
    ctx.set_source_rgba(*col, a); ctx.set_line_width(w)
    ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    ang = math.atan2(y1 - y0, x1 - x0); L = 34
    ctx.move_to(x1, y1); ctx.line_to(x1 - L * math.cos(ang - 0.5), y1 - L * math.sin(ang - 0.5))
    ctx.line_to(x1 - L * math.cos(ang + 0.5), y1 - L * math.sin(ang + 0.5)); ctx.close_path(); ctx.fill()

def row_card(ctx, y, title, sub, kind, a, x=110, w=860, h=190):
    ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, x, y, w, h, 32); ctx.fill()
    cy = y + h / 2
    if kind == "tick": tick(ctx, x + 90, cy, 46, GREEN, a)
    elif kind == "cross": cross(ctx, x + 90, cy, 46, RED, a)
    else:
        ctx.move_to(x + 90, cy - 46); ctx.line_to(x + 140, cy + 42); ctx.line_to(x + 40, cy + 42); ctx.close_path()
        ctx.set_source_rgba(*YEL, a); ctx.fill()
        font(ctx, HEAD, 54); ctx.move_to(x + 80, cy + 34); ctx.set_source_rgba(*BG, a); ctx.show_text("!")
    font(ctx, BODY, 50, True); ctx.move_to(x + 170, cy - 8); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(title)
    font(ctx, BODY, 36); ctx.move_to(x + 170, cy + 46); ctx.set_source_rgba(*MUTED, a); ctx.show_text(sub)

WA = (0.15, 0.78, 0.45)   # generic chat-app green (no logo)

def photo_tile(ctx, x, y, w, h, hue, a=1, kind="photo"):
    # a generic "photo" thumbnail: sky, sun, hills; or a video tile with a play button
    ctx.save(); rrect(ctx, x, y, w, h, 18); ctx.clip()
    ctx.set_source_rgba(*hue, a); ctx.paint()
    ctx.set_source_rgba(1, 1, 1, 0.75 * a); ctx.arc(x + w * 0.72, y + h * 0.3, h * 0.12, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgba(0.08, 0.25, 0.18, 0.85 * a)
    ctx.move_to(x, y + h); ctx.line_to(x + w * 0.35, y + h * 0.55); ctx.line_to(x + w * 0.6, y + h * 0.8)
    ctx.line_to(x + w * 0.8, y + h * 0.62); ctx.line_to(x + w, y + h); ctx.close_path(); ctx.fill()
    ctx.restore()
    if kind == "video":
        cx, cy = x + w / 2, y + h / 2
        ctx.arc(cx, cy, h * 0.18, 0, 2 * math.pi); ctx.set_source_rgba(0, 0, 0, 0.55 * a); ctx.fill()
        ctx.move_to(cx - h * 0.06, cy - h * 0.09); ctx.line_to(cx + h * 0.1, cy); ctx.line_to(cx - h * 0.06, cy + h * 0.09)
        ctx.close_path(); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()

HUES = [(0.35, 0.62, 0.92), (0.95, 0.62, 0.35), (0.55, 0.45, 0.85), (0.30, 0.75, 0.75), (0.92, 0.45, 0.55), (0.60, 0.80, 0.40)]

def chat_row(ctx, x, y, w, name, a=1, thumb=0):
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, x, y, w, 118, 26); ctx.fill()
    ctx.arc(x + 62, y + 59, 38, 0, 2 * math.pi); ctx.set_source_rgba(*WA, a); ctx.fill()
    font(ctx, HEAD, 34); e = ctx.text_extents(name[0]); ctx.move_to(x + 62 - e[4] / 2, y + 72); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(name[0])
    font(ctx, BODY, 34, True); ctx.move_to(x + 118, y + 52); ctx.set_source_rgba(*DARK, a); ctx.show_text(name)
    font(ctx, BODY, 26); ctx.move_to(x + 118, y + 92); ctx.set_source_rgba(*GREY, a); ctx.show_text("Photo")
    photo_tile(ctx, x + w - 112, y + 17, 84, 84, HUES[thumb], a)

def hub_page(ctx, x, y, w, h, a=1, reveal=None, labels=True):
    # mock "Media shared with you" page: header, 2x2 tiles, a link card
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, x, y, w, h, 34); ctx.fill()
    font(ctx, BODY, int(w * 0.062), True); ctx.move_to(x + w * 0.07, y + w * 0.12); ctx.set_source_rgba(*DARK, a)
    ctx.show_text("Media shared with you")
    tw = (w - w * 0.14 - 20) / 2; th = tw * 0.78
    names = [("Family", "09:14", "photo"), ("Work", "Yesterday", "video"), ("Five-a-side", "08:02", "photo"), ("Book club", "Mon", "photo")]
    for i, (nm, tm, kind) in enumerate(names):
        r = 1 if reveal is None else reveal[min(i, len(reveal) - 1)]
        if r <= 0.01: continue
        tx = x + w * 0.07 + (i % 2) * (tw + 20); ty = y + w * 0.18 + (i // 2) * (th + (64 if labels else 20))
        photo_tile(ctx, tx, ty, tw, th, HUES[i], a * r, kind)
        if labels:
            font(ctx, BODY, int(w * 0.042), True); ctx.move_to(tx + 4, ty + th + 36); ctx.set_source_rgba(*DARK, a * r); ctx.show_text(nm)
            font(ctx, BODY, int(w * 0.036)); e = ctx.text_extents(tm); ctx.move_to(tx + tw - e[4] - 4, ty + th + 36); ctx.set_source_rgba(*GREY, a * r); ctx.show_text(tm)
    r = 1 if reveal is None else reveal[-1]
    if r > 0.01:
        ly = y + w * 0.18 + 2 * (th + (64 if labels else 20)) + 6
        ctx.set_source_rgba(0.88, 0.90, 0.94, a * r); rrect(ctx, x + w * 0.07, ly, w * 0.86, h - (ly - y) - w * 0.06, 20); ctx.fill()
        ctx.set_source_rgba(0.05, 0.40, 0.70, a * r); rrect(ctx, x + w * 0.1, ly + 22, 70, 70, 14); ctx.fill()
        font(ctx, BODY, int(w * 0.042), True); ctx.move_to(x + w * 0.1 + 92, ly + 50); ctx.set_source_rgba(*DARK, a * r); ctx.show_text("Link: page title")
        font(ctx, BODY, int(w * 0.036)); ctx.move_to(x + w * 0.1 + 92, ly + 88); ctx.set_source_rgba(0.05, 0.40, 0.70, a * r); ctx.show_text("example.co.uk")


def laptop(ctx, cx, cy, s, a=1, screen=None):
    # generic laptop, no logo
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(0.75, 0.79, 0.86, a); rrect(ctx, -230, -170, 460, 300, 22); ctx.fill()
    ctx.set_source_rgba(0.09, 0.13, 0.21, a); rrect(ctx, -212, -152, 424, 264, 12); ctx.fill()
    if screen: screen(ctx, a)
    ctx.set_source_rgba(0.62, 0.66, 0.74, a)
    ctx.move_to(-290, 140); ctx.line_to(290, 140); ctx.line_to(260, 175); ctx.line_to(-260, 175); ctx.close_path(); ctx.fill()
    ctx.set_source_rgba(0.45, 0.49, 0.57, a); rrect(ctx, -70, 145, 140, 18, 6); ctx.fill()   # touchpad
    ctx.restore()

def warn_tri(ctx, cx, cy, r, col, a=1):
    ctx.move_to(cx, cy - r); ctx.line_to(cx + r * 1.05, cy + r * 0.8); ctx.line_to(cx - r * 1.05, cy + r * 0.8); ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.fill()
    font(ctx, HEAD, int(r * 1.1)); e = ctx.text_extents("!"); ctx.move_to(cx - e[4] / 2 - e[0], cy + r * 0.62); ctx.set_source_rgba(*BG, a); ctx.show_text("!")

def touchpad_icon(ctx, cx, cy, s, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(0.75, 0.79, 0.86, a); rrect(ctx, -150, -110, 300, 220, 26); ctx.fill()
    ctx.set_source_rgba(0.45, 0.49, 0.57, a); ctx.rectangle(-150, 50, 300, 6); ctx.fill(); ctx.rectangle(-3, 56, 6, 54); ctx.fill()
    ctx.restore()

def sysinfo(ctx, x, y, w, a=1, hl=0):
    window(ctx, x, y, w, 560, "System Information", a)
    rows = [("OS Name", "Windows"), ("System Manufacturer", "ASUSTeK"), ("System Model", "X555... (example)"), ("System Type", "x64-based PC")]
    for i, (k, v) in enumerate(rows):
        ry = y + 130 + i * 105
        if i == 2 and hl > 0.01:
            ctx.set_source_rgba(*YEL, 0.35 * hl * a); rrect(ctx, x + 18, ry - 52, w - 36, 84, 14); ctx.fill()
            ctx.set_source_rgba(*YEL, hl * a); ctx.set_line_width(5); rrect(ctx, x + 18, ry - 52, w - 36, 84, 14); ctx.stroke()
        font(ctx, BODY, 32, True); ctx.move_to(x + 40, ry); ctx.set_source_rgba(*DARK, a); ctx.show_text(k)
        font(ctx, BODY, 32); ctx.move_to(x + w * 0.56, ry); ctx.set_source_rgba(*GREY, a); ctx.show_text(v)

def bell(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(*col, a)
    ctx.move_to(-55, 40); ctx.curve_to(-55, -10, -45, -60, 0, -62); ctx.curve_to(45, -60, 55, -10, 55, 40)
    ctx.line_to(70, 58); ctx.line_to(-70, 58); ctx.close_path(); ctx.fill()
    ctx.arc(0, 72, 16, 0, 2 * math.pi); ctx.fill()
    ctx.arc(0, -68, 10, 0, 2 * math.pi); ctx.fill()
    ctx.restore()

def notif_card(ctx, x, y, w, a=1, title="Reminder: your free trial ends soon", sub="You'll be charged unless you cancel"):
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, x, y, w, 250, 34); ctx.fill()
    ctx.set_source_rgba(*YEL, a); rrect(ctx, x + 30, y + 40, 110, 110, 26); ctx.fill()
    bell(ctx, x + 85, y + 92, 0.55, BG, a)
    font(ctx, BODY, 36, True); ctx.set_source_rgba(*DARK, a)
    lines = wrap(ctx, title, w - 210)
    for i, ln in enumerate(lines[:2]):
        ctx.move_to(x + 170, y + 80 + i * 44); ctx.show_text(ln)
    font(ctx, BODY, 30); ctx.set_source_rgba(*GREY, a); ctx.move_to(x + 170, y + 80 + len(lines[:2]) * 44 + 4); ctx.show_text(sub)
    # buttons
    ctx.set_source_rgba(*RED, a); rrect(ctx, x + 170, y + 178, 200, 52, 26); ctx.fill()
    font(ctx, BODY, 28, True); e = ctx.text_extents("Cancel"); ctx.move_to(x + 270 - e[4] / 2, y + 214); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("Cancel")
    ctx.set_source_rgba(0.85, 0.87, 0.91, a); rrect(ctx, x + 390, y + 178, 200, 52, 26); ctx.fill()
    e = ctx.text_extents("Keep"); ctx.move_to(x + 490 - e[4] / 2, y + 214); ctx.set_source_rgba(*DARK, a); ctx.show_text("Keep")

def calendar(ctx, cx, cy, s, top, big, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s)
    ctx.set_source_rgba(0.95, 0.96, 0.98, a); rrect(ctx, -150, -140, 300, 290, 30); ctx.fill()
    ctx.set_source_rgba(*RED, a); rrect(ctx, -150, -140, 300, 90, 30); ctx.fill(); ctx.rectangle(-150, -80, 300, 30); ctx.fill()
    font(ctx, HEAD, 48); e = ctx.text_extents(top); ctx.move_to(-e[4] / 2, -78); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(top)
    font(ctx, HEAD, 150); e = ctx.text_extents(big); ctx.move_to(-e[4] / 2 - e[0], 105); ctx.set_source_rgba(*DARK, a); ctx.show_text(big)
    ctx.restore()


def update_screen(ctx, x, y, w, h, a=1, ver="iOS 27.3.1"):
    # generic phone software-update screen (no logos)
    phone(ctx, x, y, w, h, a)
    ix, iy, iw = x + 40, y + 90, w - 80
    font(ctx, BODY, 40, True); ctx.move_to(ix, iy + 40); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text("Software Update")
    ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, ix, iy + 80, iw, h - 190, 26); ctx.fill()
    gear(ctx, ix + 70, iy + 160, 0.5, MUTED, a)
    font(ctx, HEAD, 58); ctx.move_to(ix + 140, iy + 182); ctx.set_source_rgba(*YEL, a); ctx.show_text(ver)
    font(ctx, BODY, 30); ctx.move_to(ix + 140, iy + 228); ctx.set_source_rgba(*MUTED, a); ctx.show_text("Security fixes")
    ctx.set_source_rgba(*GREEN, a); rrect(ctx, ix + 30, iy + h - 225, iw - 60, 90, 45); ctx.fill()
    font(ctx, BODY, 40, True); e = ctx.text_extents("Update Now"); ctx.move_to(x + w / 2 - e[4] / 2, iy + h - 166); ctx.set_source_rgba(*BG, a); ctx.show_text("Update Now")

def gear(ctx, cx, cy, s, col, a=1):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(s, s); ctx.set_source_rgba(*col, a)
    for k in range(8):
        ctx.save(); ctx.rotate(k * math.pi / 4); rrect(ctx, -14, -78, 28, 40, 6); ctx.fill(); ctx.restore()
    ctx.arc(0, 0, 55, 0, 2 * math.pi); ctx.fill()
    ctx.arc(0, 0, 24, 0, 2 * math.pi); ctx.set_source_rgba(*BG, a); ctx.fill()
    ctx.restore()

def cookie(ctx, cx, cy, r, a=1):
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.set_source_rgba(0.82, 0.62, 0.36, a); ctx.fill()
    ctx.set_source_rgba(0.36, 0.22, 0.12, a)
    for (dx, dy, rr) in [(-0.4, -0.3, 0.13), (0.3, -0.35, 0.11), (0.05, 0.1, 0.14), (-0.35, 0.35, 0.1), (0.4, 0.3, 0.12)]:
        ctx.arc(cx + dx * r, cy + dy * r, rr * r, 0, 2 * math.pi); ctx.fill()

def globe(ctx, cx, cy, r, col, a=1):
    ctx.set_source_rgba(*col, a); ctx.set_line_width(10)
    ctx.arc(cx, cy, r, 0, 2 * math.pi); ctx.stroke()
    ctx.save(); ctx.translate(cx, cy); ctx.scale(0.45, 1); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.restore(); ctx.stroke()
    ctx.move_to(cx - r, cy); ctx.line_to(cx + r, cy); ctx.stroke()
    for k in (-0.5, 0.5):
        hw = r * math.sqrt(1 - k * k); ctx.move_to(cx - hw, cy + k * r); ctx.line_to(cx + hw, cy + k * r); ctx.stroke()

def toggle(ctx, cx, cy, on, a=1):
    w, h = 220, 120
    ctx.set_source_rgba(*(GREEN if on > 0.5 else (0.35, 0.38, 0.45)), a); rrect(ctx, cx - w / 2, cy - h / 2, w, h, h / 2); ctx.fill()
    kx = cx - w / 2 + h / 2 + (w - h) * clamp(on)
    ctx.arc(kx, cy, h / 2 - 10, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, a); ctx.fill()

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("A hacked website", WHITE), ("can be enough", YEL), ("on older iOS 27", WHITE)]
    else:
        lines = [("Before you browse:", WHITE), ("iOS 27.3.1", YEL), ("on your iPhone?", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 520 + i * 108, HEAD, 84, col, 1)
    py = 800 + 6 * math.sin(lt * 2)
    update_screen(ctx, 250, py, 580, 520, 1)
    # payoff chip, on screen from frame 0
    pill(ctx, "SETTINGS > GENERAL > SOFTWARE UPDATE", W / 2, py + 550, GREEN, size=28, alpha=1)

def scene_how(ctx, lt, d):
    a = ease(lt / 0.3)
    pill(ctx, "UPDATE TO iOS 27.3.1 OR LATER", W / 2, 470, CYAN, size=30, alpha=a)
    x, y, w = 110, 570, 860
    window(ctx, x, y, w, 420, "Settings", a)
    for i, (lab, t0) in enumerate([("Settings", 0.4), ("General", 1.45), ("Software Update", 2.35)]):
        ry = y + 100 + i * 100
        hl = ease((lt - t0) / 0.25)
        if hl > 0.01:
            ctx.set_source_rgba(*YEL, 0.35 * hl * a); rrect(ctx, x + 20, ry, w - 40, 84, 16); ctx.fill()
        font(ctx, BODY, 40, True); ctx.move_to(x + 50, ry + 56); ctx.set_source_rgba(*DARK, a); ctx.show_text(("› " if i else "") + lab)
    wa = back((lt - 3.9) / 0.45); cl = clamp(wa * 1.5)
    if cl > 0.01:
        row_card(ctx, 1040, "Older iOS 27 versions", "a hacked site can be enough", "warn", cl, h=180)

def scene_what(ctx, lt, d):
    a = ease(lt / 0.3)
    pill(ctx, "SECURITY FIRM iVERIFY", W / 2, 470, CYAN, size=30, alpha=a)
    globe(ctx, W / 2, 680, 110, WHITE, a)
    ba = back((lt - 1.0) / 0.45)
    if ba > 0.01:
        ctx.save(); ctx.translate(W / 2 + 100, 600); ctx.scale(ba, ba); warn_tri(ctx, 0, 0, 55, RED, 1); ctx.restore()
    for i, (t1, t2, kind, t0) in enumerate([("27 Dec", "attack code posted publicly", "warn", 5.0), ("28 Dec", "live on websites", "cross", 6.9)]):
        b = back((lt - t0) / 0.4); ca = clamp(b * 1.5)
        row_card(ctx, 850 + i * 190, t1, t2, kind, ca, h=170)
    na = back((lt - 8.2) / 0.45)
    if na > 0.01:
        ctx.save(); ctx.translate(W / 2, 1290); ctx.scale(na, na)
        pill(ctx, "ABOUT 14 HOURS", 0, -40, YEL, size=44, alpha=1); ctx.restore()

def scene_detail(ctx, lt, d):
    a = ease(lt / 0.3)
    pill(ctx, "WHAT IT GOES AFTER", W / 2, 470, CYAN, size=30, alpha=a)
    ca = back((lt - 0.9) / 0.45)
    if ca > 0.01:
        ctx.save(); ctx.translate(300, 680); ctx.scale(ca, ca); cookie(ctx, 0, 0, 110, 1); ctx.restore()
        text_c(ctx, "Safari cookies", 300, 850, BODY, 40, WHITE, clamp(ca), bold=True, maxw=400)
    la = back((lt - 3.4) / 0.45)
    if la > 0.01:
        arrow(ctx, 440, 680, 620, 680, WHITE, clamp(la))
        ctx.save(); ctx.translate(780, 680); ctx.scale(la, la); lock(ctx, 0, 0, 1.0, YEL, 1); ctx.restore()
        text_c(ctx, "Your accounts", 780, 850, BODY, 40, WHITE, clamp(la), bold=True, maxw=400)
    for i, (t1, t2, kind, t0) in enumerate([("Unreliable", "it often fails", "warn", 6.0), ("No stolen data seen", "so far, say researchers", "tick", 7.2)]):
        b = back((lt - t0) / 0.4); al = clamp(b * 1.5)
        row_card(ctx, 930 + i * 200, t1, t2, kind, al, h=175)

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE CATCH", W / 2, 560, HEAD, 120, YEL, ease(lt / 0.3))
    cards = [("A handful of sites", "seen so far", "warn", 2.3),
             ("Updating won't show", "if you were already hit", "cross", 3.8),
             ("Check your accounts", "for sign-ins you don't know", "tick", 6.4)]
    for i, (a1, a2, kind, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45); al = clamp(a * 1.5)
        y = 680 + i * 215
        ctx.save(); ctx.translate(W / 2, y + 90); sc = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(sc, sc); ctx.translate(-W / 2, -(y + 90))
        row_card(ctx, y, a1, a2, kind, al, h=180)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    text_c(ctx, "Attacks land in hours now", W / 2, 720, BODY, 50, WHITE, ease((lt - 1.0) / 0.4), bold=True)
    ta = ease((lt - 3.9) / 0.4)
    toggle(ctx, W / 2, 900, ease((lt - 4.4) / 0.35), max(0.35, ta) * ease((lt - 0.6) / 0.4))
    text_c(ctx, "Turn on automatic updates", W / 2, 1110, BODY, 52, GREEN, ta, bold=True)
    text_c(ctx, "Settings > General > Software Update", W / 2, 1185, BODY, 38, MUTED, ta)

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*CYAN); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "One tech story a day.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Explained by someone in IT.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))
    qa = ease((lt - 1.0) / 0.4)
    ctx.set_source_rgba(*YEL, 0.14 * qa); rrect(ctx, 70, 1060, 940, 160, 30); ctx.fill()
    text_c(ctx, "Does your iPhone update itself automatically?", W / 2, 1120, BODY, 40, WHITE, qa, bold=True, maxw=900)
    text_c(ctx, "Tell me in the comments", W / 2, 1190, BODY, 34, MUTED, qa)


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
    for t0 in (0.4, 1.45, 2.35): add(st["how"] + t0, click(), 0.6)
    add(st["how"] + 3.9, thud(), 0.9)
    add(st["what"] + 1.0, thud(), 0.7)
    for t0 in (5.0, 6.9, 8.2): add(st["what"] + t0, thud(), 0.8)
    for t0 in (0.9, 3.4, 6.0, 7.2): add(st["detail"] + t0, thud(), 0.8)
    for t0 in (2.3, 3.8, 6.4): add(st["catch"] + t0, thud(), 0.85)
    add(st["take"] + 4.4, click(), 0.7)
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


