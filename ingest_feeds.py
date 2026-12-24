"""
Cybersecurity Threat & News Feed Aggregator (EN & FR)
-----------------------------------------------------
Reads data/tier_a_rss.csv (55 RSS/Atom sources) + CISA KEV JSON catalog,
deduplicates, normalizes, and generates:
  - docs/feed.json (machine-readable archive)
  - docs/feed.opml (importable into any RSS reader)
  - digests/YYYY-MM-DD-en.md & digests/YYYY-MM-DD-fr.md
  - PROFILE_SNIPPET.md (AI-themed color-coded badges grouped by Category)
  - Injects PROFILE_SNIPPET.md into README.md between <!-- FEED:START --> and <!-- FEED:END -->
"""

import csv
import html
import json
import os
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from xml.etree.ElementTree import Element, SubElement, tostring

import feedparser

CATEGORY_THEME = {
    "Government & standards": {"color": "0F172A", "label_color": "0F766E"},
    "Microsoft ecosystem": {"color": "0284C7", "label_color": "0F172A"},
    "News & awareness": {"color": "0F766E", "label_color": "1E293B"},
    "Threat intel & research": {"color": "4338CA", "label_color": "0F172A"},
    "Institutions (FR)": {"color": "1E3A8A", "label_color": "0F172A"},
    "Media (FR)": {"color": "0369A1", "label_color": "1E293B"},
    "Vendor research (FR)": {"color": "3730A3", "label_color": "0F172A"},
    "Community & forums": {"color": "334155", "label_color": "0F172A"},
    "Podcasts": {"color": "475569", "label_color": "0F172A"},
}
DEFAULT_THEME = {"color": "0F766E", "label_color": "0F172A"}

SOURCES_CSV = "data/tier_a_rss.csv"
CISA_KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
MAX_ITEMS_PER_FEED = 3
REQUEST_TIMEOUT = 12
USER_AGENT = "CyberSecFeedBot/1.0 (+https://github.com/manjhimeghnath)"

