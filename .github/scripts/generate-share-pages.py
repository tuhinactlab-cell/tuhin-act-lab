from pathlib import Path
from html import escape
from urllib.parse import quote
import re

ROOT = Path(".")
SITE = "https://tuhinactlab-cell.github.io/tuhin-act-lab"
POSTS = ROOT / "content" / "posts"
OUT = ROOT / "share"

def frontmatter(text):
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    data = {}
    for line in parts[1].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip("'").strip('"')
    return data

def plain_excerpt(markdown):
    text = markdown.split("---", 2)[-1]
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[#>*_|]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:220] or "HSC হিসাববিজ্ঞান — Tuhin-Act-lab"

for file in POSTS.glob("*.md"):
    raw = file.read_text(encoding="utf-8")
    meta = frontmatter(raw)
    title = meta.get("title") or file.stem
    category = meta.get("category", "")
    image = meta.get("image", "")
    description = plain_excerpt(raw)
    slug = file.stem
    url = f"{SITE}/share/{quote(slug)}/"
    image_url = ""
    if image:
        image_path = image if image.startswith("/") else "/" + image
        image_url = SITE + quote(image_path, safe="/")
    image_meta = f'<meta property="og:image" content="{escape(image_url, quote=True)}">\n<meta property="og:image:secure_url" content="{escape(image_url, quote=True)}">\n<meta name="twitter:image" content="{escape(image_url, quote=True)}">' if image_url else ""
    image_html = f'<img class="cover" src="{escape(image_url, quote=True)}" alt="{escape(title, quote=True)}">' if image_url else ""
    page = f'''<!doctype html>
<html lang="bn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Tuhin-Act-lab</title>
<meta name="description" content="{escape(description, quote=True)}">
<link rel="canonical" href="{escape(url, quote=True)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Tuhin-Act-lab">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(description, quote=True)}">
<meta property="og:url" content="{escape(url, quote=True)}">
{image_meta}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(title, quote=True)}">
<meta name="twitter:description" content="{escape(description, quote=True)}">
<style>
body{{font-family:Arial,'Noto Sans Bengali',sans-serif;max-width:850px;margin:30px auto;padding:0 18px;line-height:1.8;color:#1d3145;background:#f3f7fb}}
main{{background:white;padding:24px;border-radius:14px}}.cover{{width:100%;max-height:440px;object-fit:cover;border-radius:12px}}
a{{color:#1769aa}}.brand{{font-weight:bold;color:#102a43}}
</style>
</head>
<body><main>
<p class="brand">TUHIN-ACT-LAB</p>
{image_html}
<h1>{escape(title)}</h1>
<p>{escape(category)} | HSC হিসাববিজ্ঞান</p>
<p>{escape(description)}</p>
<p><a href="{SITE}/">মূল ওয়েবসাইটে ফিরে যাও</a></p>
</main></body></html>'''
    target = OUT / slug / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
