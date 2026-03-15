"use client";
import Sidebar from "@/components/Sidebar";
import TopBar from "@/components/TopBar";
import { PriceProvider } from "@/context/PriceContext";

export default function AppShell({ children }: { children: React.ReactNode }) {
    return (
        <PriceProvider>
            <div style={{ display: "flex", minHeight: "100vh" }}>
                <Sidebar />
                <div
                    style={{
                        flex: 1,
                        marginLeft: 240,
                        display: "flex",
                        flexDirection: "column",
                        minHeight: "100vh",
                        transition: "margin-left 0.3s ease",
                    }}
                >
                    <TopBar />
                    <main
                        style={{
                            flex: 1,
                            padding: 24,
                            overflowY: "auto",
                        }}
                        className="grid-bg"
                    >
                        {children}
                    </main>
                </div>
            </div>
        </PriceProvider>
    );
}
