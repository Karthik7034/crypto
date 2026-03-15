// ============================================================
// REAL MARKET DATA API — Direct from Binance (FREE, NO KEY)
// ============================================================

export const ALL_COINS = [
    { symbol: 'BTCUSDT', name: 'Bitcoin', shortName: 'BTC', icon: '₿' },
    { symbol: 'ETHUSDT', name: 'Ethereum', shortName: 'ETH', icon: 'Ξ' },
    { symbol: 'BNBUSDT', name: 'BNB', shortName: 'BNB', icon: '◆' },
    { symbol: 'SOLUSDT', name: 'Solana', shortName: 'SOL', icon: '◎' },
    { symbol: 'XRPUSDT', name: 'XRP', shortName: 'XRP', icon: '✕' },
    { symbol: 'DOGEUSDT', name: 'Dogecoin', shortName: 'DOGE', icon: '🐕' },
    { symbol: 'ADAUSDT', name: 'Cardano', shortName: 'ADA', icon: '♦' },
    { symbol: 'AVAXUSDT', name: 'Avalanche', shortName: 'AVAX', icon: '🔺' },
    { symbol: 'DOTUSDT', name: 'Polkadot', shortName: 'DOT', icon: '●' },
    { symbol: 'TRXUSDT', name: 'TRON', shortName: 'TRX', icon: '◈' },
    { symbol: 'LINKUSDT', name: 'Chainlink', shortName: 'LINK', icon: '⬡' },
    { symbol: 'MATICUSDT', name: 'Polygon', shortName: 'MATIC', icon: '⬟' },
    { symbol: 'UNIUSDT', name: 'Uniswap', shortName: 'UNI', icon: '🦄' },
    { symbol: 'SHIBUSDT', name: 'Shiba Inu', shortName: 'SHIB', icon: '🐕' },
    { symbol: 'LTCUSDT', name: 'Litecoin', shortName: 'LTC', icon: 'Ł' },
    { symbol: 'ATOMUSDT', name: 'Cosmos', shortName: 'ATOM', icon: '⚛' },
    { symbol: 'NEARUSDT', name: 'NEAR Protocol', shortName: 'NEAR', icon: 'Ⓝ' },
    { symbol: 'BCHUSDT', name: 'Bitcoin Cash', shortName: 'BCH', icon: '₿' },
    { symbol: 'APTUSDT', name: 'Aptos', shortName: 'APT', icon: '◆' },
    { symbol: 'FILUSDT', name: 'Filecoin', shortName: 'FIL', icon: '⌁' },
    { symbol: 'ARBUSDT', name: 'Arbitrum', shortName: 'ARB', icon: '🔵' },
    { symbol: 'OPUSDT', name: 'Optimism', shortName: 'OP', icon: '🔴' },
    { symbol: 'MKRUSDT', name: 'Maker', shortName: 'MKR', icon: '◇' },
    { symbol: 'AAVEUSDT', name: 'Aave', shortName: 'AAVE', icon: '👻' },
    { symbol: 'GRTUSDT', name: 'The Graph', shortName: 'GRT', icon: '◉' },
    { symbol: 'INJUSDT', name: 'Injective', shortName: 'INJ', icon: '💉' },
    { symbol: 'SUIUSDT', name: 'Sui', shortName: 'SUI', icon: '💧' },
    { symbol: 'SEIUSDT', name: 'Sei', shortName: 'SEI', icon: '🌊' },
    { symbol: 'TIAUSDT', name: 'Celestia', shortName: 'TIA', icon: '☀' },
    { symbol: 'IMXUSDT', name: 'Immutable X', shortName: 'IMX', icon: '✖' },
    { symbol: 'SANDUSDT', name: 'The Sandbox', shortName: 'SAND', icon: '🏖' },
    { symbol: 'MANAUSDT', name: 'Decentraland', shortName: 'MANA', icon: '🌐' },
    { symbol: 'AXSUSDT', name: 'Axie Infinity', shortName: 'AXS', icon: '🎮' },
    { symbol: 'FTMUSDT', name: 'Fantom', shortName: 'FTM', icon: '👻' },
    { symbol: 'THETAUSDT', name: 'Theta', shortName: 'THETA', icon: 'θ' },
    { symbol: 'ALGOUSDT', name: 'Algorand', shortName: 'ALGO', icon: '△' },
    { symbol: 'XTZUSDT', name: 'Tezos', shortName: 'XTZ', icon: 'ꜩ' },
    { symbol: 'EOSUSDT', name: 'EOS', shortName: 'EOS', icon: '◎' },
    { symbol: 'ARUSDT', name: 'Arweave', shortName: 'AR', icon: '📦' },
    { symbol: 'EGLDUSDT', name: 'MultiversX', shortName: 'EGLD', icon: '✕' },
    { symbol: 'FLOWUSDT', name: 'Flow', shortName: 'FLOW', icon: '〰' },
    { symbol: 'COMPUSDT', name: 'Compound', shortName: 'COMP', icon: '🏛' },
    { symbol: 'SNXUSDT', name: 'Synthetix', shortName: 'SNX', icon: '⟐' },
    { symbol: 'CRVUSDT', name: 'Curve', shortName: 'CRV', icon: '↗' },
    { symbol: 'LDOUSDT', name: 'Lido DAO', shortName: 'LDO', icon: '🏔' },
    { symbol: 'APEUSDT', name: 'ApeCoin', shortName: 'APE', icon: '🦍' },
    { symbol: 'CHZUSDT', name: 'Chiliz', shortName: 'CHZ', icon: '🌶' },
    { symbol: 'DYDXUSDT', name: 'dYdX', shortName: 'DYDX', icon: '📊' },
    { symbol: 'GMXUSDT', name: 'GMX', shortName: 'GMX', icon: '💹' },
    { symbol: 'PENDLEUSDT', name: 'Pendle', shortName: 'PENDLE', icon: '⏳' },
    { symbol: 'RUNEUSDT', name: 'THORChain', shortName: 'RUNE', icon: 'ᚱ' },
    { symbol: 'WLDUSDT', name: 'Worldcoin', shortName: 'WLD', icon: '🌍' },
    { symbol: 'FETUSDT', name: 'Fetch.ai', shortName: 'FET', icon: '🤖' },
    { symbol: 'RNDRUSDT', name: 'Render', shortName: 'RNDR', icon: '🎨' },
    { symbol: 'STXUSDT', name: 'Stacks', shortName: 'STX', icon: '📚' },
    { symbol: 'CFXUSDT', name: 'Conflux', shortName: 'CFX', icon: '🌀' },
    { symbol: 'MINAUSDT', name: 'Mina', shortName: 'MINA', icon: '📐' },
    { symbol: 'ROSEUSDT', name: 'Oasis', shortName: 'ROSE', icon: '🌹' },
    { symbol: 'ZILUSDT', name: 'Zilliqa', shortName: 'ZIL', icon: '▲' },
    { symbol: 'ENJUSDT', name: 'Enjin', shortName: 'ENJ', icon: '🎮' },
    { symbol: 'GALAUSDT', name: 'Gala', shortName: 'GALA', icon: '🎭' },
    { symbol: 'VETUSDT', name: 'VeChain', shortName: 'VET', icon: '✓' },
    { symbol: 'ICPUSDT', name: 'Internet Computer', shortName: 'ICP', icon: '∞' },
    { symbol: 'HBARUSDT', name: 'Hedera', shortName: 'HBAR', icon: 'ℏ' },
    { symbol: 'QNTUSDT', name: 'Quant', shortName: 'QNT', icon: '⬡' },
    { symbol: 'BLURUSDT', name: 'Blur', shortName: 'BLUR', icon: '🖼' },
    { symbol: 'PEPEUSDT', name: 'Pepe', shortName: 'PEPE', icon: '🐸' },
    { symbol: 'FLOKIUSDT', name: 'Floki', shortName: 'FLOKI', icon: '⚔' },
    { symbol: 'BONKUSDT', name: 'Bonk', shortName: 'BONK', icon: '🐕' },
    { symbol: 'ORDIUSDT', name: 'ORDI', shortName: 'ORDI', icon: '🅾' },
    { symbol: '1000SATSUSDT', name: '1000SATS', shortName: 'SATS', icon: '₿' },
    { symbol: 'WIFUSDT', name: 'dogwifhat', shortName: 'WIF', icon: '🧢' },
    { symbol: 'JUPUSDT', name: 'Jupiter', shortName: 'JUP', icon: '♃' },
    { symbol: 'PYTHUSDT', name: 'Pyth Network', shortName: 'PYTH', icon: '🐍' },
    { symbol: 'JITOUSDT', name: 'Jito', shortName: 'JTO', icon: '⚡' },
    { symbol: 'MANTAUSDT', name: 'Manta Network', shortName: 'MANTA', icon: '🐋' },
    { symbol: 'STRKUSDT', name: 'Starknet', shortName: 'STRK', icon: '⚡' },
    { symbol: 'ENAUSDT', name: 'Ethena', shortName: 'ENA', icon: '🟣' },
    { symbol: 'WUSDT', name: 'Wormhole', shortName: 'W', icon: '🕳' },
    { symbol: 'ZETAUSDT', name: 'ZetaChain', shortName: 'ZETA', icon: 'Z' },
    { symbol: 'ONDOUSDT', name: 'Ondo', shortName: 'ONDO', icon: '🏦' },
    { symbol: 'KASUSDT', name: 'Kaspa', shortName: 'KAS', icon: '◆' },
    { symbol: 'YGGUSDT', name: 'Yield Guild', shortName: 'YGG', icon: '🎮' },
    { symbol: 'LPTUSDT', name: 'Livepeer', shortName: 'LPT', icon: '🎬' },
    { symbol: '1INCHUSDT', name: '1inch', shortName: '1INCH', icon: '🦄' },
    { symbol: 'SUSHIUSDT', name: 'SushiSwap', shortName: 'SUSHI', icon: '🍣' },
    { symbol: 'YFIUSDT', name: 'yearn.finance', shortName: 'YFI', icon: '💙' },
    { symbol: 'BALUSDT', name: 'Balancer', shortName: 'BAL', icon: '⚖' },
    { symbol: 'ZRXUSDT', name: '0x Protocol', shortName: 'ZRX', icon: '0x' },
    { symbol: 'BATUSDT', name: 'Basic Attention', shortName: 'BAT', icon: '🦁' },
    { symbol: 'IOTAUSDT', name: 'IOTA', shortName: 'IOTA', icon: 'ι' },
    { symbol: 'KAVAUSDT', name: 'Kava', shortName: 'KAVA', icon: '🌿' },
    { symbol: 'DASHUSDT', name: 'Dash', shortName: 'DASH', icon: '⟐' },
    { symbol: 'ZECUSDT', name: 'Zcash', shortName: 'ZEC', icon: 'ⓩ' },
    { symbol: 'WAVESUSDT', name: 'Waves', shortName: 'WAVES', icon: '〰' },
    { symbol: 'SKLUSDT', name: 'SKALE', shortName: 'SKL', icon: '⛓' },
    { symbol: 'ANKRUSDT', name: 'Ankr', shortName: 'ANKR', icon: '⚓' },
    { symbol: 'KSMUSDT', name: 'Kusama', shortName: 'KSM', icon: '🦅' },
    { symbol: 'ONEUSDT', name: 'Harmony', shortName: 'ONE', icon: '1' },
    { symbol: 'CELOUSDT', name: 'Celo', shortName: 'CELO', icon: '🟡' },
    { symbol: 'MASKUSDT', name: 'Mask Network', shortName: 'MASK', icon: '🎭' },
    { symbol: 'API3USDT', name: 'API3', shortName: 'API3', icon: '🔌' },
    { symbol: 'BANDUSDT', name: 'Band Protocol', shortName: 'BAND', icon: '🎵' },
    { symbol: 'STORJUSDT', name: 'Storj', shortName: 'STORJ', icon: '💾' },
    { symbol: 'COTIUSDT', name: 'COTI', shortName: 'COTI', icon: '💳' },
    { symbol: 'ONTUSDT', name: 'Ontology', shortName: 'ONT', icon: '🔗' },
];

