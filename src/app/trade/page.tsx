import { Suspense } from "react";
import AppShell from "@/components/AppShell";
import TradeContent from "./TradeContent";

export default function TradePage() {
    return (
        <AppShell>
            <Suspense fallback={<div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100vh", color: "#64748b" }}>Loading...</div>}>
                <TradeContent />
            </Suspense>
        </AppShell>
    );
}
