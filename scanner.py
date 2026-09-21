import datetime
import random
import requests
import yfinance as yf
import pandas as pd
import pytz

NTFY_TOPIC = "omar_stocks_2026_secure"


def send_ntfy(title, message):
  url = f"https://ntfy.sh/{NTFY_TOPIC}"
  try:
    requests.post(
        url,
        data=message.encode("utf-8"),
        headers={"Title": title.encode("utf-8"), "Priority": "high"},
    )
  except Exception as e:
    print(f"Error sending ntfy: {e}")


def get_market_symbols():
  base_pool = [
      "BAC",
      "AAPL",
      "AMD",
      "F",
      "T",
      "SIRI",
      "NIO",
      "CCL",
      "PLTR",
      "VALE",
      "AAL",
      "SNAP",
      "ZIM",
      "UBER",
      "SOFI",
      "AMZN",
      "MSFT",
      "GOOGL",
      "NVDA",
      "META",
      "PFE",
      "INTC",
      "HBAN",
      "C",
      "WFC",
      "CSCO",
      "CMCSA",
      "XOM",
      "VZ",
      "KO",
      "PEP",
      "DIS",
      "BA",
      "CAT",
      "IBM",
      "GE",
      "NEE",
      "RTX",
      "LOW",
      "HON",
      "AMAT",
      "COP",
      "SBUX",
      "BBD",
      "BITF",
      "HIVE",
      "OPEN",
      "LUMN",
      "BB",
      "NTEC",
      "MULN",
      "GME",
      "AMC",
      "WKHS",
      "SNDL",
      "EDR",
      "CPG",
      "AG",
      "EURN",
      "BTG",
      "DNN",
      "UEC",
      "NXE",
      "WISH",
      "CLOV",
      "MVIS",
      "KPLT",
      "SDC",
      "PROG",
      "CEI",
      "OCGN",
      "MARK",
      "BBIG",
      "ANY",
      "IRNT",
      "OPAD",
      "ATER",
      "FSR",
      "GOEV",
      "RIDE",
      "HYLN",
      "NKLA",
      "XPEV",
      "LI",
      "BILI",
      "IQ",
      "HUYA",
      "DOYU",
      "TME",
      "VIPS",
      "ATHM",
  ]
  random.shuffle(base_pool)
  return base_pool[:30]


def scan_market():
  symbols = get_market_symbols()
  stock_opportunities = []
  option_opportunities = []

  # قائمة رموز ممتازة للبحث المستقل عن عقود الخيارات القوية
  options_pool = ["AAPL", "AMD", "PLTR", "SOFI", "NIO", "BAC", "F", "SNAP"]

  # 1. مسح الأسهم (تحت 5$ مع الأهداف والدخول)
  for symbol in symbols:
    try:
      ticker = yf.Ticker(symbol)
      df = ticker.history(period="5d", interval="1d")

      if df.empty or len(df) < 2:
        continue

      current_price = float(df["Close"].iloc[-1])
      prev_price = float(df["Close"].iloc[-2])
      volume = float(df["Volume"].iloc[-1])

      if current_price <= 5.00 and volume > 50000:
        change_pct = ((current_price - prev_price) / prev_price) * 100
        entry_price = current_price
        target_1 = entry_price * 1.04
        target_2 = entry_price * 1.08
        stop_loss = entry_price * 0.975

        stock_text = (
            f"🎯 السهم: {symbol}\n"
            f"💵 السعر: ${current_price:.2f} ({change_pct:+.2f}%)\n"
            f"📊 الحجم: {int(volume):,}\n"
            f"🟢 الدخول: ${entry_price:.2f} | 🎯 الأهداف: ${target_1:.2f} /"
            f" ${target_2:.2f}\n"
            f"🛑 وقف الخسارة: ${stop_loss:.2f}"
        )
        stock_opportunities.append(stock_text)
    except Exception:
      pass

  # 2. مسح عقود الخيارات (Call) بشكل مستقل تماماً لأفضل الفرص
  for opt_sym in options_pool:
    try:
      t_opt = yf.Ticker(opt_sym)
      exp_dates = t_opt.options
      if exp_dates:
        chain = t_opt.option_chain(exp_dates[0])
        calls = chain.calls
        # اختيار العقود النشطة ذات السيولة العالية وعرض سعر مناسب
        active_calls = calls[
            (calls["volume"] > 100)
            & (calls["ask"].notna())
            & (calls["ask"] > 0.10)
        ]
        if not active_calls.empty:
          best_c = active_calls.iloc[0]
          opt_text = (
              f"📈 عقد Call ({opt_sym}):\n"
              f"🏷️ Strike: ${best_c['strike']} | 💰 Ask: ${float(best_c['ask']):.2f}\n"
              f"📊 حجم التداول بالعقد: {int(best_c['volume']) if pd.notna(best_c['volume']) else 0}"
          )
          option_opportunities.append(opt_text)
          if (
              len(option_opportunities) >= 3
          ):  جعلها تأخذ أفضل 3 عقود قوية كحد أقصى لتكون الرسالة مركزة
            break
    except Exception:
      pass

  sa_tz = pytz.timezone("Asia/Riyadh")
  current_time = datetime.datetime.now(sa_tz).strftime("%Y-%m-%d %H:%M:%S")

  # تجميع التقارير في رسالة واحدة مرتبة ومستقلة
  report_parts = [f"⏰ وقت الفحص: {current_time}\n"]

  if stock_opportunities:
    report_parts.append(
        "🔥 **[ أولاً: أفضل فرص الأسهم تحت 5$ ]**\n"
        + "\n-----------------------------------\n".join(
            stock_opportunities[:4]
        )
    )

  if option_opportunities:
    report_parts.append(
        "\n🚀 **[ ثانياً: أفضل عقود الخيارات (Call) النشطة ]**\n"
        + "\n-----------------------------------\n".join(option_opportunities)
    )

  if len(report_parts) > 1:
    send_ntfy("🎯 تقرير الأسهم وعقود الخيارات المستقلة", "\n".join(report_parts))
  else:
    send_ntfy(
        "⚡ تحديث دوري - فحص السوق",
        (
            f"وقت الفحص: {current_time}\nجاري مسح السوق بجميع الحروف والبحث عن"
            " الفرص المستقلة..."
        ),
    )


if __name__ == "__main__":
  scan_market()