// Timeframes for chart
export const TIMEFRAMES = [
    { label: '1m', value: '1m', seconds: 60 },
    { label: '3m', value: '3m', seconds: 180 },
    { label: '5m', value: '5m', seconds: 300 },
    { label: '15m', value: '15m', seconds: 900 },
    { label: '30m', value: '30m', seconds: 1800 },
    { label: '1H', value: '1h', seconds: 3600 },
    { label: '2H', value: '2h', seconds: 7200 },
    { label: '4H', value: '4h', seconds: 14400 },
    { label: '6H', value: '6h', seconds: 21600 },
    { label: '12H', value: '12h', seconds: 43200 },
    { label: '1D', value: '1d', seconds: 86400 },
    { label: '3D', value: '3d', seconds: 259200 },
    { label: '1W', value: '1w', seconds: 604800 },
    { label: '1M', value: '1M', seconds: 2592000 },
];

export interface CandleData {
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
}

// Fetch REAL candle data from Binance
export async function fetchCandles(symbol: string, interval: string = '1h', limit: number = 1000): Promise<CandleData[]> {
    try {
        const res = await fetch(`https://api.binance.com/api/v3/klines?symbol=${symbol}&interval=${interval}&limit=${limit}`);
        if (!res.ok) throw new Error(`Binance error: ${res.status}`);
        const data = await res.json();
        return data.map((k: number[]) => ({
            time: k[0] / 1000,
            open: parseFloat(String(k[1])),
            high: parseFloat(String(k[2])),
            low: parseFloat(String(k[3])),
            close: parseFloat(String(k[4])),
            volume: parseFloat(String(k[5])),
        }));
    } catch (err) {
        console.error('fetchCandles error:', err);
        return [];
    }
}

