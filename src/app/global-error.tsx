"use client";

export default function GlobalError({
    error,
    reset,
}: {
    error: Error & { digest?: string };
    reset: () => void;
}) {
    return (
        <html lang="en">
            <body style={{ background: "#0a0e1a", color: "white", fontFamily: "Inter, sans-serif", display: "flex", alignItems: "center", justifyContent: "center", minHeight: "100vh", margin: 0 }}>
                <div style={{ textAlign: "center", maxWidth: 500 }}>
                    <div style={{ fontSize: 64, marginBottom: 16 }}>⚠️</div>
                    <h1 style={{ fontSize: 28, fontWeight: 800, marginBottom: 12 }}>Something went wrong</h1>
                    <p style={{ color: "rgba(255,255,255,0.6)", fontSize: 14, marginBottom: 24, lineHeight: 1.6 }}>
                        {error.message || "An unexpected error occurred. Our team has been notified."}
                    </p>
                    <button
                        onClick={reset}
                        style={{
                            padding: "12px 32px",
                            background: "linear-gradient(135deg, #6366f1, #06b6d4)",
                            border: "none",
                            borderRadius: 12,
                            color: "white",
                            fontSize: 14,
                            fontWeight: 600,
                            cursor: "pointer",
                        }}
                    >
                        Try Again
                    </button>
                </div>
            </body>
        </html>
    );
}
