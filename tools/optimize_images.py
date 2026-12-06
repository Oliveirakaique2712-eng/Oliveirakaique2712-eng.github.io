"""Gera as imagens WebP otimizadas de cada marca a partir das fotos originais.

Uso:
    python tools/optimize_images.py --src PASTA_DAS_FOTOS_ORIGINAIS [--group-logo ARQUIVO_DA_LOGO_RK]

Requer Pillow (pip install pillow). As fotos de produto saem em proporção 4:5.
Cada marca tem a sua própria pasta de imagens (assets/img/rk-drop, assets/img/rk-country).

Logo oficial do RK Group: passe --group-logo com o arquivo recebido (PNG com fundo transparente
é o ideal). O script gera logo, favicon e imagem de compartilhamento a partir dela. Sem a logo,
gera apenas uma marca PROVISÓRIA em texto ("RK") para favicon e compartilhamento.
"""
import argparse
import json
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

RATIO = 4 / 5

# marca -> slug -> (arquivo original, modo, foco vertical, larguras)
#   'crop': recorta para 4:5 mantendo o foco | 'pad': completa com a cor do fundo da própria foto
PRODUCTS = {
    "rk-country": {
        "botina-couro":    ("WhatsApp_Image_2026-06-24_at_11_03_27__10_.jpeg", "pad",  0.5,  (480, 800)),
        "cinto-muladeiro": ("WhatsApp_Image_2026-06-24_at_11_03_27__1_.jpeg",  "crop", 0.47, (480, 800)),
    },
    "rk-drop": {
        "cinto-dupla-face": ("WhatsApp_Image_2026-07-08_at_18_58_21__2_.jpeg", "crop", 0.5,  (480, 800)),
        "cinto-feminino":   ("WhatsApp_Image_2026-07-08_at_18_58_22__2_.jpeg", "crop", 0.40, (480, 800)),
        # as fotos dos moletons são pequenas: não são ampliadas além de ~1,2x
        "moletom-canguru":  ("WhatsApp_Image_2026-07-08_at_19_22_05__1_.jpeg", "crop", 0.5,  (400,)),
        "moletom-careca":   ("WhatsApp_Image_2026-07-08_at_19_22_05.jpeg",     "pad",  0.5,  (480,)),
    },
}
COUNTRY_BADGE = "logo-RK-Country-500px.jpg"   # selo atual da RK Country (usado só na área RK Country)
BG = (5, 9, 20)                               # #050914


def edge_color(im):
    w, h = im.size
    px = []
    for x in range(0, w, max(1, w // 40)):
        px += [im.getpixel((x, 2)), im.getpixel((x, h - 3))]
    for y in range(0, h, max(1, h // 40)):
        px += [im.getpixel((2, y)), im.getpixel((w - 3, y))]
    return tuple(sorted(p[i] for p in px)[len(px) // 2] for i in range(3))


def to_ratio(im, mode, focus):
    w, h = im.size
    r = w / h
    if mode == "pad":
        bg = edge_color(im)
        if r > RATIO:
            nh = round(w / RATIO)
            canvas = Image.new("RGB", (w, nh), bg)
            canvas.paste(im, (0, (nh - h) // 2))
            return canvas
        nw = round(h * RATIO)
        canvas = Image.new("RGB", (nw, h), bg)
        canvas.paste(im, ((nw - w) // 2, 0))
        return canvas
    if r > RATIO:
        nw = round(h * RATIO)
        x0 = round((w - nw) * 0.5)
        return im.crop((x0, 0, x0 + nw, h))
    nh = round(w / RATIO)
    y0 = min(max(0, round(h * focus - nh / 2)), h - nh)
    return im.crop((0, y0, w, y0 + nh))


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def provisional_mark(size):
    """Marca PROVISÓRIA em texto. Não é a logo da empresa."""
    im = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(im)
    pad = size // 10
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=size // 6, outline=(22, 117, 185), width=max(2, size // 32))
    f = font(int(size * 0.42))
    w = d.textlength("RK", font=f)
    d.text(((size - w) / 2, size * 0.26), "RK", font=f, fill=(255, 255, 255))
    return im


def build_brand(out, group_logo):
    os.makedirs(f"{out}/brand", exist_ok=True)
    meta = {"oficial": False}
    if group_logo:
        logo = Image.open(group_logo)
        logo = ImageOps.exif_transpose(logo).convert("RGBA")
        for h in (56, 120):
            w = max(1, round(logo.width * h / logo.height))
            logo.resize((w, h), Image.LANCZOS).save(f"{out}/brand/logo-{h}.webp", "WEBP", quality=90, method=6)
        meta = {"oficial": True, "ratio": round(logo.width / logo.height, 4)}
        square = Image.new("RGBA", (256, 256), BG + (255,))
        fit = ImageOps.contain(logo, (216, 216))
        square.paste(fit, ((256 - fit.width) // 2, (256 - fit.height) // 2), fit)
        icon = square.convert("RGB")
        og = Image.new("RGB", (1200, 630), BG)
        big = ImageOps.contain(logo, (700, 360))
        og.paste(big, ((1200 - big.width) // 2, (630 - big.height) // 2), big)
    else:
        icon = provisional_mark(256)
        og = Image.new("RGB", (1200, 630), BG)
        d = ImageDraw.Draw(og)
        f1, f2 = font(120), font(34)
        t1, t2 = "RK GROUP", "CENTRAL DE NEGÓCIOS"
        d.text(((1200 - d.textlength(t1, font=f1)) / 2, 230), t1, font=f1, fill=(255, 255, 255))
        d.text(((1200 - d.textlength(t2, font=f2)) / 2, 380), t2, font=f2, fill=(105, 185, 237))
    icon.resize((32, 32), Image.LANCZOS).save(f"{out}/brand/favicon-32.png", optimize=True)
    icon.resize((180, 180), Image.LANCZOS).save(f"{out}/brand/apple-touch-icon.png", optimize=True)
    og.save(f"{out}/brand/og-image.jpg", "JPEG", quality=86, optimize=True)
    with open(f"{out}/brand/logo-meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f)
    print("marca do grupo:", "LOGO OFICIAL aplicada" if meta["oficial"] else "provisória (sem a logo oficial)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", default="assets/img")
    ap.add_argument("--group-logo", default=None)
    a = ap.parse_args()

    for brand, items in PRODUCTS.items():
        os.makedirs(f"{a.out}/{brand}", exist_ok=True)
        for slug, (fn, mode, focus, widths) in items.items():
            im = ImageOps.exif_transpose(Image.open(os.path.join(a.src, fn))).convert("RGB")
            im = to_ratio(im, mode, focus)
            for w in widths:
                out = im.resize((w, round(w / RATIO)), Image.LANCZOS)
                p = f"{a.out}/{brand}/{slug}-{w}.webp"
                out.save(p, "WEBP", quality=80, method=6)
                print(p, out.size, os.path.getsize(p) // 1024, "KB")

    badge = Image.open(os.path.join(a.src, COUNTRY_BADGE)).convert("RGB")
    for w in (96, 240):
        p = f"{a.out}/rk-country/badge-{w}.webp"
        badge.resize((w, w), Image.LANCZOS).save(p, "WEBP", quality=85, method=6)
        print(p, os.path.getsize(p) // 1024, "KB")

    build_brand(a.out, a.group_logo)


if __name__ == "__main__":
    main()
