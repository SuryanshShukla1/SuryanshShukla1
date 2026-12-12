#!/usr/bin/env python3
"""Generates every graphic used by README.md as a self-contained SVG.

    python scripts/build.py --all         # rebuild all assets
    python scripts/build.py --activity    # refresh only the contribution graph (used by the workflow)
    python scripts/build.py --all --static --out /tmp/preview   # final-state frames, no animation

No third-party services: the contribution graph is drawn from GitHub's own data.
"""
import argparse, datetime as dt, json, math, os, random, re, sys, urllib.request
from xml.sax.saxutils import escape

LOGIN = "SuryanshShukla1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BG, PANEL, LINE, LINE2 = "#0a0d0b", "#0d120e", "#1c2a20", "#2b3f31"
TEXT, MUTE, DIM = "#e7eee8", "#8a978d", "#5b685f"
LIME, GREEN = "#b8f55a", "#4f8a3f"
TEAL, SKY, VIOLET = "#3fe0b5", "#5aa9ff", "#a58bff"
MONO = "'JetBrains Mono','SF Mono',SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"
SERIF = "Georgia,'Iowan Old Style','Palatino Linotype','Times New Roman',serif"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
ANIM = True


# ---------- helpers ----------
def svg(w, h, body, defs="", title="", desc=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(title)}">\n<title>{escape(title)}</title>\n<desc>{escape(desc or title)}</desc>\n'
            f'<defs>{defs}</defs>\n{body}\n</svg>\n')

def op0(): return ' opacity="0"' if ANIM else ''
def fade(begin, dur=0.8):
    return f'<animate attributeName="opacity" from="0" to="1" begin="{begin}s" dur="{dur}s" fill="freeze"/>' if ANIM else ''
def pulse(cx, cy, color=LIME, r0=3.5, r1=9, dur=2.4):
    ring = (f'<circle cx="{cx}" cy="{cy}" r="{r0}" fill="none" stroke="{color}" stroke-width="1.2" opacity="0">'
            f'<animate attributeName="r" values="{r0};{r1}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.7;0" dur="{dur}s" repeatCount="indefinite"/></circle>') if ANIM else ''
    return f'{ring}<circle cx="{cx}" cy="{cy}" r="{r0}" fill="{color}"/>'
def arrow(x, y, color=LIME, s=1.0):
    return (f'<path d="M{x} {y+8*s} L{x+8*s} {y} M{x+1*s} {y} H{x+8*s} V{y+7*s}" fill="none" stroke="{color}" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')

def edge_sweep(w, h, rx, begin=0, dur=6.5, ln=80, color=None):
    """A short bright segment that travels around a rounded rectangle's border."""
    if not ANIM: return ''
    c = color or LIME
    def one(sw, op):
        return (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{rx}" fill="none" stroke="{c}" stroke-width="{sw}" '
                f'pathLength="1000" stroke-dasharray="{ln} {1000-ln}" stroke-linecap="round" opacity="{op}">'
                f'<animate attributeName="stroke-dashoffset" from="1000" to="0" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></rect>')
    return one(6, 0.10) + one(1.6, 0.95)

def keyframes(attr, pairs, dur, begin=0, extra=''):
    """pairs = [(t, value)], t in 0..1"""
    kt = ";".join(f"{t:.4f}" for t, _ in pairs); vs = ";".join(str(v) for _, v in pairs)
    return f'<animate attributeName="{attr}" values="{vs}" keyTimes="{kt}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"{extra}/>' if ANIM else ''

def corner_ticks(x, y, w, h, c=LINE2, n=9):
    return (f'<path d="M{x} {y+n} V{y} H{x+n} M{x+w-n} {y} H{x+w} V{y+n} M{x+w} {y+h-n} V{y+h} H{x+w-n} M{x+n} {y+h} H{x} V{y+h-n}" '
            f'fill="none" stroke="{c}" stroke-width="1.2"/>')

def write(out, name, content):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("wrote", name, len(content), "bytes")


