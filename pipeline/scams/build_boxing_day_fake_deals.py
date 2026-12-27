import cairocffi as cairo, math, subprocess, sys, os, numpy as np, wave

W, H, FPS = 1080, 1920, 30
BG = (0.043, 0.071, 0.125)
CYAN = (0.22, 0.74, 0.97)
YEL = (0.98, 0.80, 0.08)
WHITE = (1, 1, 1)
MUTED = (0.58, 0.64, 0.72)
RED = (0.94, 0.27, 0.27)
GREEN = (0.3, 0.85, 0.55)
HEAD = "Archivo Black"
BODY = "DM Sans"
MONO = "DejaVu Sans Mono"

# scene: (name, start, end, captions[(text, speaker)])
SCENES = [
    ("hook", 0.0, 6.63, [("Stop before you click that Boxing Day bargain", "ai"), ("in a text, email or advert.", "ai"), ("Here's why.", "ai")]),
    ("how", 6.63, 13.91, [("It could be a fake shop.", "ai"), ("Go straight to the retailer's own website instead,", "ai"), ("and pay by credit card if you can.", "ai")]),
    ("what", 13.91, 21.67, [("On Boxing Day, North Wales Police's cyber crime team", "ai"), ("warned about fake sale deals", "ai"), ("sent by email, text and social media.", "ai")]),
    ("trick", 21.67, 30.75, [("They use countdown timers and limited-time offers", "ai"), ("to rush you into paying.", "ai"), ("Never pay by bank transfer,", "ai"), ("and only give the details you need to buy.", "ai")]),
    ("tell", 30.75, 37.79, [("The tell?", "ai"), ("A huge discount from a shop you've never heard of.", "ai"), ("If it looks too good to be true, it probably is.", "ai")]),
    ("do", 37.79, 48.79, [("Already paid?", "ai"), ("Call 159 to reach your bank,", "ai"), ("then tell Report Fraud,", "ai"), ("or Police Scotland on 101.", "ai"), ("Forward scam texts to 7726.", "ai")]),
    ("cta", 48.79, 53.03, [("Follow for the latest scams, told straight.", "ai")]),
]
HOOK_VARIANT = os.environ.get("HOOK_VARIANT", "A")
import json
CHUNK_T = {}
if os.path.exists("sout/timings.json"):
    tj = json.load(open("sout/timings.json"))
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
    pill(ctx, "SCAM ALERT  ·  27 DEC", W / 2, 262, RED, fg=WHITE, size=26, alpha=0.95)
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
            vis = 1.0 if (shown <= k + 0.6 or (si == 0 and i == 0)) else 0.28  # hook caption fully readable on frame 0
            key = any(c.isdigit() for c in w) or w.strip(",.?:'").lower() in ("never", "stop", "fake", "click", "bargain", "shop", "own", "credit", "bank", "transfer", "rush", "huge", "true", "tell", "159", "101", "7726")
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


