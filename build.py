#!/usr/bin/env python3
"""Gera o site do RK Group (central + RK Drop + RK Country + RK Accessory + Grupo VIP + Método RK).

Uso:
    python build.py                                        # gera o site
    python build.py --site-url https://www.seudominio.com.br   # inclui canonical, Open Graph e sitemap

Somente biblioteca padrão do Python 3.8+. Edite os arquivos em data/ e rode de novo.
"""
import argparse
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

from rkbuild import content_pages, core, institutional  # noqa: E402
from rkbuild.commerce import Store  # noqa: E402


def bundle_css():
    for theme, files in core.THEME_CSS.items():
        parts = []
        for name in files:
            with open(os.path.join(HERE, "src", "css", f"{name}.css"), encoding="utf-8") as f:
                parts.append(f.read())
        core.write(f"assets/css/{theme}.css", "\n".join(parts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-url", default=core.GROUP.get("siteUrl", ""), help="ex.: https://www.seudominio.com.br (sem barra no final)")
    a = ap.parse_args()
    core.STATE["site_url"] = a.site_url.rstrip("/")

    stores = [Store("rk-drop"), Store("rk-country")]
    # regra de ouro: as operações não se misturam. Nenhum produto pode existir em duas lojas.
    seen = {}
    for s in stores:
        for p in s.products:
            if p["id"] in seen:
                raise SystemExit(f"produto '{p['id']}' aparece em {seen[p['id']]} e em {s.id}: as lojas não podem compartilhar produtos")
            seen[p["id"]] = s.id

    pages = {}
    pages.update(institutional.build_all())
    pages.update(content_pages.build_all())
    for s in stores:
        pages.update(s.build())
    for path, html in pages.items():
        core.write(path, html)
    bundle_css()

    base = core.STATE["site_url"]
    indexable = sorted(p for p in pages if p != "404.html" and not p.endswith("carrinho.html"))
    if base:
        today = datetime.date.today().isoformat()
        urls = "".join(f"  <url><loc>{core.e(core.abs_url(p))}</loc><lastmod>{today}</lastmod></url>\n" for p in indexable)
        core.write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")
        core.write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /rk-drop/carrinho.html\nDisallow: /rk-country/carrinho.html\n\nSitemap: {base}/sitemap.xml\n")
    else:
        sm = os.path.join(HERE, "sitemap.xml")
        if os.path.exists(sm):
            os.remove(sm)
        core.write("robots.txt", "User-agent: *\nAllow: /\nDisallow: /rk-drop/carrinho.html\nDisallow: /rk-country/carrinho.html\n")
    core.write("_headers", "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
                           "  X-Frame-Options: DENY\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
                           "/assets/*\n  Cache-Control: public, max-age=604800\n")
    logo = "oficial" if core.logo_meta().get("oficial") else "PROVISÓRIA (aguardando a logo oficial)"
    print(f"OK: {len(pages)} páginas | logo: {logo} | SITE_URL={base or '(não definido)'}")


if __name__ == "__main__":
    main()