# ---------- header ----------
def header():
    W, H = 1000, 340
    sub = "Backend, systems and applied AI. Building things from scratch."
    n = len(sub); span = 640
    steps = ";".join(str(round(i * span / n)) for i in range(n + 1))
    steps_x = ";".join(str(48 + round(i * span / n)) for i in range(n + 1))
    typed_dur = 2.2
    name_w = 0 if ANIM else 760
    name_anim = '<animate attributeName="width" from="0" to="760" begin="0.35s" dur="1.4s" fill="freeze"/>' if ANIM else ''
    sub_w = 0 if ANIM else span + 20
    sub_anim = (f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="1.9s" dur="{typed_dur}s" fill="freeze"/>') if ANIM else ''
    cursor = ''
    if ANIM:
        cursor = (f'<rect y="200" width="9" height="19" fill="{LIME}" opacity="0" x="48">'
                  f'<set attributeName="opacity" to="1" begin="1.9s"/>'
                  f'<animate attributeName="x" values="{steps_x}" calcMode="discrete" begin="1.9s" dur="{typed_dur}s" fill="freeze"/>'
                  f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" begin="4.3s" repeatCount="indefinite"/></rect>')

    def trace(seed, amp, phase, y0):
        pts = []
        for i in range(0, 61):
            x = 660 + i * 5
            v = (math.sin(i * 0.33 + seed) * 0.55 + math.sin(i * 0.91 + phase) * 0.28 + math.sin(i * 0.12 + seed * 2) * 0.35)
            pts.append(f"{x},{y0 - v * amp:.1f}")
        return "M" + " L".join(pts)
    p1, p2, p3 = trace(0.6, 34, 1.1, 150), trace(2.3, 22, 0.2, 168), trace(4.1, 14, 2.4, 128)
    dash = '<animate attributeName="stroke-dashoffset" from="420" to="-420" dur="6s" repeatCount="indefinite"/>' if ANIM else ''
    grid = "".join(f'<line x1="{x}" y1="86" x2="{x}" y2="222" stroke="#121c15" stroke-width="1"/>' for x in range(660, 961, 30))
    grid += "".join(f'<line x1="660" y1="{y}" x2="960" y2="{y}" stroke="#121c15" stroke-width="1"/>' for y in range(94, 223, 32))

    # drifting aurora (gradient ellipses, no blur filters)
    def drift(vals, dur):
        return (f'<animateTransform attributeName="transform" type="translate" values="{vals}" dur="{dur}s" repeatCount="indefinite"/>') if ANIM else ''
    aurora = (f'<ellipse cx="800" cy="120" rx="330" ry="190" fill="url(#b1)">{drift("0 0;-70 34;30 -16;0 0", 16)}</ellipse>'
              f'<ellipse cx="170" cy="340" rx="360" ry="170" fill="url(#b2)">{drift("0 0;60 -20;-30 10;0 0", 21)}</ellipse>'
              f'<ellipse cx="520" cy="40" rx="260" ry="90" fill="url(#b3)">{drift("0 0;-50 14;40 6;0 0", 13)}</ellipse>')

    # rising particles
    rnd = random.Random(11); parts = ""
    for _ in range(30):
        x = rnd.uniform(40, 960); y = rnd.uniform(110, 330); r = rnd.choice([1, 1.2, 1.5, 2]); dur = rnd.uniform(7, 14)
        dx = rnd.uniform(-18, 18); dy = rnd.uniform(40, min(120, y - 56)); b = f"-{rnd.uniform(0, dur):.1f}s"
        if ANIM:
            parts += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{LIME}" opacity="0">'
                      f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx:.0f} {-dy:.0f}" dur="{dur:.1f}s" begin="{b}" repeatCount="indefinite"/>'
                      f'<animate attributeName="opacity" values="0;0.75;0" dur="{dur:.1f}s" begin="{b}" repeatCount="indefinite"/></circle>')
        else:
            parts += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{LIME}" opacity="0.3"/>'

    # periodic glitch: three horizontal slices of the name, shifted for a moment
    def slice_(cid, y, h, color, dx_vals):
        if not ANIM: return '', ''
        clip = f'<clipPath id="{cid}"><rect x="30" y="{y}" width="780" height="{h}"/></clipPath>'
        kt = "0;0.82;0.84;0.87;0.90;0.92;1"
        g = (f'<g clip-path="url(#{cid})" opacity="0"><animate attributeName="opacity" values="0;0;1;1;1;0;0" keyTimes="{kt}" dur="7s" begin="4.6s" repeatCount="indefinite"/>'
             f'<text x="46" y="172" font-family="{SERIF}" font-size="78" letter-spacing="-1.5" fill="{color}">Suryansh Shukla'
             f'<animateTransform attributeName="transform" type="translate" values="{dx_vals}" keyTimes="{kt}" dur="7s" begin="4.6s" repeatCount="indefinite"/></text></g>')
        return clip, g
    c1, g1 = slice_("gl1", 112, 20, LIME, "0 0;0 0;9 0;-6 0;4 0;0 0;0 0")
    c2, g2 = slice_("gl2", 138, 16, "#ffffff", "0 0;0 0;-8 0;5 0;-3 0;0 0;0 0")
    c3, g3 = slice_("gl3", 156, 18, GREEN, "0 0;0 0;5 0;-9 0;6 0;0 0;0 0")
    glow_pulse = '<animate attributeName="opacity" values="0.10;0.26;0.10" dur="4s" repeatCount="indefinite"/>' if ANIM else ''

    def field(x, label, value, begin):
        return (f'<g{op0()}>{fade(begin)}<text x="{x}" y="282" font-family="{MONO}" font-size="11" letter-spacing="2.2" fill="{DIM}">{label}</text>'
                f'<text x="{x}" y="306" font-family="{MONO}" font-size="14" fill="{TEXT}">{value}</text></g>')

    defs = f'''
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#16231a"/></pattern>
<radialGradient id="b1"><stop offset="0" stop-color="{LIME}" stop-opacity="0.20"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></radialGradient>
<radialGradient id="b2"><stop offset="0" stop-color="{TEAL}" stop-opacity="0.13"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>
<radialGradient id="b3"><stop offset="0" stop-color="{GREEN}" stop-opacity="0.22"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
<linearGradient id="scan" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{LIME}" stop-opacity="0"/><stop offset="1" stop-color="{LIME}" stop-opacity="0.07"/></linearGradient>
<clipPath id="panel"><rect width="{W}" height="{H}" rx="14"/></clipPath>
<clipPath id="nameclip"><rect x="40" y="96" height="100" width="{name_w}">{name_anim}</rect></clipPath>
<clipPath id="subclip"><rect x="48" y="196" height="30" width="{sub_w}">{sub_anim}</rect></clipPath>
{c1}{c2}{c3}'''
    scan = (f'<rect x="0" y="-80" width="{W}" height="80" fill="url(#scan)">'
            f'<animateTransform attributeName="transform" type="translate" from="0 0" to="0 {H+80}" dur="9s" repeatCount="indefinite"/></rect>') if ANIM else ''
    body = f'''
<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>
<g clip-path="url(#panel)"><rect width="{W}" height="{H}" fill="url(#dots)"/>{aurora}{scan}{parts}</g>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{LINE2}"/>
{edge_sweep(W, H, 14, 0.5, 8, 110)}
<line x1="0" y1="46" x2="{W}" y2="46" stroke="{LINE}"/>
<text x="48" y="29" font-family="{MONO}" font-size="13" fill="{DIM}"><tspan fill="{LIME}">~</tspan>/suryansh/<tspan fill="{MUTE}">profile</tspan></text>
{pulse(952, 24)}
<text x="932" y="28" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1.6" fill="{MUTE}">ONLINE  /  BUILDING</text>
<g>{grid}</g>
<path d="{p3}" fill="none" stroke="{GREEN}" stroke-opacity="0.35" stroke-width="1.2"/>
<path d="{p2}" fill="none" stroke="{GREEN}" stroke-opacity="0.55" stroke-width="1.2"/>
<path d="{p1}" fill="none" stroke="{GREEN}" stroke-opacity="0.8" stroke-width="1.4"/>
<path d="{p1}" fill="none" stroke="{LIME}" stroke-width="2" stroke-linecap="round" stroke-dasharray="70 800" stroke-dashoffset="420">{dash}</path>
<text x="48" y="92" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{GREEN}"{op0()}>{fade(0.1)}COMPUTER SCIENCE STUDENT  —  INDIA</text>
<g clip-path="url(#nameclip)">
<text x="46" y="172" font-family="{SERIF}" font-size="78" letter-spacing="-1.5" fill="none" stroke="{LIME}" stroke-width="7" stroke-linejoin="round" opacity="0.12">{glow_pulse}<tspan stroke="none">Suryansh </tspan><tspan font-style="italic">Shukla</tspan></text>
<text x="46" y="172" font-family="{SERIF}" font-size="78" letter-spacing="-1.5" fill="{TEXT}">Suryansh <tspan fill="{LIME}" font-style="italic">Shukla</tspan></text>
</g>
{g1}{g2}{g3}
<g clip-path="url(#subclip)"><text x="48" y="217" font-family="{MONO}" font-size="16" fill="{MUTE}">{escape(sub)}</text></g>
{cursor}
<line x1="48" y1="252" x2="952" y2="252" stroke="{LINE}"/>
{field(48, "FOCUS", "backend · systems · applied AI", 3.0)}
{field(360, "BUILDING", "LUMEN · BuildCycle · KSHAR", 3.3)}
{field(700, "BASED IN", "India", 3.6)}'''
    return svg(W, H, body, defs, "Suryansh Shukla — computer science student",
               "Profile header: Suryansh Shukla, computer science student in India, focused on backend, systems and applied AI.")


