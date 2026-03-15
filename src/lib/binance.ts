// ============================================================
// BINANCE API — FREE, NO API KEY NEEDED
// ============================================================

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export async function getCandles(symbol: string, interval: string, limit = 1000): Promise<any[]> {
    try {
        const r = await fetch(`https://api.binance.com/api/v3/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`);
        if (!r.ok) return [];
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const data: any[] = await r.json();
        return data.map((k) => ({
            time: k[0] / 1000,
            open: +k[1], high: +k[2], low: +k[3], close: +k[4], volume: +k[5],
        }));
    } catch { return []; }
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export async function getAllTickers(): Promise<any[]> {
    try {
        const r = await fetch('https://api.binance.com/api/v3/ticker/24hr');
        if (!r.ok) return [];
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        return (await r.json()).map((t: any) => ({
            symbol: t.symbol,
            price: +t.lastPrice,
            change: +t.priceChangePercent,
            high: +t.highPrice,
            low: +t.lowPrice,
            volume: +t.quoteVolume,
        }));
    } catch { return []; }
}

export async function getDepth(symbol: string) {
    try {
        const r = await fetch(`https://api.binance.com/api/v3/depth?symbol=${symbol}&limit=20`);
        if (!r.ok) return null;
        const d = await r.json();
        return {
            bids: d.bids.map((b: string[]) => [+b[0], +b[1]]),
            asks: d.asks.map((a: string[]) => [+a[0], +a[1]]),
        };
    } catch { return null; }
}

export async function getNews() {
    try {
        const r = await fetch('https://min-api.cryptocompare.com/data/v2/news/?lang=EN');
        if (!r.ok) return [];
        const d = await r.json();
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        return (d.Data || []).slice(0, 40).map((n: any) => ({
            id: n.id, title: n.title, url: n.url,
            source: n.source_info?.name || n.source,
            image: n.imageurl, time: n.published_on * 1000,
            categories: n.categories, body: n.body?.slice(0, 150),
        }));
    } catch { return []; }
}

export async function getFearGreed() {
    try {
        const r = await fetch('https://api.alternative.me/fng/?limit=1');
        if (!r.ok) return null;
        const d = await r.json();
        return d.data?.[0] || null;
    } catch { return null; }
}

export async function getGlobal() {
    try {
        const r = await fetch('https://api.coingecko.com/api/v3/global');
        if (!r.ok) return null;
        return (await r.json()).data;
    } catch { return null; }
}