// Fetch all ticker prices
export async function fetchAllTickers() {
    try {
        const res = await fetch('https://api.binance.com/api/v3/ticker/24hr');
        if (!res.ok) throw new Error(`error: ${res.status}`);
        const data = await res.json();
        const symbolSet = new Set(ALL_COINS.map(c => c.symbol));
        return data
            .filter((t: Record<string, string>) => symbolSet.has(t.symbol))
            .map((t: Record<string, string>) => ({
                symbol: t.symbol,
                price: parseFloat(t.lastPrice),
                change: parseFloat(t.priceChange),
                changePercent: parseFloat(t.priceChangePercent),
                high: parseFloat(t.highPrice),
                low: parseFloat(t.lowPrice),
                volume: parseFloat(t.quoteVolume),
            }));
    } catch (err) {
        console.error('fetchAllTickers error:', err);
        return [];
    }
}

// Fetch single ticker
export async function fetchTicker(symbol: string) {
    try {
        const res = await fetch(`https://api.binance.com/api/v3/ticker/24hr?symbol=${symbol}`);
        if (!res.ok) return null;
        const t = await res.json();
        return {
            symbol: t.symbol,
            price: parseFloat(t.lastPrice),
            change: parseFloat(t.priceChange),
            changePercent: parseFloat(t.priceChangePercent),
            high: parseFloat(t.highPrice),
            low: parseFloat(t.lowPrice),
            volume: parseFloat(t.quoteVolume),
            bid: parseFloat(t.bidPrice),
            ask: parseFloat(t.askPrice),
        };
    } catch { return null; }
}

