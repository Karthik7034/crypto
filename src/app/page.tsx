"use client";
import Link from "next/link";
import { useState, useEffect } from "react";

function AnimatedCounter({ end, suffix = "", prefix = "" }: { end: number; suffix?: string; prefix?: string }) {
  const [count, setCount] = useState(0);
  useEffect(() => {
    let start = 0;
    const duration = 2000;
    const increment = end / (duration / 16);
    const timer = setInterval(() => {
      start += increment;
      if (start >= end) {
        setCount(end);
        clearInterval(timer);
      } else {
        setCount(Math.floor(start));
      }
    }, 16);
    return () => clearInterval(timer);
  }, [end]);
  return <span>{prefix}{count.toLocaleString()}{suffix}</span>;
}

const features = [
  {
    icon: "🧠",
    title: "AI Ensemble Engine",
    desc: "30+ ML models including Transformers, LSTM, XGBoost working together for 78%+ prediction accuracy",
    gradient: "linear-gradient(135deg, #6366f1, #818cf8)",
  },
  {
    icon: "⚡",
    title: "10ms Execution",
    desc: "Ultra-low latency trading engine built in Go with smart order routing across 50+ exchanges",
    gradient: "linear-gradient(135deg, #06b6d4, #22d3ee)",
  },
  {
    icon: "🤖",
    title: "AI Trading Bots",
    desc: "DCA, Grid, Momentum, Arbitrage, and fully autonomous AI bots with reinforcement learning",
    gradient: "linear-gradient(135deg, #10b981, #34d399)",
  },
  {
    icon: "🐋",
    title: "Whale Intelligence",
    desc: "Real-time whale wallet tracking, exchange flow analysis, and smart money detection",
    gradient: "linear-gradient(135deg, #f59e0b, #fbbf24)",
  },
  {
    icon: "📊",
    title: "On-Chain Analytics",
    desc: "Deep on-chain metrics, DeFi analytics, token unlock alerts, and network health scoring",
    gradient: "linear-gradient(135deg, #ec4899, #f472b6)",
  },
  {
    icon: "🛡️",
    title: "Risk Management",
    desc: "VaR, CVaR, Monte Carlo simulation, auto stop-loss, and AI-powered risk scoring",
    gradient: "linear-gradient(135deg, #8b5cf6, #a78bfa)",
  },
];

const plans = [
  {
    name: "Free",
    price: "$0",
    period: "forever",
    features: ["Paper trading", "3 AI signals/day", "1 bot", "Basic charts", "Community"],
    cta: "Start Free",
    popular: false,
  },
  {
    name: "Pro",
    price: "$49",
    period: "/month",
    features: [
      "5 exchange connections",
      "Unlimited AI signals",
      "10 active bots",
      "Advanced backtesting",
      "Whale tracker",
      "Copy trading",
      "Priority support",
    ],
    cta: "Start Pro",
    popular: true,
  },
  {
    name: "Premium",
    price: "$99",
    period: "/month",
    features: [
      "All exchanges",
      "Unlimited everything",
      "Smart Order Routing",
      "Arbitrage bot",
      "API access",
      "AI Chat unlimited",
      "Tax reporting",
      "VIP support",
    ],
    cta: "Go Premium",
    popular: false,
  },
  {
    name: "Elite",
    price: "$249",
    period: "/month",
    features: [
      "Everything in Premium",
      "Custom AI model training",
      "Priority execution",
      "Team access (3 seats)",
      "10K API req/min",
      "Dedicated manager",
      "Monthly strategy call",
    ],
    cta: "Contact Sales",
    popular: false,
  },
];

const liveSignals = [
  { coin: "BTC", signal: "LONG", entry: "$67,420", tp: "$72,000", confidence: 87 },
  { coin: "ETH", signal: "LONG", entry: "$3,456", tp: "$3,800", confidence: 82 },
  { coin: "SOL", signal: "LONG", entry: "$178", tp: "$195", confidence: 79 },
  { coin: "DOGE", signal: "SHORT", entry: "$0.153", tp: "$0.135", confidence: 74 },
];

