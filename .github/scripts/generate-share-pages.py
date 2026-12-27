from pathlib import Path
from html import escape
from urllib.parse import quote
import re
import json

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

def inline_markdown(value):
    value = escape(value, quote=False)
    value = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<img src="\2" alt="\1" class="post-image">', value)
    value = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2" rel="noopener noreferrer">\1</a>', value)
    value = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', value)
    value = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', value)
    value = re.sub(r'`([^`]+)`', r'<code>\1</code>', value)
    return value

def markdown_to_html(markdown):
    lines = markdown.splitlines()
    output = []
    paragraph = []
    list_type = None
    in_table = False

    def flush_paragraph():
        if paragraph:
            output.append('<p>' + '<br>'.join(inline_markdown(x) for x in paragraph) + '</p>')
            paragraph.clear()

    def close_list():
        nonlocal list_type
        if list_type:
            output.append(f'</{list_type}>')
            list_type = None

    def close_table():
        nonlocal in_table
        if in_table:
            output.append('</tbody></table>')
            in_table = False

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            flush_paragraph()
            close_list()
            close_table()
            i += 1
            continue

        if line.startswith('|') and '|' in line[1:]:
            flush_paragraph()
            close_list()
            cells = [c.strip() for c in line.strip('|').split('|')]
            if i + 1 < len(lines) and re.match(r'^\s*\|?\s*:?-{3,}', lines[i+1]):
                output.append('<table><thead><tr>' + ''.join('<th>' + inline_markdown(c) + '</th>' for c in cells) + '</tr></thead><tbody>')
                in_table = True
                i += 2
                while i < len(lines) and lines[i].strip().startswith('|'):
                    row = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                    output.append('<tr>' + ''.join('<td>' + inline_markdown(c) + '</td>' for c in row) + '</tr>')
                    i += 1
                close_table()
                continue

        heading = re.match(r'^(#{1,6})\s+(.+)$', line)
        if heading:
            flush_paragraph(); close_list(); close_table()
            level = len(heading.group(1))
            output.append(f'<h{level}>{inline_markdown(heading.group(2))}</h{level}>')
            i += 1
            continue

        if re.match(r'^[-*_]{3,}$', line):
            flush_paragraph(); close_list(); close_table()
            output.append('<hr>')
            i += 1
            continue

        item = re.match(r'^[-*+]\s+(.+)$', line)
        numbered = re.match(r'^\d+[.)]\s+(.+)$', line)
        if item or numbered:
            flush_paragraph(); close_table()
            wanted = 'ul' if item else 'ol'
            if list_type != wanted:
                close_list()
                output.append(f'<{wanted}>')
                list_type = wanted
            output.append('<li>' + inline_markdown((item or numbered).group(1)) + '</li>')
            i += 1
            continue

        if line.startswith('>'):
            flush_paragraph(); close_list(); close_table()
            output.append('<blockquote>' + inline_markdown(line.lstrip('> ').strip()) + '</blockquote>')
            i += 1
            continue

        close_list()
        close_table()
        paragraph.append(line)
        i += 1

    flush_paragraph()
    close_list()
    close_table()
    return '\n'.join(output)

def plain_excerpt(markdown):
    body = markdown.split("---", 2)[-1]
    text = re.sub(r"!?\[[^\]]*\]\([^)]*\)", "", body)
    text = re.sub(r"[#>*_|]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:220] or "HSC হিসাববিজ্ঞান — Tuhin-Act-lab"


def sync_posts_json():
    json_path = ROOT / "posts.json"
    try:
        existing = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else []
    except (json.JSONDecodeError, OSError):
        existing = []

    by_slug = {post.get("slug"): post for post in existing if post.get("slug")}
    for file in POSTS.glob("*.md"):
        raw = file.read_text(encoding="utf-8")
        parts = raw.split("---", 2)
        meta = frontmatter(raw)
        body = parts[2].strip() if len(parts) > 2 else raw
        slug = file.stem
        by_slug[slug] = {
            "title": meta.get("title") or slug,
            "date": meta.get("date", ""),
            "category": meta.get("category", ""),
            "image": meta.get("image", ""),
            "slug": slug,
            "body": body
        }

    posts = sorted(by_slug.values(), key=lambda post: post.get("date", ""), reverse=True)
    json_path.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")

sync_posts_json()

for file in POSTS.glob("*.md"):
    raw = file.read_text(encoding="utf-8")
    parts = raw.split("---", 2)
    meta = frontmatter(raw)
    markdown = parts[2].strip() if len(parts) > 2 else raw
    title = meta.get("title") or file.stem
    category = meta.get("category", "")
    image = meta.get("image", "")
    description = plain_excerpt(raw)
    slug = file.stem
    url = f"{SITE}/share/{quote(slug)}/"
    image_url = ""
    if image:
        if image.startswith("http://") or image.startswith("https://"):
            image_url = image
        else:
            image_path = image if image.startswith("/") else "/" + image
            image_url = SITE + quote(image_path, safe="/")
    image_meta = f'<meta property="og:image" content="{escape(image_url, quote=True)}">\n<meta property="og:image:secure_url" content="{escape(image_url, quote=True)}">\n<meta name="twitter:image" content="{escape(image_url, quote=True)}">' if image_url else ""
    image_html = f'<img class="cover" src="{escape(image_url, quote=True)}" alt="{escape(title, quote=True)}">' if image_url else ""
    body_html = markdown_to_html(markdown)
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
body{{font-family:Arial,'Noto Sans Bengali',sans-serif;max-width:850px;margin:30px auto;padding:0 18px;line-height:1.85;color:#1d3145;background:#f3f7fb}}
main{{background:white;padding:clamp(18px,4vw,32px);border-radius:14px;box-shadow:0 6px 24px #102a4310}}
.cover{{width:100%;max-height:440px;object-fit:cover;border-radius:12px}}
a{{color:#1769aa}}.brand{{font-weight:bold;color:#102a43}}h1,h2,h3{{line-height:1.4;color:#102a43}}
table{{width:100%;border-collapse:collapse;display:block;overflow-x:auto;margin:16px 0}}
th,td{{border:1px solid #d9e3ec;padding:9px;text-align:left;white-space:normal}}
th{{background:#edf5fa}}blockquote{{border-left:4px solid #0e9f91;margin:16px 0;padding:8px 16px;background:#f1faf8}}
.post-image{{max-width:100%;height:auto;border-radius:10px}}li{{margin:6px 0}}code{{background:#edf2f7;padding:2px 5px;border-radius:4px}}
</style>
</head>
<body><main>
<p class="brand">TUHIN-ACT-LAB</p>
{image_html}
<h1>{escape(title)}</h1>
<p>{escape(category)} | HSC হিসাববিজ্ঞান</p>
{body_html}
<hr>
<p><a href="{SITE}/">মূল ওয়েবসাইটে ফিরে যাও</a></p>
</main></body></html>'''
    target = OUT / slug / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
