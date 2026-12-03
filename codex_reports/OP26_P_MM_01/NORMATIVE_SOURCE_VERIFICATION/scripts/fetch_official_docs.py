#!/usr/bin/env python3
"""Fetch official metadata and PDF/Word attachments from docs.eaeunion.org."""
import hashlib
import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OUT_DIR = Path("codex_reports/OP26_P_MM_01/NORMATIVE_SOURCE_VERIFICATION/official_downloads")
OUT_DIR.mkdir(parents=True, exist_ok=True)

DOCS = [
    ("DOC-TREATY-EAEU-2014", "https://docs.eaeunion.org/documents/236/8429/"),
    ("DOC-EEC-COL-2015-005", "https://docs.eaeunion.org/documents/292/4147/"),
    ("DOC-EEC-COL-2015-125", "https://docs.eaeunion.org/documents/292/1849/"),
    ("DOC-EEC-COL-2016-122", "https://docs.eaeunion.org/documents/305/2529/"),
    ("DOC-EEC-CNC-2016-078", "https://docs.eaeunion.org/documents/306/2601/"),
    ("DOC-EEC-CNC-2016-084", "https://docs.eaeunion.org/documents/306/2591/"),
    ("DOC-EEC-COL-2017-079", "https://docs.eaeunion.org/documents/315/3043/"),
    ("DOC-EEC-COL-2022-067", "https://docs.eaeunion.org/documents/399/6612/"),
    ("DOC-EEC-COL-2022-068", "https://docs.eaeunion.org/documents/399/6613/"),
    ("DOC-EEC-COL-2022-124", "https://docs.eaeunion.org/documents/399/6895/"),
    ("DOC-EEC-COL-2022-192", "https://docs.eaeunion.org/documents/399/7097/"),
    ("DOC-EEC-COL-2025-008", "https://docs.eaeunion.org/documents/446/9818/"),
    ("DOC-EEC-COL-2025-012", "https://docs.eaeunion.org/documents/446/9833/"),
    ("DOC-EEC-COL-2025-140", "https://docs.eaeunion.org/documents/446/10427/"),
    ("DOC-EEC-COL-2026-076", "https://docs.eaeunion.org/documents/463/10764/"),
    ("DOC-EEC-COL-2026-077", "https://docs.eaeunion.org/documents/463/10765/"),
]

# Core OP26 + technical core docs to download PDF/ZIP locally if not already in OFFICIAL_SOURCES_20261202
DOWNLOAD_IDS = {
    "DOC-EEC-COL-2015-005",
    "DOC-EEC-COL-2015-125",
    "DOC-EEC-COL-2016-122",
    "DOC-EEC-CNC-2016-084",
    "DOC-EEC-COL-2017-079",
    "DOC-EEC-COL-2022-068",
    "DOC-EEC-COL-2022-124",
    "DOC-EEC-COL-2022-192",
    "DOC-EEC-COL-2025-008",
    "DOC-EEC-COL-2025-012",
    "DOC-EEC-COL-2025-140",
    "DOC-EEC-COL-2026-076",
    "DOC-EEC-COL-2026-077",
}