// Fetch order book
export async function fetchOrderBook(symbol: string, limit: number = 20) {
    try {
        const res = await fetch(`https://api.binance.com/api/v3/depth?symbol=${symbol}&limit=${limit}`);
        if (!res.ok) return null;
        const data = await res.json();
        return {
            bids: data.bids.map((b: string[]) => ({ price: parseFloat(b[0]), qty: parseFloat(b[1]) })),
            asks: data.asks.map((a: string[]) => ({ price: parseFloat(a[0]), qty: parseFloat(a[1]) })),
        };
    } catch { return null; }
}

// Fetch news (free, no API key)
export async function fetchNews() {
    try {
        const res = await fetch('https://min-api.cryptocompare.com/data/v2/news/?lang=EN&sortOrder=latest');
        if (!res.ok) return [];
        const data = await res.json();
        return (data.Data || []).slice(0, 50).map((n: Record<string, unknown>) => ({
            id: n.id,
            title: n.title,
            body: typeof n.body === 'string' ? n.body.substring(0, 200) : '',
            url: n.url,
            source: (n.source_info as Record<string, string>)?.name || n.source,
            image: n.imageurl,
            time: (n.published_on as number) * 1000,
            categories: n.categories,
        }));
    } catch { return []; }
}

// ============================================================
// TECHNICAL INDICATORS
// ============================================================
export function calculateSMA(data: number[], period: number): (number | null)[] {
    const result: (number | null)[] = [];
    for (let i = 0; i < data.length; i++) {
        if (i < period - 1) { result.push(null); }
        else {
            const sum = data.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
            result.push(sum / period);
        }
    }
    return result;
}

