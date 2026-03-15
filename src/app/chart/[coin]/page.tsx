import AppShell from "@/components/AppShell";
import ChartContent from "./ChartContent";

export default async function ChartPage({ params }: { params: Promise<{ coin: string }> }) {
    const { coin } = await params;
    return (
        <AppShell>
            <ChartContent coin={coin.toUpperCase()} />
        </AppShell>
    );
}
