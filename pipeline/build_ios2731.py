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
    ("hook", 0.0, 8.01, [("Why you should update your iPhone to 27.3.1", "ai"), ("before Christmas Day,", "ai"), ("even if nobody is targeting you.", "ai")]),
    ("how", 8.01, 15.52, [("Open Settings, General, Software Update.", "ai"), ("Not on 27.3.1?", "ai"), ("Tap Update Now.", "ai")]),
    ("what", 15.52, 19.13, [("Apple released it on Monday,", "ai"), ("for iPhone 11 and later.", "ai")]),
    ("detail", 19.13, 26.2, [("It fixes a backup flaw", "ai"), ("that Apple says may have been used", "ai"), ("in an extremely sophisticated attack", "ai"), ("on specific people.", "ai")]),
    ("catch", 26.2, 32.64, [("It also stops websites seeing your IP address", "ai"), ("through Private Relay.", "ai"), ("Older iPhones got their own updates.", "ai")]),
    ("take", 32.64, 40.11, [("My take?", "haydn"), ("Once a fix is public, copycats study it.", "haydn"), ("At work, I'd push this to every company iPhone today.", "haydn")]),
    ("cta", 40.11, 43.2, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  24 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.").lower() in ("iphone", "27.3.1", "update", "now", "backup", "attack", "private", "relay", "ip", "take?", "today")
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

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("Is your iPhone", WHITE), ("on 27.3.1?", YEL), ("Check now.", WHITE)]
    else:
        lines = [("Update your", WHITE), ("iPhone", YEL), ("before Christmas", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 530 + i * 108, HEAD, 98 if len(txt) < 15 else 88, col, 1)
    py = 860 + 8 * math.sin(lt * 2)
    phone(ctx, 330, py, 420, 540, 1)
    # update badge on the phone screen
    shield(ctx, 540, py + 210, 0.95, CYAN, 1)
    font(ctx, HEAD, 64); e = ctx.text_extents("27.3.1")
    ctx.move_to(540 - e[4] / 2, py + 420); ctx.set_source_rgba(*WHITE, 1); ctx.show_text("27.3.1")
    pulse = 0.55 + 0.45 * math.sin(lt * 5)
    ctx.arc(700, py + 70, 22, 0, 2 * math.pi); ctx.set_source_rgba(*RED, pulse); ctx.fill()
    font(ctx, HEAD, 28); ctx.move_to(691, py + 81); ctx.set_source_rgba(1, 1, 1, pulse); ctx.show_text("1")

def scene_how(ctx, lt, d):
    a = ease(lt / 0.3)
    phone(ctx, 250, 450, 580, 900, a)
    rows = ["Settings", "General", "Software Update"]
    times = [0.0, 1.2, 2.1]
    for i, r in enumerate(rows):
        ra = ease((lt - times[i]) / 0.3)
        y = 560 + i * 120
        hi = 1.0 if (lt >= times[i] and (i == 2 or lt < times[i + 1] + 0.4)) else 0.0
        ctx.set_source_rgba(*(CYAN if hi else (1, 1, 1)), (0.35 if hi else 0.08) * ra); rrect(ctx, 300, y, 480, 96, 22); ctx.fill()
        font(ctx, BODY, 44, True); ctx.move_to(340, y + 63); ctx.set_source_rgba(1, 1, 1, ra); ctx.show_text(r)
        font(ctx, HEAD, 44); ctx.move_to(730, y + 63); ctx.set_source_rgba(*MUTED, ra); ctx.show_text(">")
    # update card
    ua = ease((lt - 3.4) / 0.4)
    ctx.set_source_rgba(1, 1, 1, 0.08 * ua); rrect(ctx, 300, 960, 480, 300, 26); ctx.fill()
    text_c(ctx, "iOS 27.3.1", W / 2, 1040, HEAD, 64, WHITE, ua)
    text_c(ctx, "Security update", W / 2, 1095, BODY, 36, MUTED, ua)
    ba = back((lt - 5.7) / 0.4)
    ctx.save(); ctx.translate(W / 2, 1180); s = max(0.01, 0.7 + 0.3 * clamp(ba, 0, 1.2)); ctx.scale(s, s)
    rrect(ctx, -170, -40, 340, 80, 40); ctx.set_source_rgba(*YEL, clamp(ba * 1.5)); ctx.fill()
    font(ctx, BODY, 40, True); e = ctx.text_extents("Update Now")
    ctx.move_to(-e[4] / 2, 14); ctx.set_source_rgba(*BG, clamp(ba * 1.5)); ctx.show_text("Update Now")
    ctx.restore()

def scene_what(ctx, lt, d):
    pill(ctx, "APPLE  ·  MON 21 DEC", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    s = back((lt - 0.1) / 0.6)
    ctx.save(); ctx.translate(W / 2, 720); ctx.scale(max(s, 0.01), max(s, 0.01))
    font(ctx, HEAD, 150); e = ctx.text_extents("iOS 27.3.1")
    g = cairo.LinearGradient(-e[4] / 2, 0, e[4] / 2, 0)
    g.add_color_stop_rgb(0, *CYAN); g.add_color_stop_rgb(1, 0.65, 0.55, 1)
    ctx.move_to(-e[4] / 2, 50); ctx.text_path("iOS 27.3.1"); ctx.set_source(g); ctx.fill()
    ctx.restore()
    pa = ease((lt - 1.5) / 0.4)
    for i in range(5):
        pa_i = ease((lt - 1.5 - i * 0.15) / 0.3)
        mini_phone(ctx, 260 + i * 140, 990, 0.9, pa_i, WHITE)
        tick_dot(ctx, 290 + i * 140, 1060, 26, pa_i)
    text_c(ctx, "iPhone 11 and later", W / 2, 1210, BODY, 60, WHITE, pa, bold=True)

def scene_detail(ctx, lt, d):
    text_c(ctx, "THE BIG FIX", W / 2, 560, HEAD, 110, YEL, ease(lt / 0.3))
    text_c(ctx, "in iPhone backups (MobileBackup)", W / 2, 630, BODY, 40, MUTED, ease((lt - 0.4) / 0.4))
    cards = [("“May have been exploited”", "Apple's own words", 1.2), ("Extremely sophisticated attack", "on specific targeted people", 3.0)]
    for i, (a1, a2, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45); al = clamp(a * 1.5)
        y = 720 + i * 270
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 90, y, 900, 220, 32); ctx.fill()
        ctx.move_to(190, y + 60); ctx.line_to(240, y + 150); ctx.line_to(140, y + 150); ctx.close_path()
        ctx.set_source_rgba(*YEL, al); ctx.fill()
        font(ctx, HEAD, 56); ctx.move_to(180, y + 140); ctx.set_source_rgba(*BG, al); ctx.show_text("!")
        font(ctx, BODY, 46, True); ctx.move_to(275, y + 100); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 40); ctx.move_to(275, y + 160); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
    ta = ease((lt - 5.2) / 0.4)
    text_c(ctx, "Not everyone. But the fix is for everyone.", W / 2, 1310, BODY, 38, WHITE, ta, bold=True)

