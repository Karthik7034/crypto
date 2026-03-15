"use client";
import { useState, useRef, useEffect } from "react";

interface Message {
    id: number;
    role: "user" | "ai";
    content: string;
    timestamp: string;
}

const suggestedPrompts = [
    "What's your analysis on BTC right now?",
    "Should I take profit on my ETH position?",
    "Set up a DCA strategy for SOL",
    "What are the top AI signals today?",
    "Explain the current market regime",
    "Compare BTC vs ETH performance this month",
    "What's happening on-chain with Bitcoin?",
    "Help me optimize my portfolio allocation",
];

const aiResponses: Record<string, string> = {
    default: `**📊 Market Analysis Update**

Based on my multi-model analysis, here's the current market overview:

**Bitcoin (BTC) — $67,842**
- **Signal:** LONG | Confidence: 85%
- RSI(14) at 42.3 — oversold territory with bullish divergence
- Whale accumulation detected: +450 BTC by Galaxy Digital
- Key support: $65,000 | Resistance: $72,000

**Market Regime: BULLISH** (73% confidence)
- Uptrend confirmed across 4H and 1D timeframes
- Volatility: Medium — ideal for momentum strategies
- Sentiment: +65 (Social media turning optimistic)

**🧠 AI Recommendation:**
Consider scaling into a long BTC position with 3 entry layers:
1. **Entry 1:** $67,400 (current) — 40% of position
2. **Entry 2:** $66,200 (support retest) — 35% of position
3. **Entry 3:** $65,000 (strong support) — 25% of position

Stop Loss: $63,800 | Take Profit 1: $70,500 | Take Profit 2: $73,200

*Risk/Reward Ratio: 1:2.8 — Favorable*

Would you like me to set this up as a trade or configure a bot to execute this strategy?`,
};

