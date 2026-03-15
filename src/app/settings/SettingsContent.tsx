"use client";
import { useState, useEffect, useCallback } from "react";

/* eslint-disable @typescript-eslint/no-explicit-any */

function Toggle({ on, onToggle }: { on: boolean; onToggle: () => void }) {
    return (
        <div onClick={onToggle} style={{ width: 44, height: 24, borderRadius: 12, background: on ? "#10b981" : "var(--color-bg-tertiary)", cursor: "pointer", padding: 2, transition: "background 0.2s" }}>
            <div style={{ width: 20, height: 20, borderRadius: "50%", background: "white", transition: "margin-left 0.2s", marginLeft: on ? 20 : 0 }} />
        </div>
    );
}

const API = "http://localhost:5000";
const apiKeys = [
    { exchange: "Binance", status: "connected", label: "Main Trading", added: "Feb 12, 2024" },
    { exchange: "Coinbase", status: "connected", label: "DCA Account", added: "Jan 28, 2024" },
    { exchange: "OKX", status: "disconnected", label: "", added: "" },
    { exchange: "Bybit", status: "disconnected", label: "", added: "" },
];

interface AlertEntry { id: string; type: string; title: string; details: any; timestamp: string; read: boolean; }

export default function SettingsContent() {
    const [activeTab, setActiveTab] = useState("profile");
    const [notifications, setNotifications] = useState({ signals: true, whale: true, bot: true, price: true, news: false, email: true, telegram: true, push: true, sms: false });
    const [security, setSecurity] = useState({ twoFactor: true, biometric: false, loginAlerts: true, withdrawWhitelist: true, antiPhishing: true, sessionTimeout: "30" });

    // ─── ALERTS STATE
    const [alertConfig, setAlertConfig] = useState<any>(null);
    const [recentAlerts, setRecentAlerts] = useState<AlertEntry[]>([]);
    const [alertsLoading, setAlertsLoading] = useState(false);
    const [testResult, setTestResult] = useState<{ channel: string; success: boolean; message: string } | null>(null);
    const [tgToken, setTgToken] = useState("");
    const [tgChatId, setTgChatId] = useState("");
    const [tgEnabled, setTgEnabled] = useState(false);
    const [tgMinQuality, setTgMinQuality] = useState(60);
    const [tgOnlyStrong, setTgOnlyStrong] = useState(false);
    const [dcWebhook, setDcWebhook] = useState("");
    const [dcEnabled, setDcEnabled] = useState(false);
    const [dcMinQuality, setDcMinQuality] = useState(60);
    const [dcOnlyStrong, setDcOnlyStrong] = useState(false);
    const [alertTypes, setAlertTypes] = useState({ send_signals: true, send_whale_alerts: true, send_volatility_alerts: true, send_liquidation_alerts: true, send_drift_alerts: true, send_outcome_alerts: true });

    const fetchAlertsConfig = useCallback(async () => {
        try {
            const res = await fetch(`${API}/api/alerts/config`);
            const data = await res.json();
            if (data.success) {
                setAlertConfig(data.config);
                const tg = data.config.telegram || {};
                const dc = data.config.discord || {};
                setTgEnabled(tg.enabled || false);
                setTgMinQuality(tg.min_quality_score || 60);
                setTgOnlyStrong(tg.only_strong_signals || false);
                setDcEnabled(dc.enabled || false);
                setDcMinQuality(dc.min_quality_score || 60);
                setDcOnlyStrong(dc.only_strong_signals || false);
                setAlertTypes({ send_signals: tg.send_signals !== false, send_whale_alerts: tg.send_whale_alerts !== false, send_volatility_alerts: tg.send_volatility_alerts !== false, send_liquidation_alerts: tg.send_liquidation_alerts !== false, send_drift_alerts: tg.send_drift_alerts !== false, send_outcome_alerts: tg.send_outcome_alerts !== false });
            }
        } catch (e) { console.error("Failed to load alerts config", e); }
    }, []);

    const fetchRecentAlerts = useCallback(async () => {
        try {
            const res = await fetch(`${API}/api/alerts/recent?limit=30`);
            const data = await res.json();
            if (data.success) setRecentAlerts(data.alerts || []);
        } catch (e) { /* silent */ }
    }, []);

    useEffect(() => { if (activeTab === "alerts") { fetchAlertsConfig(); fetchRecentAlerts(); } }, [activeTab, fetchAlertsConfig, fetchRecentAlerts]);

    const saveAlertsConfig = async () => {
        setAlertsLoading(true);
        try {
            const payload: any = {
                telegram: { enabled: tgEnabled, min_quality_score: tgMinQuality, only_strong_signals: tgOnlyStrong, ...alertTypes },
                discord: { enabled: dcEnabled, min_quality_score: dcMinQuality, only_strong_signals: dcOnlyStrong, ...alertTypes },
            };
            if (tgToken && !tgToken.includes("...")) payload.telegram.bot_token = tgToken;
            if (tgChatId) payload.telegram.chat_id = tgChatId;
            if (dcWebhook && !dcWebhook.includes("...")) payload.discord.webhook_url = dcWebhook;
            await fetch(`${API}/api/alerts/config`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
            await fetchAlertsConfig();
            setTestResult({ channel: "save", success: true, message: "Settings saved!" });
            setTimeout(() => setTestResult(null), 3000);
        } catch { setTestResult({ channel: "save", success: false, message: "Failed to save" }); }
        setAlertsLoading(false);
    };

    const testAlert = async (channel: string) => {
        setTestResult(null);
        try {
            const res = await fetch(`${API}/api/alerts/test/${channel}`, { method: "POST" });
            const data = await res.json();
            setTestResult({ channel, success: data.success, message: data.message });
        } catch { setTestResult({ channel, success: false, message: "Connection failed" }); }
        setTimeout(() => setTestResult(null), 5000);
    };

    const toggleNotification = (key: string) => setNotifications(prev => ({ ...prev, [key]: !prev[key as keyof typeof prev] }));
    const toggleSecurity = (key: string) => setSecurity(prev => ({ ...prev, [key]: !prev[key as keyof typeof prev] }));
    const toggleAlertType = (key: string) => setAlertTypes(prev => ({ ...prev, [key]: !prev[key as keyof typeof prev] }));

    const alertTypeLabel = (key: string) => ({ send_signals: "New AI Signals", send_whale_alerts: "Whale Activity", send_volatility_alerts: "Volatility Spikes", send_liquidation_alerts: "Liquidation Risk", send_drift_alerts: "Model Drift", send_outcome_alerts: "Signal Outcomes" }[key] || key);
    const alertTypeIcon = (key: string) => ({ send_signals: "📡", send_whale_alerts: "🐳", send_volatility_alerts: "⚡", send_liquidation_alerts: "💥", send_drift_alerts: "⚠️", send_outcome_alerts: "✅" }[key] || "🔔");

    const CARD: React.CSSProperties = { background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 12, padding: 24 };
    const INPUT: React.CSSProperties = { width: "100%", padding: "8px 12px", borderRadius: 8, border: "1px solid var(--color-border)", background: "var(--color-bg-secondary, #0d1117)", color: "#fff", fontSize: 13, fontFamily: "monospace" };

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
                <h1 style={{ fontSize: 28, fontWeight: 800 }}>⚙️ <span className="gradient-text">Settings</span></h1>
                <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>Manage your profile, security, API keys, alerts, and preferences</p>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: 20 }}>
                {/* Left Nav */}
                <div className="card" style={{ padding: 8, height: "fit-content" }}>
                    {[
                        { id: "profile", label: "Profile", icon: "👤" },
                        { id: "security", label: "Security", icon: "🔒" },
                        { id: "api-keys", label: "API Keys", icon: "🔑" },
                        { id: "alerts", label: "Alerts", icon: "🔔" },
                        { id: "notifications", label: "Notifications", icon: "📬" },
                        { id: "trading", label: "Trading", icon: "📊" },
                        { id: "appearance", label: "Appearance", icon: "🎨" },
                    ].map((item) => (
                        <button key={item.id} onClick={() => setActiveTab(item.id)} style={{
                            display: "flex", alignItems: "center", gap: 10, width: "100%", padding: "10px 14px",
                            borderRadius: "var(--radius-md)", background: activeTab === item.id ? "var(--color-bg-elevated)" : "transparent",
                            border: "none", cursor: "pointer", fontSize: 13, fontWeight: activeTab === item.id ? 600 : 400,
                            color: activeTab === item.id ? "var(--color-text-primary)" : "var(--color-text-secondary)", transition: "all 0.2s",
                        }}>
                            <span style={{ fontSize: 16 }}>{item.icon}</span>
                            {item.label}
                            {item.id === "alerts" && <span style={{ marginLeft: "auto", fontSize: 9, padding: "2px 6px", borderRadius: 8, background: "linear-gradient(135deg,#6366f1,#8b5cf6)", color: "#fff", fontWeight: 700 }}>NEW</span>}
                        </button>
                    ))}
                </div>

                {/* Main Content */}
                <div>
                    {/* Profile */}
                    {activeTab === "profile" && (
                        <div style={CARD}>
                            <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 24 }}>Profile Settings</h2>
                            <div style={{ display: "flex", alignItems: "center", gap: 20, marginBottom: 32 }}>
                                <div style={{ width: 80, height: 80, borderRadius: "50%", background: "linear-gradient(135deg, #6366f1, #06b6d4)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 28, fontWeight: 800, color: "white" }}>K</div>
                                <div>
                                    <div style={{ fontSize: 16, fontWeight: 700 }}>Karthik</div>
                                    <div style={{ fontSize: 13, color: "var(--color-text-muted)" }}>karthik@example.com</div>
                                </div>
                            </div>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Full Name</label><input className="input" defaultValue="Karthik" /></div>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Username</label><input className="input" defaultValue="karthik_trader" /></div>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Email</label><input className="input" type="email" defaultValue="karthik@example.com" /></div>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Phone</label><input className="input" type="tel" placeholder="+91..." /></div>
                            </div>
                            <div style={{ display: "flex", gap: 8, marginTop: 24, justifyContent: "flex-end" }}><button className="btn btn-secondary">Cancel</button><button className="btn btn-primary">Save</button></div>
                        </div>
                    )}

                    {/* Security */}
                    {activeTab === "security" && (
                        <div style={CARD}>
                            <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 24 }}>Security Settings</h2>
                            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                                {[
                                    { key: "twoFactor", label: "Two-Factor Authentication", desc: "Google Authenticator / Authy", critical: true },
                                    { key: "loginAlerts", label: "Login Alerts", desc: "Email when someone logs in" },
                                    { key: "withdrawWhitelist", label: "Withdrawal Whitelist", desc: "Pre-approved addresses only", critical: true },
                                ].map((item) => (
                                    <div key={item.key} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: 16, background: "var(--color-bg-secondary)", borderRadius: "var(--radius-md)", borderLeft: item.critical ? "3px solid #f59e0b" : "none" }}>
                                        <div><div style={{ fontSize: 14, fontWeight: 600 }}>{item.label}</div><div style={{ fontSize: 12, color: "var(--color-text-muted)", marginTop: 2 }}>{item.desc}</div></div>
                                        <Toggle on={!!security[item.key as keyof typeof security]} onToggle={() => toggleSecurity(item.key)} />
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* API Keys */}
                    {activeTab === "api-keys" && (
                        <div style={CARD}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
                                <h2 style={{ fontSize: 18, fontWeight: 700 }}>API Key Management</h2>
                                <button className="btn btn-primary btn-sm">+ Connect Exchange</button>
                            </div>
                            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                                {apiKeys.map((api, i) => (
                                    <div key={i} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: 18, background: "var(--color-bg-secondary)", borderRadius: "var(--radius-md)", borderLeft: `3px solid ${api.status === "connected" ? "#10b981" : "var(--color-border)"}` }}>
                                        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                                            <div style={{ width: 44, height: 44, borderRadius: "var(--radius-md)", background: api.status === "connected" ? "rgba(16,185,129,0.1)" : "var(--color-bg-tertiary)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 18 }}>{api.status === "connected" ? "🔗" : "⊘"}</div>
                                            <div><div style={{ fontSize: 15, fontWeight: 600 }}>{api.exchange}</div>{api.label && <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>{api.label} • Added {api.added}</div>}</div>
                                        </div>
                                        <span className={`badge ${api.status === "connected" ? "badge-success" : "badge-warning"}`}>{api.status === "connected" ? "Connected" : "Not Connected"}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* ═══════════ ALERTS TAB ═══════════ */}
                    {activeTab === "alerts" && (
                        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                            {/* Header with Save */}
                            <div style={CARD}>
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                    <div>
                                        <h2 style={{ fontSize: 18, fontWeight: 700 }}>🔔 Real-Time Alert Configuration</h2>
                                        <p style={{ fontSize: 12, color: "var(--color-text-muted)", marginTop: 4 }}>Configure Telegram & Discord to receive instant trading alerts</p>
                                    </div>
                                    <button className="btn btn-primary" onClick={saveAlertsConfig} disabled={alertsLoading} style={{ minWidth: 120 }}>{alertsLoading ? "⏳ Saving..." : "💾 Save Config"}</button>
                                </div>
                                {testResult && (
                                    <div style={{ marginTop: 10, padding: "8px 12px", borderRadius: 8, background: testResult.success ? "rgba(16,185,129,0.1)" : "rgba(239,68,68,0.1)", border: `1px solid ${testResult.success ? "#10b98130" : "#ef444430"}`, fontSize: 12, color: testResult.success ? "#10b981" : "#ef4444", fontWeight: 600 }}>
                                        {testResult.success ? "✅" : "❌"} {testResult.message}
                                    </div>
                                )}
                            </div>

                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                                {/* TELEGRAM */}
                                <div style={{ ...CARD, borderLeft: tgEnabled ? "3px solid #06b6d4" : "3px solid var(--color-border)" }}>
                                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                            <span style={{ fontSize: 24 }}>✈️</span>
                                            <div><div style={{ fontSize: 15, fontWeight: 700 }}>Telegram</div><div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Bot API alerts</div></div>
                                        </div>
                                        <Toggle on={tgEnabled} onToggle={() => setTgEnabled(!tgEnabled)} />
                                    </div>
                                    <div style={{ display: "flex", flexDirection: "column", gap: 12, opacity: tgEnabled ? 1 : 0.4, pointerEvents: tgEnabled ? "auto" : "none" }}>
                                        <div>
                                            <label style={{ fontSize: 11, fontWeight: 600, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Bot Token</label>
                                            <input style={INPUT} type="password" placeholder="123456:ABC-DEF..." value={tgToken} onChange={e => setTgToken(e.target.value)} />
                                            <div style={{ fontSize: 10, color: "var(--color-text-muted)", marginTop: 2 }}>Get from <a href="https://t.me/BotFather" target="_blank" rel="noreferrer" style={{ color: "#06b6d4" }}>@BotFather</a></div>
                                        </div>
                                        <div>
                                            <label style={{ fontSize: 11, fontWeight: 600, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Chat ID</label>
                                            <input style={INPUT} placeholder="-1001234567890" value={tgChatId} onChange={e => setTgChatId(e.target.value)} />
                                            <div style={{ fontSize: 10, color: "var(--color-text-muted)", marginTop: 2 }}>Get from <a href="https://t.me/userinfobot" target="_blank" rel="noreferrer" style={{ color: "#06b6d4" }}>@userinfobot</a></div>
                                        </div>
                                        <div>
                                            <label style={{ fontSize: 11, fontWeight: 600, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Min Quality Score</label>
                                            <div style={{ display: "flex", gap: 4 }}>
                                                {[0, 50, 60, 70, 80].map(q => (
                                                    <button key={q} onClick={() => setTgMinQuality(q)} style={{ flex: 1, padding: "6px 0", borderRadius: 6, border: "1px solid var(--color-border)", cursor: "pointer", fontWeight: 600, fontSize: 11, background: tgMinQuality === q ? "#6366f1" : "transparent", color: tgMinQuality === q ? "#fff" : "var(--color-text-muted)" }}>{q === 0 ? "All" : `≥${q}`}</button>
                                                ))}
                                            </div>
                                        </div>
                                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                            <span style={{ fontSize: 12 }}>Only STRONG signals</span>
                                            <Toggle on={tgOnlyStrong} onToggle={() => setTgOnlyStrong(!tgOnlyStrong)} />
                                        </div>
                                        <button onClick={() => testAlert("telegram")} style={{ width: "100%", padding: "8px 0", borderRadius: 8, border: "1px solid #06b6d4", background: "rgba(6,182,212,0.1)", color: "#06b6d4", fontWeight: 700, fontSize: 12, cursor: "pointer" }}>📤 Send Test Message</button>
                                    </div>
                                    {alertConfig?.telegram?.bot_token && alertConfig.telegram.bot_token !== "" && (
                                        <div style={{ marginTop: 8, fontSize: 10, color: "#10b981", fontWeight: 600 }}>✅ Token: {alertConfig.telegram.bot_token}</div>
                                    )}
                                </div>

                                {/* DISCORD */}
                                <div style={{ ...CARD, borderLeft: dcEnabled ? "3px solid #7c3aed" : "3px solid var(--color-border)" }}>
                                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                            <span style={{ fontSize: 24 }}>🎮</span>
                                            <div><div style={{ fontSize: 15, fontWeight: 700 }}>Discord</div><div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>Webhook alerts</div></div>
                                        </div>
                                        <Toggle on={dcEnabled} onToggle={() => setDcEnabled(!dcEnabled)} />
                                    </div>
                                    <div style={{ display: "flex", flexDirection: "column", gap: 12, opacity: dcEnabled ? 1 : 0.4, pointerEvents: dcEnabled ? "auto" : "none" }}>
                                        <div>
                                            <label style={{ fontSize: 11, fontWeight: 600, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Webhook URL</label>
                                            <input style={INPUT} type="password" placeholder="https://discord.com/api/webhooks/..." value={dcWebhook} onChange={e => setDcWebhook(e.target.value)} />
                                            <div style={{ fontSize: 10, color: "var(--color-text-muted)", marginTop: 2 }}>Server Settings → Integrations → Webhooks</div>
                                        </div>
                                        <div>
                                            <label style={{ fontSize: 11, fontWeight: 600, color: "var(--color-text-muted)", display: "block", marginBottom: 4 }}>Min Quality Score</label>
                                            <div style={{ display: "flex", gap: 4 }}>
                                                {[0, 50, 60, 70, 80].map(q => (
                                                    <button key={q} onClick={() => setDcMinQuality(q)} style={{ flex: 1, padding: "6px 0", borderRadius: 6, border: "1px solid var(--color-border)", cursor: "pointer", fontWeight: 600, fontSize: 11, background: dcMinQuality === q ? "#7c3aed" : "transparent", color: dcMinQuality === q ? "#fff" : "var(--color-text-muted)" }}>{q === 0 ? "All" : `≥${q}`}</button>
                                                ))}
                                            </div>
                                        </div>
                                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                                            <span style={{ fontSize: 12 }}>Only STRONG signals</span>
                                            <Toggle on={dcOnlyStrong} onToggle={() => setDcOnlyStrong(!dcOnlyStrong)} />
                                        </div>
                                        <button onClick={() => testAlert("discord")} style={{ width: "100%", padding: "8px 0", borderRadius: 8, border: "1px solid #7c3aed", background: "rgba(124,58,237,0.1)", color: "#7c3aed", fontWeight: 700, fontSize: 12, cursor: "pointer" }}>📤 Send Test Message</button>
                                    </div>
                                    {alertConfig?.discord?.webhook_url && alertConfig.discord.webhook_url !== "" && (
                                        <div style={{ marginTop: 8, fontSize: 10, color: "#10b981", fontWeight: 600 }}>✅ Webhook: {alertConfig.discord.webhook_url}</div>
                                    )}
                                </div>
                            </div>

                            {/* ALERT TYPES */}
                            <div style={CARD}>
                                <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>📋 Alert Types</h3>
                                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
                                    {Object.entries(alertTypes).map(([key, on]) => (
                                        <div key={key} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "10px 12px", borderRadius: 8, background: "var(--color-bg-secondary, rgba(255,255,255,0.03))" }}>
                                            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                                                <span style={{ fontSize: 16 }}>{alertTypeIcon(key)}</span>
                                                <span style={{ fontSize: 12, fontWeight: 600 }}>{alertTypeLabel(key)}</span>
                                            </div>
                                            <Toggle on={on} onToggle={() => toggleAlertType(key)} />
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* SETUP GUIDE */}
                            <div style={{ ...CARD, background: "rgba(99,102,241,0.04)", borderColor: "rgba(99,102,241,0.15)" }}>
                                <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 10 }}>🔧 Setup Guide</h3>
                                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, fontSize: 12, color: "var(--color-text-muted)", lineHeight: 1.7 }}>
                                    <div>
                                        <div style={{ fontWeight: 700, color: "#06b6d4", marginBottom: 4 }}>✈️ Telegram Setup</div>
                                        <div>1. Open Telegram, search <b>@BotFather</b></div>
                                        <div>2. Send <code>/newbot</code> and follow instructions</div>
                                        <div>3. Copy the <b>API Token</b> → paste above</div>
                                        <div>4. Send <code>/start</code> to your new bot</div>
                                        <div>5. Get Chat ID from <b>@userinfobot</b></div>
                                        <div>6. Paste Chat ID above and test!</div>
                                    </div>
                                    <div>
                                        <div style={{ fontWeight: 700, color: "#7c3aed", marginBottom: 4 }}>🎮 Discord Setup</div>
                                        <div>1. Open Discord Server Settings</div>
                                        <div>2. Go to <b>Integrations → Webhooks</b></div>
                                        <div>3. Click <b>New Webhook</b></div>
                                        <div>4. Choose a channel for alerts</div>
                                        <div>5. Copy the <b>Webhook URL</b></div>
                                        <div>6. Paste above and test!</div>
                                    </div>
                                </div>
                            </div>

                            {/* RECENT ALERTS */}
                            <div style={CARD}>
                                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                                    <h3 style={{ fontSize: 14, fontWeight: 700 }}>📨 Recent Alerts ({recentAlerts.length})</h3>
                                    <button className="btn btn-ghost btn-sm" onClick={fetchRecentAlerts} style={{ fontSize: 11 }}>⟳ Refresh</button>
                                </div>
                                {recentAlerts.length === 0 ? (
                                    <div style={{ textAlign: "center", padding: 30, color: "var(--color-text-muted)", fontSize: 13 }}>No alerts yet. Alerts appear when signals change direction.</div>
                                ) : (
                                    <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 300, overflowY: "auto" }}>
                                        {recentAlerts.map((alert) => {
                                            const tc: Record<string, string> = { signal: "#6366f1", whale: "#f59e0b", volatility: "#ef4444", liquidation: "#dc2626", drift: "#f59e0b", outcome: "#10b981" };
                                            return (
                                                <div key={alert.id} style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", borderRadius: 8, background: alert.read ? "transparent" : "rgba(99,102,241,0.04)", borderLeft: `3px solid ${tc[alert.type] || "#6b7280"}` }}>
                                                    <div style={{ flex: 1 }}>
                                                        <div style={{ fontSize: 12, fontWeight: 600 }}>{alert.title}</div>
                                                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{new Date(alert.timestamp).toLocaleString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit", day: "2-digit", month: "short" })}</div>
                                                    </div>
                                                    <span style={{ fontSize: 9, padding: "2px 6px", borderRadius: 4, background: `${tc[alert.type] || "#6b7280"}15`, color: tc[alert.type] || "#6b7280", fontWeight: 600, textTransform: "uppercase" }}>{alert.type}</span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* Notifications */}
                    {activeTab === "notifications" && (
                        <div style={CARD}>
                            <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 24 }}>Notification Preferences</h2>
                            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                                {[ { key: "signals", label: "AI Signals", icon: "📡" }, { key: "whale", label: "Whale Alerts", icon: "🐋" }, { key: "bot", label: "Bot Activity", icon: "🤖" }, { key: "price", label: "Price Alerts", icon: "💰" }, { key: "news", label: "Breaking News", icon: "📰" } ].map(n => (
                                    <div key={n.key} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "12px 0", borderBottom: "1px solid var(--color-border)" }}>
                                        <div style={{ display: "flex", alignItems: "center", gap: 12 }}><span style={{ fontSize: 20 }}>{n.icon}</span><span style={{ fontSize: 14, fontWeight: 600 }}>{n.label}</span></div>
                                        <Toggle on={!!notifications[n.key as keyof typeof notifications]} onToggle={() => toggleNotification(n.key)} />
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Trading */}
                    {activeTab === "trading" && (
                        <div style={CARD}>
                            <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 24 }}>Trading Preferences</h2>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Default Exchange</label><select className="input"><option>Binance</option><option>Coinbase</option></select></div>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Default Pair</label><select className="input"><option>BTC/USDT</option><option>ETH/USDT</option></select></div>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Default Leverage</label><select className="input"><option>1x</option><option>3x</option><option>5x</option><option>10x</option></select></div>
                                <div><label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Order Type</label><select className="input"><option>Market</option><option>Limit</option></select></div>
                            </div>
                            <div style={{ display: "flex", gap: 8, marginTop: 24, justifyContent: "flex-end" }}><button className="btn btn-primary">Save</button></div>
                        </div>
                    )}

                    {/* Appearance */}
                    {activeTab === "appearance" && (
                        <div style={CARD}>
                            <h2 style={{ fontSize: 18, fontWeight: 700, marginBottom: 24 }}>Appearance</h2>
                            <div>
                                <label style={{ fontSize: 14, fontWeight: 600, marginBottom: 10, display: "block" }}>Theme</label>
                                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                                    {[{ name: "Dark", bg: "#0a0e1a", active: true }, { name: "Midnight", bg: "#141824" }, { name: "AMOLED", bg: "#000" }].map(t => (
                                        <div key={t.name} style={{ padding: 16, borderRadius: "var(--radius-md)", background: t.bg, border: t.active ? "2px solid #6366f1" : "2px solid var(--color-border)", cursor: "pointer", textAlign: "center" }}>
                                            <div style={{ fontSize: 13, fontWeight: 600 }}>{t.name}</div>
                                            {t.active && <span className="badge badge-primary" style={{ fontSize: 9 }}>Active</span>}
                                        </div>
                                    ))}
                                </div>
                            </div>
                            <div style={{ marginTop: 20 }}>
                                <label style={{ fontSize: 14, fontWeight: 600, marginBottom: 10, display: "block" }}>Accent Color</label>
                                <div style={{ display: "flex", gap: 8 }}>
                                    {["#6366f1","#06b6d4","#10b981","#f59e0b","#ef4444","#ec4899","#8b5cf6"].map(c => (
                                        <div key={c} style={{ width: 36, height: 36, borderRadius: "50%", background: c, cursor: "pointer", border: c === "#6366f1" ? "3px solid white" : "3px solid transparent" }} />
                                    ))}
                                </div>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
