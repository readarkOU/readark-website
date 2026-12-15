#!/usr/bin/env python3
"""Atlas sayfalarının dosyadan açılan önizlemesi: python3 scripts/onizleme.py [ÇIKTI_KLASÖRÜ]
Sayfaları ve assets/ klasörünü (font, görsel, ses, betik, stil) eksiksiz kopyalar, /assets/ yollarını göreli yapar."""
import re, shutil, sys
from pathlib import Path
kok = Path(__file__).resolve().parent.parent
cikti = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "Library/Application Support/Atlas/onizleme/atlas-sade")
sayfalar = {"products/atlas.html": "atlas-en.html", "tr/products/atlas.html": "atlas-tr.html",
            "products/atlas-pricing.html": "atlas-fiyatlar-en.html", "tr/products/atlas-pricing.html": "atlas-fiyatlar-tr.html"}
cikti.mkdir(parents=True, exist_ok=True)
shutil.copytree(kok / "assets", cikti / "assets", dirs_exist_ok=True)
for kaynak, ad in sayfalar.items():
    s = (kok / kaynak).read_text(encoding="utf-8")
    s = re.sub(r'(["\'(])/assets/', r'\1assets/', s)
    s = s.replace('href="/pricing"', 'href="atlas-fiyatlar-en.html"').replace('href="/tr/pricing"', 'href="atlas-fiyatlar-tr.html"')
    s = s.replace('href="/"', 'href="atlas-en.html"').replace('href="/tr/"', 'href="atlas-tr.html"')
    (cikti / ad).write_text(s, encoding="utf-8")
eksik = [m for ad in sayfalar.values() for m in re.findall(r'(?:src|href)="(assets/[^"?#]+)', (cikti / ad).read_text(encoding="utf-8")) if not (cikti / m).exists()]
print("yazıldı:", cikti, "| eksik varlık:", eksik or "yok")
sys.exit(1 if eksik else 0)