# ---------- link buttons ----------
def button(label, w):
    H = 44
    body = (f'<rect x="0.5" y="0.5" width="{w-1}" height="{H-1}" rx="22" fill="{BG}" stroke="{LINE2}"/>'
            f'<text x="26" y="27.5" font-family="{MONO}" font-size="12.5" letter-spacing="2.2" fill="{LIME}">{label}</text>'
            f'{arrow(w-38, 16, LIME, 1.0)}')
    return svg(w, H, body, "", f"{label.title()} link")


# ---------- section headings ----------
def section(num, label, tag, idx=0):
    W, H = 1000, 70
    glint = (f'<rect x="-160" y="60.5" width="160" height="3" fill="url(#gl)"><animate attributeName="x" from="-160" to="1000" dur="5.5s" begin="{idx*1.1:.1f}s" repeatCount="indefinite"/></rect>') if ANIM else ''
    defs = f'<linearGradient id="gl"><stop offset="0" stop-color="{LIME}" stop-opacity="0"/><stop offset="0.7" stop-color="{LIME}" stop-opacity="0.9"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></linearGradient>'
    flick = (f'<animate attributeName="opacity" values="1;1;0.35;1;1;1;0.5;1" keyTimes="0;0.7;0.72;0.74;0.9;0.92;0.94;1" dur="7s" begin="{idx*0.8:.1f}s" repeatCount="indefinite"/>') if ANIM else ''
    body = (f'<text x="0" y="36" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{LIME}">{num}{flick}</text>'
            f'<text x="44" y="42" font-family="{SERIF}" font-size="32" fill="{TEXT}">{escape(label)}</text>'
            f'<text x="1000" y="38" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1.6" fill="{DIM}">// {escape(tag)}</text>'
            f'<line x1="0" y1="62" x2="1000" y2="62" stroke="{LINE}"/>{glint}'
            f'<rect x="0" y="61" width="56" height="2" fill="{LIME}"/>')
    return svg(W, H, body, defs, label)


# ---------- project rows ----------
def pill_w(text, per=7.3, pad=22): return round(len(text) * per + pad)

def node_lit(cx, cy, size, t_arrive, dur, shape="rect"):
    """Stroke + fill that light up when the packet arrives and reset at the end of the loop."""
    a = max(t_arrive, 0.001)
    st = keyframes("stroke", [(0, LINE2), (a, LINE2), (a + 0.02, LIME), (0.9, LIME), (0.95, LINE2), (1, LINE2)], dur)
    fl = keyframes("fill-opacity", [(0, 0), (a, 0), (a + 0.02, 0.16), (0.9, 0.16), (0.95, 0), (1, 0)], dur)
    h = size / 2
    if shape == "diamond":
        return (f'<path d="M{cx} {cy-h-4} L{cx+h+4} {cy} L{cx} {cy+h+4} L{cx-h-4} {cy} Z" fill="{LIME}" fill-opacity="{0.16 if not ANIM else 0}" stroke="{LIME if not ANIM else LINE2}" stroke-width="1.5">{st}{fl}</path>')
    if shape == "circle":
        return (f'<circle cx="{cx}" cy="{cy}" r="{h+2}" fill="{LIME}" fill-opacity="{0.16 if not ANIM else 0}" stroke="{LIME if not ANIM else LINE2}" stroke-width="1.5">{st}{fl}</circle>')
    return (f'<rect x="{cx-h}" y="{cy-h}" width="{size}" height="{size}" rx="9" fill="{LIME}" fill-opacity="{0.10 if not ANIM else 0}" stroke="{LIME if not ANIM else LINE2}" stroke-width="1.5">{st}{fl}</rect>')

