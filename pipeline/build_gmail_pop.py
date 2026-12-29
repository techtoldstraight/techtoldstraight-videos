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
    ("hook", 0.0, 8.075, [("If you read your Hotmail or Yahoo email in Gmail,", "ai"), ("stop.", "ai"), ("Here's what you need to check before January, and why.", "ai")]),
    ("how", 8.075, 17.432, [("On a computer, open Gmail Settings,", "ai"), ("Accounts and Import.", "ai"), ("Anything under \"Check mail from other accounts\"", "ai"), ("stops arriving in Gmail.", "ai")]),
    ("what", 17.432, 22.871, [("Google switches that off in January,", "ai"), ("along with Gmailify.", "ai"), ("There's no exact date yet.", "ai")]),
    ("detail", 22.871, 27.671, [("Good news:", "ai"), ("sending from your other address still works,", "ai"), ("and old mail stays.", "ai")]),
    ("catch", 27.671, 35.96, [("The fix?", "ai"), ("Forward from your other account,", "ai"), ("or add it to the Gmail phone app.", "ai"), ("Free Yahoo accounts can't forward, so use the app.", "ai")]),
    ("take", 35.96, 40.827, [("My take?", "haydn"), ("Never give your email password", "haydn"), ("to a tool promising to bring it back.", "haydn")]),
    ("cta", 40.827, 44.4, [("Follow for one tech story a day.", "ai")]),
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
    pill(ctx, "TODAY IN TECH  ·  29 DEC", W / 2, 262, (1, 1, 1), fg=BG, size=26, alpha=0.92)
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
            key = any(c.isdigit() for c in w) or w.strip(",.?:'\"").lower() in ("gmail", "hotmail", "yahoo", "january", "stop", "settings", "import", "gmailify", "forward", "app", "password", "take", "check", "works", "stays")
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

def scene_hook(ctx, lt, d):
    # Everything is fully drawn on frame 0: this frame is the feed preview and the cover.
    if HOOK_VARIANT == "B":
        lines = [("Gmail stops", WHITE), ("collecting your", YEL), ("other email", WHITE)]
    else:
        lines = [("Hotmail or Yahoo", WHITE), ("in your Gmail?", YEL), ("Check this", WHITE)]
    for i, (txt, col) in enumerate(lines):
        text_c(ctx, txt, W / 2, 520 + i * 108, HEAD, 92, col, 1)
    py = 820 + 6 * math.sin(lt * 2)
    inbox_card(ctx, 90, py, 400, "Hotmail")
    inbox_card(ctx, 90, py + 170, 400, "Yahoo")
    # Gmail inbox (generic envelope, no logo)
    gx, gy = 800, py + 145
    ctx.set_source_rgba(*CYAN, 1); rrect(ctx, gx - 130, gy - 120, 260, 240, 44); ctx.fill()
    mail_icon(ctx, gx, gy - 20, 0.9, WHITE, 1)
    font(ctx, HEAD, 40); e = ctx.text_extents("GMAIL"); ctx.move_to(gx - e[4] / 2, gy + 92); ctx.set_source_rgba(*BG, 1); ctx.show_text("GMAIL")
    arrow(ctx, 500, py + 60, 655, gy - 30, WHITE, 0.85)
    arrow(ctx, 500, py + 230, 655, gy + 30, WHITE, 0.85)
    pul = 1 + 0.05 * math.sin(lt * 5)
    cross(ctx, 580, gy, 48 * pul, RED, 1)
    pill(ctx, "JAN", 580, gy + 70, RED, fg=WHITE, size=28, alpha=1)
    # payoff chip, on screen from frame 0
    pill(ctx, "SETTINGS  >  ACCOUNTS AND IMPORT", W / 2, py + 330, GREEN, size=32, alpha=1)

