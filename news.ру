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


if __name__ == "__main__":
    main()
