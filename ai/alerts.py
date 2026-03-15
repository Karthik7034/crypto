"""
╔══════════════════════════════════════════════════════════════╗
║          REAL-TIME ALERT ENGINE v1.0                        ║
║  Telegram • Discord • In-App Alert System                   ║
╚══════════════════════════════════════════════════════════════╝

Sends professional trading alerts via:
  - Telegram Bot API
  - Discord Webhooks
  - In-app notification feed

Alert Types:
  1. New AI Signal (BUY/SELL with full details)
  2. Whale Transaction Detected
  3. Liquidation Cascade Risk
  4. Volatility Spike
  5. Model Drift Warning
  6. Signal Outcome (TP/SL hit)
"""

import json
import os
import time
import threading
import traceback
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None

# ─── CONFIG ──────────────────────────────────────────────────
CONFIG_PATH = Path(__file__).parent / "alerts_config.json"
ALERTS_LOG_PATH = Path(__file__).parent / "alerts_log.json"

DEFAULT_CONFIG = {
    "telegram": {
        "enabled": False,
        "bot_token": "",
        "chat_id": "",
        "send_signals": True,
        "send_whale_alerts": True,
        "send_volatility_alerts": True,
        "send_liquidation_alerts": True,
        "send_drift_alerts": True,
        "send_outcome_alerts": True,
        "min_quality_score": 60,
        "only_strong_signals": False,
    },
    "discord": {
        "enabled": False,
        "webhook_url": "",
        "send_signals": True,
        "send_whale_alerts": True,
        "send_volatility_alerts": True,
        "send_liquidation_alerts": True,
        "send_drift_alerts": True,
        "send_outcome_alerts": True,
        "min_quality_score": 60,
        "only_strong_signals": False,
    },
    "in_app": {
        "enabled": True,
        "max_alerts": 100,
    },
    "cooldowns": {
        "signal_cooldown_min": 5,
        "whale_cooldown_min": 10,
        "volatility_cooldown_min": 15,
    }
}