def packet(xs, cy, arrive, dur):
    """xs: node x positions; arrive: arrival times (0..1). Packet dwells at each node, then fades at the end."""
    if not ANIM:
        return ''
    pairs = [(0, xs[0])]
    for i, x in enumerate(xs):
        if i > 0: pairs.append((arrive[i] - 0.09, xs[i-1]))
        pairs.append((arrive[i], x))
        pairs.append((arrive[i] + 0.06 if i < len(xs) - 1 else 0.88, x))
    pairs.append((1, xs[-1]))
    mv = keyframes("cx", pairs, dur)
    op = keyframes("opacity", [(0, 0), (0.02, 1), (0.88, 1), (0.94, 0), (1, 0)], dur)
    return (f'<circle cx="{xs[0]}" cy="{cy}" r="9" fill="{LIME}" opacity="0.18">{mv}{op}</circle>'
            f'<circle cx="{xs[0]}" cy="{cy}" r="4.5" fill="{LIME}" opacity="0">{mv}{op}</circle>')

def lab(x, y, t): return f'<text x="{x}" y="{y}" text-anchor="middle" font-family="{MONO}" font-size="10.5" letter-spacing="1.2" fill="{DIM}">{t}</text>'

def viz_kshar():
    dur = 7; cy = 104; xs = [628, 720, 812, 904]; arrive = [0.03, 0.22, 0.41, 0.60]
    out = "".join(f'<line x1="{xs[i]+26}" y1="{cy}" x2="{xs[i+1]-26}" y2="{cy}" stroke="{LINE2}" stroke-width="1.5" stroke-dasharray="3 5"/>' for i in range(3))
    for i in range(3): out += node_lit(xs[i], cy, 40, arrive[i], dur)
    out += node_lit(xs[3], cy, 36, arrive[3], dur, "diamond")
    chk = keyframes("opacity", [(0, 0), (arrive[3] + 0.03, 0), (arrive[3] + 0.06, 1), (0.9, 1), (0.95, 0), (1, 0)], dur)
    out += (f'<path d="M{xs[3]-6} {cy+1} L{xs[3]-1.5} {cy+5.5} L{xs[3]+7} {cy-5}" fill="none" stroke="{LIME}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity="{1 if not ANIM else 0}">{chk}</path>')
    for x, t in zip(xs, ["INTAKE", "CLASSIFY", "DRAFT", "HUMAN GATE"]): out += lab(x, 148, t)
    out += packet(xs, cy, arrive, dur)
    return out

def viz_buildcycle():
    dur = 8; cy = 104; xs = [618, 698, 778, 858, 938]; arrive = [0.03, 0.19, 0.35, 0.51, 0.69]
    out = "".join(f'<line x1="{xs[i]+24}" y1="{cy}" x2="{xs[i+1]-24}" y2="{cy}" stroke="{LINE2}" stroke-width="1.5" stroke-dasharray="3 5"/>' for i in range(4))
    for i in range(4):
        out += node_lit(xs[i], cy, 40, arrive[i], dur)
        out += f'<text x="{xs[i]}" y="{cy+4.5}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{TEXT}">G{i+1}</text>'
    out += node_lit(xs[4], cy, 40, arrive[4], dur, "circle")
    out += f'<text x="{xs[4]}" y="{cy+4.5}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{TEXT}">OK</text>'
    for x, t in zip(xs, ["AVAILABLE", "INTEROP", "CONDITION", "TRANSFER", "DECISION"]): out += lab(x, 148, t)
    out += packet(xs, cy, arrive, dur)
    return out

def viz_lumen():
    x0, y0, pitch, kw, kh, rp = 606, 66, 27, 23, 17, 21
    cols = [TEAL, SKY, VIOLET, LIME]
    rows = [[(c, 1) for c in range(13)] for _ in range(3)] + [[(0, 1), (1, 1), (2, 1), (3, 7), (10, 1), (11, 1), (12, 1)]]
    def mix(t):
        t = t % 1.0 * len(cols); i = int(t); f = t - i
        a, b = cols[i % len(cols)], cols[(i + 1) % len(cols)]
        ca = [int(a[k:k+2], 16) for k in (1, 3, 5)]; cb = [int(b[k:k+2], 16) for k in (1, 3, 5)]
        return "#%02x%02x%02x" % tuple(round(ca[j] + (cb[j] - ca[j]) * f) for j in range(3))
    out = ""
    for r, row in enumerate(rows):
        for c, span in row:
            x = x0 + c * pitch; w = kw + (span - 1) * pitch; cx = (x + w / 2 - x0) / (13 * pitch)
            if ANIM:
                ph = f"-{cx * 3.2 + r * 0.25:.2f}s"
                cyc = ";".join(cols + [cols[0]])
                out += (f'<rect x="{x}" y="{y0 + r*rp}" width="{w}" height="{kh}" rx="4" fill="{LIME}" opacity="0.3">'
                        f'<animate attributeName="fill" values="{cyc}" dur="8s" begin="{ph}" repeatCount="indefinite"/>'
                        f'<animate attributeName="opacity" values="0.22;1;0.22" dur="3.2s" begin="{ph}" repeatCount="indefinite"/></rect>')
            else:
                out += f'<rect x="{x}" y="{y0 + r*rp}" width="{w}" height="{kh}" rx="4" fill="{mix(cx*0.9)}" opacity="{0.35 + 0.6*abs(math.sin(cx*6+r))*0.8:.2f}"/>'
    return out