export function calculateEMA(data: number[], period: number): (number | null)[] {
    const result: (number | null)[] = [];
    const m = 2 / (period + 1);
    for (let i = 0; i < data.length; i++) {
        if (i < period - 1) { result.push(null); }
        else if (i === period - 1) {
            result.push(data.slice(0, period).reduce((a, b) => a + b, 0) / period);
        } else {
            result.push((data[i] - result[i - 1]!) * m + result[i - 1]!);
        }
    }
    return result;
}

export function calculateBollingerBands(closes: number[], period = 20, stdDev = 2) {
    const sma = calculateSMA(closes, period);
    const upper: (number | null)[] = [];
    const lower: (number | null)[] = [];
    for (let i = 0; i < closes.length; i++) {
        if (sma[i] === null) { upper.push(null); lower.push(null); }
        else {
            const slice = closes.slice(i - period + 1, i + 1);
            const mean = sma[i]!;
            const variance = slice.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / period;
            const sd = Math.sqrt(variance) * stdDev;
            upper.push(mean + sd);
            lower.push(mean - sd);
        }
    }
    return { middle: sma, upper, lower };
}

// ============================================================
// FORMAT HELPERS
// ============================================================
export function formatPrice(price: number): string {
    if (price >= 10000) return price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    if (price >= 100) return price.toFixed(2);
    if (price >= 1) return price.toFixed(4);
    if (price >= 0.01) return price.toFixed(6);
    return price.toFixed(8);
}

export function formatVolume(vol: number): string {
    if (vol >= 1e9) return `$${(vol / 1e9).toFixed(2)}B`;
    if (vol >= 1e6) return `$${(vol / 1e6).toFixed(2)}M`;
    if (vol >= 1e3) return `$${(vol / 1e3).toFixed(1)}K`;
    return `$${vol.toFixed(0)}`;
}

export function formatChange(change: number): string {
    return `${change >= 0 ? '+' : ''}${change.toFixed(2)}%`;
}

export function timeAgo(timestamp: number): string {
    const seconds = Math.floor((Date.now() - timestamp) / 1000);
    if (seconds < 60) return 'Just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    return `${Math.floor(seconds / 86400)}d ago`;
}