def parse_page(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        status = r.status
        body = r.read().decode("utf-8", errors="ignore")
    t = re.search(r"<title>(.*?)</title>", body, re.S)
    title = re.sub(r"\s+", " ", html.unescape(t.group(1))).strip() if t else ""
    # Extract metadata table/cards
    # Look for label/value pairs in Detail page
    props = {}
    for m in re.finditer(
        r'<div[^>]*class="[^"]*DocDetail[^"]*__ItemTitle[^"]*"[^>]*>(.*?)</div>\s*'
        r'<div[^>]*class="[^"]*DocDetail[^"]*__ItemText[^"]*"[^>]*>(.*?)</div>',
        body, re.S
    ):
        k = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip()
        v = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(2)))).strip()
        props[k] = v
    # Fallback regex for metadata labels
    if not props:
        for label in ["Номер документа", "Дата принятия документа", "Дата опубликования", "Дата вступления в силу", "Статус документа", "Орган, принявший документ"]:
            m = re.search(re.escape(label) + r'\s*</div>\s*<div[^>]*>(.*?)</div>', body, re.S)
            if m:
                props[label] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(m.group(1)))).strip()
    # Extract Russian PDF and Word/ZIP links
    files = []
    seen_f = set()
    for href in re.findall(r'href="(/upload/[^"]+)"', body):
        if href in seen_f:
            continue
        seen_f.add(href)
        # skip non-Russian translations when obvious
        low = href.lower()
        if any(x in low for x in ["_arm.", "_kaz", "kaz.", "bel.", "kyr.", "rashenne", "voroshum", "кыр", "бел", "қаз", "հայ"]):
            continue
        files.append("https://docs.eaeunion.org" + href)
    return {"status": status, "title": title, "props": props, "files": files}

manifest = []
attempts = []

for doc_id, url in DOCS:
    ts = datetime.now(timezone.utc).isoformat()
    try:
        info = parse_page(url)
        attempts.append({
            "doc_id": doc_id,
            "url": url,
            "timestamp": ts,
            "http_status": info["status"],
            "outcome": "OK",
            "title": info["title"],
            "props": info["props"],
            "files": info["files"],
        })
        print(f"OK {doc_id}: {info['title'][:80]} | props={info['props']}")
        if doc_id in DOWNLOAD_IDS:
            doc_dir = OUT_DIR / doc_id
            doc_dir.mkdir(parents=True, exist_ok=True)
            for furl in info["files"]:
                if not (furl.endswith(".pdf") or furl.endswith(".zip") or furl.endswith(".docx") or furl.endswith(".doc")):
                    continue
                # Download Russian PDF and attachment ZIP (avoid duplicate docx if zip exists, or download main pdf + att.zip)
                fname = furl.split("/")[-1]
                # Skip duplicate non-rus docx if we already have pdf/att.zip
                if fname.endswith(".docx") and any(x.endswith(".pdf") for x in info["files"]):
                    if "_att" not in fname and "skachat" not in fname:
                        continue
                dest = doc_dir / fname
                ts_dl = datetime.now(timezone.utc).isoformat()
                try:
                    req = urllib.request.Request(furl, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        data = r.read()
                        http_st = r.status
                    dest.write_bytes(data)
                    sha = hashlib.sha256(data).hexdigest()
                    manifest.append({
                        "doc_id": doc_id,
                        "page_url": url,
                        "download_url": furl,
                        "local_path": str(dest),
                        "size_bytes": len(data),
                        "sha256": sha,
                        "retrieved_at": ts_dl,
                    })
                    attempts.append({
                        "doc_id": doc_id,
                        "url": furl,
                        "timestamp": ts_dl,
                        "http_status": http_st,
                        "outcome": "DOWNLOADED",
                        "sha256": sha,
                    })
                    print(f"  DL -> {dest} ({len(data)} bytes, {sha[:12]}...)")
                except Exception as e:
                    attempts.append({
                        "doc_id": doc_id,
                        "url": furl,
                        "timestamp": ts_dl,
                        "http_status": getattr(e, "code", "ERR"),
                        "outcome": f"ERROR: {e}",
                    })
    except Exception as e:
        attempts.append({
            "doc_id": doc_id,
            "url": url,
            "timestamp": ts,
            "http_status": getattr(e, "code", "ERR"),
            "outcome": f"ERROR: {e}",
        })
        print(f"ERR {doc_id}: {e}")

(OUT_DIR.parent / "official_metadata_raw.json").write_text(json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT_DIR.parent / "OFFICIAL_DOWNLOAD_MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nDone. Manifest entries: {len(manifest)}, Attempts: {len(attempts)}")
