#!/usr/bin/env python3
"""Atlas sayfalarının tek dosyalık önizlemesi: python3 scripts/onizleme.py [ÇIKTI_KLASÖRÜ]
Her sayfa tamamen kendi içinde yeterli tek HTML: stil, betik satır içi; font, görsel, ses data adresiyle gömülü.
Yanında assets klasörü gerekmez (Atlas belge görüntüleyicisi yalnızca tek dosya sunar)."""
import base64, mimetypes, re, sys
from pathlib import Path
kok = Path(__file__).resolve().parent.parent
cikti = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "Library/Application Support/Atlas/onizleme/atlas-sade")
sayfalar = {"products/atlas.html": "atlas-en.html", "tr/products/atlas.html": "atlas-tr.html",
            "products/atlas-pricing.html": "atlas-fiyatlar-en.html", "tr/products/atlas-pricing.html": "atlas-fiyatlar-tr.html"}
MIME = {".woff2": "font/woff2", ".m4a": "audio/mp4", ".jpg": "image/jpeg", ".png": "image/png"}
def veri(yol):
    p = kok / "assets" / yol
    return "data:%s;base64,%s" % (MIME.get(p.suffix) or mimetypes.guess_type(p.name)[0], base64.b64encode(p.read_bytes()).decode())
def dosya(yol):
    return (kok / "assets" / yol).read_text(encoding="utf-8")
def gom(m):  # "assets/x" ya da "/assets/x" yolunu data adresine çevir
    return m.group(1) + veri(m.group(2)) + m.group(3)
def css_yaz(yol):
    c = dosya(yol)
    return re.sub(r'url\((["\']?)(?!data:|https?:)([^)"\']+\.woff2)\1\)', lambda m: 'url("%s")' % veri(m.group(2)), c)
cikti.mkdir(parents=True, exist_ok=True)
for ad in list(cikti.glob("*.html")): ad.unlink()
sorun = []
for kaynak, ad in sayfalar.items():
    s = (kok / kaynak).read_text(encoding="utf-8")
    s = re.sub(r'(["\'(])/assets/', r'\1assets/', s)
    # ön yükleme ipuçları gereksiz
    s = re.sub(r'\s*<link rel="preload"[^>]*>', '', s)
    s = re.sub(r'<link rel="stylesheet" href="assets/([^"?]+)(?:\?[^"]*)?">', lambda m: "<style>\n%s\n</style>" % css_yaz(m.group(1)), s)
    s = re.sub(r'<script src="assets/([^"?]+)"[^>]*></script>', lambda m: "<script>\n%s\n</script>" % dosya(m.group(1)).replace("</script", "<\\/script"), s)
    s = re.sub(r'((?:src|href|data-src)=")assets/([^"?#]+)(")', gom, s)
    s = s.replace('href="/pricing"', 'href="atlas-fiyatlar-en.html"').replace('href="/tr/pricing"', 'href="atlas-fiyatlar-tr.html"')
    s = s.replace('href="/"', 'href="atlas-en.html"').replace('href="/tr/"', 'href="atlas-tr.html"')
    (cikti / ad).write_text(s, encoding="utf-8")
    sorun += [(ad, m) for m in re.findall(r'(?:src|href|data-src)="(?:\.?/)?assets/[^"]*|url\((?!["\']?data:)[^)]*\)', s)]
    sorun += [(ad, m) for m in re.findall(r'https://fonts\.[a-z.]+[^"\')]*', s)]
print("yazıldı:", cikti, "| kalan dış bağ:", sorun or "yok")
sys.exit(1 if sorun else 0)