def load_tier_a_sources(path):
    sources = []
    if not os.path.exists(path):
        print(f"[WARN] {path} not found.")
        return sources
    with open(path, mode="r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            feed_url = (row.get("RSS / Atom feed") or "").strip()
            if feed_url.startswith("http"):
                sources.append(row)
    return sources

def fetch_rss_items(source):
    url = source["RSS / Atom feed"].strip()
    items = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            raw = resp.read()
        parsed = feedparser.parse(raw)
        for entry in parsed.entries[:MAX_ITEMS_PER_FEED]:
            title = html.unescape((entry.get("title") or "Untitled").strip())
            link = (entry.get("link") or source.get("Website") or "").strip()
            published = (entry.get("published") or entry.get("updated") or "").strip()
            summary = html.unescape((entry.get("summary") or "").strip())
            items.append({
                "source": source["Resource"].strip(),
                "category": source.get("Category", "Other").strip(),
                "language": source.get("Language", "EN").strip().upper(),
                "priority": source.get("Priority", "Medium").strip(),
                "title": title,
                "url": link,
                "published": published,
                "summary": summary[:280],
            })
    except Exception as exc:
        print(f"[SKIP] {source['Resource']} ({url}): {exc}")
    return items

def fetch_cisa_kev(limit=5):
    items = []
    try:
        req = urllib.request.Request(CISA_KEV_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        vulns = data.get("vulnerabilities", [])
        vulns.sort(key=lambda v: v.get("dateAdded", ""), reverse=True)
        for v in vulns[:limit]:
            cve = v.get("cveID", "")
            name = v.get("vulnerabilityName", "")
            vendor = v.get("vendorProject", "")
            product = v.get("product", "")
            date_added = v.get("dateAdded", "")
            items.append({
                "source": "CISA Known Exploited Vulnerabilities",
                "category": "Government & standards",
                "language": "EN",
                "priority": "High",
                "title": f"{cve}: {name} ({vendor} {product})",
                "url": f"https://nvd.nist.gov/vuln/detail/{cve}",
                "published": date_added,
                "summary": (v.get("shortDescription") or "")[:280],
            })
    except Exception as exc:
        print(f"[SKIP] CISA KEV JSON: {exc}")
    return items

def deduplicate(items):
    seen = set()
    out = []
    for item in items:
        key = item["url"].lower().strip() or item["title"].lower().strip()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out

def export_opml(sources, out_path="docs/feed.opml"):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    opml = Element("opml", version="2.0")
    head = SubElement(opml, "head")
    SubElement(head, "title").text = "Cybersecurity Threat & Breach Feeds (EN / FR)"
    body = SubElement(opml, "body")
    grouped = defaultdict(list)
    for s in sources:
        grouped[s.get("Category", "Other")].append(s)
    for cat, rows in sorted(grouped.items()):
        cat_node = SubElement(body, "outline", text=cat, title=cat)
        for r in rows:
            SubElement(
                cat_node, "outline", type="rss",
                text=r["Resource"], title=r["Resource"],
                xmlUrl=r["RSS / Atom feed"], htmlUrl=r.get("Website", ""),
            )
    header = b'<?xml version="1.0" encoding="UTF-8"?>' + b"\n"
    with open(out_path, "wb") as f:
        f.write(header + tostring(opml, encoding="utf-8"))

def build_badge_url(text, bg_hex, label_hex="0F172A"):
    safe = text.replace("-", "--").replace("_", "__").replace(" ", "%20").replace("&", "%26")
    return f"https://img.shields.io/badge/{safe}-{bg_hex}?style=for-the-badge&labelColor={label_hex}"

def render_profile_snippet(items):
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    grouped = defaultdict(list)
    for it in items:
        grouped[it["category"]].append(it)
    lines = [
        "<div align=\"center\">",
        "  <img src=\"https://img.shields.io/badge/LIVE%20THREAT%20%26%20CYBER%20BREACH%20FEED-0F766E?style=for-the-badge&labelColor=0F172A\" alt=\"Live Threat Feed\" />",
        f"  <p><sub>Last updated automatically: <b>{now_str}</b> &bull; Bilingual EN / FR &bull; Curated via GitHub Actions</sub></p>",
        "</div>",
        "",
    ]
    preferred_order = [
        "Government & standards", "Microsoft ecosystem", "Threat intel & research",
        "News & awareness", "Institutions (FR)", "Media (FR)", "Vendor research (FR)",
        "Community & forums", "Podcasts",
    ]
    all_cats = preferred_order + [c for c in sorted(grouped.keys()) if c not in preferred_order]
    for cat in all_cats:
        cat_items = grouped.get(cat, [])
        if not cat_items:
            continue
        theme = CATEGORY_THEME.get(cat, DEFAULT_THEME)
        badge = build_badge_url(cat, theme["color"], theme["label_color"])
        lines.append(f"### ![{cat}]({badge})")
        lines.append("")
        lines.append("| Lang | Priority | Headline | Source |")
        lines.append("| :---: | :---: | :--- | :--- |")
        for it in cat_items[:5]:
            lang = it["language"]
            prio = it["priority"]
            title = it["title"].replace("|", "\\|")
            url = it["url"]
            src = it["source"].replace("|", "\\|")
            prio_icon = "🔴" if prio == "High" else ("🟠" if prio == "Medium" else "⚪")
            lines.append(f"| `{lang}` | {prio_icon} {prio} | [{title}]({url}) | {src} |")
        lines.append("")
    return "\n".join(lines)

def write_digests(items):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    os.makedirs("digests", exist_ok=True)
    for lang in ("EN", "FR"):
        lang_items = [i for i in items if i["language"] == lang]
        path = f"digests/{today}-{lang.lower()}.md"
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Cybersecurity Threat Digest ({lang}) — {today}\n\n")
            for it in lang_items:
                f.write(f"- **[{it['source']}]** [{it['title']}]({it['url']})  \n")
                if it["published"]:
                    f.write(f"  <sub>{it['published']} | Priority: {it['priority']} | Category: {it['category']}</sub>\n")

def inject_into_readme(snippet, readme_path="README.md"):
    start_marker = "<!-- FEED:START -->"
    end_marker = "<!-- FEED:END -->"
    if not os.path.exists(readme_path):
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(f"# Cybersecurity Threat & News Hub\n\n{start_marker}\n{snippet}\n{end_marker}\n")
        return
    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()
    if start_marker in content and end_marker in content:
        before = content.split(start_marker)[0]
        after = content.split(end_marker)[1]
        new_content = f"{before}{start_marker}\n{snippet}\n{end_marker}{after}"
    else:
        new_content = f"{content}\n\n{start_marker}\n{snippet}\n{end_marker}\n"
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(new_content)

def main():
    sources = load_tier_a_sources(SOURCES_CSV)
    print(f"[INFO] Loaded {len(sources)} Tier A RSS/Atom sources.")
    all_items = []
    for s in sources:
        all_items.extend(fetch_rss_items(s))
    all_items.extend(fetch_cisa_kev(limit=5))
    all_items = deduplicate(all_items)
    print(f"[INFO] Collected {len(all_items)} unique items.")
    os.makedirs("docs", exist_ok=True)
    with open("docs/feed.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": datetime.now(timezone.utc).isoformat(), "count": len(all_items), "items": all_items}, f, indent=2, ensure_ascii=False)
    export_opml(sources, "docs/feed.opml")
    write_digests(all_items)
    snippet = render_profile_snippet(all_items)
    with open("PROFILE_SNIPPET.md", "w", encoding="utf-8") as f:
        f.write(snippet)
    inject_into_readme(snippet, "README.md")
    print("[DONE] Generated docs/feed.json, docs/feed.opml, digests/, PROFILE_SNIPPET.md, and updated README.md.")

if __name__ == "__main__":
    main()