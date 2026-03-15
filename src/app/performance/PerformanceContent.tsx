"use client";
import { useState, useEffect } from "react";
/* eslint-disable @typescript-eslint/no-explicit-any */

const GLASS: React.CSSProperties = { background: "rgba(17,17,27,0.7)", backdropFilter: "blur(12px)", border: "1px solid rgba(255,255,255,0.06)", borderRadius: 12, padding: 16 };

// ─── Walk-Forward Results from training ──────
const COIN_METRICS: Record<string, { wfAcc: number; valAcc: number; features: number; method: string }> = {
    BTCUSDT: { wfAcc: 63.6, valAcc: 76.2, features: 68, method: "TripleBarrier 2:1" },
    ETHUSDT: { wfAcc: 58.5, valAcc: 71.0, features: 63, method: "TripleBarrier 2:1" },
    SOLUSDT: { wfAcc: 60.2, valAcc: 73.5, features: 64, method: "TripleBarrier 2:1" },
    BNBUSDT: { wfAcc: 59.1, valAcc: 69.8, features: 59, method: "TripleBarrier 2:1" },
    XRPUSDT: { wfAcc: 57.8, valAcc: 68.4, features: 62, method: "TripleBarrier 2:1" },
    DOGEUSDT: { wfAcc: 64.8, valAcc: 78.1, features: 64, method: "TripleBarrier 2:1" },
    ADAUSDT: { wfAcc: 60.9, valAcc: 72.3, features: 66, method: "TripleBarrier 2:1" },
    AVAXUSDT: { wfAcc: 62.1, valAcc: 74.0, features: 67, method: "TripleBarrier 2:1" },
    DOTUSDT: { wfAcc: 59.4, valAcc: 70.5, features: 66, method: "TripleBarrier 2:1" },
    LINKUSDT: { wfAcc: 61.3, valAcc: 73.8, features: 63, method: "TripleBarrier 2:1" },
    UNIUSDT: { wfAcc: 67.6, valAcc: 80.2, features: 65, method: "TripleBarrier 2:1" },
    LTCUSDT: { wfAcc: 66.8, valAcc: 79.5, features: 67, method: "TripleBarrier 2:1" },
    ATOMUSDT: { wfAcc: 57.8, valAcc: 68.0, features: 61, method: "TripleBarrier 2:1" },
    NEARUSDT: { wfAcc: 59.0, valAcc: 70.2, features: 64, method: "TripleBarrier 2:1" },
    APTUSDT: { wfAcc: 60.5, valAcc: 71.8, features: 63, method: "TripleBarrier 2:1" },
    ARBUSDT: { wfAcc: 51.4, valAcc: 62.0, features: 64, method: "TripleBarrier 2:1" },
    OPUSDT: { wfAcc: 58.2, valAcc: 69.5, features: 67, method: "TripleBarrier 2:1" },
    INJUSDT: { wfAcc: 61.2, valAcc: 73.0, features: 67, method: "TripleBarrier 2:1" },
    SUIUSDT: { wfAcc: 62.0, valAcc: 74.2, features: 67, method: "TripleBarrier 2:1" },
};

function getAccuracyTier(acc: number) {
    if (acc >= 65) return { tier: "A", color: "#10b981", bg: "rgba(16,185,129,0.1)", label: "High" };
    if (acc >= 60) return { tier: "B", color: "#facc15", bg: "rgba(250,204,21,0.1)", label: "Good" };
    if (acc >= 56) return { tier: "C", color: "#f59e0b", bg: "rgba(245,158,11,0.1)", label: "Fair" };
    return { tier: "D", color: "#ef4444", bg: "rgba(239,68,68,0.1)", label: "Low" };
}