def project(idx, name, desc_lines, tags, status, kind, right_top, right_bottom, linked, title, viz="", begin=0):
    W, H = 1000, 220
    chip_w = pill_w(status, 9.0, 52)
    cx = 964 - chip_w
    dot_col = LIME if kind != "team" else GREEN
    chip_stroke = LIME if kind == "live" else (LINE2 if kind == "team" else "#6b8f3a")
    dot = pulse(cx + 18, 38, dot_col, 3, 8) if kind in ("live", "dev") else f'<circle cx="{cx+18}" cy="38" r="3" fill="{dot_col}"/>'
    bar_anim = '<animate attributeName="opacity" values="0.45;1;0.45" dur="5s" repeatCount="indefinite"/>' if ANIM else ''
    sheen = (f'<g clip-path="url(#card)"><rect x="-200" y="0" width="140" height="{H}" fill="url(#sheen)" transform="skewX(-18)">'
             f'<animate attributeName="x" from="-260" to="1200" dur="9s" begin="{begin+2}s" repeatCount="indefinite"/></rect></g>') if ANIM else ''
    desc = "".join(f'<text x="36" y="{118 + i*21}" font-family="{SANS}" font-size="14.5" fill="{MUTE}">{escape(l)}</text>' for i, l in enumerate(desc_lines))
    x = 36; pills = ""
    for t in tags:
        w = pill_w(t)
        pills += (f'<rect x="{x+.5}" y="176.5" width="{w}" height="24" rx="12" fill="none" stroke="{LINE2}"/>'
                  f'<text x="{x + w/2 + .5}" y="192.5" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{TEXT}">{escape(t)}</text>')
        x += w + 8
    link = ''
    if linked:
        link = (f'<text x="940" y="194" text-anchor="end" font-family="{MONO}" font-size="12.5" letter-spacing="1.8" fill="{LIME}">{escape(right_top)}</text>'
                f'{arrow(950, 184, LIME, 1.0)}'
                f'<text x="964" y="212" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">{escape(right_bottom)}</text>')
    else:
        link = f'<text x="964" y="194" text-anchor="end" font-family="{MONO}" font-size="12.5" letter-spacing="1.8" fill="{MUTE}">{escape(right_top)}</text>'
    defs = (f'<clipPath id="card"><rect width="{W}" height="{H}" rx="12"/></clipPath>'
            f'<linearGradient id="sheen" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.045"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<pattern id="d" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="0.9" fill="#15211a"/></pattern>')
    body = f'''
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="12" fill="{PANEL}" stroke="{LINE}"/>
<g clip-path="url(#card)"><rect x="560" y="0" width="440" height="{H}" fill="url(#d)" opacity="0.9"/></g>
<line x1="560" y1="24" x2="560" y2="{H-24}" stroke="{LINE}"/>
{sheen}
{edge_sweep(W, H, 12, begin, 7.5, 70)}
<rect x="0" y="34" width="3" height="152" rx="1.5" fill="{LIME}">{bar_anim}</rect>
<text x="36" y="40" font-family="{MONO}" font-size="12" letter-spacing="2.4" fill="{DIM}">PROJECT / {idx}</text>
<text x="36" y="84" font-family="{SERIF}" font-size="38" fill="{TEXT}">{escape(name)}</text>
{desc}
{pills}
{viz}
<rect x="{cx+.5}" y="22.5" width="{chip_w}" height="32" rx="16" fill="{PANEL}" stroke="{chip_stroke}"/>
{dot}
<text x="{cx+34}" y="42.5" font-family="{MONO}" font-size="11.5" letter-spacing="1.8" fill="{TEXT}">{escape(status)}</text>
{link}'''
    return svg(W, H, body, defs, title)


