"""
Telegram Alert Bot for NexusAI Signals.
Sends alerts when strong signals fire (BUY/SELL with conf >= 70%).
Run: python telegram_alerts.py
Setup: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env or below.
"""
import os, json, time, requests
from datetime import datetime

# ═══ CONFIGURATION ════════════════════════
# Get your bot token: message @BotFather on Telegram -> /newbot
# Get your chat ID: message @userinfobot on Telegram
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

AI_SERVER = "http://127.0.0.1:5000"
MIN_CONFIDENCE = 70      # Only alert on >= 70% confidence
ALERT_DIRECTIONS = {"STRONG_BUY", "BUY", "STRONG_SELL", "SELL"}
CHECK_INTERVAL = 60      # Check every 60 seconds
ALERT_LOG = os.path.join(os.path.dirname(__file__), "alert_log.json")
# ══════════════════════════════════════════


def send_telegram(message: str):
    """Send a message via Telegram Bot API."""
    if not BOT_TOKEN or not CHAT_ID:
        print("⚠️  Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID!")
        return False
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(url, json={
            "chat_id": CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
        }, timeout=10)
        return r.status_code == 200
    except Exception as e:
        print(f"Telegram error: {e}")
        return False


def load_alert_log():
    if os.path.exists(ALERT_LOG):
        with open(ALERT_LOG) as f:
            return json.load(f)
    return {}


def save_alert_log(log):
    with open(ALERT_LOG, "w") as f:
        json.dump(log, f)


def get_predictions():
    try:
        r = requests.get(f"{AI_SERVER}/api/predictions", timeout=15)
        if r.status_code == 200:
            j = r.json()
            return j.get("data", {})
    except Exception as e:
        print(f"Server error: {e}")
    return {}


def format_alert(symbol, pred):
    signal = pred.get("signal", "HOLD")
    conf = pred.get("confidence", 0)
    price = pred.get("entry_price", 0)
    tp1 = pred.get("take_profit_1", 0)
    tp2 = pred.get("take_profit_2", 0)
    sl = pred.get("stop_loss", 0)
    rr = pred.get("risk_reward", 0)
    regime = pred.get("market_regime", "")
    qual = pred.get("quality_score", 0)
    coin = symbol.replace("USDT", "")

    is_buy = "BUY" in signal
    emoji = "🟢" if is_buy else "🔴"
    arrow = "📈" if is_buy else "📉"

    def fp(p):
        if p >= 10000: return f"${p:,.2f}"
        if p >= 1: return f"${p:.4f}"
        return f"${p:.6f}"

    lines = [
        f"{emoji} <b>NexusAI Signal — {coin}/USDT</b> {arrow}",
        f"",
        f"📊 <b>{signal.replace('_', ' ')}</b>  |  Conf: <b>{conf}%</b>  |  Quality: {qual}",
        f"",
        f"💰 Entry:   <code>{fp(price)}</code>",
        f"🎯 TP1:     <code>{fp(tp1)}</code>",
        f"🎯 TP2:     <code>{fp(tp2)}</code>",
        f"🛑 SL:      <code>{fp(sl)}</code>",
        f"📐 R:R:     <b>{rr}x</b>",
    ]

    if regime and regime != "normal":
        regime_emoji = {"crash": "🔴", "strong_trend": "📈", "ranging": "↔️", "euphoria": "🚀"}.get(regime, "⚠️")
        lines.append(f"")
        lines.append(f"{regime_emoji} Regime: <i>{regime.replace('_', ' ').title()}</i>")

    lines.append(f"")
    lines.append(f"⏰ {datetime.now().strftime('%d %b %H:%M IST')}")
    lines.append(f"🌐 <a href='http://localhost:3000/signals'>View on NexusAI</a>")

    return "\n".join(lines)


def main():
    print("\n" + "="*50)
    print("NexusAI Telegram Alert Bot")
    print("="*50)

    if not BOT_TOKEN or not CHAT_ID:
        print("\n❌ Missing configuration!")
        print("Set these environment variables:")
        print("  TELEGRAM_BOT_TOKEN=your_bot_token")
        print("  TELEGRAM_CHAT_ID=your_chat_id")
        print("\nHow to get them:")
        print("1. Message @BotFather on Telegram → /newbot → copy token")
        print("2. Message @userinfobot on Telegram → copy your ID")
        print("\nThen run:")
        print('  set TELEGRAM_BOT_TOKEN=your_token_here')
        print('  set TELEGRAM_CHAT_ID=your_id_here')
        print('  python telegram_alerts.py')
        return

    print(f"Bot Token: ...{BOT_TOKEN[-10:]}")
    print(f"Chat ID: {CHAT_ID}")
    print(f"Min confidence: {MIN_CONFIDENCE}%")
    print(f"Checking every: {CHECK_INTERVAL}s")
    print("\nSending startup test message...")

    ok = send_telegram(
        "✅ <b>NexusAI Alert Bot Started!</b>\n\n"
        f"Will alert on signals with ≥{MIN_CONFIDENCE}% confidence.\n"
        "Monitoring 20 coins 24/7 🔍"
    )
    print("✅ Startup message sent!" if ok else "❌ Failed to send test message")

    alert_log = load_alert_log()
    last_signals = {}

    print("\nMonitoring signals...\n")
    while True:
        try:
            preds = get_predictions()
            new_alerts = 0

            for symbol, pred in preds.items():
                signal = pred.get("signal", "HOLD")
                conf = pred.get("confidence", 0)

                # Skip HOLD or low confidence
                if signal not in ALERT_DIRECTIONS or conf < MIN_CONFIDENCE:
                    continue

                # Skip if same signal was already alerted (only alert on change)
                last = last_signals.get(symbol, {})
                if last.get("signal") == signal and last.get("conf") == conf:
                    continue

                # Send alert
                msg = format_alert(symbol, pred)
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 🔔 Alerting: {symbol} {signal} ({conf}%)")
                sent = send_telegram(msg)

                if sent:
                    last_signals[symbol] = {"signal": signal, "conf": conf, "time": time.time()}
                    alert_log[f"{symbol}_{int(time.time())}"] = {
                        "symbol": symbol, "signal": signal, "conf": conf,
                        "time": datetime.now().isoformat()
                    }
                    save_alert_log(alert_log)
                    new_alerts += 1
                    time.sleep(1)  # Avoid Telegram rate limit

            if new_alerts == 0:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Checked {len(preds)} signals — no new alerts")

        except Exception as e:
            print(f"Error: {e}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
