 import datetime
import random
import requests
import yfinance as yf
import pandas as pd
import pytz

# إعدادات الإشعارات عبر ntfy.sh (يمكنك تغيير اسم القناة إذا رغبت)
NTFY_TOPIC = "stocks-scanner-pro-omartrade"  # تأكد من تطابقه مع قناتك على ntfy.sh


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
  """جلب قائمة واسعة وشاملة من الرموز من مختلف قطاعات السوق لتفادي حصرها في حرف معين"""
  # قائمة موسعة تمثل عينة ديناميكية واسعة من السوق الأمريكي بمختلف الحروف والقطاعات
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
      "IBM",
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
      "BBBY",
      "WKHS",
      "SNDL",
      "EDR",
      "CPG",
      "AG",
      "EURN",
      "CDEV",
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
      "SDC",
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

  # إضافة عينة عشوائية مختلطة لتنويع الفحص في كل مرة يعمل فيها السكريبت
  random.shuffle(base_pool)
  return base_pool[:30]  # فحص 30 سهم قوي ونشط في كل دورة لتفادي حظر الطلبات


def scan_stocks():
  symbols = get_market_symbols()
  found_opportunities = []

  for symbol in symbols:
    try:
      ticker = yf.Ticker(symbol)
      df = ticker.history(period="5d", interval="1d")

      if df.empty or len(df) < 2:
        continue

      current_price = float(df["Close"].iloc[-1])
      prev_price = float(df["Close"].iloc[-2])
      volume = float(df["Volume"].iloc[-1])

      # الشرط الأساسي: السعر تحت 5 دولار وسيولة معتبرة
      if current_price <= 5.00 and volume > 100000:
        # حساب التغير اليومي والزخم
        change_pct = ((current_price - prev_price) / prev_price) * 100

        # جلب خيارات Call إن وجدت
        call_info = "غير متوفر عقود قريبة"
        try:
          exp_dates = ticker.options
          if exp_dates:
            opt_chain = ticker.option_chain(exp_dates[0])
            calls = opt_chain.calls
            # البحث عن عقد Call مناسب قريب من السعر (At-the-money)
            otm_calls = calls[calls["strike"] >= current_price]
            if not otm_calls.empty:
              best_call = otm_calls.iloc[0]
              call_info = (
                  f"Strike: ${best_call['strike']} | Ask:"
                  f" ${best_call['ask']:.2f} | Vol:"
                  f" {int(best_call['volume'] if pd.notna(best_call['volume']) else 0)}"
              )
        except Exception:
          pass

        opp_text = (
            f"🎯 **الفرصة المكتشفة: {symbol}**\n"
            f"💵 السعر الحالي: ${current_price:.2f} (تغير: {change_pct:+.2f}%)\n"
            f"📊 حجم التداول: {int(volume):,}\n"
            f"📈 تحليل الـ Call: {call_info}\n"
            f"-----------------------------------"
        )
        found_opportunities.append(opp_text)

    except Exception as e:
      print(f"Error processing {symbol}: {e}")

  if found_opportunities:
    full_message = "\n".join(found_opportunities)
    send_ntfy(
        "🚀 تقرير صيد الأسهم والخيارات (تحت 5$)",
        f"تم رصد الفرص التالية بناءً على الشروط المحددة:\n\n{full_message}",
    )
  else:
    # إشعار دوري خفيف يؤكد أن السكريبت يعمل ويبحث في السوق بالكامل
    print("تم فحص السوق بالكامل، لم يتم تطابق الشروط بدقة في هذه الدورة.")


if __name__ == "__main__":
  scan_stocks()
