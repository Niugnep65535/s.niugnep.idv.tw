import bsky
import os
import yt
import mastodon
import json

try:
    bsky_posts = bsky.process("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor=niugnep.idv.tw")
except Exception as e:
    print(f"An error raised while processing Bluesky posts. Ignoring. ({e})")
    bsky_posts = []
    
for i in bsky_posts:
    if i["type"] == 'reply':
        continue
    md = f"""---
title: \"[Bluesky] {i['text'][0:10].replace('\n', ' ')}{'...' if len(i['text']) > 10 else ''}\"
date: {i['time']}
---
{i['text'].replace('\n', '  \n')}

"""
    for img in i["images"]:
        md += f'![{img}]({img})  \n'

    if i["quote_url"] != None:
        md += f'引用的文章：[{i["quote_url"]}]({i["quote_url"]})  \n'

    md += f'原文連結：[{i["url"]}]({i["url"]})'

    os.makedirs('content/bsky', exist_ok=True)
    with open(f'content/bsky/{i["url"].split('/')[-1]}.md', 'w') as f:
        f.write(md)
    print(f'Generated Bluesky: {i["url"].split('/')[-1]}.')

try:
    yt_videos = yt.process("https://www.youtube.com/feeds/videos.xml?channel_id=UCZwP5mh_u9pR-ae4buCHE8A")
except Exception as e:
    print(f"An error raised while processing YouTube videos. Ignoring. ({e})")
    yt_videos = []

for i in yt_videos:
    md = f"""---
title: \"[YouTube] {i['title']}\"
date: {i['updated']}
---
[{i["url"]}]({i["url"]})

![{i['thumbnail']}]({i['thumbnail']})

<p>
{i['description'].replace('\n', '<br>\n')}
</p>
"""
    os.makedirs('content/yt', exist_ok=True)
    with open(f'content/yt/{i["url"].split('/')[-1].split('=')[-1]}.md', 'w') as f:
        f.write(md)
    print(f'Generated YouTube: {i["url"].split('/')[-1].split('=')[-1]}.')

try:
    mast_posts = mastodon.process("https://g0v.social/api/v1/accounts/117802206751457001:id/statuses?limit=10")
except Exception as e:
    print(f"An error raised while processing Mastodon posts. Ignoring. ({e})")
    mast_posts = []

for i in mast_posts:
    if i["type"] == 'reply':
        continue
    md = f"""---
title: \"[Mastodon] {i['text'][0:10].replace('\n', ' ')}{'...' if len(i['text']) > 10 else ''}\"
date: {i['time']}
---
{i['text'].replace('\n', '  \n')}

"""
    for img in i["images"]:
        md += f'![{img}]({img})  \n'

    if i["quote_url"] != None:
        md += f'引用的文章：[{i["quote_url"]}]({i["quote_url"]})  \n'

    md += f'原文連結：[{i["url"]}]({i["url"]})'

    os.makedirs('content/mastodon', exist_ok=True)
    with open(f'content/mastodon/{i["url"].split('/')[-1]}.md', 'w') as f:
        f.write(md)
    print(f'Generated Mastodon: {i["url"].split('/')[-1]}.')