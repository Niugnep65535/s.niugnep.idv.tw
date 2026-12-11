import json
import urllib.request
import xml.etree.ElementTree as ET

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}

def process_youtube_feed(url: str) -> list[dict]:
    with urllib.request.urlopen(url, timeout=15) as res:
        xml_data = res.read()

    root = ET.fromstring(xml_data)
    results = []

    for entry in root.findall("atom:entry", NS):
        video_id = entry.findtext("yt:videoId", default="", namespaces=NS)
        link_el = entry.find("atom:link[@rel='alternate']", NS)
        video_url = link_el.attrib.get("href", "") if link_el is not None else ""

        group = entry.find("media:group", NS)
        thumb_el = group.find("media:thumbnail", NS) if group is not None else None
        stats_el = (
            group.find("media:community/media:statistics", NS)
            if group is not None
            else None
        )

        results.append({
            "id": video_id,
            "type": "short" if "/shorts/" in video_url else "video",
            "title": entry.findtext("atom:title", default="", namespaces=NS),
            "url": video_url,
            "published": entry.findtext("atom:published", default="", namespaces=NS),
            "updated": entry.findtext("atom:updated", default="", namespaces=NS),
            "thumbnail": thumb_el.attrib.get("url", "") if thumb_el is not None else "",
            "description": (
                group.findtext("media:description", default="", namespaces=NS)
                if group is not None
                else ""
            ),
            "views": int(stats_el.attrib.get("views", 0)) if stats_el is not None else 0,
        })

    return results

if __name__ == "__main__":
    feed_url = "https://www.youtube.com/feeds/videos.xml?channel_id=UCZwP5mh_u9pR-ae4buCHE8A"
    print(json.dumps(process_youtube_feed(feed_url), ensure_ascii=False, indent=2))