def scene_how(ctx, lt, d):
    a = ease(lt / 0.3)
    window(ctx, 90, 470, 900, 820, "Gmail  >  Settings", a)
    tabs = ["General", "Labels", "Inbox", "Accounts and Import"]
    x = 120; font(ctx, BODY, 30, True)
    on = ease((lt - 2.9) / 0.3)
    for i, tb in enumerate(tabs):
        e = ctx.text_extents(tb)
        if i == 3:
            ctx.set_source_rgba(*CYAN, 0.25 * on); rrect(ctx, x - 12, 572, e[4] + 24, 56, 14); ctx.fill()
            ctx.set_source_rgba(*CYAN, a * (0.4 + 0.6 * on)); ctx.rectangle(x, 626, e[4], 5 * on); ctx.fill()
            col = (0.05, 0.40, 0.70)
        else:
            col = GREY
        ctx.move_to(x, 610); ctx.set_source_rgba(*col, a); ctx.show_text(tb); x += e[4] + 36
    rows = [("Change account settings:", "Change password"), ("Import mail and contacts:", "Import from another address"),
            ("Send mail as:", "you@hotmail.co.uk"), ("Check mail from other accounts:", "you@hotmail.co.uk (POP3)")]
    for i, (k, v) in enumerate(rows):
        ra = ease((lt - 3.1 - i * 0.25) / 0.3) * a
        y = 660 + i * 135
        if i == 3:
            hl = ease((lt - 4.77) / 0.3)
            ctx.set_source_rgba(*YEL, 0.35 * hl); rrect(ctx, 110, y - 20, 860, 130, 18); ctx.fill()
        font(ctx, BODY, 32, True); ctx.move_to(140, y + 30); ctx.set_source_rgba(*DARK, ra); ctx.show_text(k)
        font(ctx, BODY, 30); ctx.move_to(140, y + 76); ctx.set_source_rgba(0.05, 0.40, 0.70, ra); ctx.show_text(v)
    # stamp
    st = back((lt - 7.33) / 0.4)
    if st > 0.01:
        ctx.save(); ctx.translate(W / 2, 1262); ctx.rotate(-0.05); ctx.scale(st, st)
        font(ctx, HEAD, 58); e = ctx.text_extents("STOPS IN JANUARY")
        ctx.set_source_rgba(*RED, 1); rrect(ctx, -e[4] / 2 - 30, -70, e[4] + 60, 100, 18); ctx.fill()
        ctx.move_to(-e[4] / 2, 4); ctx.set_source_rgba(1, 1, 1, 1); ctx.show_text("STOPS IN JANUARY")
        ctx.restore()

def scene_what(ctx, lt, d):
    pill(ctx, "GOOGLE HELP CENTRE", W / 2, 470, CYAN, size=30, alpha=ease(lt / 0.3))
    # calendar
    s = back((lt - 0.1) / 0.5); al = clamp(s * 1.5)
    ctx.save(); ctx.translate(W / 2, 720); ctx.scale(max(s, .01), max(s, .01))
    ctx.set_source_rgba(1, 1, 1, al); rrect(ctx, -170, -150, 340, 300, 34); ctx.fill()
    ctx.set_source_rgba(*RED, al); rrect(ctx, -170, -150, 340, 90, 34); ctx.fill(); ctx.rectangle(-170, -100, 340, 40); ctx.fill()
    font(ctx, HEAD, 56); e = ctx.text_extents("JAN"); ctx.move_to(-e[4] / 2, -82); ctx.set_source_rgba(1, 1, 1, al); ctx.show_text("JAN")
    font(ctx, HEAD, 130); e = ctx.text_extents("2027"[:0] + "?"); ctx.move_to(-e[4] / 2, 100); ctx.set_source_rgba(*BG, al); ctx.show_text("?")
    ctx.restore()
    text_c(ctx, "2027", W / 2, 935, MONO, 44, WHITE, al, bold=True)
    for i, (t1, t2, t0) in enumerate([("\"Check mail\" (POP)", "pulling in other inboxes", 0.3), ("Gmailify", "spam filter for other accounts", 2.0)]):
        a = back((lt - t0) / 0.45); ca = clamp(a * 1.5)
        row_card(ctx, 975 + i * 190, t1, t2, "cross", ca, h=170)
    text_c(ctx, "Exact day: not announced", W / 2, 1395, BODY, 40, YEL, ease((lt - 3.85) / 0.4), bold=True)

def scene_detail(ctx, lt, d):
    text_c(ctx, "GOOD NEWS", W / 2, 600, HEAD, 120, GREEN, ease(lt / 0.3))
    cards = [("\"Send mail as\" stays", "send from your other address", 0.9), ("Old mail stays", "already-collected mail isn't deleted", 3.1)]
    for i, (a1, a2, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45); al = clamp(a * 1.5)
        y = 720 + i * 260
        ctx.save(); ctx.translate(W / 2, y + 100); sc = 0.7 + 0.3 * clamp(a, 0, 1.1); ctx.scale(sc, sc); ctx.translate(-W / 2, -(y + 100))
        row_card(ctx, y, a1, a2, "tick", al, h=200)
        ctx.restore()
    text_c(ctx, "Google changed its plan on 16 Dec", W / 2, 1290, BODY, 38, MUTED, ease((lt - 3.6) / 0.4))

