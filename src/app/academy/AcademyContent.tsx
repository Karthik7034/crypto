"use client";
import { useState } from "react";

const courses = [
    {
        id: 1, title: "Crypto Trading Fundamentals", level: "Beginner", lessons: 24, duration: "6h 30m",
        progress: 100, rating: 4.9, students: 12400, icon: "📚",
        desc: "Master the basics of cryptocurrency trading, from reading charts to placing your first trade.",
        tags: ["Charts", "Orders", "Risk"],
        color: "#10b981",
    },
    {
        id: 2, title: "Technical Analysis Mastery", level: "Intermediate", lessons: 36, duration: "12h",
        progress: 68, rating: 4.8, students: 8900, icon: "📊",
        desc: "Learn advanced charting, candlestick patterns, indicators (RSI, MACD, Bollinger), and price action.",
        tags: ["RSI", "MACD", "Patterns"],
        color: "#06b6d4",
    },
    {
        id: 3, title: "AI-Powered Trading Strategies", level: "Advanced", lessons: 18, duration: "8h",
        progress: 32, rating: 4.9, students: 5600, icon: "🧠",
        desc: "Leverage AI signals, ensemble models, and reinforcement learning agents for automated trading.",
        tags: ["AI", "ML", "Signals"],
        color: "#6366f1",
    },
    {
        id: 4, title: "DeFi Deep Dive", level: "Intermediate", lessons: 28, duration: "10h",
        progress: 0, rating: 4.7, students: 7200, icon: "🏦",
        desc: "Understand yield farming, liquidity pools, DEXs, lending protocols, and DeFi risk management.",
        tags: ["DeFi", "Yield", "Pools"],
        color: "#f59e0b",
    },
    {
        id: 5, title: "On-Chain Analysis & Whale Tracking", level: "Advanced", lessons: 20, duration: "7h",
        progress: 0, rating: 4.8, students: 4300, icon: "⛓️",
        desc: "Decode on-chain metrics, MVRV, NUPL, exchange flows, whale movements, and smart money signals.",
        tags: ["On-Chain", "Whales", "Metrics"],
        color: "#8b5cf6",
    },
    {
        id: 6, title: "Trading Bot Development", level: "Expert", lessons: 32, duration: "14h",
        progress: 0, rating: 4.9, students: 3100, icon: "🤖",
        desc: "Build and deploy trading bots — from grid and DCA strategies to fully autonomous AI agents.",
        tags: ["Bots", "Python", "API"],
        color: "#ec4899",
    },
    {
        id: 7, title: "Risk Management & Psychology", level: "Beginner", lessons: 16, duration: "5h",
        progress: 85, rating: 4.9, students: 15200, icon: "🛡️",
        desc: "Master position sizing, stop losses, portfolio risk, and the psychology of profitable trading.",
        tags: ["Risk", "Psychology", "Sizing"],
        color: "#ef4444",
    },
    {
        id: 8, title: "Macro Economics & Crypto", level: "Intermediate", lessons: 22, duration: "8h",
        progress: 0, rating: 4.6, students: 6800, icon: "🌍",
        desc: "How central bank policy, inflation, geopolitics, and monetary cycles impact crypto markets.",
        tags: ["Macro", "Fed", "Cycles"],
        color: "#14b8a6",
    },
];

const certifications = [
    { name: "Certified Crypto Trader (CCT)", courses: 3, earned: true, icon: "🏅" },
    { name: "AI Trading Specialist", courses: 2, earned: false, icon: "🎖️" },
    { name: "DeFi Expert", courses: 2, earned: false, icon: "🏆" },
    { name: "On-Chain Analyst", courses: 2, earned: false, icon: "📜" },
];

const leaderboard = [
    { rank: 1, name: "CryptoWhiz", xp: 24500, level: 42, badge: "🏆" },
    { rank: 2, name: "AlphaTrader", xp: 22100, level: 39, badge: "🥈" },
    { rank: 3, name: "DeFi_Master", xp: 19800, level: 36, badge: "🥉" },
    { rank: 4, name: "Karthik", xp: 18200, level: 34, badge: "⭐" },
    { rank: 5, name: "SolanaGuru", xp: 16900, level: 31, badge: "" },
    { rank: 6, name: "BitMaxi", xp: 15400, level: 29, badge: "" },
];

