"""Moomin SEC 53-Source Cyber & AI News Feed Bot for Telegram + LangMind."""

from __future__ import annotations

import argparse
import calendar
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import html
import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import feedparser
import requests

BASE_DIR = Path(__file__).resolve().parent
SOURCES_PATH = BASE_DIR / "sources.json"
CACHE_PATH = BASE_DIR / "sent_cache.json"

BKK_TZ = timezone(timedelta(hours=7))
USER_AGENT = (
    "Mozilla/5.0 (compatible; MoominSECBot/2.0; +https://t.me/MoominSECbot)"
)
REQUEST_TIMEOUT = 12
MAX_CACHE_ITEMS = 3000
MAX_TELEGRAM_CHARS = 3800


@dataclass
class NewsItem:
    key: str
    source_id: int
    source_name: str
    group: str  # "green" or "blue"
    title: str
    link: str
    published_ts: float


def item_key(link: str, title: str) -> str:
    raw = (link.strip() or title.strip()).encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:24]


def parse_entry_timestamp(entry: Any) -> float:
    for field in ("published_parsed", "updated_parsed", "created_parsed"):
        parsed = entry.get(field)
        if parsed:
            try:
                return float(calendar.timegm(parsed))
            except (TypeError, ValueError, OverflowError):
                pass
    return 0.0


def translate_zh_to_th(text: str) -> str:
    """Best-effort Chinese-to-Thai title translation via MyMemory."""
    if not text.strip():
        return text
    try:
        resp = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text[:400], "langpair": "zh|th"},
            timeout=6,
        )
        if resp.ok:
            translated = (
                resp.json().get("responseData", {}).get("translatedText", "").strip()
            )
            if translated:
                return f"{translated} ({text})"
    except requests.RequestException:
        pass
    return text


