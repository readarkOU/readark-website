#!/usr/bin/env python3
"""Language consistency check for readark.eu; scripts/deploy.sh runs it and stops the deploy when it fails.

Rule (Ömer, 10 Dec 2026): whichever language is selected, every page, legal pages included, is 100% in that language;
not a single word in another language. English pages live at the root, Turkish copies under tr/ (same names).

  python3 scripts/check_languages.py [--ref REF]   # check the files of a commit (default: the working tree)
  python3 scripts/check_languages.py --record      # check passes -> mark today's translations as confirmed

Checks, per page pair:
  1. every English page has its Turkish copy and the other way round; <html lang> is en / tr.
  2. no English left in Turkish pages (English function words: the, and, you, your, with...) and no Turkish in English
     pages (Turkish letters and function words), in visible text, alt / title / aria-label and meta descriptions.
     Proper names that are spelled the same everywhere go in PROPER; elements with their own lang attribute (the
     language switch) are skipped.
  3. stale translation: the English page's visible text changed since it was last confirmed, but the Turkish copy
     did not. If the Turkish really needs no change (e.g. an English typo fix), confirm with --record.
     Record: scripts/language-sync.json (not shipped: scripts/ is export-ignored).
Unlisted pages that exist in one language only (signature/, annealx/7j7aux/) are skipped.
The Atlas licensing pages (atlas.readark.eu) are checked in the Atlas repo (tools/site_dil_denetim.py, run by its deploy).
"""
import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORD = os.path.join("scripts", "language-sync.json")
SKIP = ("signature/", "annealx/7j7aux/")
PROPER = ["Ömer Karaoğlu", "Karaoğlu", "Ozan", "Karaokur OÜ", "OÜ", "Türkiye", "Türkçe"]
EN_WORDS = set("the and you your yours with this that these those from our ours please here which when what where "
               "were would should could about into only they their them".split())
TR_WORDS = set("ve bir bu için ile olarak değil çok sizin daha gibi kadar sonra şirket ama veya".split())
TR_LETTERS = re.compile(r"[çğıİşŞĞÇ]")


def files(ref):
    if ref:
        out = subprocess.run(["git", "-C", ROOT, "ls-tree", "-r", "--name-only", ref], capture_output=True, text=True,
                             check=True).stdout.split()
    else:
        # Hidden folders are skipped by their path inside the repo, not the absolute path: a checkout under a dot
        # folder (~/.readark/wt/...) used to skip every page and pass with 0 page pairs (15 Dec 2026).
        out = []
        for d, ds, fs in os.walk(ROOT):
            ds[:] = [x for x in ds if not x.startswith(".")]
            out += [os.path.relpath(os.path.join(d, f), ROOT) for f in fs]
    return sorted(p for p in out if p.endswith(".html") and not p.startswith(SKIP))


def read(ref, p):
    if ref:
        return subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{p}"], capture_output=True, text=True,
                              check=True).stdout
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def visible(s):
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    s = re.sub(r'(?is)<(a|span)\b[^>]*\blang="[a-z-]+"[^>]*>.*?</\1>', " ", s)   # language switch
    extra = re.findall(r'\b(?:alt|title|aria-label|placeholder)="([^"]*)"', s)
    extra += re.findall(r'<meta[^>]+(?:name|property)="(?:description|og:title|og:description|twitter:[a-z]+)"'
                        r'[^>]*content="([^"]*)"', s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s) + " " + " ".join(extra))
    s = re.sub(r"https?://\S+|\S+@\S+", " ", s)
    for name in sorted(PROPER, key=len, reverse=True):
        s = s.replace(name, " ")
    return re.sub(r"\s+", " ", s).strip()


def words(s):
    return re.findall(r"[^\W\d_]+", s)


def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def check(ref=None, record=None):
    errors, sync = [], {}
    fs = files(ref)
    if not fs:   # an empty check is not a pass
        errors.append("no pages found (wrong folder or ref?)")
    en = [p for p in fs if not p.startswith("tr/")]
    tr = [p for p in fs if p.startswith("tr/")]
    for p in en:
        if "tr/" + p not in tr:
            errors.append(f"{p}: no Turkish copy (tr/{p})")
    for p in tr:
        if p[3:] not in en:
            errors.append(f"{p}: no English page ({p[3:]})")
    for p in en:
        if "tr/" + p not in tr:
            continue
        e_src, t_src = read(ref, p), read(ref, "tr/" + p)
        for path, src, lang in ((p, e_src, "en"), ("tr/" + p, t_src, "tr")):
            m = re.search(r"<html[^>]*\blang=\"([a-z-]+)\"", src)
            if not m or m.group(1) != lang:
                errors.append(f"{path}: <html lang> should be {lang}")
        e_vis, t_vis = visible(e_src), visible(t_src)
        bad = sorted({w for w in words(t_vis) if w.lower() in EN_WORDS})
        if bad:
            errors.append(f"tr/{p}: English words in the Turkish page: {' '.join(bad[:12])}")
        bad = sorted({w for w in words(e_vis) if w.lower() in TR_WORDS or TR_LETTERS.search(w)})
        if bad:
            errors.append(f"{p}: Turkish words in the English page: {' '.join(bad[:12])}")
        sync[p] = [digest(e_vis), digest(t_vis)]
        old = (record or {}).get(p)
        if old and old[0] != sync[p][0] and old[1] == sync[p][1]:
            errors.append(f"tr/{p}: the English page changed since the Turkish copy was last confirmed, the Turkish did "
                          f"not (update it, or confirm with --record if it needs no change)")
    return errors, sync


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--ref", default="")
    a.add_argument("--record", action="store_true")
    o = a.parse_args(argv)
    try:
        with open(os.path.join(ROOT, RECORD), encoding="utf-8") as f:
            rec = json.load(f).get("pages", {})
    except (OSError, ValueError):
        rec = {}
    errors, sync = check(o.ref or None, rec)
    if errors:
        print("LANGUAGE CHECK FAILED: deploy stopped. Every page must be 100% in the selected language.")
        for e in errors:
            print("  -", e)
        return 1
    if o.record:
        with open(os.path.join(ROOT, RECORD), "w", encoding="utf-8") as f:
            json.dump({"_": "written by scripts/check_languages.py --record: page -> [English text digest, Turkish "
                            "text digest]. Do not edit by hand.", "pages": sync}, f, indent=1, sort_keys=True)
            f.write("\n")
        print("recorded:", RECORD)
    print(f"language check passed: {len(sync)} page pairs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
