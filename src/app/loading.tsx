export default function Loading() {
    return (
        <div style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            minHeight: "100vh",
            background: "#0a0e1a",
        }}>
            <div style={{ textAlign: "center" }}>
                <div style={{
                    width: 48,
                    height: 48,
                    border: "3px solid rgba(99, 102, 241, 0.2)",
                    borderTopColor: "#6366f1",
                    borderRadius: "50%",
                    animation: "spin 0.8s linear infinite",
                    margin: "0 auto 16px",
                }} />
                <div style={{ color: "rgba(255,255,255,0.6)", fontSize: 14, fontWeight: 500 }}>
                    Loading NexusAI...
                </div>
            </div>
        </div>
    );
}
