import type { Metadata } from "next";
import HeatmapContent from "./HeatmapContent";

export const metadata: Metadata = {
    title: "Market Heatmap | NexusAI",
    description: "Real-time crypto market heatmap with sector performance, correlation matrix, and strength analysis",
};

export default function HeatmapPage() {
    return <HeatmapContent />;
}