def mock_deal(ctx, x, y, w, lt, a=1):
    # generic mock-up of a fake sale message: invented shop, no logo, no real link
    h = 420
    ctx.set_source_rgba(0.97, 0.97, 0.98, a); rrect(ctx, x, y, w, h, 28); ctx.fill()
    font(ctx, MONO, 22, True); ctx.move_to(x + 34, y + 50); ctx.set_source_rgba(0.45, 0.48, 0.55, a); ctx.show_text("SALE MESSAGE  \u00b7  MOCK-UP, NOT REAL")
    font(ctx, BODY, 30, True); ctx.move_to(x + 34, y + 100); ctx.set_source_rgba(0.35, 0.38, 0.45, a); ctx.show_text("From: \u201cExample Outlet\u201d (fake)  0XXX XXX XXXX")
    rrect(ctx, x + 30, y + 128, w - 60, 262, 26); ctx.set_source_rgba(0.88, 0.89, 0.92, a); ctx.fill()
    font(ctx, HEAD, 44); ctx.set_source_rgba(0.75, 0.2, 0.2, a)
    ctx.move_to(x + 60, y + 192); ctx.show_text("BOXING DAY MEGA SALE")
    font(ctx, BODY, 36); ctx.set_source_rgba(0.1, 0.12, 0.18, a)
    ctx.move_to(x + 60, y + 245); ctx.show_text("Huge discounts on top brands!")
    secs = max(0, 599 - int(lt * 3))
    font(ctx, MONO, 36, True); ctx.move_to(x + 60, y + 298); ctx.set_source_rgba(0.1, 0.12, 0.18, a)
    ctx.show_text("Ends in 00:%02d:%02d" % (secs // 60, secs % 60))
    font(ctx, BODY, 34, True); ctx.move_to(x + 60, y + 355); ctx.set_source_rgba(0.75, 0.2, 0.2, a); ctx.show_text("[link removed]")
    ctx.set_source_rgba(*YEL, 0.35 * a); rrect(ctx, x + 52, y + 262, 430, 50, 12); ctx.fill()
    return h

def stamp(ctx, txt, cx, cy, lt, t0, size=80, rot=-0.06, col=RED):
    if lt <= t0: return
    s = back((lt - t0) / 0.5)
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, size); e = ctx.text_extents(txt)
    rrect(ctx, -e[4] / 2 - 40, -size * 1.02, e[4] + 80, size * 1.4, 24); ctx.set_source_rgb(*col); ctx.fill()
    ctx.move_to(-e[4] / 2, 0); ctx.set_source_rgb(1, 1, 1); ctx.show_text(txt)
    ctx.restore()

def scene_hook(ctx, lt, d):
    # fully drawn on frame 0 (feed preview and cover)
    if HOOK_VARIANT == "B":
        lines = [("Huge discount?", WHITE), ("Countdown timer?", WHITE), ("It could be a fake shop.", RED)]
    else:
        lines = [("Boxing Day bargain", WHITE), ("in a text or advert?", WHITE), ("Stop before you click.", RED)]
    size = 76
    y = 540
    for txt, col in lines:
        n = text_c(ctx, txt, W / 2, y, HEAD, size, col, 1, maxw=980)
        y += n * size * 1.12 + 4
    mock_deal(ctx, 110, max(900, y + 10) + 8 * math.sin(lt * 1.4), 860, lt, 1)
    stamp(ctx, "SCAM?", W / 2 + 250, 1000, lt, 4.4, size=96, rot=0.1)

def check_row(ctx, y, t1, t2, aa, good=True):
    col = GREEN if good else RED
    ctx.set_source_rgba(1, 1, 1, 0.08 * aa); rrect(ctx, 110, y, 860, 170, 30); ctx.fill()
    ctx.arc(195, y + 85, 40, 0, 2 * math.pi); ctx.set_source_rgba(*col, aa); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, aa); ctx.set_line_width(9)
    if good:
        ctx.move_to(176, y + 87); ctx.line_to(191, y + 103); ctx.line_to(216, y + 70); ctx.stroke()
    else:
        ctx.move_to(180, y + 70); ctx.line_to(210, y + 100); ctx.move_to(210, y + 70); ctx.line_to(180, y + 100); ctx.stroke()
    font(ctx, BODY, 44, True); ctx.move_to(265, y + 80); ctx.set_source_rgba(1, 1, 1, aa); ctx.show_text(t1)
    font(ctx, BODY, 32); ctx.move_to(265, y + 128); ctx.set_source_rgba(*MUTED, aa); ctx.show_text(t2)

def scene_how(ctx, lt, d):
    a = ease(lt / 0.3)
    text_c(ctx, "Could be a", W / 2, 560, HEAD, 74, WHITE, a)
    text_c(ctx, "fake shop", W / 2, 660, HEAD, 80, RED, a)
    check_row(ctx, 740, "Link in a text or advert?", "don't buy through it", ease((lt - 0.2) / 0.35), good=False)
    check_row(ctx, 935, "Go to the shop's own site", "type the address yourself", ease((lt - 1.94) / 0.35), good=True)
    check_row(ctx, 1130, "Pay by credit card", "if you can: it may give extra protection", ease((lt - 5.02) / 0.35), good=True)

