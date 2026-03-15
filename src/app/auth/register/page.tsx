"use client";
import Link from "next/link";
import { useState } from "react";

export default function RegisterPage() {
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");

    return (
        <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--color-bg-primary)", position: "relative", overflow: "hidden" }}>
            <div style={{ position: "absolute", width: 500, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(99, 102, 241, 0.1) 0%, transparent 70%)", top: "10%", right: "30%", pointerEvents: "none" }} />

            <div style={{ width: 420, padding: 40 }}>
                <div style={{ textAlign: "center", marginBottom: 40 }}>
                    <Link href="/" style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 10 }}>
                        <div style={{ width: 44, height: 44, borderRadius: "var(--radius-md)", background: "linear-gradient(135deg, #6366f1, #06b6d4)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                            <svg width="24" height="24" viewBox="0 0 24 24" fill="white"><path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" /></svg>
                        </div>
                        <span style={{ fontSize: 26, fontWeight: 800 }} className="gradient-text">NexusAI</span>
                    </Link>
                    <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginTop: 12 }}>Start trading with AI. Create your free account.</p>
                </div>

                <div className="card" style={{ padding: 32 }}>
                    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                        <div>
                            <label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Full Name</label>
                            <input className="input" type="text" placeholder="John Doe" value={name} onChange={(e) => setName(e.target.value)} />
                        </div>
                        <div>
                            <label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Email</label>
                            <input className="input" type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
                        </div>
                        <div>
                            <label style={{ fontSize: 13, fontWeight: 600, marginBottom: 6, display: "block" }}>Password</label>
                            <input className="input" type="password" placeholder="Min 12 characters" value={password} onChange={(e) => setPassword(e.target.value)} />
                            <div style={{ marginTop: 6 }}>
                                <div className="progress-bar" style={{ height: 3 }}>
                                    <div className="progress-bar-fill" style={{ width: `${Math.min(100, (password.length / 12) * 100)}%`, background: password.length >= 12 ? "#10b981" : password.length >= 8 ? "#f59e0b" : "#ef4444" }} />
                                </div>
                                <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginTop: 3 }}>
                                    {password.length >= 12 ? "✓ Strong password" : password.length >= 8 ? "⚠ Could be stronger" : "Min 12 characters"}
                                </div>
                            </div>
                        </div>

                        <div style={{ display: "flex", alignItems: "flex-start", gap: 8, fontSize: 12, color: "var(--color-text-muted)" }}>
                            <input type="checkbox" style={{ marginTop: 2 }} />
                            <span>I agree to the <a href="#" style={{ color: "var(--color-primary-light)" }}>Terms of Service</a> and <a href="#" style={{ color: "var(--color-primary-light)" }}>Privacy Policy</a></span>
                        </div>

                        <Link href="/dashboard" className="btn btn-primary btn-lg" style={{ width: "100%", textDecoration: "none", textAlign: "center" }}>
                            Create Account — It&apos;s Free
                        </Link>

                        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                            <hr className="divider" style={{ flex: 1 }} />
                            <span style={{ fontSize: 12, color: "var(--color-text-muted)" }}>or</span>
                            <hr className="divider" style={{ flex: 1 }} />
                        </div>

                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8 }}>
                            <button className="btn btn-secondary" style={{ fontSize: 13 }}>G Google</button>
                            <button className="btn btn-secondary" style={{ fontSize: 13 }}>⌨ GitHub</button>
                            <button className="btn btn-secondary" style={{ fontSize: 13 }}>🦊 Wallet</button>
                        </div>
                    </div>
                </div>

                <p style={{ textAlign: "center", marginTop: 24, fontSize: 14, color: "var(--color-text-muted)" }}>
                    Already have an account?{" "}
                    <Link href="/auth/login" style={{ color: "var(--color-primary-light)", textDecoration: "none", fontWeight: 600 }}>Sign In</Link>
                </p>
            </div>
        </div>
    );
}
