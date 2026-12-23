from django.conf import settings
import requests as sorov
def send_receipt_tg(message):
    token = settings.TG_TOKEN
    user_id = 8887471601
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    params = {
        "chat_id": user_id,
        "text": message,
        "parse_mode": "HTML",
    }
    sorov.get(url, params=params, timeout=10)