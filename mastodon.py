import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser


class MastodonHTMLToText(HTMLParser):
    """將 Mastodon 的 HTML content 轉成純文字，保留換行並略過 quote-inline 備援區塊。"""

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        if self._skip_depth:
            if tag not in ("br", "hr", "img"):
                self._skip_depth += 1
            return

        attr_dict = dict(attrs)
        classes = (attr_dict.get("class") or "").split()
        # Mastodon 4.4+ 引用貼文時會附上 quote-inline 作為舊版相容連結，轉純文字時略過
        if "quote-inline" in classes:
            self._skip_depth = 1
            return

        if tag == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag: str):
        if self._skip_depth:
            self._skip_depth -= 1
            return

        if tag == "p":
            self.parts.append("\n\n")

    def handle_data(self, data: str):
        if not self._skip_depth:
            self.parts.append(data)

    def get_text(self) -> str:
        text = html.unescape("".join(self.parts))
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()


def html_to_text(content: str) -> str:
    parser = MastodonHTMLToText()
    parser.feed(content or "")
    return parser.get_text()


def fetch_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode("utf-8"))


def get_instance_base(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def extract_reply_url(
    instance: str,
    item: dict,
    resolve_reply: bool = True,
    cache: dict[str, str | None] | None = None,
) -> str | None:
    reply_id = item.get("in_reply_to_id")
    if not reply_id:
        return None

    # 1. 優先透過 API 查原貼文的真實 url（最準確，可避免跨站 ID 問題）
    if resolve_reply:
        if cache is not None and reply_id in cache:
            return cache[reply_id]
        try:
            parent = fetch_json(f"{instance}/api/v1/statuses/{reply_id}")
            parent_url = parent.get("url") or parent.get("uri")
        except (urllib.error.URLError, json.JSONDecodeError):
            parent_url = None
        if cache is not None:
            cache[reply_id] = parent_url
        if parent_url:
            return parent_url

    # 2. 備援：若原貼文查不到或關閉查詢，嘗試從 mentions 拼出網址（僅限同站帳號較準確）
    reply_account_id = item.get("in_reply_to_account_id")
    for m in item.get("mentions") or []:
        if m.get("id") == reply_account_id and m.get("url"):
            return f"{m['url'].rstrip('/')}/{reply_id}"

    return None


def extract_quote_url(target: dict) -> str | None:
    # 相容 Mastodon 4.4/4.5+ 的 quote 物件結構
    quote = target.get("quote") or {}
    quoted_status = quote.get("quoted_status") or {}
    if quoted_status:
        return quoted_status.get("url") or quoted_status.get("uri")
    return None


def extract_images(target: dict) -> list[str]:
    media = target.get("media_attachments") or []
    return [
        m["url"]
        for m in media
        if m.get("type") == "image" and m.get("url")
    ]


def process(url: str, resolve_reply: bool = True) -> list[dict]:
    data = fetch_json(url)
    instance = get_instance_base(url)
    reply_cache: dict[str, str | None] = {}

    results = []
    for item in data:
        reblog = item.get("reblog")
        is_repost = reblog is not None
        # 若為轉推（boost），內文/網址/圖片取自 reblog 內的原貼文
        target = reblog if is_repost else item

        reply_url = None if is_repost else extract_reply_url(
            instance, item, resolve_reply=resolve_reply, cache=reply_cache
        )
        quote_url = extract_quote_url(target)

        if is_repost:
            post_type = "repost"
        elif reply_url or item.get("in_reply_to_id"):
            post_type = "reply"
        elif quote_url:
            post_type = "quote"
        else:
            post_type = "post"

        results.append({
            "type": post_type,
            "time": item["created_at"],
            "url": target.get("url") or target.get("uri"),
            "text": html_to_text(target.get("content", "")),
            "reply_url": reply_url,
            "quote_url": quote_url,
            "images": extract_images(target),
        })

    return results


if __name__ == "__main__":
    print(
        json.dumps(
            process("https://g0v.social/api/v1/accounts/117802206751457001/statuses?limit=10"),
            ensure_ascii=False,
            indent=2,
        )
    )