export default function AIChatContent() {
    const [messages, setMessages] = useState<Message[]>([
        {
            id: 0,
            role: "ai",
            content: `👋 **Welcome to NexusAI Chat!**

I'm your AI-powered crypto trading assistant. I can help you with:

• 📊 **Market Analysis** — Real-time price analysis and predictions
• 🤖 **Bot Configuration** — Set up and optimize trading bots
• 🐋 **Whale Tracking** — Monitor large wallet movements
• 📈 **Trade Execution** — Place trades directly through chat
• 🧠 **Strategy Building** — Design and backtest trading strategies
• 📰 **News Summary** — Get AI-curated market updates

What would you like to know?`,
            timestamp: new Date().toLocaleTimeString(),
        },
    ]);
    const [input, setInput] = useState("");
    const [typing, setTyping] = useState(false);
    const endRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        endRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, typing]);

    const sendMessage = async (text?: string) => {
        const msg = text || input;
        if (!msg.trim()) return;

        const userMsg: Message = {
            id: messages.length,
            role: "user",
            content: msg,
            timestamp: new Date().toLocaleTimeString(),
        };
        setMessages((prev) => [...prev, userMsg]);
        setInput("");
        setTyping(true);

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: msg,
                    history: messages.filter((m) => m.role === "user" || m.role === "ai").map((m) => ({ role: m.role === "ai" ? "assistant" : "user", content: m.content })),
                }),
            });
            const data = await res.json();
            const aiMsg: Message = {
                id: messages.length + 1,
                role: "ai",
                content: data.response || "Sorry, I couldn't process that request. Please try again.",
                timestamp: new Date().toLocaleTimeString(),
            };
            setMessages((prev) => [...prev, aiMsg]);
        } catch {
            const aiMsg: Message = {
                id: messages.length + 1,
                role: "ai",
                content: "⚠️ Connection error. Please check your network and try again.",
                timestamp: new Date().toLocaleTimeString(),
            };
            setMessages((prev) => [...prev, aiMsg]);
        } finally {
            setTyping(false);
        }
    };

    return (
        <div style={{ display: "flex", gap: 16, height: "calc(100vh - 112px)" }}>
            {/* Main Chat */}
            <div style={{ flex: 1, display: "flex", flexDirection: "column" }}>
                {/* Header */}
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                        <div style={{ width: 44, height: 44, borderRadius: "50%", background: "linear-gradient(135deg, #6366f1, #06b6d4)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <svg width="22" height="22" viewBox="0 0 24 24" fill="white"><path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" /></svg>
                        </div>
                        <div>
                            <h1 style={{ fontSize: 20, fontWeight: 800 }}>
                                NexusAI <span className="gradient-text">Assistant</span>
                            </h1>
                            <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12 }}>
                                <div className="live-dot" style={{ width: 6, height: 6 }} />
                                <span style={{ color: "#10b981", fontWeight: 600 }}>Online</span>
                                <span style={{ color: "var(--color-text-muted)" }}>• GPT-4o + 30 AI models</span>
                            </div>
                        </div>
                    </div>
                    <div style={{ display: "flex", gap: 6 }}>
                        <button className="btn btn-ghost btn-sm">Clear Chat</button>
                        <button className="btn btn-secondary btn-sm">Export</button>
                    </div>
                </div>

                {/* Messages */}
                <div
                    className="card"
                    style={{
                        flex: 1,
                        padding: 20,
                        overflowY: "auto",
                        display: "flex",
                        flexDirection: "column",
                        gap: 16,
                    }}
                >
                    {messages.map((msg) => (
                        <div
                            key={msg.id}
                            style={{
                                display: "flex",
                                justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
                                gap: 10,
                            }}
                        >
                            {msg.role === "ai" && (
                                <div style={{ width: 32, height: 32, borderRadius: "50%", background: "linear-gradient(135deg, #6366f1, #06b6d4)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="white"><path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" /></svg>
                                </div>
                            )}
                            <div
                                style={{
                                    maxWidth: "70%",
                                    padding: 16,
                                    borderRadius: "var(--radius-lg)",
                                    background: msg.role === "user" ? "linear-gradient(135deg, #6366f1, #4f46e5)" : "var(--color-bg-secondary)",
                                    border: msg.role === "ai" ? "1px solid var(--color-border)" : "none",
                                    fontSize: 14,
                                    lineHeight: 1.6,
                                    whiteSpace: "pre-wrap",
                                }}
                            >
                                {msg.content}
                                <div style={{ fontSize: 10, color: msg.role === "user" ? "rgba(255,255,255,0.6)" : "var(--color-text-muted)", marginTop: 8 }}>
                                    {msg.timestamp}
                                </div>
                            </div>
                            {msg.role === "user" && (
                                <div style={{ width: 32, height: 32, borderRadius: "50%", background: "var(--color-bg-tertiary)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13, fontWeight: 700, flexShrink: 0, border: "1px solid var(--color-border)" }}>
                                    K
                                </div>
                            )}
                        </div>
                    ))}

                    {typing && (
                        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                            <div style={{ width: 32, height: 32, borderRadius: "50%", background: "linear-gradient(135deg, #6366f1, #06b6d4)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="white"><path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" /></svg>
                            </div>
                            <div style={{ padding: "12px 20px", background: "var(--color-bg-secondary)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)", display: "flex", gap: 4 }}>
                                {[0, 1, 2].map((i) => (
                                    <div
                                        key={i}
                                        style={{
                                            width: 8,
                                            height: 8,
                                            borderRadius: "50%",
                                            background: "#6366f1",
                                            animation: `pulse-glow 1.4s ease-in-out ${i * 0.2}s infinite`,
                                        }}
                                    />
                                ))}
                            </div>
                        </div>
                    )}
                    <div ref={endRef} />
                </div>

                {/* Input */}
                <div style={{ marginTop: 12, display: "flex", gap: 8 }}>
                    <div style={{ flex: 1, position: "relative" }}>
                        <input
                            className="input"
                            placeholder="Ask NexusAI anything about crypto markets..."
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => e.key === "Enter" && sendMessage()}
                            style={{ paddingRight: 80, fontSize: 14, padding: "14px 80px 14px 16px", borderRadius: "var(--radius-lg)" }}
                        />
                        <button
                            className="btn btn-primary"
                            onClick={() => sendMessage()}
                            disabled={!input.trim() || typing}
                            style={{ position: "absolute", right: 4, top: "50%", transform: "translateY(-50%)", padding: "8px 16px", fontSize: 13 }}
                        >
                            Send
                        </button>
                    </div>
                </div>

                {/* Suggested Prompts */}
                <div style={{ display: "flex", gap: 6, marginTop: 8, flexWrap: "wrap" }}>
                    {suggestedPrompts.slice(0, 4).map((p, i) => (
                        <button
                            key={i}
                            className="tag"
                            onClick={() => sendMessage(p)}
                            style={{ cursor: "pointer", fontSize: 11, transition: "all 0.2s" }}
                            onMouseEnter={(e) => { e.currentTarget.style.borderColor = "var(--color-primary)"; e.currentTarget.style.color = "var(--color-text-primary)"; }}
                            onMouseLeave={(e) => { e.currentTarget.style.borderColor = "var(--color-border)"; e.currentTarget.style.color = "var(--color-text-secondary)"; }}
                        >
                            {p}
                        </button>
                    ))}
                </div>
            </div>

            {/* Right Panel */}
            <div style={{ width: 280, display: "flex", flexDirection: "column", gap: 12, flexShrink: 0 }}>
                <div className="card" style={{ padding: 16 }}>
                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>AI Capabilities</h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                        {[
                            { icon: "📊", label: "Market Analysis", desc: "Real-time TA & FA" },
                            { icon: "🤖", label: "Bot Control", desc: "Configure & manage" },
                            { icon: "📈", label: "Trade Execution", desc: "Direct from chat" },
                            { icon: "🔍", label: "Research", desc: "On-chain & sentiment" },
                            { icon: "📋", label: "Portfolio Review", desc: "Optimization tips" },
                            { icon: "⚠️", label: "Risk Alerts", desc: "Proactive warnings" },
                        ].map((c, i) => (
                            <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, padding: "6px 0" }}>
                                <span style={{ fontSize: 18 }}>{c.icon}</span>
                                <div>
                                    <div style={{ fontSize: 12, fontWeight: 600 }}>{c.label}</div>
                                    <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>{c.desc}</div>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                <div className="card" style={{ padding: 16 }}>
                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Quick Actions</h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                        {suggestedPrompts.map((p, i) => (
                            <button
                                key={i}
                                className="btn btn-ghost btn-sm"
                                style={{ justifyContent: "flex-start", fontSize: 12, padding: "8px 10px" }}
                                onClick={() => sendMessage(p)}
                            >
                                {p}
                            </button>
                        ))}
                    </div>
                </div>

                <div className="card" style={{ padding: 16 }}>
                    <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 12 }}>Chat Stats</h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 13 }}>
                        <div style={{ display: "flex", justifyContent: "space-between" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>Messages</span>
                            <span style={{ fontWeight: 600, fontFamily: "var(--font-mono)" }}>{messages.length}</span>
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>Model</span>
                            <span style={{ fontWeight: 600 }}>GPT-4o</span>
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>Context</span>
                            <span style={{ fontWeight: 600, fontFamily: "var(--font-mono)" }}>128K tokens</span>
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between" }}>
                            <span style={{ color: "var(--color-text-muted)" }}>Status</span>
                            <span style={{ fontWeight: 600, color: "#10b981" }}>Active</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
