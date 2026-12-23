import html
import os

import requests
from dotenv import load_dotenv

load_dotenv()


def send_telegram_alert(message: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": html.escape(message),
        "parse_mode": "HTML",
    }
    try:
        response = requests.post(url, json=payload, timeout=5)
        response.raise_for_status()
    except requests.RequestException:
        return False
    return True


def check_and_alert(cpu: float, ram: float, disk: float) -> bool:
    alerts = []
    if cpu > 80:
        alerts.append(f"CPU usage is high: {cpu:.1f}%")
    if ram > 85:
        alerts.append(f"RAM usage is high: {ram:.1f}%")
    if disk > 90:
        alerts.append(f"Disk usage is high: {disk:.1f}%")

    if not alerts:
        return False
    return send_telegram_alert("Server health alert\n" + "\n".join(alerts))
