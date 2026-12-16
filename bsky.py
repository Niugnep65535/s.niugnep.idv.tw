import json
import urllib.request

def at_uri_to_url(uri: str, handle: str | None = None) -> str:
    # uri 格式: at://did:plc:xxx/app.bsky.feed.post/3n3yxk32ovs2e
    parts = uri.removeprefix("at://").split("/")
    actor = handle or parts[0]
    rkey = parts[2]
    return f"https://bsky.app/profile/{actor}/post/{rkey}"

def extract_reply_url(item: dict) -> str | None:
    # 1. 優先從外層 reply.parent 拿（可取得乾淨的 handle）
    parent_view = (item.get("reply") or {}).get("parent") or {}
    if "uri" in parent_view:
        handle = (parent_view.get("author") or {}).get("handle")
        return at_uri_to_url(parent_view["uri"], handle)

    # 2. 備援：若原貼文已刪除/封鎖，外層可能沒有完整資訊，改從 record.reply 拿 uri
    parent_rec = (item["post"]["record"].get("reply") or {}).get("parent") or {}
    if "uri" in parent_rec:
        return at_uri_to_url(parent_rec["uri"])

    return None

def extract_quote_url(embed: dict | None) -> str | None:
    if not embed:
        return None
    embed_type = embed.get("$type")
    if embed_type == "app.bsky.embed.record#view":
        rec = embed.get("record") or {}
    elif embed_type == "app.bsky.embed.recordWithMedia#view":
        rec = (embed.get("record") or {}).get("record") or {}
    else:
        return None

    if "uri" in rec:
        handle = (rec.get("author") or {}).get("handle")
        return at_uri_to_url(rec["uri"], handle)
    return None

def extract_images(embed: dict | None) -> list[str]:
    if not embed:
        return []
    imgs = embed.get("images") or (embed.get("media") or {}).get("images") or []
    return [img["fullsize"] for img in imgs if "fullsize" in img]

def process(url):
    with urllib.request.urlopen(url) as res:
        data = json.loads(res.read().decode("utf-8"))

    results = []
    for item in data.get("feed", []):
        post = item["post"]
        reason = item.get("reason") or {}
        is_repost = reason.get("$type") == "app.bsky.feed.defs#reasonRepost"
        embed = post.get("embed")

        reply_url = None if is_repost else extract_reply_url(item)
        quote_url = extract_quote_url(embed)

        if is_repost:
            post_type = "repost"
        elif reply_url:
            post_type = "reply"
        elif quote_url:
            post_type = "quote"
        else:
            post_type = "post"

        results.append({
            "type": post_type,
            "time": reason.get("indexedAt") if is_repost else post["record"]["createdAt"],
            "url": at_uri_to_url(post["uri"], post["author"].get("handle")),
            "text": post["record"].get("text", ""),
            "reply_url": reply_url,
            "quote_url": quote_url,
            "images": extract_images(embed),
        })

    return results

if __name__ == '__main__':
    print(json.dumps(process("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor=niugnep.idv.tw&limit=10"), ensure_ascii=False, indent=2))


