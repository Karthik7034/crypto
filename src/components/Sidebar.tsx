"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
    {
        label: "Dashboard",
        href: "/dashboard",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
            </svg>
        ),
    },
    {
        label: "Trade",
        href: "/trade",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" /><polyline points="16 7 22 7 22 13" />
            </svg>
        ),
    },
    {
        label: "AI Signals",
        href: "/signals",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2a4 4 0 0 0-4 4c0 2 2 3 2 6H14c0-3 2-4 2-6a4 4 0 0 0-4-4z" /><line x1="10" y1="16" x2="14" y2="16" /><line x1="10" y1="20" x2="14" y2="20" /><line x1="11" y1="16" x2="11" y2="20" /><line x1="13" y1="16" x2="13" y2="20" />
            </svg>
        ),
        badge: "LIVE",
    },
    {
        label: "Charts",
        href: "/chart/BTCUSDT",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M3 3v18h18" /><path d="M7 16l4-8 4 4 4-8" />
            </svg>
        ),
        badge: "NEW",
    },
    {
        label: "Performance",
        href: "/performance",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 20V10" /><path d="M18 20V4" /><path d="M6 20v-4" />
            </svg>
        ),
        badge: "NEW",
    },
    {
        label: "Bots",
        href: "/bots",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="11" width="18" height="10" rx="2" /><circle cx="12" cy="5" r="3" /><line x1="12" y1="8" x2="12" y2="11" /><circle cx="8" cy="16" r="1" /><circle cx="16" cy="16" r="1" />
            </svg>
        ),
    },
    {
        label: "Portfolio",
        href: "/portfolio",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 12V7H5a2 2 0 0 1 0-4h14v4" /><path d="M3 5v14a2 2 0 0 0 2 2h16v-5" /><path d="M18 12a2 2 0 0 0 0 4h4v-4h-4z" />
            </svg>
        ),
    },
    {
        label: "Backtest",
        href: "/backtest",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10" /><polyline points="12 6 12 12 16 14" />
            </svg>
        ),
    },
    {
        label: "Whales",
        href: "/whales",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M2 12c2-4 6-7 10-7s8 3 10 7c-2 4-6 7-10 7s-8-3-10-7z" /><circle cx="12" cy="12" r="3" />
            </svg>
        ),
    },
    {
        label: "On-Chain",
        href: "/onchain",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" /><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
            </svg>
        ),
    },
    {
        label: "News",
        href: "/news",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6z" /><path d="M14 2v6h6" /><path d="M16 13H8" /><path d="M16 17H8" /><path d="M10 9H8" />
            </svg>
        ),
        badge: "LIVE",
    },
    {
        label: "Heatmap",
        href: "/heatmap",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" />
            </svg>
        ),
        badge: "NEW",
    },
    {
        label: "AI Chat",
        href: "/ai-chat",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
            </svg>
        ),
        badge: "AI",
    },
];

const bottomItems = [
    {
        label: "Academy",
        href: "/academy",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z" /><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z" />
            </svg>
        ),
    },
    {
        label: "Settings",
        href: "/settings",
        icon: (
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="3" /><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
            </svg>
        ),
    },
];

