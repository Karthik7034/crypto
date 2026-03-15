"use client";
import Link from "next/link";
import { useState } from "react";

export default function LoginPage() {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    return (
        <div
            style={{
                minHeight: "100vh",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                background: "var(--color-bg-primary)",
                position: "relative",
                overflow: "hidden",
            }}
        >
            {/* Background glow */}
            <div style={{ position: "absolute", width: 500, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(99, 102, 241, 0.1) 0%, transparent 70%)", top: "20%", left: "30%", pointerEvents: "none" }} />
            <div style={{ position: "absolute", width: 400, height: 400, borderRadius: "50%", background: "radial-gradient(circle, rgba(6, 182, 212, 0.08) 0%, transparent 70%)", bottom: "20%", right: "30%", pointerEvents: "none" }} />

            <div style={{ width: 420, padding: 40, position: "relative" }}>
                {/* Logo */}
                <div style={{ textAlign: "center", marginBottom: 40 }}>
                    <Link href="/" style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 10 }}>
                        <div style={{ width: 44, height: 44, borderRadius: "var(--radius-md)", background: "linear-gradient(135deg, #6366f1, #06b6d4)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <svg width="24" height="24" viewBox="0 0 24 24" fill="white"><path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" /></svg>
                        </div>
                        <span style={{ fontSize: 26, fontWeight: 800 }} className="gradient-text">NexusAI</span>
                    </Link>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 12 }}>
                        Welcome back. Sign in to continue trading.
                    </p>
                </div>

                {/* Form */}
                <div className="card" style={{ padding: 32 }}>
                    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                        <div>
                            <label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Email</label>
                            <input className="input" type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
                        </div>
                        <div>
                            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                                <label style={{ fontSize: 13, fontWeight: 600 }}>Password</label>
                                <a href="#" style={{ fontSize: 12, color: "var(--color-primary-light)", textDecoration: "none" }}>Forgot?</a>
                            </div>
                            <input className="input" type="password" placeholder="••••••••••••" value={password} onChange={(e) => setPassword(e.target.value)} />
                        </div>

                        <Link href="/dashboard" className="btn btn-primary btn-lg" style={{ width: "100%", textDecoration: "none", textAlign: "center" }}>
                            Sign In
                        </Link>

                        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                            <hr className="divider" style={{ flex: 1 }} />
                            <span style={{ fontSize: 12, color: "var(--color-text-muted)" }}>or continue with</span>
                            <hr className="divider" style={{ flex: 1 }} />
                        </div>

                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8 }}>
                            {[
                                { name: "Google", icon: "G" },
                                { name: "GitHub", icon: "⌨" },
                                { name: "Wallet", icon: "🦊" },
                            ].map((provider) => (
                                <button key={provider.name} className="btn btn-secondary" style={{ fontSize: 13 }}>
                                    {provider.icon} {provider.name}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>

                <p style={{ textAlign: "center", marginTop: 24, fontSize: 14, color: "var(--color-text-muted)" }}>
                    Don&apos;t have an account?{" "}
                    <Link href="/auth/register" style={{ color: "var(--color-primary-light)", textDecoration: "none", fontWeight: 600 }}>
                        Sign Up
                    </Link>
                </p>
            </div>
        </div>
    );
}
