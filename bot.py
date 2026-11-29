import os
import json
import urllib.request
import urllib.parse

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
CHANNEL_ID = os.environ["TELEGRAM_CHANNEL_ID"]

PENDING_FILE = "pending.json"
OFFSET_FILE = "updates_offset.json"


def api_call(method, data):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    request = urllib.request.Request(url, data=encoded)
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error in {method}: {result}")
    return result["result"]


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, value):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=2)


def main():
    pending = load_json(PENDING_FILE, {})
    offset_data = load_json(OFFSET_FILE, {"offset": 0})
    offset = int(offset_data.get("offset", 0))

    updates = api_call("getUpdates", {
        "offset": offset,
        "timeout": 0,
        "allowed_updates": json.dumps(["callback_query"]),
    })

    processed = 0

    for update in updates:
        offset = max(offset, update["update_id"] + 1)
        callback = update.get("callback_query")
        if not callback:
            continue

        callback_id = callback["id"]
        data = callback.get("data", "")
        message = callback.get("message", {})
        message_id = message.get("message_id")
        chat_id = message.get("chat", {}).get("id")

        try:
            action, news_id = data.split(":", 1)
            item = pending.get(news_id)

            if action == "publish" and item:
                text = (
                    "🎮 " + item["title"] + "\n"
                    + "Источник: " + item["source"] + "\n"
                    + item["link"]
                )
                api_call("sendMessage", {
                    "chat_id": CHANNEL_ID,
                    "text": text,
                    "disable_web_page_preview": "true",
                })
                answer = "Опубликовано в канале."
                pending.pop(news_id, None)

            elif action == "reject" and item:
                answer = "Новость отклонена."
                pending.pop(news_id, None)

            else:
                answer = "Эта новость уже обработана или недоступна."

            api_call("answerCallbackQuery", {
                "callback_query_id": callback_id,
                "text": answer,
            })

            if message_id and chat_id == int(CHAT_ID):
                api_call("editMessageReplyMarkup", {
                    "chat_id": chat_id,
                    "message_id": message_id,
                    "reply_markup": json.dumps({"inline_keyboard": []}),
                })

            processed += 1

        except Exception as error:
            print("Ошибка обработки кнопки:", error)
            api_call("answerCallbackQuery", {
                "callback_query_id": callback_id,
                "text": "Не удалось обработать действие. Попробуй позже.",
                "show_alert": "true",
            })

    save_json(PENDING_FILE, pending)
    save_json(OFFSET_FILE, {"offset": offset})
    print("Обработано нажатий:", processed)


if __name__ == "__main__":
    main()
