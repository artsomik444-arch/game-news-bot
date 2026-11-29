import os
import json
import html
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

SOURCES = {
"iXBT.games": "https://ixbt.games/export/news/rss.xml",
"PlayGround": "http://www.playground.ru/rss/news.xml",
"StopGame": "https://rss.stopgame.ru/rss_news.xml",
"VGTimes": "https://vgtimes.ru/rss.xml",
"GoHa.ru": "https://www.goha.ru/rss/news",
}

STATE_FILE = "seen.json"

def send_message(text):
url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
data = urllib.parse.urlencode({
"chat_id": CHAT_ID,
"text": text,
"disable_web_page_preview": "true"
}).encode()


Python
request = urllib.request.Request(url, data=data)
urllib.request.urlopen(request, timeout=20)
def load_seen():
try:
with open(STATE_FILE, "r", encoding="utf-8") as file:
return set(json.load(file))
except (FileNotFoundError, json.JSONDecodeError):
return None

def save_seen(seen):
with open(STATE_FILE, "w", encoding="utf-8") as file:
json.dump(sorted(seen), file, ensure_ascii=False)

def read_feed(source, feed_url):
request = urllib.request.Request(
feed_url,
headers={"User-Agent": "GameNewsBot/1.0"}
)


Python
with urllib.request.urlopen(request, timeout=25) as response:
    root = ET.fromstring(response.read())

items = root.findall(".//item")
if not items:
    items = root.findall(".//{*}entry")

news = []

for item in items[:20]:
    title_element = item.find("title")
    if title_element is None:
        title_element = item.find("{*}title")

    title = (
        "".join(title_element.itertext()).strip()
        if title_element is not None
        else "Без названия"
    )

    link = item.findtext("link") or ""
    if not link:
        link_element = item.find("{*}link")
        if link_element is not None:
            link = link_element.attrib.get("href", "")

    if link:
        news.append({
            "source": source,
            "title": html.unescape(title),
            "link": link.strip()
        })

return news
def main():
seen = load_seen()
feeds = {}


Python
for source, url in SOURCES.items():
    try:
        feeds[source] = read_feed(source, url)
        print(f"Получены новости: {source}")
    except Exception as error:
        print(f"Ошибка {source}: {error}")

if len(feeds) != len(SOURCES):
    print("Не все источники доступны. Повторим проверку позже.")
    raise SystemExit(1)

all_links = {
    item["link"]
    for items in feeds.values()
    for item in items
}

if seen is None:
    save_seen(all_links)
    print("Первичная настройка завершена. Старые новости пропущены.")
    return

new_items = []

for items in feeds.values():
    for item in items:
        if item["link"] not in seen:
            new_items.append(item)

new_items = new_items[:10]

for item in new_items:
    message = (
        f"🎮 {item['title']}\n"
        f"Источник: {item['source']}\n"
        f"{item['link']}"
    )
    send_message(message)

seen.update(all_links)
save_seen(seen)

print(f"Отправлено новостей: {len(new_items)}")
if name == "main":
main()