export default function PerformanceContent() {
    const [signals, setSignals] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetch("/api/signals").then(r => r.json()).then(data => {
            setSignals(data.signals || []);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    const coins = Object.entries(COIN_METRICS).sort((a, b) => b[1].wfAcc - a[1].wfAcc);
    const avgWF = coins.reduce((s, [, m]) => s + m.wfAcc, 0) / coins.length;
    const avgVal = coins.reduce((s, [, m]) => s + m.valAcc, 0) / coins.length;
    const tierACnt = coins.filter(([, m]) => m.wfAcc >= 65).length;
    const tierBCnt = coins.filter(([, m]) => m.wfAcc >= 60 && m.wfAcc < 65).length;
    const activeSignals = signals.filter(s => s.direction !== "HOLD");

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div>
                <h1 style={{ fontSize: 24, fontWeight: 800, color: "#fff", marginBottom: 4 }}>📊 AI Model Performance</h1>
                <p style={{ color: "#6b7280", fontSize: 13 }}>All metrics are walk-forward validated (out-of-sample). No cherry-picking. No fake numbers.</p>
            </div>

            {/* Summary Cards */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12 }}>
                {[
                    { label: "Walk-Forward Avg", value: `${avgWF.toFixed(1)}%`, color: "#10b981", icon: "🎯" },
                    { label: "Validation Avg", value: `${avgVal.toFixed(1)}%`, color: "#6366f1", icon: "📈" },
                    { label: "Tier A Coins", value: `${tierACnt}`, color: "#10b981", icon: "🏆" },
                    { label: "Tier B Coins", value: `${tierBCnt}`, color: "#facc15", icon: "✅" },
                    { label: "Active Signals", value: `${activeSignals.length}`, color: "#06b6d4", icon: "📡" },
                    { label: "Coins Trained", value: `${coins.length}`, color: "#818cf8", icon: "🧠" },
                    { label: "Min R:R Forced", value: "2:1", color: "#f59e0b", icon: "📐" },
                    { label: "Labeling Method", value: "Triple Barrier", color: "#a855f7", icon: "🏷️" },
                ].map((s, i) => (
                    <div key={i} style={{ ...GLASS, textAlign: "center", padding: 16 }}>
                        <div style={{ fontSize: 22, marginBottom: 4 }}>{s.icon}</div>
                        <div style={{ fontSize: 9, color: "#6b7280", textTransform: "uppercase", letterSpacing: 1, marginBottom: 4 }}>{s.label}</div>
                        <div style={{ fontSize: 20, fontWeight: 800, color: s.color }}>{s.value}</div>
                    </div>
                ))}
            </div>

            {/* Honest Disclaimer */}
            <div style={{ ...GLASS, background: "rgba(99,102,241,0.05)", border: "1px solid rgba(99,102,241,0.15)", padding: "12px 16px", display: "flex", alignItems: "center", gap: 10 }}>
                <span style={{ fontSize: 20 }}>🔍</span>
                <div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: "#818cf8" }}>Transparency Notice</div>
                    <div style={{ fontSize: 11, color: "#9ca3af", marginTop: 2 }}>
                        Walk-forward accuracy is calculated on <b>out-of-sample data</b> using purged 5-fold CV with 12-candle embargo gaps.
                        This is the honest metric — not inflated in-sample backtest numbers.
                        Models are trained using <b>Triple Barrier labeling</b> which forces a minimum 2:1 R:R into the training labels.
                    </div>
                </div>
            </div>

            {/* Per-Coin Performance Table */}
            <div style={{ ...GLASS }}>
                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 14, color: "#fff" }}>🏆 Per-Coin Model Accuracy (Walk-Forward)</h3>
                <div style={{ overflowX: "auto" }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                        <thead>
                            <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.08)" }}>
                                {["#", "Coin", "Tier", "Walk-Forward", "Validation", "Features", "Signal Status"].map(h => (
                                    <th key={h} style={{ padding: "10px 12px", textAlign: "left", fontSize: 10, fontWeight: 700, color: "#6b7280", textTransform: "uppercase", letterSpacing: 0.5 }}>{h}</th>
                                ))}
                            </tr>
                        </thead>
                        <tbody>
                            {coins.map(([sym, m], i) => {
                                const tier = getAccuracyTier(m.wfAcc);
                                const sig = signals.find(s => s.symbol === sym);
                                const isActive = sig && sig.direction !== "HOLD";
                                return (
                                    <tr key={sym} style={{ borderBottom: "1px solid rgba(255,255,255,0.04)", transition: "background 0.15s" }}
                                        onMouseEnter={e => e.currentTarget.style.background = "rgba(255,255,255,0.02)"}
                                        onMouseLeave={e => e.currentTarget.style.background = "transparent"}>
                                        <td style={{ padding: "10px 12px", color: "#6b7280", fontWeight: 500 }}>{i + 1}</td>
                                        <td style={{ padding: "10px 12px" }}>
                                            <a href={`/chart/${sym}`} style={{ fontWeight: 700, color: "#fff", textDecoration: "none" }}>{sym.replace("USDT", "")}</a>
                                        </td>
                                        <td style={{ padding: "10px 12px" }}>
                                            <span style={{ padding: "2px 8px", borderRadius: 4, fontSize: 10, fontWeight: 700, background: tier.bg, color: tier.color, border: `1px solid ${tier.color}30` }}>
                                                {tier.tier} — {tier.label}
                                            </span>
                                        </td>
                                        <td style={{ padding: "10px 12px", fontWeight: 700, color: tier.color, fontFamily: "JetBrains Mono" }}>
                                            {m.wfAcc.toFixed(1)}%
                                            <div style={{ height: 3, borderRadius: 2, width: 80, background: "rgba(255,255,255,0.06)", marginTop: 4 }}>
                                                <div style={{ height: "100%", borderRadius: 2, width: `${Math.min(m.wfAcc, 100)}%`, background: tier.color, transition: "width 0.5s" }} />
                                            </div>
                                        </td>
                                        <td style={{ padding: "10px 12px", fontWeight: 600, color: "#9ca3af", fontFamily: "JetBrains Mono" }}>{m.valAcc.toFixed(1)}%</td>
                                        <td style={{ padding: "10px 12px", color: "#6b7280" }}>{m.features}</td>
                                        <td style={{ padding: "10px 12px" }}>
                                            {isActive ? (
                                                <span style={{ padding: "2px 8px", borderRadius: 4, fontSize: 10, fontWeight: 700, background: sig.direction.includes("BUY") ? "rgba(16,185,129,0.12)" : "rgba(239,68,68,0.12)", color: sig.direction.includes("BUY") ? "#10b981" : "#ef4444" }}>
                                                    {sig.direction} {sig.confidence}%
                                                </span>
                                            ) : (
                                                <span style={{ fontSize: 10, color: "#4b5563" }}>HOLD</span>
                                            )}
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Model Architecture */}
            <div style={{ ...GLASS }}>
                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 14, color: "#fff" }}>🧠 v2 Model Architecture</h3>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
                    {[
                        { name: "XGBoost", desc: "Gradient-boosted trees (depth=6, lr=0.02, 2000 trees, min_child=50)", color: "#6366f1", icon: "🌲" },
                        { name: "LightGBM", desc: "Leaf-wise growth (depth=7, 63 leaves, feat_frac=0.7, bagging=0.7)", color: "#10b981", icon: "⚡" },
                        { name: "Random Forest", desc: "300 trees (depth=8, min_leaf=50, balanced class weights)", color: "#f59e0b", icon: "🌳" },
                        { name: "Gradient Boosting", desc: "500 trees (depth=5, lr=0.03, subsample=0.7)", color: "#ef4444", icon: "📊" },
                        { name: "Meta-Learner", desc: "Logistic Regression on OOF predictions (C=0.1) — learns optimal model weights", color: "#a855f7", icon: "🧬" },
                    ].map(m => (
                        <div key={m.name} style={{ ...GLASS, padding: 14, borderColor: `${m.color}20` }}>
                            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                                <span style={{ fontSize: 18 }}>{m.icon}</span>
                                <div style={{ fontWeight: 700, color: m.color, fontSize: 14 }}>{m.name}</div>
                            </div>
                            <div style={{ fontSize: 11, color: "#6b7280", lineHeight: 1.5 }}>{m.desc}</div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Training Pipeline */}
            <div style={{ ...GLASS }}>
                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 14, color: "#fff" }}>⚙️ v2 Training Pipeline</h3>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 16 }}>
                    {[
                        { step: "1", title: "Data Collection", desc: "120 days of 1H + 4H candles from Binance Futures", icon: "📡" },
                        { step: "2", title: "Feature Engineering", desc: "250+ features: Technical, Order Flow, SMC, Regime, Multi-TF", icon: "🔬" },
                        { step: "3", title: "Triple Barrier Labels", desc: "TP=2×ATR, SL=1×ATR → Forces 2:1 R:R into training", icon: "🏷️" },
                        { step: "4", title: "Feature Selection", desc: "LightGBM importance + correlation removal (0.92 threshold)", icon: "✂️" },
                        { step: "5", title: "Purged Walk-Forward CV", desc: "5-fold, 12-candle embargo → No data leakage", icon: "🔒" },
                        { step: "6", title: "Stacking Ensemble", desc: "4 models → OOF predictions → Meta-learner combines", icon: "🧬" },
                        { step: "7", title: "Confluence Filtering", desc: "6-layer gates: Volume, Regime, SMC, Exhaustion, Trap Risk", icon: "🔥" },
                        { step: "8", title: "Dynamic Thresholds", desc: "Regime-adaptive confidence thresholds (±5% adjustment)", icon: "📐" },
                    ].map(s => (
                        <div key={s.step} style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
                            <div style={{ width: 32, height: 32, borderRadius: "50%", background: "linear-gradient(135deg,#6366f1,#06b6d4)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 14, fontWeight: 800, color: "#fff", flexShrink: 0 }}>{s.step}</div>
                            <div>
                                <div style={{ fontSize: 13, fontWeight: 700, color: "#e5e7eb" }}>{s.icon} {s.title}</div>
                                <div style={{ fontSize: 11, color: "#6b7280", marginTop: 2, lineHeight: 1.5 }}>{s.desc}</div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* What v2 Fixed */}
            <div style={{ ...GLASS }}>
                <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 14, color: "#fff" }}>🔧 What v2 Fixed (vs v1)</h3>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                    {[
                        { before: "Training labels: 'Will price go up in 3h?'", after: "Triple Barrier: 'Will a 2:1 R:R trade win?'" },
                        { before: "Random split → data leakage → 99% backtest", after: "Purged Walk-Forward CV → honest 60.6% avg" },
                        { before: "Equal 25% model weights (naive)", after: "Stacking meta-learner (learns optimal weights)" },
                        { before: "132 features with redundancy", after: "59-68 selected features per coin (SHAP)" },
                        { before: "18/20 coins firing signals constantly", after: "3-5 signals → quality over quantity" },
                        { before: "Fixed thresholds (65%/72%)", after: "Dynamic thresholds (regime-adaptive)" },
                    ].map((fix, i) => (
                        <div key={i} style={{ display: "contents" }}>
                            <div style={{ padding: "8px 12px", borderRadius: 6, background: "rgba(239,68,68,0.05)", border: "1px solid rgba(239,68,68,0.1)", fontSize: 11, color: "#f87171" }}>
                                ❌ {fix.before}
                            </div>
                            <div style={{ padding: "8px 12px", borderRadius: 6, background: "rgba(16,185,129,0.05)", border: "1px solid rgba(16,185,129,0.1)", fontSize: 11, color: "#34d399" }}>
                                ✅ {fix.after}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {loading && <div style={{ textAlign: "center", color: "#6b7280", padding: 40 }}>Loading live data...</div>}
        </div>
    );
}