# ---------- terminal ----------
def terminal():
    W, H = 1000, 310
    cw = 9.3; fs = 15; x0 = 62
    def typed(cid, y, text, begin):
        n = len(text); dur = max(0.5, n * 0.07)
        steps = ";".join(str(round(i * (n * cw + 8) / n)) for i in range(n + 1))
        anim = f'<animate attributeName="width" values="{steps}" calcMode="discrete" begin="{begin}s" dur="{dur:.2f}s" fill="freeze"/>' if ANIM else ''
        w = 0 if ANIM else round(n * cw + 40)
        clip = f'<clipPath id="{cid}"><rect x="{x0}" y="{y-18}" height="26" width="{w}">{anim}</rect></clipPath>'
        pr = f'<text x="40" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{LIME}"{op0()}>{fade(begin, 0.05)}$</text>'
        tx = f'<g clip-path="url(#{cid})"><text x="{x0}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{TEXT}">{escape(text)}</text></g>'
        return clip, pr + tx, begin + dur
    def out_line(y, inner, begin):
        return f'<text x="{x0}" y="{y}" font-family="{MONO}" font-size="{fs}" fill="{MUTE}"{op0()}>{fade(begin, 0.5)}{inner}</text>'
    c1, l1, e1 = typed("t1", 96, "whoami", 0.6)
    c2, l2, e2 = typed("t2", 160, "focus --list", e1 + 0.9)
    c3, l3, e3 = typed("t3", 224, "now", e2 + 0.9)
    o1 = out_line(122, f'suryansh<tspan fill="{DIM}"> — </tspan>computer science student, india', e1 + 0.15)
    o2 = out_line(186, f'<tspan fill="{TEXT}">backend engineering</tspan> · system design · <tspan fill="{TEXT}">applied AI</tspan> · <tspan fill="{TEXT}">Rust</tspan> · Windows internals', e2 + 0.15)
    o3 = out_line(250, f'<tspan fill="{DIM}">building</tspan><tspan dx="14" fill="{LIME}">LUMEN</tspan> · <tspan fill="{TEXT}">BuildCycle</tspan> · <tspan fill="{TEXT}">KSHAR</tspan>', e3 + 0.15)
    last = e3 + 0.9
    prompt = (f'<text x="40" y="290" font-family="{MONO}" font-size="{fs}" fill="{LIME}"{op0()}>{fade(last, 0.05)}$</text>')
    cur = (f'<rect x="{x0}" y="276" width="9" height="17" fill="{LIME}" opacity="0"><set attributeName="opacity" to="1" begin="{last}s"/>'
           f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" begin="{last+0.2}s" repeatCount="indefinite"/></rect>') if ANIM else f'<rect x="{x0}" y="276" width="9" height="17" fill="{LIME}"/>'
    defs = f'<linearGradient id="tb" x1="0" x2="1"><stop offset="0" stop-color="{LIME}" stop-opacity="0.07"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></linearGradient>{c1}{c2}{c3}'
    body = f'''
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{BG}" stroke="{LINE2}"/>
<path d="M1 46 V14.5 Q1 1 14.5 1 H985.5 Q999 1 999 14.5 V46 Z" fill="url(#tb)"/>
<line x1="0" y1="46" x2="{W}" y2="46" stroke="{LINE}"/>
<circle cx="40" cy="24" r="3.5" fill="{LIME}"/>
<text x="56" y="28.5" font-family="{MONO}" font-size="12.5" letter-spacing="1" fill="{DIM}">suryansh@dev: ~</text>
{edge_sweep(W, H, 14, 2, 9, 90)}
{l1}{o1}{l2}{o2}{l3}{o3}{prompt}{cur}'''
    return svg(W, H, body, defs, "Terminal: whoami, focus and what I'm building now",
               "A terminal panel: Suryansh, a computer science student in India, focused on backend engineering, system design, applied AI, Rust and Windows internals; currently building LUMEN, BuildCycle and KSHAR.")


# ---------- stack ----------
def stack():
    W, H = 1000, 296
    cols = [
        ("01", "Web", "Interfaces and product surfaces", ["TypeScript", "React", "Next.js", "Vercel"]),
        ("02", "Systems & desktop", "Native apps and lower-level work", ["Rust", "Tauri", "Svelte"]),
        ("03", "Backend & AI", "Services, data and agent logic", ["Python", "FastAPI", "SQLite", "Pydantic", "MCP", "LLM agents"]),
    ]
    cw, gap = 320, 20
    out = ""; k = 0; total_chips = sum(len(c[3]) for c in cols); sdur = total_chips * 0.55 + 3
    for i, (num, title, sub, items) in enumerate(cols):
        x0 = i * (cw + gap)
        out += f'<rect x="{x0+.5}" y="0.5" width="{cw-1}" height="206" rx="12" fill="{PANEL}" stroke="{LINE}"/>'
        out += corner_ticks(x0 + 8, 8, cw - 16, 190, LINE2)
        out += f'<text x="{x0+26}" y="38" font-family="{MONO}" font-size="11.5" letter-spacing="2.4" fill="{LIME}">{num}</text>'
        out += f'<text x="{x0+26}" y="72" font-family="{SERIF}" font-size="26" fill="{TEXT}">{escape(title)}</text>'
        out += f'<text x="{x0+26}" y="96" font-family="{SANS}" font-size="13" fill="{MUTE}">{escape(sub)}</text>'
        cx, cy, maxw = x0 + 26, 120, cw - 52
        for t in items:
            w = round(len(t) * 8.0 + 26)
            if cx + w > x0 + 26 + maxw:
                cx, cy = x0 + 26, cy + 38
            a = max(k / total_chips * (1 - 3 / sdur), 0.001); b = 0.55 / sdur
            st = keyframes("stroke", [(0, LINE2), (a, LINE2), (a + b * 0.3, LIME), (a + b * 1.6, LINE2), (1, LINE2)], sdur)
            fl = keyframes("fill-opacity", [(0, 0), (a, 0), (a + b * 0.3, 0.2), (a + b * 1.6, 0), (1, 0)], sdur)
            k += 1
            out += (f'<rect x="{cx+.5}" y="{cy+.5}" width="{w}" height="28" rx="14" fill="{LIME}" fill-opacity="0" stroke="{LINE2}">{st}{fl}</rect>'
                    f'<text x="{cx + w/2 + .5}" y="{cy+19}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{TEXT}">{escape(t)}</text>')
            cx += w + 8
    exploring = "system design  ·  Windows internals  ·  systems programming in Rust  ·  LLM-powered applications"
    out += (f'<rect x="0.5" y="226.5" width="{W-1}" height="56" rx="12" fill="none" stroke="{LINE}" stroke-dasharray="3 5"/>'
            f'{pulse(30, 255, LIME, 3, 7, 3.2)}'
            f'<text x="50" y="259.5" font-family="{MONO}" font-size="11.5" letter-spacing="2.4" fill="{LIME}">EXPLORING</text>'
            f'<text x="150" y="259.5" font-family="{MONO}" font-size="13" fill="{MUTE}">{escape(exploring)}</text>'
            f'{edge_sweep(W, 56, 12, 1, 10, 60).replace(chr(60)+"rect", chr(60)+"rect transform=" + chr(34) + "translate(0 226)" + chr(34), 2)}')
    return svg(W, H, out, "", "Technology stack",
               "Technologies grouped by area: web, systems and desktop, backend and AI, plus current areas of exploration.")


# ---------- activity ----------
LEVELS = ["#111a14", "#1f3a1d", "#3a7027", "#76c234", LIME]

def fetch_graphql(token):
    q = ('query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions '
         'weeks{contributionDays{date contributionCount contributionLevel}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"l": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-readme-build"})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    days = [(x["date"], lv[x["contributionLevel"]], x["contributionCount"])
            for w in cal["weeks"] for x in w["contributionDays"]]
    return days, cal["totalContributions"]

def fetch_scrape():
    req = urllib.request.Request(f"https://github.com/users/{LOGIN}/contributions", headers={"User-Agent": "profile-readme-build"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    tips = {}
    for m in re.finditer(r'<tool-tip[^>]*?\bfor="([^"]+)"[^>]*>\s*([^<]*?)\s*</tool-tip>', html):
        n = re.match(r"(\d+)\s+contribution", m.group(2))
        tips[m.group(1)] = int(n.group(1)) if n else 0
    days = []
    for m in re.finditer(r"<td\b([^>]*)>", html):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', m.group(1)))
        if "data-date" in a:
            days.append((a["data-date"], int(a.get("data-level", 0)), tips.get(a.get("id", ""), None)))
    days.sort()
    tm = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total = int(tm.group(1).replace(",", "")) if tm else None
    if not days: raise RuntimeError("no contribution cells found")
    return days, total

def load_days():
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        try: return fetch_graphql(tok)
        except Exception as e: print("graphql failed:", e, file=sys.stderr)
    return fetch_scrape()

def activity(days, total):
    W, H = 1000, 326
    d0 = dt.date.fromisoformat(days[0][0])
    pitch, cell, gx, gy = 16, 13, 88, 112
    cells, months = [], {}
    for date, lvl, cnt in days:
        d = dt.date.fromisoformat(date)
        off = (d - d0).days + (d0.weekday() + 1) % 7  # Sunday-first columns
        col, row = off // 7, off % 7
        cells.append((col, row, lvl, date))
        if d.day <= 7 and row == 0 or (col == 0 and d.day <= 20 and row == 0):
            months.setdefault(col, d.strftime("%b"))
    ncols = max(c[0] for c in cells) + 1
    # month labels with spacing guard
    mlabels, last = "", -10
    for col in sorted(months):
        if col - last >= 3:
            mlabels += f'<text x="{gx + col*pitch}" y="{gy-12}" font-family="{MONO}" font-size="11" fill="{DIM}">{months[col]}</text>'
            last = col
    wd = "".join(f'<text x="{gx-12}" y="{gy + r*pitch + 10.5}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{DIM}">{n}</text>'
                 for r, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    rects = ""; glows = ""
    today = days[-1][0]
    for col, row, lvl, date in cells:
        if lvl > 0 and ANIM:
            gcx, gcy = gx + col * pitch + cell / 2, gy + row * pitch + cell / 2
            glows += (f'<circle cx="{gcx}" cy="{gcy}" r="17" fill="url(#cg)" opacity="0.2"><animate attributeName="opacity" values="0.15;0.75;0.15" '
                      f'dur="3.6s" begin="-{(col * 0.37) % 3.6:.2f}s" repeatCount="indefinite"/></circle>')
    for col, row, lvl, date in cells:
        x, y = gx + col * pitch, gy + row * pitch
        a = ''
        o = ' opacity="0"' if ANIM else ''
        if ANIM:
            a = f'<animate attributeName="opacity" from="0" to="1" begin="{0.2 + col*0.025:.3f}s" dur="0.5s" fill="freeze"/>'
        stroke = f' stroke="{LIME}" stroke-opacity="0.9"' if date == today else ''
        rects += f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[lvl]}"{stroke}{o}>{a}</rect>'
    active = [d for d in days if d[1] > 0]
    longest = run = 0; prev = None
    for date, lvl, _ in days:
        dd = dt.date.fromisoformat(date)
        if lvl > 0:
            run = run + 1 if prev and (dd - prev).days == 1 else 1
            longest = max(longest, run); prev = dd
    if total is None: total = sum(c or 0 for _, _, c in days)
    synced = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    def stat(x, num, label):
        return (f'<text x="{x}" y="286" font-family="{SERIF}" font-size="34" fill="{TEXT}">{num}</text>'
                f'<text x="{x}" y="308" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{DIM}">{label}</text>')
    lx = 952 - (5 * 16 + 80)
    legend = (f'<text x="{lx}" y="290" font-family="{MONO}" font-size="11" fill="{DIM}">Less</text>'
              + "".join(f'<rect x="{lx+34+i*16}" y="279" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[i]}"/>' for i in range(5))
              + f'<text x="{lx+34+5*16+6}" y="290" font-family="{MONO}" font-size="11" fill="{DIM}">More</text>')
    wave = (f'<g clip-path="url(#gridclip)"><rect x="{gx-90}" y="{gy-6}" width="90" height="{7*pitch+10}" fill="url(#wv)">'
            f'<animate attributeName="x" from="{gx-90}" to="{gx+ncols*pitch}" dur="7s" repeatCount="indefinite"/></rect></g>') if ANIM else ''
    defs = (f'<radialGradient id="cg"><stop offset="0" stop-color="{LIME}" stop-opacity="0.55"/><stop offset="1" stop-color="{LIME}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="wv" x1="0" x2="1"><stop offset="0" stop-color="{LIME}" stop-opacity="0"/><stop offset="0.85" stop-color="{LIME}" stop-opacity="0.16"/><stop offset="1" stop-color="{LIME}" stop-opacity="0.5"/></linearGradient>'
            f'<clipPath id="gridclip"><rect x="{gx-2}" y="{gy-2}" width="{ncols*pitch+2}" height="{7*pitch+2}"/></clipPath>')
    body = f'''
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{PANEL}" stroke="{LINE}"/>
{edge_sweep(W, H, 14, 1.5, 10, 70)}
<text x="48" y="48" font-family="{SERIF}" font-size="26" fill="{TEXT}">Contribution activity</text>
<text x="952" y="46" text-anchor="end" font-family="{MONO}" font-size="11.5" letter-spacing="1.2" fill="{DIM}">last 12 months  ·  synced {synced} UTC</text>
{mlabels}{wd}{glows}{rects}{wave}
<line x1="48" y1="250" x2="952" y2="250" stroke="{LINE}"/>
{stat(48, f"{total:,}", "CONTRIBUTIONS")}
{stat(260, str(len(active)), "ACTIVE DAYS")}
{stat(450, f"{longest}", "LONGEST STREAK, DAYS" if longest != 1 else "LONGEST STREAK, DAY")}
{legend}'''
    return svg(W, H, body, defs, "GitHub contribution activity, last 12 months",
               f"{total} contributions across {len(active)} active days in the last 12 months, drawn from GitHub's contribution calendar.")


# ---------- footer ----------
def footer():
    W, H = 1000, 96
    unit, uw = "BUILD   ·   LEARN   ·   REPEAT   ·   ", 440
    marquee = "".join(f'<text x="{k*uw}" y="40" textLength="{uw}" lengthAdjust="spacing" font-family="{MONO}" font-size="13" fill="{DIM}" letter-spacing="2">{unit}</text>' for k in range(4))
    mv = f'<animateTransform attributeName="transform" type="translate" from="0 0" to="-{uw} 0" dur="22s" repeatCount="indefinite"/>' if ANIM else ''
    defs = (f'<clipPath id="fc"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14"/></clipPath>'
            f'<linearGradient id="fl" x1="0" x2="1"><stop offset="0" stop-color="{PANEL}"/><stop offset="0.12" stop-color="{PANEL}" stop-opacity="0"/>'
            f'<stop offset="0.88" stop-color="{PANEL}" stop-opacity="0"/><stop offset="1" stop-color="{PANEL}"/></linearGradient>')
    body = (f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="{PANEL}" stroke="{LINE}"/>'
            f'<g clip-path="url(#fc)"><g transform="translate(0 6)"><g>{marquee}{mv}</g></g><rect width="{W}" height="64" fill="url(#fl)"/></g>'
            f'<line x1="48" y1="62" x2="952" y2="62" stroke="{LINE}"/>'
            f'<text x="500" y="82" text-anchor="middle" font-family="{MONO}" font-size="11.5" letter-spacing="1.4" fill="{DIM}">every graphic on this page is an SVG in this repository — no third-party widgets</text>')
    return svg(W, H, body, defs, "Footer")


def build_static(out):
    write(out, "header.svg", header())
    write(out, "link-linkedin.svg", button("LINKEDIN", 168))
    write(out, "link-portfolio.svg", button("PORTFOLIO", 178))
    write(out, "link-github.svg", button("GITHUB", 150))
    write(out, "section-about.svg", section("01", "About", "how I work", 0))
    write(out, "section-work.svg", section("02", "Selected work", "three projects", 1))
    write(out, "section-stack.svg", section("03", "Stack", "what I build with", 2))
    write(out, "section-activity.svg", section("04", "Activity", "public contributions", 3))
    write(out, "terminal.svg", terminal())
    write(out, "project-kshar.svg", project("01", "KSHAR",
        ["An AI automation studio. Maps repetitive business processes",
         "and designs human-gated agent workflows around them, with",
         "an in-browser playground of six simulations."],
        ["Next.js", "Zustand", "Vercel"], "LIVE", "live", "OPEN SITE", "kshar.vercel.app", True,
        "KSHAR — AI automation studio", viz_kshar(), 0))
    write(out, "project-buildcycle.svg", project("02", "BuildCycle",
        ["A multi-agent decision system for reusing mission-critical",
         "equipment. Four independent reuse gates, deterministic cost",
         "logic and explicit escalation to humans."],
        ["Python", "FastAPI", "SQLite", "MCP"], "TEAM PROJECT", "team", "VIEW REPOSITORY", "Kaya AI Grand Challenge 2026", True,
        "BuildCycle — equipment reuse decision system", viz_buildcycle(), 2.5))
    write(out, "project-lumen.svg", project("03", "LUMEN",
        ["A desktop lighting controller for the Lenovo LOQ keyboard.",
         "Rust backend with a Tauri and Svelte interface, built on",
         "top of an open-source 24-zone controller."],
        ["Rust", "Tauri", "Svelte"], "IN DEVELOPMENT", "dev", "NOT PUBLIC YET", "", False,
        "LUMEN — Lenovo LOQ keyboard RGB controller", viz_lumen(), 5))
    write(out, "stack.svg", stack())
    write(out, "footer.svg", footer())

def build_activity(out):
    try:
        days, total = load_days()
    except Exception as e:
        print("could not fetch contribution data, keeping existing graph:", e, file=sys.stderr); return
    write(out, "activity.svg", activity(days, total))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true"); ap.add_argument("--activity", action="store_true")
    ap.add_argument("--static", action="store_true", help="no animation (final-state frames for previews)")
    ap.add_argument("--out", default=os.path.join(ROOT, "assets"))
    a = ap.parse_args()
    if a.static: ANIM = False
    if a.all: build_static(a.out)
    if a.all or a.activity: build_activity(a.out)
    if not (a.all or a.activity): ap.print_help()