export default function Sidebar() {
    const pathname = usePathname();
    const [collapsed, setCollapsed] = useState(false);

    return (
        <aside
            style={{
                width: collapsed ? 68 : 240,
                minHeight: "100vh",
                background: "var(--color-bg-secondary)",
                borderRight: "1px solid var(--color-border)",
                display: "flex",
                flexDirection: "column",
                transition: "width 0.3s cubic-bezier(0.4, 0, 0.2, 1)",
                position: "fixed",
                top: 0,
                left: 0,
                zIndex: 50,
                overflow: "hidden",
            }}
        >
            {/* Logo */}
            <div
                style={{
                    padding: collapsed ? "20px 14px" : "20px 20px",
                    display: "flex",
                    alignItems: "center",
                    gap: 10,
                    borderBottom: "1px solid var(--color-border)",
                }}
            >
                <div
                    style={{
                        width: 36,
                        height: 36,
                        borderRadius: "var(--radius-md)",
                        background: "linear-gradient(135deg, #6366f1, #06b6d4)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        flexShrink: 0,
                    }}
                >
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="white">
                        <path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" />
                    </svg>
                </div>
                {!collapsed && (
                    <span
                        style={{
                            fontSize: 18,
                            fontWeight: 800,
                            letterSpacing: "-0.5px",
                            whiteSpace: "nowrap",
                        }}
                        className="gradient-text"
                    >
                        NexusAI
                    </span>
                )}
            </div>

            {/* Nav Items */}
            <nav
                style={{
                    flex: 1,
                    padding: "12px 8px",
                    display: "flex",
                    flexDirection: "column",
                    gap: 2,
                    overflowY: "auto",
                }}
            >
                {navItems.map((item) => {
                    const isActive = pathname === item.href || pathname?.startsWith(item.href + "/");
                    return (
                        <Link
                            key={item.href}
                            href={item.href}
                            style={{
                                display: "flex",
                                alignItems: "center",
                                gap: 12,
                                padding: collapsed ? "10px 14px" : "10px 14px",
                                borderRadius: "var(--radius-md)",
                                color: isActive
                                    ? "var(--color-primary-light)"
                                    : "var(--color-text-secondary)",
                                background: isActive ? "rgba(99, 102, 241, 0.1)" : "transparent",
                                textDecoration: "none",
                                fontSize: 14,
                                fontWeight: isActive ? 600 : 500,
                                transition: "all 0.15s ease",
                                position: "relative",
                            }}
                            onMouseEnter={(e) => {
                                if (!isActive) {
                                    e.currentTarget.style.background = "var(--color-bg-hover)";
                                    e.currentTarget.style.color = "var(--color-text-primary)";
                                }
                            }}
                            onMouseLeave={(e) => {
                                if (!isActive) {
                                    e.currentTarget.style.background = "transparent";
                                    e.currentTarget.style.color = "var(--color-text-secondary)";
                                }
                            }}
                        >
                            {isActive && (
                                <div
                                    style={{
                                        position: "absolute",
                                        left: -8,
                                        top: "50%",
                                        transform: "translateY(-50%)",
                                        width: 3,
                                        height: 20,
                                        borderRadius: 2,
                                        background: "var(--color-primary)",
                                    }}
                                />
                            )}
                            <span style={{ flexShrink: 0, display: "flex" }}>{item.icon}</span>
                            {!collapsed && (
                                <>
                                    <span style={{ flex: 1, whiteSpace: "nowrap" }}>{item.label}</span>
                                    {item.badge && (
                                        <span
                                            style={{
                                                padding: "2px 6px",
                                                borderRadius: 4,
                                                fontSize: 9,
                                                fontWeight: 700,
                                                background:
                                                    item.badge === "LIVE"
                                                        ? "rgba(16, 185, 129, 0.2)"
                                                        : "rgba(99, 102, 241, 0.2)",
                                                color:
                                                    item.badge === "LIVE" ? "#34d399" : "#818cf8",
                                                letterSpacing: "0.5px",
                                            }}
                                        >
                                            {item.badge}
                                        </span>
                                    )}
                                </>
                            )}
                        </Link>
                    );
                })}
            </nav>

            {/* Bottom Items */}
            <div
                style={{
                    padding: "8px 8px",
                    borderTop: "1px solid var(--color-border)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 2,
                }}
            >
                {bottomItems.map((item) => {
                    const isActive = pathname === item.href;
                    return (
                        <Link
                            key={item.href}
                            href={item.href}
                            style={{
                                display: "flex",
                                alignItems: "center",
                                gap: 12,
                                padding: "10px 14px",
                                borderRadius: "var(--radius-md)",
                                color: isActive ? "var(--color-primary-light)" : "var(--color-text-muted)",
                                background: isActive ? "rgba(99, 102, 241, 0.1)" : "transparent",
                                textDecoration: "none",
                                fontSize: 13,
                                fontWeight: 500,
                                transition: "all 0.15s ease",
                            }}
                            onMouseEnter={(e) => {
                                if (!isActive) {
                                    e.currentTarget.style.background = "var(--color-bg-hover)";
                                    e.currentTarget.style.color = "var(--color-text-secondary)";
                                }
                            }}
                            onMouseLeave={(e) => {
                                if (!isActive) {
                                    e.currentTarget.style.background = "transparent";
                                    e.currentTarget.style.color = "var(--color-text-muted)";
                                }
                            }}
                        >
                            <span style={{ flexShrink: 0, display: "flex" }}>{item.icon}</span>
                            {!collapsed && <span style={{ whiteSpace: "nowrap" }}>{item.label}</span>}
                        </Link>
                    );
                })}

                {/* Collapse Button */}
                <button
                    onClick={() => setCollapsed(!collapsed)}
                    style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: collapsed ? "center" : "flex-start",
                        gap: 12,
                        padding: "10px 14px",
                        borderRadius: "var(--radius-md)",
                        color: "var(--color-text-muted)",
                        background: "transparent",
                        border: "none",
                        fontSize: 13,
                        cursor: "pointer",
                        transition: "all 0.15s ease",
                        width: "100%",
                    }}
                    onMouseEnter={(e) => {
                        e.currentTarget.style.background = "var(--color-bg-hover)";
                    }}
                    onMouseLeave={(e) => {
                        e.currentTarget.style.background = "transparent";
                    }}
                >
                    <svg
                        width="20"
                        height="20"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        style={{
                            transform: collapsed ? "rotate(180deg)" : "none",
                            transition: "transform 0.3s ease",
                        }}
                    >
                        <path d="M11 19l-7-7 7-7" />
                        <path d="M18 19l-7-7 7-7" />
                    </svg>
                    {!collapsed && <span>Collapse</span>}
                </button>
            </div>
        </aside>
    );
}