export default function LandingPage() {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 50);
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <div style={{ background: "var(--color-bg-primary)", minHeight: "100vh" }}>
      {/* ═══ NAVBAR ═══ */}
      <nav
        style={{
          position: "fixed",
          top: 0,
          left: 0,
          right: 0,
          height: 72,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 48px",
          zIndex: 100,
          background: scrolled ? "rgba(10, 11, 15, 0.9)" : "transparent",
          backdropFilter: scrolled ? "blur(20px)" : "none",
          borderBottom: scrolled ? "1px solid var(--color-border)" : "none",
          transition: "all 0.3s ease",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div
            style={{
              width: 40,
              height: 40,
              borderRadius: "var(--radius-md)",
              background: "linear-gradient(135deg, #6366f1, #06b6d4)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <svg width="22" height="22" viewBox="0 0 24 24" fill="white">
              <path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" />
            </svg>
          </div>
          <span style={{ fontSize: 22, fontWeight: 800, letterSpacing: "-0.5px" }} className="gradient-text">
            NexusAI
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 32 }} className="hide-mobile">
          {["Features", "Pricing", "Signals", "Academy", "Blog"].map((item) => (
            <a
              key={item}
              href={`#${item.toLowerCase()}`}
              style={{
                color: "var(--color-text-secondary)",
                textDecoration: "none",
                fontSize: 14,
                fontWeight: 500,
                transition: "color 0.2s",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.color = "var(--color-text-primary)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = "var(--color-text-secondary)";
              }}
            >
              {item}
            </a>
          ))}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <Link href="/auth/login" className="btn btn-ghost" style={{ textDecoration: "none" }}>
            Log In
          </Link>
          <Link href="/auth/register" className="btn btn-primary" style={{ textDecoration: "none" }}>
            Get Started
          </Link>
        </div>
      </nav>

      {/* ═══ HERO SECTION ═══ */}
      <section
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          flexDirection: "column",
          gap: 40,
          padding: "120px 48px 80px",
          position: "relative",
          overflow: "hidden",
        }}
      >
        {/* Background Effects */}
        <div
          style={{
            position: "absolute",
            width: 600,
            height: 600,
            borderRadius: "50%",
            background: "radial-gradient(circle, rgba(99, 102, 241, 0.12) 0%, transparent 70%)",
            top: "10%",
            left: "50%",
            transform: "translateX(-50%)",
            pointerEvents: "none",
          }}
        />
        <div
          style={{
            position: "absolute",
            width: 400,
            height: 400,
            borderRadius: "50%",
            background: "radial-gradient(circle, rgba(6, 182, 212, 0.08) 0%, transparent 70%)",
            bottom: "20%",
            right: "10%",
            pointerEvents: "none",
          }}
        />

        {/* Live Badge */}
        <div
          className="animate-slide-up"
          style={{
            display: "flex",
            alignItems: "center",
            gap: 8,
            padding: "8px 20px",
            borderRadius: 100,
            background: "rgba(99, 102, 241, 0.1)",
            border: "1px solid rgba(99, 102, 241, 0.2)",
            fontSize: 13,
            fontWeight: 600,
          }}
        >
          <div className="live-dot" />
          <span className="gradient-text">AI Trading Signals Live Now — 78% Win Rate</span>
        </div>

        {/* Headline */}
        <div style={{ textAlign: "center", maxWidth: 900 }} className="animate-slide-up">
          <h1
            style={{
              fontSize: "clamp(40px, 6vw, 76px)",
              fontWeight: 900,
              lineHeight: 1.05,
              letterSpacing: "-2px",
              marginBottom: 24,
            }}
          >
            The World&apos;s Most
            <br />
            <span className="gradient-text">Intelligent</span> Crypto
            <br />
            Trading Platform
          </h1>
          <p
            style={{
              fontSize: "clamp(16px, 2vw, 20px)",
              color: "var(--color-text-secondary)",
              lineHeight: 1.6,
              maxWidth: 640,
              margin: "0 auto",
            }}
          >
            30+ AI models. 50+ exchanges. Real-time signals. Automated bots. On-chain intelligence.
            The edge you&apos;ve been looking for.
          </p>
        </div>

        {/* CTAs */}
        <div
          style={{ display: "flex", gap: 16, flexWrap: "wrap", justifyContent: "center" }}
          className="animate-slide-up"
        >
          <Link
            href="/auth/register"
            className="btn btn-primary btn-lg"
            style={{
              textDecoration: "none",
              padding: "16px 40px",
              fontSize: 17,
              boxShadow: "0 4px 30px rgba(99, 102, 241, 0.4)",
            }}
          >
            Start Trading Free
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <path d="M5 12h14M12 5l7 7-7 7" />
            </svg>
          </Link>
          <Link
            href="/dashboard"
            className="btn btn-secondary btn-lg"
            style={{ textDecoration: "none", padding: "16px 32px", fontSize: 17 }}
          >
            View Live Demo
          </Link>
        </div>

        {/* Stats */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, 1fr)",
            gap: 32,
            marginTop: 40,
            textAlign: "center",
          }}
          className="animate-slide-up"
        >
          {[
            { value: <AnimatedCounter end={125482} prefix="$" />, label: "Avg. Portfolio Growth" },
            { value: <AnimatedCounter end={78} suffix="%" />, label: "AI Win Rate" },
            { value: <AnimatedCounter end={50000} suffix="+" />, label: "Active Traders" },
            { value: <AnimatedCounter end={50} suffix="+" />, label: "Connected Exchanges" },
          ].map((stat, i) => (
            <div key={i}>
              <div
                style={{
                  fontSize: "clamp(24px, 3vw, 36px)",
                  fontWeight: 800,
                  fontFamily: "var(--font-mono)",
                }}
                className="gradient-text"
              >
                {stat.value}
              </div>
              <div style={{ fontSize: 13, color: "var(--color-text-muted)", marginTop: 4 }}>
                {stat.label}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ═══ LIVE SIGNALS PREVIEW ═══ */}
      <section
        id="signals"
        style={{
          padding: "80px 48px",
          borderTop: "1px solid var(--color-border)",
        }}
      >
        <div style={{ textAlign: "center", marginBottom: 48 }}>
          <span className="badge badge-primary" style={{ marginBottom: 12, display: "inline-flex" }}>
            LIVE SIGNALS
          </span>
          <h2 style={{ fontSize: 36, fontWeight: 800, letterSpacing: "-1px" }}>
            AI Signals <span className="gradient-text">Right Now</span>
          </h2>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
            gap: 16,
            maxWidth: 1200,
            margin: "0 auto",
          }}
        >
          {liveSignals.map((s, i) => (
            <div
              key={i}
              className="card"
              style={{
                padding: 24,
                display: "flex",
                flexDirection: "column",
                gap: 16,
                animationDelay: `${i * 0.1}s`,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <div
                    style={{
                      width: 40,
                      height: 40,
                      borderRadius: "50%",
                      background: `linear-gradient(135deg, ${s.signal === "LONG" ? "#10b981, #059669" : "#ef4444, #dc2626"})`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                    }}
                  >
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="white" style={{ transform: s.signal === "SHORT" ? "rotate(180deg)" : "none" }}>
                      <path d="M12 3l8 12H4z" />
                    </svg>
                  </div>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 16 }}>{s.coin}</div>
                    <span className={`badge ${s.signal === "LONG" ? "badge-success" : "badge-danger"}`}>
                      {s.signal}
                    </span>
                  </div>
                </div>
                <div
                  style={{
                    width: 48,
                    height: 48,
                    borderRadius: "50%",
                    background: `conic-gradient(${s.confidence >= 80 ? "#10b981" : s.confidence >= 70 ? "#f59e0b" : "#ef4444"} ${s.confidence * 3.6}deg, var(--color-bg-tertiary) 0deg)`,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  <div
                    style={{
                      width: 40,
                      height: 40,
                      borderRadius: "50%",
                      background: "var(--color-bg-card)",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 13,
                      fontWeight: 700,
                    }}
                  >
                    {s.confidence}%
                  </div>
                </div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                <div>
                  <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 2 }}>ENTRY</div>
                  <div style={{ fontFamily: "var(--font-mono)", fontWeight: 600, fontSize: 14 }}>{s.entry}</div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "var(--color-text-muted)", marginBottom: 2 }}>TARGET</div>
                  <div style={{ fontFamily: "var(--font-mono)", fontWeight: 600, fontSize: 14, color: "#10b981" }}>{s.tp}</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ═══ FEATURES ═══ */}
      <section
        id="features"
        style={{
          padding: "100px 48px",
          borderTop: "1px solid var(--color-border)",
        }}
      >
        <div style={{ textAlign: "center", marginBottom: 64 }}>
          <span className="badge badge-accent" style={{ marginBottom: 12, display: "inline-flex" }}>
            FEATURES
          </span>
          <h2 style={{ fontSize: 40, fontWeight: 800, letterSpacing: "-1px" }}>
            Everything You Need to <span className="gradient-text">Dominate</span> the Market
          </h2>
          <p style={{ color: "var(--color-text-secondary)", fontSize: 17, marginTop: 12, maxWidth: 600, margin: "12px auto 0" }}>
            Built by quants, powered by AI, designed for both beginners and institutions.
          </p>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(340px, 1fr))",
            gap: 20,
            maxWidth: 1200,
            margin: "0 auto",
          }}
        >
          {features.map((f, i) => (
            <div
              key={i}
              className="card"
              style={{
                padding: 32,
                position: "relative",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  left: 0,
                  right: 0,
                  height: 2,
                  background: f.gradient,
                }}
              />
              <div
                style={{
                  fontSize: 40,
                  marginBottom: 16,
                }}
              >
                {f.icon}
              </div>
              <h3 style={{ fontSize: 20, fontWeight: 700, marginBottom: 8 }}>{f.title}</h3>
              <p style={{ color: "var(--color-text-secondary)", fontSize: 14, lineHeight: 1.6 }}>
                {f.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* ═══ PRICING ═══ */}
      <section
        id="pricing"
        style={{
          padding: "100px 48px",
          borderTop: "1px solid var(--color-border)",
          background: "var(--color-bg-secondary)",
        }}
      >
        <div style={{ textAlign: "center", marginBottom: 64 }}>
          <span className="badge badge-warning" style={{ marginBottom: 12, display: "inline-flex" }}>
            PRICING
          </span>
          <h2 style={{ fontSize: 40, fontWeight: 800, letterSpacing: "-1px" }}>
            Plans That <span className="gradient-text-gold">Scale</span> With You
          </h2>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
            gap: 20,
            maxWidth: 1200,
            margin: "0 auto",
          }}
        >
          {plans.map((plan, i) => (
            <div
              key={i}
              className={plan.popular ? "gradient-border" : "card"}
              style={{
                padding: 32,
                borderRadius: "var(--radius-lg)",
                position: "relative",
                background: plan.popular ? "var(--color-bg-elevated)" : undefined,
                border: plan.popular ? undefined : undefined,
              }}
            >
              {plan.popular && (
                <div
                  style={{
                    position: "absolute",
                    top: -12,
                    left: "50%",
                    transform: "translateX(-50%)",
                    padding: "4px 16px",
                    borderRadius: 100,
                    background: "linear-gradient(135deg, #6366f1, #06b6d4)",
                    fontSize: 11,
                    fontWeight: 700,
                    whiteSpace: "nowrap",
                  }}
                >
                  ⭐ MOST POPULAR
                </div>
              )}
              <div style={{ marginBottom: 24 }}>
                <div style={{ fontSize: 18, fontWeight: 700, marginBottom: 8 }}>{plan.name}</div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 4 }}>
                  <span style={{ fontSize: 42, fontWeight: 800 }}>{plan.price}</span>
                  <span style={{ color: "var(--color-text-muted)", fontSize: 14 }}>{plan.period}</span>
                </div>
              </div>
              <ul style={{ listStyle: "none", padding: 0, margin: 0, marginBottom: 24, display: "flex", flexDirection: "column", gap: 10 }}>
                {plan.features.map((f, j) => (
                  <li key={j} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 14, color: "var(--color-text-secondary)" }}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#10b981" strokeWidth="2.5">
                      <path d="M20 6L9 17l-5-5" />
                    </svg>
                    {f}
                  </li>
                ))}
              </ul>
              <button
                className={`btn ${plan.popular ? "btn-primary" : "btn-secondary"}`}
                style={{ width: "100%" }}
              >
                {plan.cta}
              </button>
            </div>
          ))}
        </div>
      </section>

      {/* ═══ CTA SECTION ═══ */}
      <section
        style={{
          padding: "100px 48px",
          textAlign: "center",
          position: "relative",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            position: "absolute",
            width: 500,
            height: 500,
            borderRadius: "50%",
            background: "radial-gradient(circle, rgba(99, 102, 241, 0.15) 0%, transparent 70%)",
            left: "50%",
            top: "50%",
            transform: "translate(-50%, -50%)",
            pointerEvents: "none",
          }}
        />
        <h2 style={{ fontSize: 44, fontWeight: 800, letterSpacing: "-1px", marginBottom: 16, position: "relative" }}>
          Ready to Trade Like <span className="gradient-text">the Future</span>?
        </h2>
        <p style={{ color: "var(--color-text-secondary)", fontSize: 18, marginBottom: 32, position: "relative" }}>
          Join 50,000+ traders already using NexusAI to make smarter decisions.
        </p>
        <Link
          href="/auth/register"
          className="btn btn-primary btn-lg"
          style={{
            textDecoration: "none",
            padding: "18px 48px",
            fontSize: 18,
            boxShadow: "0 4px 40px rgba(99, 102, 241, 0.4)",
            position: "relative",
          }}
        >
          Start Trading Now — It&apos;s Free
        </Link>
      </section>

      {/* ═══ FOOTER ═══ */}
      <footer
        style={{
          padding: "60px 48px 32px",
          borderTop: "1px solid var(--color-border)",
          background: "var(--color-bg-secondary)",
        }}
      >
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "2fr 1fr 1fr 1fr 1fr",
            gap: 48,
            maxWidth: 1200,
            margin: "0 auto",
            marginBottom: 48,
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
              <div
                style={{
                  width: 36,
                  height: 36,
                  borderRadius: "var(--radius-md)",
                  background: "linear-gradient(135deg, #6366f1, #06b6d4)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <svg width="20" height="20" viewBox="0 0 24 24" fill="white">
                  <path d="M13 3L4 14h7l-2 7 9-11h-7l2-7z" />
                </svg>
              </div>
              <span style={{ fontSize: 20, fontWeight: 800 }} className="gradient-text">NexusAI</span>
            </div>
            <p style={{ color: "var(--color-text-muted)", fontSize: 14, lineHeight: 1.6, maxWidth: 280 }}>
              The world&apos;s most intelligent crypto trading platform. AI-powered signals, automated bots,
              and institutional-grade analytics.
            </p>
          </div>
          {[
            { title: "Product", links: ["Dashboard", "Trading", "AI Signals", "Bots", "Pricing"] },
            { title: "Resources", links: ["Academy", "Blog", "API Docs", "Changelog", "Status"] },
            { title: "Company", links: ["About", "Careers", "Contact", "Partners", "Press"] },
            { title: "Legal", links: ["Terms", "Privacy", "Risk Disclaimer", "Cookies", "GDPR"] },
          ].map((col, i) => (
            <div key={i}>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 16, color: "var(--color-text-primary)", textTransform: "uppercase", letterSpacing: "0.5px" }}>
                {col.title}
              </div>
              <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                {col.links.map((link, j) => (
                  <li key={j}>
                    <a
                      href="#"
                      style={{ color: "var(--color-text-muted)", textDecoration: "none", fontSize: 14, transition: "color 0.2s" }}
                      onMouseEnter={(e) => { e.currentTarget.style.color = "var(--color-text-secondary)"; }}
                      onMouseLeave={(e) => { e.currentTarget.style.color = "var(--color-text-muted)"; }}
                    >
                      {link}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <div
          style={{
            borderTop: "1px solid var(--color-border)",
            paddingTop: 24,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            maxWidth: 1200,
            margin: "0 auto",
          }}
        >
          <div style={{ fontSize: 13, color: "var(--color-text-muted)" }}>
            © 2024 NexusAI. All rights reserved.
          </div>
          <div style={{ display: "flex", gap: 16 }}>
            {["Twitter", "Discord", "Telegram", "GitHub"].map((s) => (
              <a
                key={s}
                href="#"
                style={{ color: "var(--color-text-muted)", textDecoration: "none", fontSize: 13 }}
              >
                {s}
              </a>
            ))}
          </div>
        </div>
      </footer>
    </div>
  );
}
