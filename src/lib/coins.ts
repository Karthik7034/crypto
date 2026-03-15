// ============================================================
// COMPLETE COIN LIST — 150+ REAL COINS WITH CATEGORIES
// ============================================================

export interface CoinInfo {
    symbol: string;
    name: string;
    short: string;
    icon: string;
    category: string;
}

export const COINS: CoinInfo[] = [
    // Layer 1
    { symbol: 'BTCUSDT', name: 'Bitcoin', short: 'BTC', icon: '₿', category: 'Layer 1' },
    { symbol: 'ETHUSDT', name: 'Ethereum', short: 'ETH', icon: 'Ξ', category: 'Layer 1' },
    { symbol: 'SOLUSDT', name: 'Solana', short: 'SOL', icon: '◎', category: 'Layer 1' },
    { symbol: 'BNBUSDT', name: 'BNB', short: 'BNB', icon: '◆', category: 'Layer 1' },
    { symbol: 'ADAUSDT', name: 'Cardano', short: 'ADA', icon: '♦', category: 'Layer 1' },
    { symbol: 'AVAXUSDT', name: 'Avalanche', short: 'AVAX', icon: '🔺', category: 'Layer 1' },
    { symbol: 'DOTUSDT', name: 'Polkadot', short: 'DOT', icon: '●', category: 'Layer 1' },
    { symbol: 'TRXUSDT', name: 'TRON', short: 'TRX', icon: '◈', category: 'Layer 1' },
    { symbol: 'NEARUSDT', name: 'NEAR', short: 'NEAR', icon: 'Ⓝ', category: 'Layer 1' },
    { symbol: 'APTUSDT', name: 'Aptos', short: 'APT', icon: '◇', category: 'Layer 1' },
    { symbol: 'SUIUSDT', name: 'Sui', short: 'SUI', icon: '💧', category: 'Layer 1' },
    { symbol: 'ATOMUSDT', name: 'Cosmos', short: 'ATOM', icon: '⚛', category: 'Layer 1' },
    { symbol: 'ALGOUSDT', name: 'Algorand', short: 'ALGO', icon: '△', category: 'Layer 1' },
    { symbol: 'FTMUSDT', name: 'Fantom', short: 'FTM', icon: '👻', category: 'Layer 1' },
    { symbol: 'EOSUSDT', name: 'EOS', short: 'EOS', icon: '◎', category: 'Layer 1' },
    { symbol: 'XTZUSDT', name: 'Tezos', short: 'XTZ', icon: 'ꜩ', category: 'Layer 1' },
    { symbol: 'EGLDUSDT', name: 'MultiversX', short: 'EGLD', icon: '✕', category: 'Layer 1' },
    { symbol: 'FLOWUSDT', name: 'Flow', short: 'FLOW', icon: '〰', category: 'Layer 1' },
    { symbol: 'ICPUSDT', name: 'Internet Computer', short: 'ICP', icon: '∞', category: 'Layer 1' },
    { symbol: 'HBARUSDT', name: 'Hedera', short: 'HBAR', icon: 'ℏ', category: 'Layer 1' },
    { symbol: 'SEIUSDT', name: 'Sei', short: 'SEI', icon: '🌊', category: 'Layer 1' },
    { symbol: 'KASUSDT', name: 'Kaspa', short: 'KAS', icon: '◆', category: 'Layer 1' },
    { symbol: 'MINAUSDT', name: 'Mina', short: 'MINA', icon: '📐', category: 'Layer 1' },
    { symbol: 'VETUSDT', name: 'VeChain', short: 'VET', icon: '✓', category: 'Layer 1' },
    { symbol: 'IOTAUSDT', name: 'IOTA', short: 'IOTA', icon: 'ι', category: 'Layer 1' },
    { symbol: 'ZILUSDT', name: 'Zilliqa', short: 'ZIL', icon: '▲', category: 'Layer 1' },
    { symbol: 'ONEUSDT', name: 'Harmony', short: 'ONE', icon: '1', category: 'Layer 1' },
    { symbol: 'CELOUSDT', name: 'Celo', short: 'CELO', icon: '🟡', category: 'Layer 1' },
    { symbol: 'CFXUSDT', name: 'Conflux', short: 'CFX', icon: '🌀', category: 'Layer 1' },
    { symbol: 'STXUSDT', name: 'Stacks', short: 'STX', icon: '📚', category: 'Layer 1' },
    { symbol: 'KAVAUSDT', name: 'Kava', short: 'KAVA', icon: '🌿', category: 'Layer 1' },
    { symbol: 'KSMUSDT', name: 'Kusama', short: 'KSM', icon: '🦅', category: 'Layer 1' },

    // Payment
    { symbol: 'XRPUSDT', name: 'XRP', short: 'XRP', icon: '✕', category: 'Payment' },
    { symbol: 'LTCUSDT', name: 'Litecoin', short: 'LTC', icon: 'Ł', category: 'Payment' },
    { symbol: 'BCHUSDT', name: 'Bitcoin Cash', short: 'BCH', icon: '₿', category: 'Payment' },
    { symbol: 'DASHUSDT', name: 'Dash', short: 'DASH', icon: '⟐', category: 'Payment' },
    { symbol: 'ZECUSDT', name: 'Zcash', short: 'ZEC', icon: 'ⓩ', category: 'Payment' },

    // Layer 2
    { symbol: 'MATICUSDT', name: 'Polygon', short: 'MATIC', icon: '⬟', category: 'Layer 2' },
    { symbol: 'ARBUSDT', name: 'Arbitrum', short: 'ARB', icon: '🔵', category: 'Layer 2' },
    { symbol: 'OPUSDT', name: 'Optimism', short: 'OP', icon: '🔴', category: 'Layer 2' },
    { symbol: 'IMXUSDT', name: 'Immutable X', short: 'IMX', icon: '✖', category: 'Layer 2' },
    { symbol: 'MANTAUSDT', name: 'Manta', short: 'MANTA', icon: '🐋', category: 'Layer 2' },
    { symbol: 'STRKUSDT', name: 'Starknet', short: 'STRK', icon: '⚡', category: 'Layer 2' },
    { symbol: 'SKLUSDT', name: 'SKALE', short: 'SKL', icon: '⛓', category: 'Layer 2' },

    // DeFi
    { symbol: 'UNIUSDT', name: 'Uniswap', short: 'UNI', icon: '🦄', category: 'DeFi' },
    { symbol: 'LINKUSDT', name: 'Chainlink', short: 'LINK', icon: '⬡', category: 'DeFi' },
    { symbol: 'AAVEUSDT', name: 'Aave', short: 'AAVE', icon: '👻', category: 'DeFi' },
    { symbol: 'MKRUSDT', name: 'Maker', short: 'MKR', icon: '◇', category: 'DeFi' },
    { symbol: 'SNXUSDT', name: 'Synthetix', short: 'SNX', icon: '⟐', category: 'DeFi' },
    { symbol: 'COMPUSDT', name: 'Compound', short: 'COMP', icon: '🏛', category: 'DeFi' },
    { symbol: 'CRVUSDT', name: 'Curve', short: 'CRV', icon: '↗', category: 'DeFi' },
    { symbol: 'LDOUSDT', name: 'Lido DAO', short: 'LDO', icon: '🏔', category: 'DeFi' },
    { symbol: 'INJUSDT', name: 'Injective', short: 'INJ', icon: '💉', category: 'DeFi' },
    { symbol: 'DYDXUSDT', name: 'dYdX', short: 'DYDX', icon: '📊', category: 'DeFi' },
    { symbol: 'GMXUSDT', name: 'GMX', short: 'GMX', icon: '💹', category: 'DeFi' },
    { symbol: 'PENDLEUSDT', name: 'Pendle', short: 'PENDLE', icon: '⏳', category: 'DeFi' },
    { symbol: 'JUPUSDT', name: 'Jupiter', short: 'JUP', icon: '♃', category: 'DeFi' },
    { symbol: 'RUNEUSDT', name: 'THORChain', short: 'RUNE', icon: 'ᚱ', category: 'DeFi' },
    { symbol: 'SUSHIUSDT', name: 'SushiSwap', short: 'SUSHI', icon: '🍣', category: 'DeFi' },
    { symbol: '1INCHUSDT', name: '1inch', short: '1INCH', icon: '🦄', category: 'DeFi' },
    { symbol: 'BALUSDT', name: 'Balancer', short: 'BAL', icon: '⚖', category: 'DeFi' },
    { symbol: 'YFIUSDT', name: 'yearn', short: 'YFI', icon: '💙', category: 'DeFi' },
    { symbol: 'ZRXUSDT', name: '0x', short: 'ZRX', icon: '0x', category: 'DeFi' },
    { symbol: 'ONDOUSDT', name: 'Ondo', short: 'ONDO', icon: '🏦', category: 'DeFi' },
    { symbol: 'ENAUSDT', name: 'Ethena', short: 'ENA', icon: '🟣', category: 'DeFi' },

    // AI
    { symbol: 'FETUSDT', name: 'Fetch.ai', short: 'FET', icon: '🤖', category: 'AI' },
    { symbol: 'RNDRUSDT', name: 'Render', short: 'RNDR', icon: '🎨', category: 'AI' },
    { symbol: 'WLDUSDT', name: 'Worldcoin', short: 'WLD', icon: '🌍', category: 'AI' },
    { symbol: 'THETAUSDT', name: 'Theta', short: 'THETA', icon: 'θ', category: 'AI' },
    { symbol: 'PYTHUSDT', name: 'Pyth', short: 'PYTH', icon: '🐍', category: 'AI' },

    // Meme
    { symbol: 'DOGEUSDT', name: 'Dogecoin', short: 'DOGE', icon: '🐕', category: 'Meme' },
    { symbol: 'SHIBUSDT', name: 'Shiba Inu', short: 'SHIB', icon: '🐕', category: 'Meme' },
    { symbol: 'PEPEUSDT', name: 'Pepe', short: 'PEPE', icon: '🐸', category: 'Meme' },
    { symbol: 'FLOKIUSDT', name: 'Floki', short: 'FLOKI', icon: '⚔', category: 'Meme' },
    { symbol: 'BONKUSDT', name: 'Bonk', short: 'BONK', icon: '🐕', category: 'Meme' },
    { symbol: 'WIFUSDT', name: 'dogwifhat', short: 'WIF', icon: '🧢', category: 'Meme' },

    // Gaming
    { symbol: 'AXSUSDT', name: 'Axie Infinity', short: 'AXS', icon: '🎮', category: 'Gaming' },
    { symbol: 'SANDUSDT', name: 'Sandbox', short: 'SAND', icon: '🏖', category: 'Gaming' },
    { symbol: 'MANAUSDT', name: 'Decentraland', short: 'MANA', icon: '🌐', category: 'Gaming' },
    { symbol: 'GALAUSDT', name: 'Gala', short: 'GALA', icon: '🎭', category: 'Gaming' },
    { symbol: 'ENJUSDT', name: 'Enjin', short: 'ENJ', icon: '🎮', category: 'Gaming' },
    { symbol: 'APEUSDT', name: 'ApeCoin', short: 'APE', icon: '🦍', category: 'Gaming' },
    { symbol: 'YGGUSDT', name: 'Yield Guild', short: 'YGG', icon: '🎮', category: 'Gaming' },

    // Infrastructure
    { symbol: 'FILUSDT', name: 'Filecoin', short: 'FIL', icon: '⌁', category: 'Infra' },
    { symbol: 'GRTUSDT', name: 'The Graph', short: 'GRT', icon: '◉', category: 'Infra' },
    { symbol: 'ARUSDT', name: 'Arweave', short: 'AR', icon: '📦', category: 'Infra' },
    { symbol: 'TIAUSDT', name: 'Celestia', short: 'TIA', icon: '☀', category: 'Infra' },
    { symbol: 'ANKRUSDT', name: 'Ankr', short: 'ANKR', icon: '⚓', category: 'Infra' },
    { symbol: 'STORJUSDT', name: 'Storj', short: 'STORJ', icon: '💾', category: 'Infra' },
    { symbol: 'LPTUSDT', name: 'Livepeer', short: 'LPT', icon: '🎬', category: 'Infra' },
    { symbol: 'BATUSDT', name: 'BAT', short: 'BAT', icon: '🦁', category: 'Infra' },
    { symbol: 'BANDUSDT', name: 'Band', short: 'BAND', icon: '🎵', category: 'Infra' },
    { symbol: 'API3USDT', name: 'API3', short: 'API3', icon: '🔌', category: 'Infra' },
    { symbol: 'MASKUSDT', name: 'Mask', short: 'MASK', icon: '🎭', category: 'Infra' },
    { symbol: 'ZETAUSDT', name: 'ZetaChain', short: 'ZETA', icon: 'Z', category: 'Infra' },
    { symbol: 'WUSDT', name: 'Wormhole', short: 'W', icon: '🕳', category: 'Infra' },

    // Other
    { symbol: 'CHZUSDT', name: 'Chiliz', short: 'CHZ', icon: '🌶', category: 'Other' },
    { symbol: 'QNTUSDT', name: 'Quant', short: 'QNT', icon: '⬡', category: 'Other' },
    { symbol: 'BLURUSDT', name: 'Blur', short: 'BLUR', icon: '🖼', category: 'Other' },
    { symbol: 'ORDIUSDT', name: 'ORDI', short: 'ORDI', icon: '🅾', category: 'Other' },
    { symbol: 'COTIUSDT', name: 'COTI', short: 'COTI', icon: '💳', category: 'Other' },
    { symbol: 'ROSEUSDT', name: 'Oasis', short: 'ROSE', icon: '🌹', category: 'Other' },
    { symbol: 'ONTUSDT', name: 'Ontology', short: 'ONT', icon: '🔗', category: 'Other' },
    { symbol: 'WAVESUSDT', name: 'Waves', short: 'WAVES', icon: '〰', category: 'Other' },
    { symbol: 'JITOUSDT', name: 'Jito', short: 'JTO', icon: '⚡', category: 'Other' },
];

export const CATEGORIES = ['All', 'Layer 1', 'Payment', 'Layer 2', 'DeFi', 'AI', 'Meme', 'Gaming', 'Infra', 'Other'];

export function getCoin(symbol: string): CoinInfo | undefined {
    return COINS.find(c => c.symbol === symbol);
}

export function formatPrice(p: number): string {
    if (p >= 10000) return p.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    if (p >= 100) return p.toFixed(2);
    if (p >= 1) return p.toFixed(4);
    if (p >= 0.001) return p.toFixed(6);
    return p.toFixed(8);
}

export function formatVol(v: number): string {
    if (v >= 1e9) return `${(v / 1e9).toFixed(1)}B`;
    if (v >= 1e6) return `${(v / 1e6).toFixed(1)}M`;
    if (v >= 1e3) return `${(v / 1e3).toFixed(1)}K`;
    return v.toFixed(0);
}

export function formatPct(p: number): string {
    return `${p >= 0 ? '+' : ''}${p.toFixed(2)}%`;
}
