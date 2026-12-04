import os
import smtplib
import urllib.request
import urllib.parse
from email.mime.text import MIMEText
from panchang_core import get_location_details, find_restricted_dates

def get_env_or_default(key: str, default: str) -> str:
    val = os.getenv(key, "").strip()
    return val if val else default

CITY = get_env_or_default("TARPANA_CITY", "Irvine, CA, USA")
LOOKAHEAD_DAYS = int(get_env_or_default("TARPANA_DAYS", "30"))
BDAY_MONTH = int(get_env_or_default("BDAY_MONTH", "1"))
BDAY_DAY = int(get_env_or_default("BDAY_DAY", "1"))
JANMA_NAKSHATRA = get_env_or_default("JANMA_NAKSHATRA", "None")
JANMA_TITHI = get_env_or_default("JANMA_TITHI", "None")

def format_message(today_local, rows):
    border = "=" * 60
    header = (
        f"{border}\n"
        f"🪔 TARPANA RESTRICTION REPORT\n"
        f"Location : {CITY}\n"
        f"Window   : {today_local} (Next {LOOKAHEAD_DAYS} days)\n"
        f"Birthday : Month {BDAY_MONTH}, Day {BDAY_DAY} (Annual)\n"
        f"{border}\n"
    )
    if not rows:
        return header + "✅ No restricted dates in this window.\n" + border
    lines = []
    for r in rows:
        lines.append(
            f"• {r['Date']} ({r['Day']}) — {r['Restriction Reason']}\n"
            f"  Tithi: {r['Tithi (at Sunrise)']} | Nakshatra: {r['Nakshatra (at Sunrise)']}"
        )
    return header + "\n".join(lines) + f"\n{border}"

def send_email(subject: str, body: str):
    sender = os.getenv("GMAIL_USER", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").strip()
    recipient = os.getenv("NOTIFY_EMAIL", "").strip() or sender
    if not sender or not password:
        print("ℹ️ Gmail secrets not set — skipping email.")
        return

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient

    with smtplib.SMTP_SSL("https://gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)
    print("✅ Email notification sent.")

def send_telegram(body: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("ℹ️ Telegram secrets not set — skipping Telegram.")
        return

    url = f"https://telegram.org{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": body}).encode("utf-8")
    urllib.request.urlopen(url, data=data)
    print("✅ Telegram notification sent.")

if __name__ == "__main__":
    loc = get_location_details(CITY)
    if not loc:
        raise ValueError(f"Could not resolve location: {CITY}")

    today_local, rows = find_restricted_dates(
        loc_data=loc,
        lookahead_days=LOOKAHEAD_DAYS,
        bday_month=BDAY_MONTH,
        bday_day=BDAY_DAY,
        janma_nakshatra=JANMA_NAKSHATRA,
        janma_tithi=JANMA_TITHI
    )
    report = format_message(today_local, rows)
    print(report)
    send_email(f"Tarpana Restricted Dates ({CITY})", report)
    send_telegram(report)
