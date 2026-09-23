import datetime
import time
import pandas as pd
import requests
import yfinance as yf
import pytz

NTFY_TOPIC = "omar_stocks_2026_secure"


def send_ntfy(title, msg):
  url = "https://ntfy.sh/" + NTFY_TOPIC
  try:
    response = requests.post(
        url,
        data=msg.encode("utf-8"),
        headers={"Title": title.encode("utf-8"), "Priority": "high"},
    )
    print(f"نتيجة إرسال {title}: {response.status_code}")
  except Exception as e:
    print(f"خطأ في إرسال الإشعار: {e}")


def scan_options_market():
  sa_tz = pytz.timezone("Asia/Riyadh")
  now_sa = datetime.datetime.now(sa_tz)
  t_now = now_sa.strftime("%H:%M:%S %d-%m-%Y")

  # التحقق من الوقت: من 4 عصراً (16:00) إلى 11 مساءً (23:00)
  current_hour = now_sa.hour
  if not (16 <= current_hour < 23):
    print(
        f"--- الوقت الحالي ({now_sa.strftime('%H:%M:%S')}) خارج فترة العمل"
        " المحددة (من 4 عصراً إلى 11 مساءً) ---"
    )
    return

  pool = [
      "BAC",
      "PLTR",
      "AAPL",
      "TSLA",
      "NVDA",
      "AMZN",
      "META",
      "AMD",
      "MSFT",
      "GOOGL",
      "SIRI",
      "NIO",
      "SOFI",
      "CLOV",
      "BITF",
      "HIVE",
      "OPEN",
      "LUMN",
      "BB",
      "SNDL",
      "SPCE",
  ]

  print(f"--- بدء دورة فحص عقود الخيارات: {t_now} ---")

  for sym in pool:
    try:
      tk = yf.Ticker(sym)
      exps = tk.options

      if exps:
        chain = tk.option_chain(exps[0])
        calls = chain.calls

        valid = calls[
            (calls["ask"].notna())
            & (calls["ask"] > 0.05)
            & (calls["ask"] <= 2.00)
        ]

        if not valid.empty:
          row = valid.iloc[0]
          strike = float(row["strike"])
          ask = float(row["ask"])
          last_price = (
              float(row["lastPrice"])
              if "lastPrice" in row and not pd.isna(row["lastPrice"])
              else ask
          )
          t1 = ask * 2.0
          t2 = ask * 4.0

          msg_opt = (
              f"📌 تنبيه خيارات {sym}\n\n"
              f"🔥 [فرصة عقد خيار Call الكبير]: سهم {sym}\n"
              "🛠️ القرار: عقد رخيص يستهدف التدويلة الكبرى!\n"
              f"📌 سعر التنفيذ (Strike): ${strike:.2f}\n"
              "📍 الموقع على الشاشة: جهة اليمين (عقود الشراء / Call)\n"
              f"💰 سعر العقد الحالي (Ask): ${ask:.2f} (آخر سعر: ${last_price:.2f})\n"
              f"🎯 الهدف المستهدف للعقد: ${t1:.2f} إلى ${t2:.2f}\n"
              f"📅 تاريخ الصلاحية: {exps[0]}\n"
              "-----------------------------\n"
              f"⏰ وقت الفحص: {t_now}"
          )

          send_ntfy(f"Options Alert: {sym}", msg_opt)
          print(f"تم إرسال ونشر عقد خيار لـ: {sym} بنجاح")

      time.sleep(0.3)

    except Exception as e:
      print(f"خطأ في سهم {sym}: {e}")
      pass

  print("--- انتهت دورة فحص العقود ---")


if __name__ == "__main__":
  scan_options_market()