def scene_catch(ctx, lt, d):
    text_c(ctx, "THE FIX", W / 2, 560, HEAD, 120, YEL, ease(lt / 0.3))
    cards = [("1. Forward it", "auto-forward from your other account", "tick", 0.98),
             ("2. Use the Gmail app", "add the account on your phone", "tick", 2.6),
             ("Free Yahoo can't forward", "so add it to the app instead", "warn", 4.9)]
    for i, (a1, a2, kind, t0) in enumerate(cards):
        a = back((lt - t0) / 0.45); al = clamp(a * 1.5)
        y = 650 + i * 225
        ctx.save(); ctx.translate(W / 2, y + 95); sc = 0.6 + 0.4 * clamp(a, 0, 1.2); ctx.scale(sc, sc); ctx.translate(-W / 2, -(y + 95))
        row_card(ctx, y, a1, a2, kind, al)
        ctx.restore()

def scene_take(ctx, lt, d):
    a = ease(lt / 0.4)
    text_c(ctx, "MY TAKE", W / 2, 600, HEAD, 150, YEL, a)
    ctx.set_source_rgba(1, 1, 1, 0.07 * a); rrect(ctx, 120, 690, 840, 600, 36); ctx.fill()
    # a "bring back Gmailify" tool asking for your password
    fa = ease((lt - 0.4) / 0.4)
    ctx.set_source_rgba(0.95, 0.96, 0.98, fa); rrect(ctx, 200, 740, 680, 330, 28); ctx.fill()
    font(ctx, BODY, 34, True); ctx.move_to(240, 800); ctx.set_source_rgba(*DARK, fa); ctx.show_text("\"Bring back Gmailify!\" tool")
    font(ctx, BODY, 30); ctx.move_to(240, 860); ctx.set_source_rgba(*GREY, fa); ctx.show_text("Your email password:")
    ctx.set_source_rgba(0.85, 0.87, 0.91, fa); rrect(ctx, 240, 885, 600, 80, 16); ctx.fill()
    dots = int(clamp((lt - 0.9) / 1.2) * 10)
    font(ctx, MONO, 46, True); ctx.move_to(265, 940); ctx.set_source_rgba(*DARK, fa); ctx.show_text("\u2022" * dots)
    ctx.set_source_rgba(0.05, 0.40, 0.70, fa); rrect(ctx, 240, 990, 220, 56, 28); ctx.fill()
    font(ctx, BODY, 28, True); ctx.move_to(290, 1027); ctx.set_source_rgba(1, 1, 1, fa); ctx.show_text("Connect")
    xa = back((lt - 2.4) / 0.4)
    if xa > 0.01:
        ctx.save(); ctx.translate(540, 905); ctx.scale(xa, xa)
        ctx.set_source_rgba(*RED, 1); ctx.set_line_width(22)
        ctx.arc(0, 0, 190, 0, 2 * math.pi); ctx.stroke()
        ctx.move_to(-134, -134); ctx.line_to(134, 134); ctx.stroke()
        ctx.restore()
    text_c(ctx, "Never hand over your password", W / 2, 1150, BODY, 48, WHITE, ease((lt - 1.0) / 0.4), bold=True)
    text_c(ctx, "Forwarding or the official app instead", W / 2, 1220, BODY, 38, MUTED, ease((lt - 2.8) / 0.4))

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
    text_c(ctx, "Still using an old email address?", W / 2, 1125, BODY, 44, WHITE, qa, bold=True)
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
    add(st["how"] + 2.9, click(), 0.6); add(st["how"] + 4.77, click(), 0.6)
    add(st["how"] + 7.33, thud(), 0.9)
    for t0 in (0.3, 2.0): add(st["what"] + t0, thud(), 0.8)
    add(st["detail"] + 0.2, rise(), 0.25)
    for t0 in (0.98, 2.6): add(st["catch"] + t0, click(), 0.6)
    add(st["catch"] + 4.9, thud(), 0.9)
    add(st["take"] + 2.4, thud(), 0.9)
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