def icon_card(ctx, cx, y, label, aa):
    if aa <= 0: return
    ctx.set_source_rgba(1, 1, 1, 0.08 * aa); rrect(ctx, cx - 140, y, 280, 150, 26); ctx.fill()
    ctx.arc(cx, y + 58, 30, 0, 2 * math.pi); ctx.set_source_rgba(*YEL, aa); ctx.fill()
    text_c(ctx, label, cx, y + 128, BODY, 34, WHITE, aa, bold=True, maxw=260)

def scene_what(ctx, lt, d):
    a = ease(lt / 0.3)
    pill(ctx, "NORTH WALES POLICE  \u00b7  26 DEC 2026", W / 2, 470, RED, fg=WHITE, size=28, alpha=a)
    text_c(ctx, "Cyber crime team warning", W / 2, 640, HEAD, 58, WHITE, a, maxw=960)
    ia = ease((lt - 3.3) / 0.35)
    if ia > 0:
        s = back((lt - 3.3) / 0.5)
        ctx.save(); ctx.translate(W / 2, 800); ctx.scale(max(s, .01), max(s, .01))
        font(ctx, HEAD, 104); e = ctx.text_extents("FAKE DEALS")
        ctx.move_to(-e[4] / 2, 40); ctx.set_source_rgba(*YEL, ia); ctx.show_text("FAKE DEALS")
        ctx.restore()
    icon_card(ctx, W / 2 - 300, 930, "Email", ease((lt - 5.54) / 0.3))
    icon_card(ctx, W / 2, 930, "Text", ease((lt - 6.22) / 0.3))
    icon_card(ctx, W / 2 + 300, 930, "Social ads", ease((lt - 6.66) / 0.3))
    text_c(ctx, "Sources: North Wales Live; Deeside.com", W / 2, 1335, BODY, 30, MUTED, ease((lt - 0.8) / 0.4))

def scene_trick(ctx, lt, d):
    a = ease(lt / 0.3)
    text_c(ctx, "HOW THEY RUSH YOU", W / 2, 560, HEAD, 64, WHITE, a)
    ta = ease((lt - 0.3) / 0.3)
    if ta > 0:
        ctx.set_source_rgba(0.16, 0.2, 0.28, ta); rrect(ctx, 140, 620, 800, 300, 30); ctx.fill()
        font(ctx, MONO, 26, True); ctx.move_to(185, 675); ctx.set_source_rgba(*MUTED, ta); ctx.show_text("LIMITED-TIME OFFER!")
        secs = max(0, 299 - int(lt * 4))
        font(ctx, MONO, 110, True); t = "00:%02d:%02d" % (secs // 60, secs % 60); e = ctx.text_extents(t)
        ctx.move_to(W / 2 - e[4] / 2, 820); ctx.set_source_rgba(*RED, ta); ctx.show_text(t)
        font(ctx, BODY, 32); ctx.move_to(185, 885); ctx.set_source_rgba(*MUTED, ta); ctx.show_text("Pressure to pay before you check")
    check_row(ctx, 990, "Never pay by bank transfer", "hard to get back if it's a scam", ease((lt - 4.58) / 0.35), good=False)
    check_row(ctx, 1180, "Only the details you need", "to complete the purchase", ease((lt - 6.54) / 0.35), good=True)

def scene_tell(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 600); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("THE TELL")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*YEL); ctx.show_text("THE TELL")
    ctx.restore()
    ba = ease((lt - 0.94) / 0.35)
    if ba > 0:
        ctx.set_source_rgba(0.16, 0.2, 0.28, ba); rrect(ctx, 140, 720, 800, 250, 30); ctx.fill()
        font(ctx, MONO, 26, True); ctx.move_to(185, 775); ctx.set_source_rgba(*MUTED, ba); ctx.show_text("HUGE DISCOUNT +")
        font(ctx, BODY, 48, True); ctx.move_to(185, 845); ctx.set_source_rgba(1, 1, 1, ba); ctx.show_text("a shop you've ")
        ctx.set_source_rgba(*YEL, ba); ctx.show_text("never heard of")
        font(ctx, BODY, 34); ctx.move_to(185, 920); ctx.set_source_rgba(*MUTED, ba); ctx.show_text("Look it up and check genuine reviews")
    check_row(ctx, 1030, "Looks too good to be true?", "it probably is", ease((lt - 3.94) / 0.35), good=False)