def fetch_rss_source(source: dict[str, Any]) -> list[NewsItem]:
    resp = requests.get(
        source["feed_url"],
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    parsed = feedparser.parse(resp.content)
    items: list[NewsItem] = []
    for entry in parsed.entries[:8]:
        title = (entry.get("title") or "").strip()
        link = (entry.get("link") or source["web_url"]).strip()
        if not title or not link:
            continue
        items.append(
            NewsItem(
                key=item_key(link, title),
                source_id=source["id"],
                source_name=source["name"],
                group=source["group"],
                title=title,
                link=link,
                published_ts=parse_entry_timestamp(entry),
            )
        )
    return items


def fetch_cisa_kev(source: dict[str, Any]) -> list[NewsItem]:
    resp = requests.get(
        source["feed_url"],
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    vulns = resp.json().get("vulnerabilities", [])
    vulns_sorted = sorted(
        vulns, key=lambda v: v.get("dateAdded", ""), reverse=True
    )[:8]
    items: list[NewsItem] = []
    for v in vulns_sorted:
        cve = v.get("cveID", "").strip()
        vendor = v.get("vendorProject", "").strip()
        product = v.get("product", "").strip()
        name = v.get("vulnerabilityName", "").strip()
        date_added = v.get("dateAdded", "")
        ts = 0.0
        if date_added:
            try:
                ts = datetime.strptime(date_added, "%Y-%m-%d").replace(
                    tzinfo=timezone.utc
                ).timestamp()
            except ValueError:
                pass
        title = f"[KEV] {cve} — {vendor} {product}: {name}".strip()
        link = f"https://nvd.nist.gov/vuln/detail/{cve}" if cve else source["web_url"]
        items.append(
            NewsItem(
                key=item_key(link, title),
                source_id=source["id"],
                source_name=source["name"],
                group=source["group"],
                title=title,
                link=link,
                published_ts=ts,
            )
        )
    return items


def fetch_html_links(source: dict[str, Any]) -> list[NewsItem]:
    resp = requests.get(
        source["feed_url"],
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    pattern = source.get("link_pattern", "")
    base_host = urlparse(source["web_url"]).netloc
    items: list[NewsItem] = []
    seen_urls: set[str] = set()

    for tag in soup.find_all("a", href=True):
        href = urljoin(source["web_url"], tag["href"].strip())
        parsed_url = urlparse(href)
        if parsed_url.scheme not in ("http", "https"):
            continue
        if pattern and pattern not in href:
            continue
        if base_host and base_host not in parsed_url.netloc:
            continue
        clean_url = href.split("#")[0]
        if clean_url.rstrip("/") == source["web_url"].rstrip("/"):
            continue
        if clean_url in seen_urls:
            continue
        text = " ".join(tag.get_text(" ", strip=True).split())
        if len(text) < 12:
            continue
        seen_urls.add(clean_url)
        if source.get("translate_zh_th"):
            text = translate_zh_to_th(text)
        items.append(
            NewsItem(
                key=item_key(clean_url, text),
                source_id=source["id"],
                source_name=source["name"],
                group=source["group"],
                title=text[:180],
                link=clean_url,
                published_ts=0.0,
            )
        )
        if len(items) >= 5:
            break
    return items


def fetch_source(source: dict[str, Any]) -> tuple[int, str, list[NewsItem], str | None]:
    src_type = source.get("type", "rss")
    try:
        if src_type == "json_cisa":
            return source["id"], source["name"], fetch_cisa_kev(source), None
        if src_type == "html_links":
            return source["id"], source["name"], fetch_html_links(source), None
        return source["id"], source["name"], fetch_rss_source(source), None
    except Exception as exc:  # noqa: BLE001
        return source["id"], source["name"], [], str(exc)


def load_cache() -> list[str]:
    if not CACHE_PATH.exists():
        return []
    try:
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        seen = data.get("seen", [])
        return [str(x) for x in seen]
    except (json.JSONDecodeError, OSError):
        return []


def save_cache(seen_list: list[str]) -> None:
    trimmed = seen_list[-MAX_CACHE_ITEMS:]
    CACHE_PATH.write_text(
        json.dumps({"seen": trimmed}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def select_items_to_post(
    fresh_items: list[NewsItem], max_posts: int
) -> list[NewsItem]:
    """Balance newest items between Green and Blue groups."""
    sorted_items = sorted(
        fresh_items,
        key=lambda x: (x.published_ts, -x.source_id),
        reverse=True,
    )
    greens = [i for i in sorted_items if i.group == "green"]
    blues = [i for i in sorted_items if i.group == "blue"]

    half = max(1, max_posts // 2)
    selected: list[NewsItem] = []
    selected.extend(greens[:half])
    selected.extend(blues[: max_posts - len(selected)])

    if len(selected) < max_posts:
        chosen_keys = {i.key for i in selected}
        for item in sorted_items:
            if item.key not in chosen_keys:
                selected.append(item)
                chosen_keys.add(item.key)
            if len(selected) >= max_posts:
                break
    return selected


def format_telegram_messages(items: list[NewsItem]) -> list[str]:
    now_str = datetime.now(BKK_TZ).strftime("%d/%m/%Y %H:%M น.")
    greens = [i for i in items if i.group == "green"]
    blues = [i for i in items if i.group == "blue"]

    lines: list[str] = [
        f"🛡️ <b>Moomin SEC Cyber &amp; AI Feed</b>",
        f"🕒 รอบอัปเดต: {html.escape(now_str)}",
        "",
    ]

    if greens:
        lines.append("🟢 <b>สาย AI &amp; Cyber ทั่วไป</b>")
        for item in greens:
            safe_src = html.escape(item.source_name)
            safe_title = html.escape(item.title)
            safe_url = html.escape(item.link, quote=True)
            lines.append(
                f"• <b>[{safe_src}]</b> <a href=\"{safe_url}\">{safe_title}</a>"
            )
        lines.append("")

    if blues:
        lines.append("🔵 <b>สายป้องกัน &amp; โครงสร้างระบบ (Blue Team)</b>")
        for item in blues:
            safe_src = html.escape(item.source_name)
            safe_title = html.escape(item.title)
            safe_url = html.escape(item.link, quote=True)
            lines.append(
                f"• <b>[{safe_src}]</b> <a href=\"{safe_url}\">{safe_title}</a>"
            )
        lines.append("")

    lines.append("💬 สงสัยข่าวไหน ถามต่อแบบ Dot-to-Dot ได้ที่ @MoominSECbot")

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for line in lines:
        add_len = len(line) + 1
        if current and current_len + add_len > MAX_TELEGRAM_CHARS:
            chunks.append("\n".join(current))
            current = [line]
            current_len = add_len
        else:
            current.append(line)
            current_len += add_len
    if current:
        chunks.append("\n".join(current))
    return chunks


def send_telegram_messages(
    token: str, chat_id: str, messages: list[str]
) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for msg in messages:
        resp = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": msg,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=15,
        )
        if not resp.ok:
            raise RuntimeError(
                f"Telegram API error {resp.status_code}: {resp.text}"
            )


def notify_langmind_webhook(webhook_url: str, items: list[NewsItem]) -> None:
    payload = {
        "source": "moomin-sec-rss-53",
        "timestamp": datetime.now(BKK_TZ).isoformat(),
        "count": len(items),
        "items": [
            {
                "source_id": i.source_id,
                "source_name": i.source_name,
                "group": i.group,
                "title": i.title,
                "link": i.link,
            }
            for i in items
        ],
    }
    try:
        resp = requests.post(webhook_url, json=payload, timeout=15)
        print(f"[LangMind Webhook] status={resp.status_code}")
    except requests.RequestException as exc:
        print(f"[LangMind Webhook] warning: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch 53 Cyber & AI feeds and post new items to Telegram."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and preview without sending to Telegram or updating cache.",
    )
    args = parser.parse_args()

    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    seen_list = load_cache()
    seen_set = set(seen_list)
    is_cold_start = len(seen_list) == 0

    max_posts = int(os.environ.get("MAX_POSTS_PER_RUN", "8"))
    if is_cold_start:
        max_posts = min(max_posts, 6)

    all_items: list[NewsItem] = []
    ok_sources = 0
    failed_sources: list[str] = []

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(fetch_source, src) for src in sources]
        for future in as_completed(futures):
            src_id, src_name, items, err = future.result()
            if err:
                failed_sources.append(f"#{src_id} {src_name}: {err}")
            else:
                ok_sources += 1
                all_items.extend(items)

    print(
        f"Fetched {len(all_items)} items from {ok_sources}/{len(sources)} sources."
    )
    if failed_sources:
        print(f"Skipped {len(failed_sources)} unreachable sources:")
        for line in failed_sources[:15]:
            print(f"  - {line}")

    deduped_fresh: list[NewsItem] = []
    batch_keys: set[str] = set()
    for item in all_items:
        if item.key in seen_set or item.key in batch_keys:
            continue
        batch_keys.add(item.key)
        deduped_fresh.append(item)

    print(f"New unseen items found: {len(deduped_fresh)}")
    if not deduped_fresh:
        print("No new items to post this cycle.")
        return 0

    selected = select_items_to_post(deduped_fresh, max_posts=max_posts)
    messages = format_telegram_messages(selected)

    if args.dry_run:
        print("\n--- DRY RUN TELEGRAM PREVIEW ---")
        for m in messages:
            print(m)
            print("--------------------------------")
        return 0

    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "@SnufminRobot").strip()
    if not bot_token:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN environment variable.")

    send_telegram_messages(bot_token, chat_id, messages)
    print(f"Posted {len(selected)} items to Telegram ({chat_id}).")

    webhook_url = os.environ.get("LANGMIND_WEBHOOK_URL", "").strip()
    if webhook_url:
        notify_langmind_webhook(webhook_url, selected)

    # On cold start, seed all currently fetched items so backlog does not flood next run.
    keys_to_save = (
        [i.key for i in deduped_fresh]
        if is_cold_start
        else [i.key for i in selected]
    )
    for k in keys_to_save:
        if k not in seen_set:
            seen_list.append(k)
            seen_set.add(k)
    save_cache(seen_list)
    print(f"Updated cache ({len(seen_list)} total tracked items).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
