"""Builds the animated SVG cards for the GitHub profile README.

Run:  python3 build.py   (needs fonttools)
Writes assets/*.svg next to this file. Light and dark variants for every themed card.
"""
import base64, io, os, re
from fontTools.ttLib import TTFont
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets")
FONT_DIR = os.path.join(HERE, "fonts")
ICON_DIR = os.path.join(HERE, "icons")
os.makedirs(OUT, exist_ok=True)

FONTS = {400: "Poppins-Regular.ttf", 500: "Poppins-Medium.ttf", 600: "Poppins-SemiBold.ttf"}
_tt = {w: TTFont(os.path.join(FONT_DIR, f)) for w, f in FONTS.items()}

# ---------- tokens (Musubi Blue) ----------
THEMES = {
    "light": dict(bg="#ffffff", card="#ffffff", muted="#f4f5f7", ink="#111111", soft="#2a2a29",
                  dim="#6f6f6b", primary="#2f6bff", psoft="#eef3ff", pos="#16803c", possoft="#edf6ef",
                  border="#ebebea", onprimary="#ffffff"),
    "dark": dict(bg="#0c0c0d", card="#111111", muted="#1a1a1a", ink="#f4f4f2", soft="#d4d4d0",
                 dim="#9a9a95", primary="#4d7dff", psoft="#131d36", pos="#4ade80", possoft="#0f2418",
                 border="#222222", onprimary="#ffffff"),
}
EASE = "cubic-bezier(.22,1,.36,1)"
SPRING = "cubic-bezier(.34,1.56,.64,1)"


def measure(text, size, weight=400):
    f = _tt[weight]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text) * size / upm


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def icon_path(name):
    svg = open(os.path.join(ICON_DIR, f"{name}.svg")).read()
    return re.search(r'<path d="([^"]+)"', svg).group(1)


class Doc:
    def __init__(self, w, h):
        self.w, self.h, self.parts, self.chars = w, h, [], {400: set(), 500: set(), 600: set()}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size, weight=400, fill="#000", anchor="start", cls="", extra=""):
        self.chars[weight].update(s)
        c = f' class="{cls}"' if cls else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
                 f'text-anchor="{anchor}"{c}{extra}>{esc(s)}</text>')

    def icon(self, name, x, y, size, fill):
        s = size / 960
        self.add(f'<path d="{icon_path(name)}" fill="{fill}" transform="translate({x},{y}) scale({s:.5f}) translate(0,960)"/>')

    def pill(self, x, y, label, t, h=30, size=13, weight=500, fill=None, color=None, pad=14):
        w = measure(label, size, weight) + pad * 2
        self.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill or t["muted"]}"/>')
        self.text(round(x + w / 2, 1), y + h / 2 + size * 0.36, label, size, weight, color or t["soft"], "middle")
        return w

    def tile(self, cx, cy, r, name, bg, fg):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{bg}"/>')
        s = r * 1.05
        self.icon(name, cx - s / 2, cy - s / 2, s, fg)

    def fonts_css(self):
        out = []
        for w, chars in self.chars.items():
            if not chars:
                continue
            opts = subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["kern", "tnum", "liga"]
            f = TTFont(os.path.join(FONT_DIR, FONTS[w]))
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)) + " ")
            sub.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff"
            f.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(f"@font-face{{font-family:P;font-weight:{w};src:url(data:font/woff;base64,{b64}) format('woff')}}")
        return "".join(out)

    def save(self, name, title):
        css = (self.fonts_css() +
               "text{font-family:P,Poppins,system-ui,sans-serif;font-feature-settings:'tnum'}"
               f".r{{animation:rise .6s {EASE} both}}"
               "@keyframes rise{from{opacity:0;transform:translateY(12px)}}"
               ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-out infinite}"
               "@keyframes pulse{0%{transform:scale(1);opacity:.5}80%,100%{transform:scale(2.8);opacity:0}}"
               ".rail{stroke-dasharray:4 8;animation:dash 1.4s linear infinite}"
               "@keyframes dash{to{stroke-dashoffset:-12}}"
               ".nudge{animation:nudge 3.6s " + EASE + " infinite}"
               "@keyframes nudge{0%,72%,100%{transform:none}82%{transform:translate(2px,-2px)}}"
               ".bar{transform-box:fill-box;transform-origin:bottom;animation:grow .9s " + EASE + " both}"
               "@keyframes grow{from{transform:scaleY(0)}}"
               ".pop{transform-box:fill-box;transform-origin:center;animation:pop .45s " + SPRING + " both}"
               "@keyframes pop{from{transform:scale(0);opacity:0}}"
               ".fade{animation:fade .4s ease both}@keyframes fade{from{opacity:0}}"
               ".draw{animation:draw .7s " + EASE + " both}@keyframes draw{from{stroke-dashoffset:var(--len)}}"
               ".dot{transform-box:fill-box;animation:bob 1.2s ease-in-out infinite}"
               "@keyframes bob{0%,60%,100%{transform:none;opacity:.55}30%{transform:translateY(-3px);opacity:1}}"
               "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(title)}">'
               f"<title>{esc(title)}</title><style>{css}</style>" + "".join(self.parts) + "</svg>")
        with open(os.path.join(OUT, name), "w") as fh:
            fh.write(svg)