def scene_catch(ctx, lt, d):
    text_c(ctx, "ALSO FIXED", W / 2, 560, HEAD, 110, CYAN, ease(lt / 0.3))
    cards = [("Private Relay IP leak", "websites could see your IP"), ("Network traffic flaw", "attackers could intercept it"), ("Older iPhones too", "they got their own updates")]
    for i, (a1, a2) in enumerate(cards):
        a = back((lt - 0.5 - i * 1.3) / 0.45)
        y = 680 + i * 230
        ctx.save(); ctx.translate(W / 2, y + 95); s = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(s, s); ctx.translate(-W / 2, -(y + 95))
        al = clamp(a * 1.5)
        ctx.set_source_rgba(1, 1, 1, 0.08 * al); rrect(ctx, 110, y, 860, 190, 32); ctx.fill()
        tick_dot(ctx, 200, y + 95, 46, al)
        font(ctx, BODY, 50, True); ctx.move_to(280, y + 90); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text(a1)
        font(ctx, BODY, 36); ctx.move_to(280, y + 142); ctx.set_source_rgba(*MUTED, al); ctx.show_text(a2)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 690, 840, 560, 36); ctx.fill()
    p1 = ease((lt - 0.6) / 0.4) * (1 - ease((lt - 3.6) / 0.3))
    if p1 > 0.01:
        # public fix note under a magnifier
        ctx.set_source_rgba(1, 1, 1, 0.9 * p1); rrect(ctx, 400, 760, 280, 320, 18); ctx.fill()
        for k in range(6):
            ctx.set_source_rgba(*BG, 0.35 * p1); rrect(ctx, 430, 800 + k * 42, 220 - (k % 3) * 40, 14, 7); ctx.fill()
        mx, my = 640 + 20 * math.sin(lt * 2), 1000
        ctx.set_source_rgba(*CYAN, p1); ctx.set_line_width(16); ctx.arc(mx, my, 70, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(mx + 50, my + 50); ctx.line_to(mx + 120, my + 120); ctx.stroke()
        text_c(ctx, "Fix public = details public", W / 2, 1180, BODY, 50, WHITE, p1, bold=True)
    p2 = ease((lt - 3.85) / 0.4)
    if p2 > 0.01:
        for r in range(2):
            for c in range(4):
                k = r * 4 + c; pa = ease((lt - 4.0 - k * 0.15) / 0.3)
                cx, cy = 300 + c * 160, 810 + r * 200
                mini_phone(ctx, cx, cy, 0.9, pa, WHITE)
                tick_dot(ctx, cx + 30, cy + 70, 24, pa)
        text_c(ctx, "Every company iPhone: today", W / 2, 1205, BODY, 50, YEL, p2, bold=True)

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
    text_c(ctx, "Have you updated yet?", W / 2, 1125, BODY, 46, WHITE, qa, bold=True)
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
