"""Gera as imagens WebP otimizadas da loja a partir das fotos originais.

Uso:   python tools/optimize_images.py --src CAMINHO_DAS_FOTOS_ORIGINAIS
Requer: Pillow  (pip install pillow)

Todas as fotos de produto saem em proporção 4:5 (a mesma usada nos cards).
"""
import argparse
import os
from PIL import Image, ImageOps

# slug -> (arquivo original, modo, foco, larguras de saída)
#   modo 'crop': recorta para 4:5 mantendo o foco vertical (0..1)
#   modo 'pad' : completa a imagem para 4:5 com a cor do fundo da própria foto
PRODUCTS = {
    "botina-couro":     ("WhatsApp_Image_2026-06-24_at_11_03_27__10_.jpeg", "pad",  0.5,  (480, 800)),
    "cinto-muladeiro":  ("WhatsApp_Image_2026-06-24_at_11_03_27__1_.jpeg",  "crop", 0.47, (480, 800)),
    "cinto-dupla-face": ("WhatsApp_Image_2026-07-08_at_18_58_21__2_.jpeg",  "crop", 0.5,  (480, 800)),
    "cinto-feminino":   ("WhatsApp_Image_2026-07-08_at_18_58_22__2_.jpeg",  "crop", 0.40, (480, 800)),
    # as fotos dos moletons são pequenas: não são ampliadas além de ~1,2x
    "moletom-canguru":  ("WhatsApp_Image_2026-07-08_at_19_22_05__1_.jpeg",  "crop", 0.5,  (400,)),
    "moletom-careca":   ("WhatsApp_Image_2026-07-08_at_19_22_05.jpeg",      "pad",  0.5,  (480,)),
}
LOGO = "logo-RK-Country-500px.jpg"   # se tiver a logo em alta resolução, troque por ela
RATIO = 4 / 5


def edge_color(im):
    """Cor mediana das bordas da imagem (usada para completar o fundo)."""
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
        if r > RATIO:                      # mais larga que 4:5 -> aumenta a altura
            nh = round(w / RATIO)
            canvas = Image.new("RGB", (w, nh), bg)
            canvas.paste(im, (0, (nh - h) // 2))
            return canvas
        nw = round(h * RATIO)              # mais estreita que 4:5 -> aumenta a largura
        canvas = Image.new("RGB", (nw, h), bg)
        canvas.paste(im, ((nw - w) // 2, 0))
        return canvas
    if r > RATIO:                          # recorta as laterais
        nw = round(h * RATIO)
        x0 = round((w - nw) * 0.5)
        return im.crop((x0, 0, x0 + nw, h))
    nh = round(w / RATIO)                  # recorta topo/base mantendo o foco
    y0 = min(max(0, round(h * focus - nh / 2)), h - nh)
    return im.crop((0, y0, w, y0 + nh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", default="assets/img")
    a = ap.parse_args()
    os.makedirs(f"{a.out}/products", exist_ok=True)
    os.makedirs(f"{a.out}/brand", exist_ok=True)

    for slug, (fn, mode, focus, widths) in PRODUCTS.items():
        im = ImageOps.exif_transpose(Image.open(os.path.join(a.src, fn))).convert("RGB")
        im = to_ratio(im, mode, focus)
        for w in widths:
            out = im.resize((w, round(w / RATIO)), Image.LANCZOS)
            p = f"{a.out}/products/{slug}-{w}.webp"
            out.save(p, "WEBP", quality=80, method=6)
            print(p, out.size, os.path.getsize(p) // 1024, "KB")

    logo = Image.open(os.path.join(a.src, LOGO)).convert("RGB")
    for w in (96, 240):
        p = f"{a.out}/brand/logo-{w}.webp"
        logo.resize((w, w), Image.LANCZOS).save(p, "WEBP", quality=85, method=6)
        print(p, os.path.getsize(p) // 1024, "KB")
    logo.resize((32, 32), Image.LANCZOS).save(f"{a.out}/brand/favicon-32.png", optimize=True)
    logo.resize((180, 180), Image.LANCZOS).save(f"{a.out}/brand/apple-touch-icon.png", optimize=True)

    # imagem de compartilhamento (Open Graph) 1200x630
    canvas = Image.new("RGB", (1200, 630), edge_color(logo))
    canvas.paste(logo.resize((630, 630), Image.LANCZOS), (285, 0))
    p = f"{a.out}/brand/og-image.jpg"
    canvas.save(p, "JPEG", quality=84, optimize=True)
    print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
