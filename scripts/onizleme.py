#!/usr/bin/env python3
"""Tek dosyalık önizleme: python3 scripts/onizleme.py [--ana] [ÇIKTI_KLASÖRÜ]
Varsayılan Atlas sayfaları (onizleme/atlas-sade); --ana şirket ana sayfası (onizleme/readark-ana).
Her sayfa tamamen kendi içinde yeterli tek HTML: stil, betik satır içi; font, görsel, ses data adresiyle gömülü.
Yanında assets klasörü gerekmez (Atlas belge görüntüleyicisi yalnızca tek dosya sunar)."""
import base64, mimetypes, re, sys
from pathlib import Path
kok = Path(__file__).resolve().parent.parent
ana = "--ana" in sys.argv
arg = [a for a in sys.argv[1:] if a != "--ana"]
cikti = Path(arg[0] if arg else Path.home() / "Library/Application Support/Atlas/onizleme" / ("readark-ana" if ana else "atlas-sade"))
sayfalar = {"index.html": "ana-en.html", "tr/index.html": "ana-tr.html"} if ana else {"products/atlas.html": "atlas-en.html", "tr/products/atlas.html": "atlas-tr.html",
            "products/atlas-pricing.html": "atlas-fiyatlar-en.html", "tr/products/atlas-pricing.html": "atlas-fiyatlar-tr.html"}
MIME = {".woff2": "font/woff2", ".m4a": "audio/mp4", ".jpg": "image/jpeg", ".png": "image/png"}
def veri(yol):
    p = kok / "assets" / yol
    return "data:%s;base64,%s" % (MIME.get(p.suffix) or mimetypes.guess_type(p.name)[0], base64.b64encode(p.read_bytes()).decode())
def dosya(yol):
    return (kok / "assets" / yol).read_text(encoding="utf-8")
def gom(m):  # "assets/x" ya da "/assets/x" yolunu data adresine çevir
    return m.group(1) + veri(m.group(2)) + m.group(3)
def yerel_font():  # style.css Google Fonts'u @import eder; önizlemede atlas.css'in yerel @font-face'leri yerine geçer
    return "\n".join(re.findall(r'@font-face \{.*?\}', dosya("atlas.css"), re.S))
def css_yaz(yol):
    c = re.sub(r'@import url\("https://fonts\.[^"]*"\);', lambda m: yerel_font(), dosya(yol))
    return re.sub(r'url\((["\']?)(?!data:|https?:)([^)"\']+\.woff2)\1\)', lambda m: 'url("%s")' % veri(m.group(2)), c)
cikti.mkdir(parents=True, exist_ok=True)
for ad in list(cikti.glob("*.html")): ad.unlink()
sorun = []
for kaynak, ad in sayfalar.items():
    s = (kok / kaynak).read_text(encoding="utf-8")
    s = re.sub(r'(["\'(])(?:/|(?:\.\./)+)assets/', r'\1assets/', s)  # /assets/ ve ../assets/ (tr sayfaları)
    # ön yükleme ipuçları gereksiz
    s = re.sub(r'\s*<link rel="preload"[^>]*>', '', s)
    s = re.sub(r'<link rel="stylesheet" href="assets/([^"?]+)(?:\?[^"]*)?">', lambda m: "<style>\n%s\n</style>" % css_yaz(m.group(1)), s)
    s = re.sub(r'<script src="assets/([^"?]+)"[^>]*></script>', lambda m: "<script>\n%s\n</script>" % dosya(m.group(1)).replace("</script", "<\\/script"), s)
    s = re.sub(r'((?:src|href|data-src)=")assets/([^"?#]+)(")', gom, s)
    s = s.replace('href="/pricing"', 'href="atlas-fiyatlar-en.html"').replace('href="/tr/pricing"', 'href="atlas-fiyatlar-tr.html"')
    if ana:
        s = s.replace('href="tr/"', 'href="ana-tr.html"').replace('href="../"', 'href="ana-en.html"').replace('href="/tr/"', 'href="ana-tr.html"').replace('href="/"', 'href="ana-en.html"')
    else:
        s = s.replace('href="/"', 'href="atlas-en.html"').replace('href="/tr/"', 'href="atlas-tr.html"')
    (cikti / ad).write_text(s, encoding="utf-8")
    sorun += [(ad, m) for m in re.findall(r'(?:src|href|data-src)="(?:\.?\.?/)*assets/[^"]*|url\((?!["\']?data:)[^)]*\)', s)]
    sorun += [(ad, m) for m in re.findall(r'https://fonts\.[a-z.]+[^"\')]*', s)]
print("yazıldı:", cikti, "| kalan dış bağ:", sorun or "yok")
sys.exit(1 if sorun else 0)