class AlertEngine:
    """Manages all alert channels and dispatching."""

    def __init__(self):
        self.config = self._load_config()
        self.alerts_log: list[dict] = self._load_alerts_log()
        self._last_sent: dict[str, float] = {}  # cooldown tracking
        self._lock = threading.Lock()
        print("  [Alerts] Alert Engine initialized")
        if self.config["telegram"]["enabled"]:
            print("  [Alerts] ✅ Telegram alerts ENABLED")
        if self.config["discord"]["enabled"]:
            print("  [Alerts] ✅ Discord alerts ENABLED")
        if not self.config["telegram"]["enabled"] and not self.config["discord"]["enabled"]:
            print("  [Alerts] ℹ️  No external channels configured (in-app only)")

    # ─── CONFIG MANAGEMENT ───────────────────────────────────

    def _load_config(self) -> dict:
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH) as f:
                    saved = json.load(f)
                # Merge with defaults for any new keys
                merged = DEFAULT_CONFIG.copy()
                for section in merged:
                    if section in saved:
                        if isinstance(merged[section], dict):
                            merged[section].update(saved[section])
                        else:
                            merged[section] = saved[section]
                return merged
            except Exception:
                pass
        return DEFAULT_CONFIG.copy()

    def save_config(self, new_config: dict):
        with self._lock:
            self.config.update(new_config)
            with open(CONFIG_PATH, "w") as f:
                json.dump(self.config, f, indent=2)
        print("  [Alerts] Config saved")

    def get_config(self) -> dict:
        # Return config but mask sensitive tokens
        safe = json.loads(json.dumps(self.config))
        if safe["telegram"]["bot_token"]:
            token = safe["telegram"]["bot_token"]
            safe["telegram"]["bot_token"] = token[:8] + "..." + token[-4:] if len(token) > 12 else "***"
        if safe["discord"]["webhook_url"]:
            url = safe["discord"]["webhook_url"]
            safe["discord"]["webhook_url"] = url[:40] + "..." if len(url) > 40 else "***"
        return safe

    def update_config(self, updates: dict):
        """Update specific config fields."""
        with self._lock:
            for section, values in updates.items():
                if section in self.config and isinstance(values, dict):
                    self.config[section].update(values)
                else:
                    self.config[section] = values
            with open(CONFIG_PATH, "w") as f:
                json.dump(self.config, f, indent=2)

    # ─── ALERTS LOG ──────────────────────────────────────────

    def _load_alerts_log(self) -> list[dict]:
        if ALERTS_LOG_PATH.exists():
            try:
                with open(ALERTS_LOG_PATH) as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _save_alerts_log(self):
        max_alerts = self.config.get("in_app", {}).get("max_alerts", 100)
        self.alerts_log = self.alerts_log[-max_alerts:]
        try:
            with open(ALERTS_LOG_PATH, "w") as f:
                json.dump(self.alerts_log, f, indent=2, default=str)
        except Exception:
            pass

    def get_recent_alerts(self, limit: int = 50) -> list[dict]:
        return list(reversed(self.alerts_log[-limit:]))

    # ─── COOLDOWN CHECK ──────────────────────────────────────

    def _check_cooldown(self, alert_type: str, key: str = "") -> bool:
        cooldown_key = f"{alert_type}:{key}"
        cooldowns = self.config.get("cooldowns", {})
        cooldown_map = {
            "signal": cooldowns.get("signal_cooldown_min", 5) * 60,
            "whale": cooldowns.get("whale_cooldown_min", 10) * 60,
            "volatility": cooldowns.get("volatility_cooldown_min", 15) * 60,
            "liquidation": 300,
            "drift": 3600,
            "outcome": 60,
        }
        cooldown_secs = cooldown_map.get(alert_type, 300)
        now = time.time()
        last = self._last_sent.get(cooldown_key, 0)
        if now - last < cooldown_secs:
            return False
        self._last_sent[cooldown_key] = now
        return True

    # ─── ALERT DISPATCHERS ───────────────────────────────────

    def _send_telegram(self, text: str, parse_mode: str = "HTML"):
        """Send a message via Telegram Bot API."""
        cfg = self.config["telegram"]
        if not cfg["enabled"] or not cfg["bot_token"] or not cfg["chat_id"]:
            return False
        if not requests:
            print("  [Alerts] ⚠️ requests library not installed")
            return False
        try:
            url = f"https://api.telegram.org/bot{cfg['bot_token']}/sendMessage"
            payload = {
                "chat_id": cfg["chat_id"],
                "text": text,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True,
            }
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                return True
            else:
                print(f"  [Alerts] Telegram error: {resp.status_code} {resp.text[:200]}")
                return False
        except Exception as e:
            print(f"  [Alerts] Telegram send failed: {e}")
            return False

    def _send_discord(self, content: str = "", embeds: list = None):
        """Send a message via Discord webhook."""
        cfg = self.config["discord"]
        if not cfg["enabled"] or not cfg["webhook_url"]:
            return False
        if not requests:
            return False
        try:
            payload: dict = {}
            if content:
                payload["content"] = content
            if embeds:
                payload["embeds"] = embeds
            resp = requests.post(cfg["webhook_url"], json=payload, timeout=10)
            if resp.status_code in (200, 204):
                return True
            else:
                print(f"  [Alerts] Discord error: {resp.status_code} {resp.text[:200]}")
                return False
        except Exception as e:
            print(f"  [Alerts] Discord send failed: {e}")
            return False

    def _log_alert(self, alert_type: str, title: str, details: dict):
        """Log alert to in-app feed."""
        with self._lock:
            entry = {
                "id": f"{alert_type}_{int(time.time()*1000)}",
                "type": alert_type,
                "title": title,
                "details": details,
                "timestamp": datetime.now().isoformat(),
                "read": False,
            }
            self.alerts_log.append(entry)
            self._save_alerts_log()

    # ─── ALERT TYPE: NEW SIGNAL ──────────────────────────────

    def alert_new_signal(self, signal: dict):
        """Send alert for a new AI trading signal."""
        coin = signal.get("coin", "???")
        direction = signal.get("direction", "HOLD")

        if direction == "HOLD":
            return

        if not self._check_cooldown("signal", coin):
            return

        quality = signal.get("quality_score", 0)
        confidence = signal.get("confidence", 0)
        entry = signal.get("entry_price", 0)
        tp1 = signal.get("tp1", 0)
        sl = signal.get("stop_loss", 0)
        rr = signal.get("risk_reward", 0)
        ev = signal.get("ev_r_multiple", 0)
        meta_prob = signal.get("meta_success_prob", 0)
        regime = signal.get("market_regime", "unknown")
        signal_type = signal.get("signal_type", "adaptive")
        duration = signal.get("trade_duration", "N/A")
        grade = signal.get("trade_grade", "N/A")

        quality_label = (
            "🟢 Elite" if quality >= 90 else
            "🔵 High" if quality >= 80 else
            "🟣 Good" if quality >= 70 else
            "🟡 Moderate" if quality >= 60 else
            "🔴 Low"
        )

        direction_emoji = "🟢" if "BUY" in direction else "🔴"

        # In-app log
        self._log_alert("signal", f"{direction_emoji} {direction} {coin}", {
            "coin": coin, "direction": direction, "quality": quality,
            "confidence": confidence, "entry": entry, "tp1": tp1, "sl": sl,
            "rr": rr, "ev": ev, "grade": grade,
        })

        # ─── Telegram
        tg_cfg = self.config["telegram"]
        if tg_cfg["enabled"] and tg_cfg.get("send_signals", True):
            if quality >= tg_cfg.get("min_quality_score", 60):
                if not tg_cfg.get("only_strong_signals") or "STRONG" in direction:
                    msg = (
                        f"{direction_emoji} <b>AI SIGNAL: {direction}</b>\n"
                        f"━━━━━━━━━━━━━━━━━━━━\n"
                        f"🪙 <b>{coin}/USDT</b>\n\n"
                        f"📍 Entry: <code>${entry:,.4f}</code>\n"
                        f"🎯 TP1: <code>${tp1:,.4f}</code>\n"
                        f"🛑 SL: <code>${sl:,.4f}</code>\n\n"
                        f"<b>AI Metrics</b>\n"
                        f"├ Quality: {quality}/100 ({quality_label})\n"
                        f"├ Confidence: {confidence}%\n"
                        f"├ Meta Prob: {meta_prob:.0f}%\n"
                        f"├ R:R: {rr}x\n"
                        f"├ EV: {'+' if ev > 0 else ''}{ev:.2f}R\n"
                        f"├ Grade: {grade}\n"
                        f"├ Regime: {regime}\n"
                        f"├ Strategy: {signal_type}\n"
                        f"└ Duration: {duration}\n\n"
                        f"⏰ {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}\n"
                        f"🤖 NexusAI Trading Engine"
                    )
                    threading.Thread(target=self._send_telegram, args=(msg,), daemon=True).start()

        # ─── Discord
        dc_cfg = self.config["discord"]
        if dc_cfg["enabled"] and dc_cfg.get("send_signals", True):
            if quality >= dc_cfg.get("min_quality_score", 60):
                if not dc_cfg.get("only_strong_signals") or "STRONG" in direction:
                    color = 0x10b981 if "BUY" in direction else 0xef4444
                    embed = {
                        "title": f"{direction_emoji} AI Signal: {direction} {coin}/USDT",
                        "color": color,
                        "fields": [
                            {"name": "📍 Entry", "value": f"`${entry:,.4f}`", "inline": True},
                            {"name": "🎯 TP1", "value": f"`${tp1:,.4f}`", "inline": True},
                            {"name": "🛑 SL", "value": f"`${sl:,.4f}`", "inline": True},
                            {"name": "📊 Quality", "value": f"**{quality}/100** ({quality_label})", "inline": True},
                            {"name": "🎯 Confidence", "value": f"{confidence}%", "inline": True},
                            {"name": "📐 R:R", "value": f"{rr}x", "inline": True},
                            {"name": "💰 EV", "value": f"{'+' if ev > 0 else ''}{ev:.2f}R", "inline": True},
                            {"name": "🧠 Meta Prob", "value": f"{meta_prob:.0f}%", "inline": True},
                            {"name": "🌍 Regime", "value": regime, "inline": True},
                            {"name": "📋 Strategy", "value": signal_type, "inline": True},
                            {"name": "⏱ Duration", "value": duration, "inline": True},
                            {"name": "📈 Grade", "value": grade, "inline": True},
                        ],
                        "footer": {"text": f"NexusAI • {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}"},
                    }
                    threading.Thread(target=self._send_discord, args=("", [embed]), daemon=True).start()

    # ─── ALERT TYPE: WHALE ACTIVITY ──────────────────────────

    def alert_whale_activity(self, coin: str, behavior: str, details: str = ""):
        """Alert when whale accumulation/distribution is detected."""
        if not self._check_cooldown("whale", coin):
            return

        emoji = "🐳"
        behavior_display = behavior.capitalize()

        self._log_alert("whale", f"{emoji} Whale {behavior_display}: {coin}", {
            "coin": coin, "behavior": behavior, "details": details,
        })

        # Telegram
        if self.config["telegram"]["enabled"] and self.config["telegram"].get("send_whale_alerts", True):
            msg = (
                f"🐳 <b>WHALE ALERT: {coin}</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"Behavior: <b>{behavior_display}</b>\n"
                f"{'📈 Bullish bias (accumulation)' if behavior == 'accumulation' else '📉 Bearish bias (distribution)' if behavior == 'distribution' else '📊 Neutral'}\n"
                f"{details}\n\n"
                f"⏰ {datetime.now().strftime('%H:%M:%S')}"
            )
            threading.Thread(target=self._send_telegram, args=(msg,), daemon=True).start()

        # Discord
        if self.config["discord"]["enabled"] and self.config["discord"].get("send_whale_alerts", True):
            color = 0x10b981 if behavior == "accumulation" else 0xef4444 if behavior == "distribution" else 0xf59e0b
            embed = {
                "title": f"🐳 Whale {behavior_display}: {coin}",
                "description": details or f"Large participant {behavior} detected",
                "color": color,
                "footer": {"text": f"NexusAI • {datetime.now().strftime('%H:%M:%S')}"},
            }
            threading.Thread(target=self._send_discord, args=("", [embed]), daemon=True).start()

    # ─── ALERT TYPE: VOLATILITY SPIKE ────────────────────────

    def alert_volatility_spike(self, coin: str, vol_regime: str, atr_pct: float):
        """Alert when extreme volatility is detected."""
        if vol_regime not in ("extreme", "high"):
            return
        if not self._check_cooldown("volatility", coin):
            return

        self._log_alert("volatility", f"⚡ Volatility Spike: {coin}", {
            "coin": coin, "regime": vol_regime, "atr_pct": atr_pct,
        })

        if self.config["telegram"]["enabled"] and self.config["telegram"].get("send_volatility_alerts", True):
            msg = (
                f"⚡ <b>VOLATILITY ALERT: {coin}</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"Regime: <b>{vol_regime.upper()}</b>\n"
                f"ATR: {atr_pct:.2f}%\n"
                f"{'⚠️ Extreme risk — reduce position sizes' if vol_regime == 'extreme' else '📊 High volatility — use caution'}\n\n"
                f"⏰ {datetime.now().strftime('%H:%M:%S')}"
            )
            threading.Thread(target=self._send_telegram, args=(msg,), daemon=True).start()

        if self.config["discord"]["enabled"] and self.config["discord"].get("send_volatility_alerts", True):
            embed = {
                "title": f"⚡ Volatility Spike: {coin}",
                "description": f"Regime: **{vol_regime.upper()}** | ATR: {atr_pct:.2f}%",
                "color": 0xef4444 if vol_regime == "extreme" else 0xf59e0b,
                "footer": {"text": f"NexusAI • {datetime.now().strftime('%H:%M:%S')}"},
            }
            threading.Thread(target=self._send_discord, args=("", [embed]), daemon=True).start()

    # ─── ALERT TYPE: LIQUIDATION CASCADE ─────────────────────

    def alert_liquidation_risk(self, coin: str, direction: str, liquidation_zone: float, current_price: float):
        """Alert when price approaches a major liquidation cluster."""
        if not self._check_cooldown("liquidation", coin):
            return

        distance_pct = abs(liquidation_zone - current_price) / current_price * 100

        self._log_alert("liquidation", f"💥 Liquidation Risk: {coin}", {
            "coin": coin, "direction": direction, "zone": liquidation_zone,
            "price": current_price, "distance_pct": round(distance_pct, 2),
        })

        if self.config["telegram"]["enabled"] and self.config["telegram"].get("send_liquidation_alerts", True):
            msg = (
                f"💥 <b>LIQUIDATION CASCADE RISK: {coin}</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"Direction: {direction}\n"
                f"Current: ${current_price:,.4f}\n"
                f"Liquidation Zone: ${liquidation_zone:,.4f}\n"
                f"Distance: {distance_pct:.1f}%\n"
                f"⚠️ Price approaching major liquidation cluster\n\n"
                f"⏰ {datetime.now().strftime('%H:%M:%S')}"
            )
            threading.Thread(target=self._send_telegram, args=(msg,), daemon=True).start()

        if self.config["discord"]["enabled"] and self.config["discord"].get("send_liquidation_alerts", True):
            embed = {
                "title": f"💥 Liquidation Cascade Risk: {coin}",
                "fields": [
                    {"name": "Price", "value": f"${current_price:,.4f}", "inline": True},
                    {"name": "Liq Zone", "value": f"${liquidation_zone:,.4f}", "inline": True},
                    {"name": "Distance", "value": f"{distance_pct:.1f}%", "inline": True},
                ],
                "color": 0xef4444,
                "footer": {"text": f"NexusAI • {datetime.now().strftime('%H:%M:%S')}"},
            }
            threading.Thread(target=self._send_discord, args=("", [embed]), daemon=True).start()

    # ─── ALERT TYPE: MODEL DRIFT ─────────────────────────────

    def alert_model_drift(self, drift_type: str, severity: str, details: str):
        """Alert when model drift is detected."""
        if not self._check_cooldown("drift", drift_type):
            return

        self._log_alert("drift", f"⚠️ Model Drift: {drift_type}", {
            "type": drift_type, "severity": severity, "details": details,
        })

        if self.config["telegram"]["enabled"] and self.config["telegram"].get("send_drift_alerts", True):
            msg = (
                f"⚠️ <b>MODEL DRIFT DETECTED</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"Type: {drift_type}\n"
                f"Severity: {'🔴 HIGH' if severity == 'high' else '🟡 MEDIUM'}\n"
                f"{details}\n\n"
                f"⏰ {datetime.now().strftime('%H:%M:%S')}"
            )
            threading.Thread(target=self._send_telegram, args=(msg,), daemon=True).start()

    # ─── ALERT TYPE: SIGNAL OUTCOME ──────────────────────────

    def alert_signal_outcome(self, coin: str, direction: str, result: str, profit_r: float):
        """Alert when a tracked signal hits TP or SL."""
        if not self._check_cooldown("outcome", coin):
            return

        emoji = "✅" if result == "tp_hit" else "❌" if result == "sl_hit" else "⏰"
        result_label = "TP HIT" if result == "tp_hit" else "SL HIT" if result == "sl_hit" else "EXPIRED"

        self._log_alert("outcome", f"{emoji} {result_label}: {coin} ({'+' if profit_r > 0 else ''}{profit_r:.2f}R)", {
            "coin": coin, "direction": direction, "result": result, "profit_r": profit_r,
        })

        if self.config["telegram"]["enabled"] and self.config["telegram"].get("send_outcome_alerts", True):
            msg = (
                f"{emoji} <b>SIGNAL {result_label}: {coin}</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"Direction: {direction}\n"
                f"Result: <b>{result_label}</b>\n"
                f"P/L: <b>{'+' if profit_r > 0 else ''}{profit_r:.2f}R</b>\n\n"
                f"⏰ {datetime.now().strftime('%H:%M:%S')}"
            )
            threading.Thread(target=self._send_telegram, args=(msg,), daemon=True).start()

        if self.config["discord"]["enabled"] and self.config["discord"].get("send_outcome_alerts", True):
            color = 0x10b981 if result == "tp_hit" else 0xef4444 if result == "sl_hit" else 0xf59e0b
            embed = {
                "title": f"{emoji} Signal {result_label}: {coin}",
                "fields": [
                    {"name": "Direction", "value": direction, "inline": True},
                    {"name": "Result", "value": result_label, "inline": True},
                    {"name": "P/L", "value": f"{'+' if profit_r > 0 else ''}{profit_r:.2f}R", "inline": True},
                ],
                "color": color,
                "footer": {"text": f"NexusAI • {datetime.now().strftime('%H:%M:%S')}"},
            }
            threading.Thread(target=self._send_discord, args=("", [embed]), daemon=True).start()

    # ─── BULK SIGNAL ALERTS ──────────────────────────────────

    def process_predictions(self, predictions: dict, previous_signals: dict):
        """
        Compare new predictions vs previous to detect new signals.
        Only alert on signals that changed direction.
        """
        try:
            for coin, pred in predictions.items():
                if not isinstance(pred, dict):
                    continue

                direction = pred.get("direction", "HOLD")
                if direction == "HOLD":
                    continue

                # Check if this is a NEW signal (direction changed)
                prev = previous_signals.get(coin, {})
                prev_dir = prev.get("direction", "HOLD") if isinstance(prev, dict) else "HOLD"

                if direction != prev_dir:
                    self.alert_new_signal({
                        "coin": coin.replace("USDT", ""),
                        "direction": direction,
                        "quality_score": pred.get("quality_score", 0),
                        "confidence": pred.get("confidence", 0),
                        "entry_price": pred.get("entry_price", 0),
                        "tp1": pred.get("tp1", 0),
                        "stop_loss": pred.get("stop_loss", 0),
                        "risk_reward": pred.get("risk_reward", 0),
                        "ev_r_multiple": pred.get("ev_r_multiple", 0),
                        "meta_success_prob": pred.get("meta_success_prob", 0),
                        "market_regime": pred.get("market_regime", "unknown"),
                        "signal_type": pred.get("signal_type", "adaptive"),
                        "trade_duration": pred.get("trade_duration", "N/A"),
                        "trade_grade": pred.get("trade_grade", "N/A"),
                    })

                # Check for whale activity
                whale = pred.get("whale_behavior", "none")
                if whale and whale != "none":
                    self.alert_whale_activity(
                        coin.replace("USDT", ""),
                        whale,
                        f"Detected in {coin} prediction"
                    )

                # Check for volatility spikes
                vol = pred.get("volatility", {})
                if isinstance(vol, dict):
                    vol_regime = vol.get("regime", "normal")
                    atr_pct = vol.get("atr_pct", 0)
                    if vol_regime in ("extreme", "high"):
                        self.alert_volatility_spike(coin.replace("USDT", ""), vol_regime, atr_pct)

        except Exception as e:
            print(f"  [Alerts] Error processing predictions: {e}")
            traceback.print_exc()

    # ─── TEST ALERTS ─────────────────────────────────────────

    def test_telegram(self) -> dict:
        """Send a test message to Telegram."""
        msg = (
            "🤖 <b>NexusAI Alert System — Test Message</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "✅ Telegram alerts are working!\n\n"
            "You will receive alerts for:\n"
            "• New AI trading signals\n"
            "• Whale activity\n"
            "• Volatility spikes\n"
            "• Signal outcomes (TP/SL)\n\n"
            f"⏰ {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}"
        )
        success = self._send_telegram(msg)
        return {"success": success, "message": "Test message sent!" if success else "Failed to send test message"}

    def test_discord(self) -> dict:
        """Send a test message to Discord."""
        embed = {
            "title": "🤖 NexusAI Alert System — Test Message",
            "description": "✅ Discord alerts are working!\n\nYou will receive alerts for:\n• New AI trading signals\n• Whale activity\n• Volatility spikes\n• Signal outcomes (TP/SL)",
            "color": 0x6366f1,
            "footer": {"text": f"NexusAI • {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}"},
        }
        success = self._send_discord("", [embed])
        return {"success": success, "message": "Test message sent!" if success else "Failed to send test message"}


# ─── SINGLETON ───────────────────────────────────────────────
_engine: AlertEngine | None = None

def get_alert_engine() -> AlertEngine:
    global _engine
    if _engine is None:
        _engine = AlertEngine()
    return _engine