def scene_do(ctx, lt, d):
    text_c(ctx, "ALREADY PAID?", W / 2, 600, HEAD, 64, WHITE, ease(lt / 0.3), maxw=1000)
    items = [("Call 159", "to reach your bank, straight away", 1.18), ("Tell Report Fraud", "reportfraud.police.uk  \u00b7  0300 123 2040", 3.54),
             ("In Scotland: call 101", "Police Scotland", 5.26), ("Forward scam texts", "free, to 7726", 7.66)]
    for i, (txt, sub, t0) in enumerate(items):
        a = ease((lt - t0) / 0.35); y = 660 + i * 178
        if a <= 0: continue
        ctx.set_source_rgba(1, 1, 1, 0.08 * a); rrect(ctx, 110, y, 860, 158, 28); ctx.fill()
        font(ctx, HEAD, 48); ctx.move_to(160, y + 97); ctx.set_source_rgba(*YEL, a); ctx.show_text(str(i + 1))
        font(ctx, BODY, 44, True); ctx.move_to(235, y + 77); ctx.set_source_rgba(1, 1, 1, a); ctx.show_text(txt)
        font(ctx, BODY, 32); ctx.move_to(235, y + 125); ctx.set_source_rgba(*MUTED, a); ctx.show_text(sub)

def scene_cta(ctx, lt, d):
    s = back(lt / 0.5)
    ctx.save(); ctx.translate(W / 2, 760); ctx.scale(max(s, .01), max(s, .01))
    font(ctx, HEAD, 140); e = ctx.text_extents("FOLLOW")
    ctx.move_to(-e[4] / 2, 50); ctx.set_source_rgb(*RED); ctx.show_text("FOLLOW")
    ctx.restore()
    text_c(ctx, "The latest scams.", W / 2, 900, BODY, 60, WHITE, ease((lt - 0.4) / 0.4), bold=True)
    text_c(ctx, "Told straight.", W / 2, 975, BODY, 44, MUTED, ease((lt - 0.7) / 0.4))
    qa = ease((lt - 1.0) / 0.4)
    ctx.set_source_rgba(*RED, 0.16 * qa); rrect(ctx, 110, 1070, 860, 130, 30); ctx.fill()
    text_c(ctx, "Seen a sale deal that looked too good?", W / 2, 1125, BODY, 38, WHITE, qa, bold=True, maxw=820)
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
    out = f"sout/scene{i}.mp4"; tmp = f"sout/scene{i}.tmp.mp4"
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
    st = {n: s0 for n, s0, s1, _ in SCENES}
    add(st["hook"] + 4.4, thud(), 0.9)
    for t0 in (0.2, 1.94, 5.02): add(st["how"] + t0, click(), 0.6)
    add(st["what"] + 3.3, thud(), 0.7)
    for t0 in (5.54, 6.22, 6.66): add(st["what"] + t0, click(), 0.4)
    add(st["trick"] + 0.3, click(), 0.5); add(st["trick"] + 4.58, thud(), 0.7); add(st["trick"] + 6.54, click(), 0.6)
    add(st["tell"] + 0.1, rise(), 0.25); add(st["tell"] + 0.94, thud(), 0.6); add(st["tell"] + 3.94, thud(), 0.7)
    for t0 in (1.18, 3.54, 5.26, 7.66): add(st["do"] + t0, click(), 0.6)
    out = out / max(1e-9, np.abs(out).max()) * 0.5
    with wave.open("sout/sfx.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    os.makedirs("sout", exist_ok=True)
    if sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]): still(t, f"sout/still_{t:05.1f}.png")
    elif sys.argv[1] == "scene":
        render_scene(int(sys.argv[2]))
    elif sys.argv[1] == "sfx":
        sfx()