def card(d, t, w, h):
    d.add(f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="20" fill="{t["card"]}" stroke="{t["border"]}"/>')


def d_(delay):
    return f' style="animation-delay:{delay:.2f}s"'


def button(d, x, y, label, t, icon="arrow_outward"):
    h, size = 40, 14
    w = measure(label, size, 500) + 20 + 18 + 26
    d.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="20" fill="{t["primary"]}"/>')
    d.text(x + 20, y + 25, label, size, 500, t["onprimary"])
    ix = x + w - 20 - 18
    d.add(f'<g class="nudge">')
    d.icon(icon, ix, y + 11, 18, t["onprimary"])
    d.add("</g>")


def chips(d, x, y, labels, t, maxw, gap=8, h=30):
    cx, cy = x, y
    for lab in labels:
        w = measure(lab, 13, 500) + 28
        if cx + w > x + maxw:
            cx, cy = x, cy + h + gap
        d.pill(cx, cy, lab, t, h=h)
        cx += w + gap
    return cy + h


# ---------- hero (always ink, like the Musubi public hero) ----------
def hero():
    W, H = 880, 400
    t = dict(bg="#0b0b0c", panel="#141416", line="#232327", ink="#ffffff", soft="#d4d4d0", dim="#9a9a95",
             primary="#4d7dff", psoft="#131d36", pos="#4ade80", possoft="#0f2418")
    d = Doc(W, H)
    d.add(f'<rect width="{W}" height="{H}" rx="24" fill="{t["bg"]}"/>')
    d.add(f'<clipPath id="c"><rect width="{W}" height="{H}" rx="24"/></clipPath><g clip-path="url(#c)">')
    for x in (24, 492):
        d.add(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}" stroke="{t["line"]}" class="rail"/>')
    d.add(f'<line x1="0" y1="372" x2="{W}" y2="372" stroke="{t["line"]}" class="rail"/>')
    for b in (0, 1.4, 2.8):
        d.add(f'<circle r="3" fill="{t["primary"]}" opacity="0"><animateMotion path="M-10,372 H{W+10}" dur="4.2s" '
              f'begin="{b}s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" '
              f'keyTimes="0;.1;.85;1" dur="4.2s" begin="{b}s" repeatCount="indefinite"/></circle>')
    d.add(f'<circle r="2.5" fill="{t["pos"]}" opacity="0"><animateMotion path="M{W+10},372 H-10" dur="5.6s" '
          f'begin="2s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;.9;.9;0" '
          f'keyTimes="0;.1;.85;1" dur="5.6s" begin="2s" repeatCount="indefinite"/></circle>')
    d.add("</g>")

    x = 56
    label = "Co founder and CTO at Musubi"
    pw = measure(label, 13, 500) + 46
    d.add(f'<g class="r"{d_(.05)}>')
    d.add(f'<rect x="{x}" y="56" width="{pw:.1f}" height="32" rx="16" fill="{t["panel"]}" stroke="{t["line"]}"/>')
    d.add(f'<circle cx="{x+18}" cy="72" r="4" fill="{t["pos"]}" class="pulse"/><circle cx="{x+18}" cy="72" r="4" fill="{t["pos"]}"/>')
    d.text(x + 32, 76.5, label, 13, 500, t["soft"])
    d.add("</g>")
    d.text(x - 3, 158, "Prateek", 62, 600, t["ink"], extra=' letter-spacing="-1.5"')
    d.text(x - 3, 224, "Bhardwaj", 62, 600, t["ink"], extra=' letter-spacing="-1.5"')
    d.add(f'<g class="r"{d_(.2)}>')
    d.text(x, 268, "Building India’s all in one platform", 17, 400, t["soft"])
    d.text(x, 294, "for creators to build, sell and earn.", 17, 400, t["dim"])
    d.add("</g>")
    cx = x
    for i, lab in enumerate(("Go", "Next.js", "AWS", "System design")):
        w = measure(lab, 12.5, 500) + 26
        d.add(f'<g class="r"{d_(.32 + i*.06)}>')
        d.add(f'<rect x="{cx}" y="318" width="{w:.1f}" height="28" rx="14" fill="{t["panel"]}" stroke="{t["line"]}"/>')
        d.text(round(cx + w / 2, 1), 336.5, lab, 12.5, 500, t["soft"], "middle")
        d.add("</g>")
        cx += w + 8

    px, py, pw2, ph = 524, 56, 300, 290
    d.add(f'<g class="r"{d_(.15)}>')
    d.add(f'<rect x="{px}" y="{py}" width="{pw2}" height="{ph}" rx="20" fill="{t["panel"]}" stroke="{t["line"]}"/>')
    d.text(px + 24, py + 38, "Inside Musubi", 15, 600, t["ink"])
    d.text(px + pw2 - 24, py + 38, "musubiclip.com", 12, 400, t["dim"], "end")
    d.add("</g>")
    rows = [("campaign", "Clipping campaigns", "Pay per verified view"),
            ("storefront", "Creator shops", "Build, sell and earn"),
            ("verified", "View checks", "Verified per creator")]
    for i, (ic, name, sub) in enumerate(rows):
        ry = py + 64 + i * 62
        d.add(f'<g class="r"{d_(.35 + i*.12)}>')
        d.tile(px + 42, ry + 22, 18, ic, t["psoft"], t["primary"])
        d.text(px + 70, ry + 18, name, 14, 600, t["ink"])
        d.text(px + 70, ry + 37, sub, 11.5, 400, t["dim"])
        lx = px + pw2 - 24 - 56
        d.add(f'<rect x="{lx}" y="{ry+9}" width="56" height="26" rx="13" fill="{t["possoft"]}"/>')
        d.add(f'<circle cx="{lx+15}" cy="{ry+22}" r="3.5" fill="{t["pos"]}" class="pulse" style="animation-delay:{i*.6:.1f}s"/>'
              f'<circle cx="{lx+15}" cy="{ry+22}" r="3.5" fill="{t["pos"]}"/>')
        d.text(lx + 25, ry + 26.5, "Live", 12, 500, t["pos"])
        d.add("</g>")
    d.add(f'<g class="r"{d_(.75)}>')
    d.icon("cloud", px + 24, py + ph - 38, 16, t["dim"])
    d.text(px + 46, py + ph - 25, "Go and Next.js on AWS", 12, 400, t["dim"])
    d.add("</g>")
    d.save("hero.svg", "Prateek Bhardwaj. Co founder and CTO at Musubi, India's all in one platform for creators to build, sell and earn.")


# ---------- now ----------
def now(theme):
    t = THEMES[theme]
    W, H = 880, 196
    d = Doc(W, H)
    card(d, t, W, H)
    d.text(32, 50, "Right now", 20, 600, t["ink"])
    cols = [("handshake", "Role", ["Co founder and CTO", "at Musubi"]),
            ("explore", "Exploring", ["Go, WebRTC and", "Pub/Sub backends"]),
            ("rocket_launch", "Ships with", ["Docker, Terraform", "and AWS"])]
    for i, (ic, lab, lines) in enumerate(cols):
        x = 32 + i * 280
        d.add(f'<g class="r"{d_(.1 + i*.1)}>')
        d.tile(x + 22, 106, 22, ic, t["psoft"], t["primary"])
        d.text(x + 58, 99, lab, 13, 400, t["dim"])
        d.text(x + 58, 121, lines[0], 15, 600, t["ink"])
        d.text(x + 58, 143, lines[1], 15, 600, t["ink"])
        d.add("</g>")
    d.save(f"now-{theme}.svg", "Right now. Role: co founder and CTO at Musubi. Exploring: Go, WebRTC and Pub/Sub backends. Ships with: Docker, Terraform and AWS.")


# ---------- featured: Musubi ----------
def musubi(theme):
    t = THEMES[theme]
    W, H = 880, 316
    d = Doc(W, H)
    card(d, t, W, H)
    d.tile(56, 56, 24, "campaign", t["psoft"], t["primary"])
    d.text(92, 61, "Co founder and CTO", 13, 500, t["dim"])
    d.text(32, 130, "Musubi", 32, 600, t["ink"], extra=' letter-spacing="-.5"')
    d.text(32, 162, "India’s all in one platform for creators to", 15, 400, t["soft"])
    d.text(32, 186, "build, sell and earn. Brands pay per verified view.", 15, 400, t["soft"])
    d.add(f'<g class="r"{d_(.15)}>')
    chips(d, 32, 208, ["Go", "Next.js", "PostgreSQL", "Redis", "AWS", "Terraform"], t, 490)
    d.add("</g>")
    d.add(f'<g class="r"{d_(.25)}>')
    button(d, 32, 252, "Visit musubiclip.com", t)
    d.add("</g>")

    # follow one rupee: four steps light up in turn
    sx, sy, gap = 560, 82, 60
    d.text(sx - 18, 44, "Follow one rupee", 12, 500, t["dim"])
    steps = [("lock", "Held in escrow", "Shown before you pay"),
             ("campaign", "On the brief", "A rate per 1,000 views"),
             ("verified", "Views verified", "Matched to the real handle"),
             ("payments", "Paid, or back to you", "Unspent budget returns")]
    for i in range(3):
        y0, y1 = sy + i * gap + 22, sy + (i + 1) * gap - 22
        d.add(f'<line x1="{sx}" y1="{y0}" x2="{sx}" y2="{y1}" stroke="{t["border"]}" stroke-width="3" stroke-linecap="round"/>')
        ln = y1 - y0
        d.add(f'<line x1="{sx}" y1="{y0}" x2="{sx}" y2="{y1}" stroke="{t["primary"]}" stroke-width="3" stroke-linecap="round" '
              f'stroke-dasharray="{ln}" style="--len:{ln};animation-delay:{.9 + i*.7 + .35:.2f}s" class="draw"/>')
    for i, (ic, title, sub) in enumerate(steps):
        cy = sy + i * gap
        dl = .9 + i * .7
        d.tile(sx, cy, 18, ic, t["muted"], t["dim"])
        d.add(f'<g class="pop"{d_(dl)}>')
        d.tile(sx, cy, 18, ic, t["primary"], t["onprimary"])
        d.add("</g>")
        d.add(f'<g class="r"{d_(dl)}>')
        d.text(sx + 32, cy - 2, title, 14, 600, t["ink"])
        d.text(sx + 32, cy + 16, sub, 12, 400, t["dim"])
        d.add("</g>")
    d.save(f"musubi-{theme}.svg", "Musubi. India's all in one platform for creators to build, sell and earn. Brands pay per verified view. Built with Go, Next.js, PostgreSQL, Redis, AWS and Terraform.")


# ---------- half cards ----------
def half(theme, name, side, icon, title, lines, tags, btn, illus, alt):
    t = THEMES[theme]
    W, H = 432, 316
    d = Doc(440, H)
    d.add(f'<g transform="translate({0 if side == "left" else 8},0)">')
    card(d, t, W, H)
    d.tile(52, 52, 22, icon, t["psoft"], t["primary"])
    illus(d, t, W)
    d.text(32, 146, title, 26, 600, t["ink"], extra=' letter-spacing="-.4"')
    d.text(32, 174, lines[0], 15, 400, t["soft"])
    d.text(32, 196, lines[1], 15, 400, t["soft"])
    d.add(f'<g class="r"{d_(.15)}>')
    chips(d, 32, 212, tags, t, 380)
    d.add("</g>")
    d.add(f'<g class="r"{d_(.25)}>')
    if btn:
        button(d, 32, 256, btn, t)
    else:
        w = measure("Private repo", 14, 500) + 20 + 18 + 26
        d.add(f'<rect x="32" y="256" width="{w:.1f}" height="40" rx="20" fill="{t["muted"]}"/>')
        d.icon("lock", 50, 267, 18, t["dim"])
        d.text(76, 281, "Private repo", 14, 500, t["dim"])
    d.add("</g></g>")
    d.save(f"{name}-{theme}.svg", alt)


def il_bingo(d, t, W):
    r, sp = 9, 22
    gx, gy = W - 32 - 4 * sp - r, 28 + r
    order = [(0, 0), (3, 1), (1, 1), (1, 4), (4, 2), (3, 3), (0, 3), (4, 4)]
    delay = {cell: .5 + i * .3 for i, cell in enumerate(order)}
    last = max(delay.values()) + .4
    for c in range(5):
        for rr in range(5):
            d.add(f'<circle cx="{gx + c*sp}" cy="{gy + rr*sp}" r="{r}" fill="{t["muted"]}"/>')
    ln = (2 * (4 * sp) ** 2) ** .5
    d.add(f'<line x1="{gx}" y1="{gy}" x2="{gx+4*sp}" y2="{gy+4*sp}" stroke="{t["primary"]}" stroke-width="12" stroke-linecap="round" '
          f'opacity=".25" stroke-dasharray="{ln:.1f}" style="--len:{ln:.1f};animation-delay:{last:.2f}s" class="draw"/>')
    d.add(f'<circle cx="{gx+2*sp}" cy="{gy+2*sp}" r="{r}" fill="{t["primary"]}"/>')
    for (c, rr), dl in delay.items():
        d.add(f'<circle cx="{gx + c*sp}" cy="{gy + rr*sp}" r="{r}" fill="{t["primary"]}" class="pop"{d_(dl)}/>')


def il_notch(d, t, W):
    # a laptop screen edge with a notch that grows into an island and back
    sx, sy, sw, sh = W - 32 - 150, 28, 150, 92
    d.add(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="20" fill="{t["muted"]}"/>')
    cx = sx + sw / 2
    nw, ew, nh, eh = 44, 124, 16, 30
    kt = "0;.15;.3;.7;.85;1"
    d.add(f'<rect x="{cx-nw/2}" y="{sy}" width="{nw}" height="{nh}" rx="8" fill="#0b0b0c">'
          f'<animate attributeName="width" values="{nw};{nw};{ew};{ew};{nw};{nw}" keyTimes="{kt}" dur="5s" repeatCount="indefinite" calcMode="spline" keySplines=".22 1 .36 1;.22 1 .36 1;.22 1 .36 1;.22 1 .36 1;.22 1 .36 1"/>'
          f'<animate attributeName="x" values="{cx-nw/2};{cx-nw/2};{cx-ew/2};{cx-ew/2};{cx-nw/2};{cx-nw/2}" keyTimes="{kt}" dur="5s" repeatCount="indefinite" calcMode="spline" keySplines=".22 1 .36 1;.22 1 .36 1;.22 1 .36 1;.22 1 .36 1;.22 1 .36 1"/>'
          f'<animate attributeName="height" values="{nh};{nh};{eh};{eh};{nh};{nh}" keyTimes="{kt}" dur="5s" repeatCount="indefinite" calcMode="spline" keySplines=".22 1 .36 1;.22 1 .36 1;.22 1 .36 1;.22 1 .36 1;.22 1 .36 1"/>'
          f'<animate attributeName="rx" values="8;8;15;15;8;8" keyTimes="{kt}" dur="5s" repeatCount="indefinite"/>'
          '</rect>')
    # island content: a green dot and three bars, only while open
    d.add(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;.25;.32;.66;.72;1" dur="5s" repeatCount="indefinite"/>')
    d.add(f'<circle cx="{cx-ew/2+16}" cy="{sy+15}" r="4" fill="#4ade80"/>')
    for i, hh in enumerate((8, 13, 6)):
        d.add(f'<rect x="{cx+ew/2-34+i*7}" y="{sy+15-hh/2}" width="4" height="{hh}" rx="2" fill="#ffffff" opacity=".85"/>')
    d.add("</g>")


def il_bars(d, t, W):
    heights = [22, 34, 28, 46, 40, 58, 70]
    bx = W - 32 - (7 * 10 + 6 * 7)
    for i, hgt in enumerate(heights):
        d.add(f'<rect x="{bx + i*17}" y="{100-hgt}" width="10" height="{hgt}" rx="5" '
              f'fill="{t["primary"] if i == 6 else t["psoft"]}" class="bar"{d_(.3 + i*.07)}/>')
    d.text(W - 32, 120, "Clicks this week", 11.5, 400, t["dim"], "end")


def il_chat(d, t, W):
    ax, ay = 236, 40
    d.add(f'<g class="r"{d_(.2)}>')
    d.add(f'<circle cx="{ax}" cy="{ay}" r="16" fill="{t["muted"]}"/>')
    d.icon("person", ax - 10, ay - 10, 20, t["dim"])
    d.add(f'<circle cx="{ax+11}" cy="{ay+11}" r="6" fill="{t["card"]}"/>')
    d.add(f'<circle cx="{ax+11}" cy="{ay+11}" r="4" fill="{t["pos"]}" class="pulse"/><circle cx="{ax+11}" cy="{ay+11}" r="4" fill="{t["pos"]}"/>')
    d.add(f'<rect x="{ax+26}" y="{ay-16}" width="138" height="32" rx="16" fill="{t["muted"]}"/>')
    d.add(f'<rect x="{ax+42}" y="{ay-3}" width="80" height="6" rx="3" fill="{t["dim"]}" opacity=".45"/>')
    d.add("</g>")
    d.add(f'<g class="r"{d_(.55)}>')
    d.add(f'<rect x="{W-32-108}" y="{ay+26}" width="108" height="32" rx="16" fill="{t["primary"]}"/>')
    d.add(f'<rect x="{W-32-92}" y="{ay+39}" width="60" height="6" rx="3" fill="#ffffff" opacity=".7"/>')
    d.add("</g>")
    d.add(f'<g class="r"{d_(.9)}>')
    d.add(f'<rect x="{ax+26}" y="{ay+66}" width="56" height="28" rx="14" fill="{t["muted"]}"/>')
    for i in range(3):
        d.add(f'<circle cx="{ax+42+i*12}" cy="{ay+80}" r="3.2" fill="{t["dim"]}" class="dot" style="animation-delay:{i*.15:.2f}s"/>')
    d.add("</g>")


def projects(th):
    half(th, "bingo", "left", "sports_esports", "Bingo", ["Real time multiplayer Bingo.", "Every mark syncs instantly."],
         ["Next.js", "Redis", "WebSockets", "Docker"], None, il_bingo,
         "Bingo. Real time multiplayer Bingo built with Next.js, Redis and WebSockets. Private repo.")
    half(th, "notchly", "right", "laptop_mac", "Notchly", ["Dynamic Island for MacBooks", "with a notch. No telemetry."],
         ["Swift", "SwiftUI", "macOS"], "View on GitHub", il_notch,
         "Notchly. A Dynamic Island for MacBooks with a notch, native SwiftUI menu bar app. View on GitHub.")
    half(th, "chatwave", "left", "chat", "Chatwave", ["Real time chat with presence", "and instant delivery."],
         ["Next.js", "Pusher", "Redis"], "View code", il_chat,
         "Chatwave. Real time chat with presence and instant delivery, built with Next.js, Pusher and Redis. View code.")
    half(th, "anturl", "right", "link", "AnTURL", ["Short links with click", "analytics built in."],
         ["React", "Node.js", "MongoDB", "Tailwind"], "View code", il_bars,
         "AnTURL. A URL shortener with click analytics, built with React, Node.js, MongoDB and Tailwind CSS. View code.")


# ---------- toolbox ----------
def toolbox(theme):
    t = THEMES[theme]
    rows = [("Languages", ["Go", "TypeScript", "JavaScript", "Swift", "C++", "Python"]),
            ("Frontend", ["React", "Next.js", "Tailwind CSS", "Vite", "Figma"]),
            ("Backend", ["Node.js", "Express", "Prisma", "WebSockets", "WebRTC", "Pub/Sub"]),
            ("Data", ["PostgreSQL", "Redis", "MongoDB"]),
            ("Infra", ["AWS", "Terraform", "Docker", "NGINX", "Linux", "Git"])]
    W = 880
    H = 84 + len(rows) * 46 + 16
    d = Doc(W, H)
    card(d, t, W, H)
    d.text(32, 50, "Toolbox", 20, 600, t["ink"])
    for i, (lab, items) in enumerate(rows):
        y = 76 + i * 46
        d.add(f'<g class="r"{d_(.08 + i*.07)}>')
        d.text(32, y + 20, lab, 14, 400, t["dim"])
        chips(d, 160, y, items, t, W - 192, h=30)
        d.add("</g>")
    d.save(f"toolbox-{theme}.svg", "Toolbox. Languages: Go, TypeScript, JavaScript, Swift, C++, Python. Frontend: React, Next.js, Tailwind CSS, Vite, Figma. Backend: Node.js, Express, Prisma, WebSockets, WebRTC, Pub/Sub. Data: PostgreSQL, Redis, MongoDB. Infra: AWS, Terraform, Docker, NGINX, Linux, Git.")


# ---------- connect buttons ----------
def link_button(theme, name, label, icon, primary):
    t = THEMES[theme]
    size, h = 15, 48
    W = round(measure(label, size, 500) + 22 + 20 + 10 + 24)
    d = Doc(W, h)
    if primary:
        d.add(f'<rect width="{W}" height="{h}" rx="24" fill="{t["primary"]}"/>')
        fg = t["onprimary"]
    else:
        d.add(f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="23.5" fill="{t["card"]}" stroke="{t["border"]}"/>')
        fg = t["ink"]
    d.icon(icon, 22, 14, 20, fg)
    d.text(52, 29.5, label, size, 500, fg)
    d.save(f"btn-{name}-{theme}.svg", label)


def section_title(theme, name, label):
    t = THEMES[theme]
    W, H = 880, 44
    d = Doc(W, H)
    d.text(2, 32, label, 22, 600, t["ink"], extra=' letter-spacing="-.3"')
    d.save(f"title-{name}-{theme}.svg", label)


if __name__ == "__main__":
    import glob
    for f in glob.glob(os.path.join(OUT, "*.svg")):
        os.remove(f)
    hero()
    for th in THEMES:
        now(th); musubi(th); projects(th); toolbox(th)
        link_button(th, "musubi", "Musubi", "public", True)
        link_button(th, "linkedin", "LinkedIn", "person", False)
        link_button(th, "email", "Email", "mail", False)
        link_button(th, "github", "Follow", "hub", False)
        section_title(th, "work", "Selected work")
        section_title(th, "activity", "Activity")
    print("built", len(os.listdir(OUT)), "files")
