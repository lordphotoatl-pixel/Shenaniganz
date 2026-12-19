import os
"""Zed - comp card renderer + preset system (demo)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1650, 2550  # 5.5 x 8.5 in @ 300 dpi (trim)
import sys as _sys
_BASE = getattr(_sys,"_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
FD = os.path.join(_BASE,"fonts")+os.sep
FONTS = {"archivo": FD+"ArchivoBlack.ttf", "anton": FD+"Anton.ttf", "bebas": FD+"BebasNeue.ttf",
         "oswald": FD+"Oswald.ttf", "playfair": FD+"Playfair.ttf", "mont": FD+"Montserrat.ttf"}

def font(key, size, wght=None):
    f = ImageFont.truetype(FONTS[key], size)
    if wght is not None:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f

def hx(c): return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))

def vgrad(w, h, top, bot):
    t, b = np.array(hx(top), float), np.array(hx(bot), float)
    ramp = np.linspace(0, 1, h)[:, None, None]
    arr = (t[None, None] * (1-ramp) + b[None, None] * ramp).astype("uint8")
    return Image.fromarray(np.repeat(arr, w, axis=1))

def photo(w, h, i=0, tone="neutral"):
    """Lit studio-portrait placeholder: light backdrop + clearly visible figure."""
    grads = {"neutral": ("#ece8e1", "#b2aca2"), "cool": ("#e4e9ee", "#a6afba"),
             "warm": ("#f0e4d4", "#cab49d"), "studio": ("#dedad2", "#938d84"),
             "dark": ("#b2b7be", "#6d727b")}
    top, bot = grads.get(tone, grads["neutral"])
    img = vgrad(w, h, top, bot)
    fig = Image.new("L", (w, h), 0); d = ImageDraw.Draw(fig)
    cx = w//2 + [0, -w//16, w//18, -w//30][i % 4]
    hr = int(h*0.135); hy = int(h*0.32)
    d.ellipse([cx-hr, hy-hr, cx+hr, hy+hr], fill=255)                     # head
    sw = int(w*0.46); sy = hy+int(hr*0.82)
    d.rounded_rectangle([cx-sw, sy, cx+sw, h+int(h*0.12)], radius=int(w*0.26), fill=255)  # shoulders
    fig = fig.filter(ImageFilter.GaussianBlur(w*0.016))
    figcol = Image.eval(Image.new("RGB", (w, h), hx(bot)), lambda p: int(p*0.58))
    img = Image.composite(figcol, img, fig.point(lambda p: int(p*0.82)))
    edge = Image.new("L", (w, h), 0); de = ImageDraw.Draw(edge)
    de.rounded_rectangle([int(w*.05), int(h*.04), int(w*.95), int(h*.96)], int(w*.08), fill=255)
    edge = edge.filter(ImageFilter.GaussianBlur(55))
    img = Image.composite(img, Image.eval(img, lambda p: int(p*0.80)), edge)
    return img

def center_crop_fill(im, w, h):
    sw, sh = im.size
    s = max(w/sw, h/sh); nw, nh = max(1, int(sw*s)), max(1, int(sh*s))
    im = im.resize((nw, nh))
    x, y = (nw-w)//2, (nh-h)//2
    return im.crop((x, y, x+w, y+h))

def slot(p, idx, w, h, i, tone):
    ph = p.get("photos")
    if ph and idx < len(ph) and ph[idx] is not None:
        return center_crop_fill(ph[idx].convert("RGB"), w, h)
    return photo(w, h, i, tone)

def tracked(d, xy, text, fnt, fill, track=0, anchor="la"):
    if track == 0:
        d.text(xy, text, font=fnt, fill=fill, anchor=anchor); return
    x, y = xy
    widths = [d.textlength(ch, font=fnt) + track for ch in text]
    total = sum(widths) - track
    if anchor[0] == "m": x -= total/2
    if anchor[0] == "r": x -= total
    for ch, wch in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill, anchor="l"+anchor[1])
        x += wch

def rounded_photo(src, w, h, rad=0):
    im = src.resize((w, h))
    if rad <= 0: return im, None
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w, h], rad, fill=255)
    return im, m

# ---------------- FRONT ----------------
def render_front(p):
    pal = p["pal"]; img = Image.new("RGB", (W, H), hx(pal["bg"]))
    disp, label, body = p["fonts"]
    name = p["model"].upper() if p.get("caps", True) else p["model"]
    tone = p.get("tone", "neutral")
    if p["front"] == "full":
        img.paste(slot(p, 0, W, H, 0, tone), (0, 0))
        sc = Image.new("L", (W, H), 0); ImageDraw.Draw(sc).rectangle([0, int(H*0.62), W, H], fill=255)
        sc = sc.filter(ImageFilter.GaussianBlur(120))
        img = Image.composite(Image.new("RGB", (W, H), hx(pal["bg"])), img, Image.eval(sc, lambda v: int(v*0.86)))
        d = ImageDraw.Draw(img)
        d.rectangle([110, H-430, 110+90, H-430+10], fill=hx(pal["accent"]))
        d.text((110, H-400), name, font=font(*disp_spec(disp, 150)), fill=hx(pal["fg"]))
        tracked(d, (116, H-210), p["channel"].upper(), font(*disp_spec(label, 40, 600)), hx(pal["muted"]), track=14)
    elif p["front"] == "band":
        bh = int(H*0.26)
        img.paste(slot(p, 0, W, H-bh, 0, tone), (0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle([0, H-bh, W, H], fill=hx(pal["card"]))
        d.text((W//2, H-bh+bh*0.42), name, font=font(*disp_spec(disp, 128)), fill=hx(pal["fg"]), anchor="mm")
        tracked(d, (W//2, H-bh+bh*0.72), p["channel"].upper(), font(*disp_spec(label, 38, 500)), hx(pal["accent"]), track=12, anchor="ma")
    else:  # border
        m = 120; pw, ph = W-2*m, int(H*0.74)
        d = ImageDraw.Draw(img)
        ph_img, _ = rounded_photo(slot(p, 0, pw, ph, 0, tone), pw, ph, 0)
        img.paste(ph_img, (m, m))
        d.rectangle([m, m+ph+54, m+70, m+ph+54+8], fill=hx(pal["accent"]))
        d.text((m, m+ph+90), name, font=font(*disp_spec(disp, 120)), fill=hx(pal["fg"]))
        tracked(d, (m+2, m+ph+90+150), p["channel"].upper(), font(*disp_spec(label, 36, 600)), hx(pal["muted"]), track=12)
    return img

# ---------------- BACK ----------------
def render_back(p):
    pal = p["pal"]; img = Image.new("RGB", (W, H), hx(pal["bg"])); d = ImageDraw.Draw(img)
    disp, label, body = p["fonts"]; tone = p.get("tone", "neutral")
    name = p["model"].upper() if p.get("caps", True) else p["model"]
    M = 110
    # header
    d.text((M, 95), name, font=font(*disp_spec(disp, 86)), fill=hx(pal["fg"]))
    d.line([M, 232, W-M, 232], fill=hx(pal["muted"]), width=3)
    gy0, gy1 = 270, int(H*0.60)
    gw = W-2*M
    tones = {"neutral": ["neutral","cool","warm","studio"], "cool": ["cool","neutral","studio","cool"],
             "warm": ["warm","neutral","warm","studio"], "dark": ["dark","cool","neutral","studio"],
             "studio": ["studio","neutral","cool","warm"]}[tone]
    rad = p.get("radius", 0)
    def place(x, y, w, h, i):
        im, m = rounded_photo(slot(p, i+1, w, h, i, tones[i % 4]), w, h, rad)
        img.paste(im, (x, y), m)
    if p["back"] == "2x2":
        g = 26; cw = (gw-g)//2; ch = (gy1-gy0-g)//2
        for i, (cx, cy) in enumerate([(M, gy0), (M+cw+g, gy0), (M, gy0+ch+g), (M+cw+g, gy0+ch+g)]):
            place(cx, cy, cw, ch, i)
    elif p["back"] == "1+3":
        g = 26; bw = int(gw*0.56); sh = (gy1-gy0-2*g)//3; sw = gw-bw-g
        place(M, gy0, bw, gy1-gy0, 0)
        for i in range(3): place(M+bw+g, gy0+i*(sh+g), sw, sh, i+1)
    else:  # strip
        g = 22; cw = (gw-3*g)//4
        for i in range(4): place(M+i*(cw+g), gy0, cw, gy1-gy0, i)
    # stats
    sy = gy1 + 70
    tracked(d, (M, sy), "STATS", font(*disp_spec(label, 34, 600)), hx(pal["accent"]), track=16)
    sy += 70; rows = p["stats"]; colw = (W-2*M)//2; lh = 92
    for i, (lab, val) in enumerate(rows):
        x = M + (i % 2)*colw; y = sy + (i//2)*lh
        tracked(d, (x, y), lab, font(*disp_spec(label, 30, 600)), hx(pal["muted"]), track=8)
        d.text((x, y+34), val, font=font(*disp_spec(body, 46, 500)), fill=hx(pal["fg"]))
    # contact
    d.line([M, H-205, W-M, H-205], fill=hx(pal["muted"]), width=3)
    tracked(d, (W//2, H-165), p["contact"], font(*disp_spec(body, 34, 500)), hx(pal["fg"]), track=4, anchor="ma")
    return img

def disp_spec(key, size, wght=None):
    # variable fonts need a weight; static ones ignore it
    var = {"oswald", "playfair", "mont"}
    if key in var and wght is None: wght = 600
    return (key, size, wght) if key in var else (key, size)

# ---------------- PRESETS ----------------
MODEL = dict(model="Avery Reese", channel="Shenaniganz Mgmt",
             contact="SHENANIGANZ MGMT   ·   404 555 0199   ·   @averyreese",
             stats=[("HEIGHT","5'9\""),("BUST","34\""),("WAIST","24\""),("HIPS","35\""),
                    ("DRESS","4"),("SHOE","8.5"),("HAIR","Brown"),("EYES","Hazel")])

def P(name, pal, fonts, front, back, **kw):
    d = dict(MODEL); d.update(name=name, pal=pal, fonts=fonts, front=front, back=back); d.update(kw); return d

PRESETS = [
 P("Noir", {"bg":"#0a0a0b","fg":"#ffffff","accent":"#e8364f","muted":"#8a8a90","card":"#161618"},
   ("archivo","mont","mont"), "full", "2x2", tone="studio", caps=True),
 P("Snow", {"bg":"#f5f4f1","fg":"#121212","accent":"#121212","muted":"#a6a29a","card":"#ffffff"},
   ("mont","mont","mont"), "border", "1+3", tone="neutral", caps=False, radius=18),
 P("Editorial", {"bg":"#ffffff","fg":"#0c0c0c","accent":"#c08a2e","muted":"#c3c0ba","card":"#f2efe9"},
   ("bebas","bebas","mont"), "full", "strip", tone="cool", caps=True),
 P("Warm", {"bg":"#efe7da","fg":"#3a2d25","accent":"#b06a4f","muted":"#a2917f","card":"#f8f2e9"},
   ("playfair","mont","mont"), "band", "2x2", tone="warm", caps=False, radius=22),
 P("Bold", {"bg":"#0f1217","fg":"#ffffff","accent":"#3ddc84","muted":"#79828d","card":"#1a1f27"},
   ("anton","oswald","mont"), "full", "1+3", tone="dark", caps=True),
 P("Mono", {"bg":"#1b1b1d","fg":"#ededed","accent":"#ededed","muted":"#7c7c82","card":"#262629"},
   ("oswald","oswald","mont"), "border", "strip", tone="cool", caps=True, radius=0),
]

if __name__ == "__main__":
    import sys
    for p in PRESETS:
        render_front(p).save(f"out/{p['name']}_front.png")
        render_back(p).save(f"out/{p['name']}_back.png")
        print("rendered", p["name"])