export default function AcademyContent() {
    const [activeTab, setActiveTab] = useState("courses");
    const [levelFilter, setLevelFilter] = useState("all");

    const filteredCourses = levelFilter === "all" ? courses : courses.filter((c) => c.level.toLowerCase() === levelFilter);

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Header */}
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                    <h1 style={{ fontSize: 28, fontWeight: 800 }}>
                        🎓 <span className="gradient-text">Trading</span> Academy
                    </h1>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 4 }}>
                        Master crypto trading with structured courses, certifications, and a global leaderboard
                    </p>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                    <div style={{ padding: "8px 16px", borderRadius: "var(--radius-md)", background: "rgba(99, 102, 241, 0.1)", border: "1px solid rgba(99, 102, 241, 0.2)" }}>
                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>Your XP</div>
                        <div style={{ fontSize: 18, fontWeight: 800, fontFamily: "var(--font-mono)", color: "#818cf8" }}>18,200</div>
                    </div>
                    <div style={{ padding: "8px 16px", borderRadius: "var(--radius-md)", background: "rgba(16, 185, 129, 0.1)", border: "1px solid rgba(16, 185, 129, 0.2)" }}>
                        <div style={{ fontSize: 10, color: "var(--color-text-muted)" }}>Level</div>
                        <div style={{ fontSize: 18, fontWeight: 800, fontFamily: "var(--font-mono)", color: "#10b981" }}>34</div>
                    </div>
                </div>
            </div>

            {/* Progress Overview */}
            <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
                {[
                    { label: "Courses Completed", value: "2 / 8", icon: "📚", color: "#10b981" },
                    { label: "Lessons Watched", value: "94", icon: "🎬" },
                    { label: "Certifications", value: "1 / 4", icon: "🏅", color: "#f59e0b" },
                    { label: "Learning Streak", value: "14 days 🔥", icon: "📆", color: "#ef4444" },
                ].map((s, i) => (
                    <div key={i} className="stat-card" style={{ padding: 16 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                            <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>{s.label}</span>
                            <span style={{ fontSize: 16 }}>{s.icon}</span>
                        </div>
                        <div style={{ fontSize: 22, fontWeight: 800, fontFamily: "var(--font-mono)", color: s.color }}>{s.value}</div>
                    </div>
                ))}
            </div>

            {/* Tabs */}
            <div className="tab-group" style={{ width: "fit-content" }}>
                {["courses", "certifications", "leaderboard"].map((t) => (
                    <button key={t} className={`tab ${activeTab === t ? "active" : ""}`} onClick={() => setActiveTab(t)} style={{ textTransform: "capitalize" }}>{t}</button>
                ))}
            </div>

            {activeTab === "courses" && (
                <>
                    {/* Level Filter */}
                    <div style={{ display: "flex", gap: 8 }}>
                        {["all", "beginner", "intermediate", "advanced", "expert"].map((l) => (
                            <button key={l} className={`tag ${levelFilter === l ? "gradient-text" : ""}`} onClick={() => setLevelFilter(l)}
                                style={{
                                    cursor: "pointer", textTransform: "capitalize", fontSize: 12,
                                    borderColor: levelFilter === l ? "var(--color-primary)" : undefined,
                                    fontWeight: levelFilter === l ? 700 : 400,
                                }}
                            >
                                {l}
                            </button>
                        ))}
                    </div>

                    {/* Course Grid */}
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(340px, 1fr))", gap: 16 }}>
                        {filteredCourses.map((course) => (
                            <div key={course.id} className="card" style={{ padding: 0, overflow: "hidden" }}>
                                {/* Color bar */}
                                <div style={{ height: 4, background: course.color }} />
                                <div style={{ padding: 24 }}>
                                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
                                        <div style={{ fontSize: 40 }}>{course.icon}</div>
                                        <span className={`badge ${course.level === "Beginner" ? "badge-success" : course.level === "Intermediate" ? "badge-warning" : course.level === "Advanced" ? "badge-primary" : "badge-danger"}`}>
                                            {course.level}
                                        </span>
                                    </div>
                                    <h3 style={{ fontSize: 17, fontWeight: 700, marginBottom: 6 }}>{course.title}</h3>
                                    <p style={{ fontSize: 13, color: "var(--color-text-secondary)", lineHeight: 1.5, marginBottom: 12 }}>{course.desc}</p>

                                    <div style={{ display: "flex", gap: 6, marginBottom: 14, flexWrap: "wrap" }}>
                                        {course.tags.map((t) => (
                                            <span key={t} className="tag" style={{ fontSize: 10 }}>{t}</span>
                                        ))}
                                    </div>

                                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "var(--color-text-muted)", marginBottom: 12 }}>
                                        <span>📖 {course.lessons} lessons</span>
                                        <span>⏱️ {course.duration}</span>
                                        <span>⭐ {course.rating}</span>
                                        <span>👥 {course.students.toLocaleString()}</span>
                                    </div>

                                    {/* Progress */}
                                    {course.progress > 0 && (
                                        <div style={{ marginBottom: 14 }}>
                                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, marginBottom: 4 }}>
                                                <span style={{ color: "var(--color-text-muted)" }}>Progress</span>
                                                <span style={{ fontWeight: 600, fontFamily: "var(--font-mono)", color: course.progress === 100 ? "#10b981" : "#818cf8" }}>
                                                    {course.progress}%
                                                </span>
                                            </div>
                                            <div className="progress-bar" style={{ height: 5 }}>
                                                <div className="progress-bar-fill" style={{ width: `${course.progress}%`, background: course.progress === 100 ? "#10b981" : course.color }} />
                                            </div>
                                        </div>
                                    )}

                                    <button className={`btn ${course.progress === 100 ? "btn-secondary" : course.progress > 0 ? "btn-primary" : "btn-secondary"}`} style={{ width: "100%" }}>
                                        {course.progress === 100 ? "✅ Completed — Review" : course.progress > 0 ? "▶ Continue Learning" : "Start Course"}
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                </>
            )}

            {activeTab === "certifications" && (
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 16 }}>
                    {certifications.map((cert, i) => (
                        <div key={i} className="card" style={{ padding: 24, textAlign: "center", position: "relative", overflow: "hidden" }}>
                            {cert.earned && (
                                <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 3, background: "linear-gradient(90deg, #f59e0b, #fbbf24)" }} />
                            )}
                            <div style={{ fontSize: 56, marginBottom: 12 }}>{cert.icon}</div>
                            <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 6 }}>{cert.name}</h3>
                            <p style={{ fontSize: 13, color: "var(--color-text-muted)", marginBottom: 16 }}>
                                Complete {cert.courses} courses to earn this certification
                            </p>
                            {cert.earned ? (
                                <span className="badge badge-success" style={{ padding: "6px 16px", fontSize: 12 }}>✅ Earned</span>
                            ) : (
                                <button className="btn btn-secondary btn-sm">View Requirements</button>
                            )}
                        </div>
                    ))}
                </div>
            )}

            {activeTab === "leaderboard" && (
                <div className="card" style={{ padding: 20 }}>
                    <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 16 }}>🏆 Global Leaderboard</h3>
                    <table className="table">
                        <thead>
                            <tr>
                                <th>Rank</th><th>Trader</th><th style={{ textAlign: "right" }}>XP</th><th style={{ textAlign: "right" }}>Level</th><th style={{ textAlign: "right" }}>Badge</th>
                            </tr>
                        </thead>
                        <tbody>
                            {leaderboard.map((p) => (
                                <tr key={p.rank} style={{ background: p.name === "Karthik" ? "rgba(99, 102, 241, 0.08)" : undefined }}>
                                    <td>
                                        <span style={{ fontWeight: 800, fontSize: 16, fontFamily: "var(--font-mono)", color: p.rank <= 3 ? "#f59e0b" : "var(--color-text-muted)" }}>
                                            #{p.rank}
                                        </span>
                                    </td>
                                    <td>
                                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                            <div style={{ width: 36, height: 36, borderRadius: "50%", background: p.name === "Karthik" ? "linear-gradient(135deg, #6366f1, #06b6d4)" : "var(--color-bg-tertiary)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 14, fontWeight: 700, border: "1px solid var(--color-border)" }}>
                                                {p.name[0]}
                                            </div>
                                            <div>
                                                <span style={{ fontWeight: 600, fontSize: 14 }}>{p.name}</span>
                                                {p.name === "Karthik" && <span style={{ fontSize: 10, color: "#818cf8", marginLeft: 6 }}>← You</span>}
                                            </div>
                                        </div>
                                    </td>
                                    <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontWeight: 600, fontSize: 14 }}>{p.xp.toLocaleString()}</td>
                                    <td style={{ textAlign: "right" }}>
                                        <span style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: 14, color: "#818cf8" }}>Lv.{p.level}</span>
                                    </td>
                                    <td style={{ textAlign: "right", fontSize: 20 }}>{p.badge}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}
