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
MAX_NEWS_PER_RUN = 10


def send_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message,
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    request = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(request, timeout=20) as response:
        response.read()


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
        headers={"User-Agent": "GameNewsBot/1.0"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        root = ET.fromstring(response.read())

    items = root.findall(".//item")
    if not items:
        items = root.findall(".//{*}entry")

    news = []
    for item in items[:30]:
        title_element = item.find("title")
        if title_element is None:
            title_element = item.find("{*}title")
        if title_element is None:
            continue

        title = "".join(title_element.itertext()).strip()
        link = item.findtext("link") or ""

        if not link:
            link_element = item.find("{*}link")
            if link_element is not None:
                link = link_element.attrib.get("href", "")

        if link:
            news.append({
                "source": source,
                "title": html.unescape(title),
                "link": link.strip(),
            })

    return news


def main():
    seen = load_seen()
    feeds = {}

    for source, feed_url in SOURCES.items():
        try:
            feeds[source] = read_feed(source, feed_url)
            print("Получены новости:", source)
        except Exception as error:
            print("Ошибка источника:", source, error)

    if not feeds:
        raise RuntimeError("Не удалось получить новости ни из одного источника")

    all_links = {
        item["link"]
        for items in feeds.values()
        for item in items
    }

    if seen is None:
        save_seen(all_links)
        print("Первичная настройка завершена. Старые новости пропущены.")
        return

    # Собираем новые публикации отдельно по каждому источнику.
    new_by_source = {}
    for source, items in feeds.items():
        new_by_source[source] = [
            item for item in items if item["link"] not in seen
        ]

    # Чередуем источники, чтобы один сайт не занял всю подборку.
    balanced_news = []
    source_names = list(new_by_source.keys())
    while len(balanced_news) < MAX_NEWS_PER_RUN:
        added_this_round = False

        for source in source_names:
            if new_by_source[source] and len(balanced_news) < MAX_NEWS_PER_RUN:
                balanced_news.append(new_by_source[source].pop(0))
                added_this_round = True

        if not added_this_round:
            break

    sent = 0
    for item in balanced_news:
        message = (
            "🎮 " + item["title"] + "\n"
            + "Источник: " + item["source"] + "\n"
            + item["link"]
        )
        send_message(message)
        seen.add(item["link"])
        sent += 1

    save_seen(seen)
    print("Отправлено новостей:", sent)


if __name__ == "__main__":
    main()
