import { NextResponse } from "next/server";
import { spawn } from "child_process";
import path from "path";

const AI_API = process.env.NEXT_PUBLIC_AI_URL || "http://127.0.0.1:5000";

// Track AI server process globally so we don't spawn multiple
let aiServerStarting = false;
let aiServerStartedAt = 0;

function tryStartAIServer() {
    // Don't start if already starting or started recently (within 60s)
    if (aiServerStarting && Date.now() - aiServerStartedAt < 60000) return;

    aiServerStarting = true;
    aiServerStartedAt = Date.now();

    const aiDir = path.resolve(process.cwd(), "ai");
    const venvPython = path.join(aiDir, "venv", "Scripts", "python.exe");
    const serverScript = path.join(aiDir, "server.py");

    console.log("[AI Auto-Start] Starting AI server...");
    console.log("[AI Auto-Start] Python:", venvPython);
    console.log("[AI Auto-Start] Script:", serverScript);

    try {
        const child = spawn(venvPython, [serverScript], {
            cwd: aiDir,
            detached: true,
            stdio: "ignore",
            windowsHide: true,
        });

        child.unref(); // Let the child process run independently

        child.on("error", (err) => {
            console.error("[AI Auto-Start] Failed to start:", err.message);
            aiServerStarting = false;
        });

        console.log("[AI Auto-Start] AI server spawned (PID:", child.pid, ")");
    } catch (err) {
        console.error("[AI Auto-Start] Spawn error:", err);
        aiServerStarting = false;
    }
}

const COIN_NAMES: Record<string, string> = {
    BTCUSDT: "Bitcoin", ETHUSDT: "Ethereum", SOLUSDT: "Solana", BNBUSDT: "BNB",
    XRPUSDT: "XRP", DOGEUSDT: "Dogecoin", ADAUSDT: "Cardano", AVAXUSDT: "Avalanche",
    DOTUSDT: "Polkadot", LINKUSDT: "Chainlink", MATICUSDT: "Polygon", UNIUSDT: "Uniswap",
    ATOMUSDT: "Cosmos", NEARUSDT: "NEAR", LTCUSDT: "Litecoin",
    APTUSDT: "Aptos", ARBUSDT: "Arbitrum", OPUSDT: "Optimism",
    INJUSDT: "Injective", SUIUSDT: "Sui",
};

export const dynamic = "force-dynamic";

export async function GET() {
    try {
        const aiUrl = `${AI_API}/api/predictions`;
        console.log("[Signals API] Fetching from:", aiUrl);
        const controller = new AbortController();
        // 90s timeout — first request triggers on-demand prediction (~30s)
        const timeoutId = setTimeout(() => controller.abort(), 90000);
        const res = await fetch(aiUrl, {
            cache: "no-store",
            signal: controller.signal,
        });
        clearTimeout(timeoutId);

        if (!res.ok) {
            return fallbackResponse("AI server returned error");
        }

        const apiData = await res.json();
        if (!apiData.success || !apiData.data) {
            return fallbackResponse("No prediction data");
        }

        // Server is up but predictions not loaded yet
        if (apiData.count === 0) {
            return NextResponse.json({
                signals: [],
                sentiment: [],
                fearGreed: null,
                backtest: {},
                btcGate: null,
                layerScores: {},
                meta: {
                    engine: "NexusAI v2 Computing...",
                    features: "250+ features (v2)",
                    validation: "Walk-forward validated",
                    trainingData: "120 days Binance data",
                    ensembleAccuracy: "Computing...",
                    lastUpdated: new Date().toISOString(),
                    note: "Server is running — predictions computing now. Auto-retrying...",
                    source: "starting",
                },
            });
        }

        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const predictions = apiData.data as Record<string, any>;
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const signals: Record<string, any>[] = [];

        for (const [symbol, pred] of Object.entries(predictions)) {
            if (!pred || !pred.signal) continue;

            const coinName = COIN_NAMES[symbol] || symbol.replace("USDT", "");
            const coin = symbol.replace("USDT", "");
            const isBuy = pred.signal.includes("BUY");
            const isSell = pred.signal.includes("SELL");

            // Build reasoning from ML indicators
            const reasoning = (pred.reasoning || []).map((r: { direction: string; name: string; value: number }) => {
                const icon = r.direction === "bullish" ? "🟢" : r.direction === "bearish" ? "🔴" : "⚪";
                return `${icon} ${r.name}: ${r.value} (${r.direction})`;
            });

            // Build indicator results for UI
            const indicators = (pred.reasoning || []).map((r: { name: string; value: number; direction: string }) => ({
                name: r.name,
                value: r.value,
                signal: r.direction as "bullish" | "bearish" | "neutral",
                weight: 10,
                description: `${r.name}: ${r.value}`,
            }));

            // Model votes for agreement display
            const modelPreds = pred.predictions || {};
            const buyVotes = Object.values(modelPreds).filter((v) => v === 1).length;
            const totalVotes = Object.keys(modelPreds).length;

            // ═══ BUG FIX: Cap quality score at 100 ═══
            const rawQuality = pred.quality_score || 0;
            const qualityScore = Math.max(0, Math.min(100, Math.round(rawQuality)));

            // ═══ Filter out coins below 50% walk-forward accuracy ═══
            const ensAcc = pred.ensemble_accuracy || 0;
            if (ensAcc > 0 && ensAcc < 0.50 && pred.signal !== 'HOLD') {
                // Downgrade to HOLD — model not accurate enough for this coin
                pred.signal = 'HOLD';
                pred.confidence = 0;
            }

            // ═══ Accuracy tier for display ═══
            const accTier = ensAcc >= 0.65 ? 'A' : ensAcc >= 0.60 ? 'B' : ensAcc >= 0.56 ? 'C' : 'D';

            signals.push({
                id: `ML-${symbol}-${Date.now()}`,
                symbol,
                coinName,
                coin,
                direction: pred.signal,
                confidence: Math.round(pred.confidence || 0),
                entryPrice: pred.entry || pred.price || 0,
                stopLoss: pred.stopLoss || 0,
                takeProfit1: pred.tp1 || 0,
                takeProfit2: pred.tp2 || 0,
                takeProfit3: pred.tp3 || 0,
                riskReward: pred.riskReward || 2.5,
                timeframe: pred.timeframe || "1h",
                timeframeLabel: pred.timeframe_label || "Intraday",
                timestamp: Date.now(),
                expiresAt: Date.now() + 3600000 * 12,
                indicators,
                reasoning,
                scores: {
                    trend: isBuy ? 75 : isSell ? 25 : 50,
                    momentum: Math.round(pred.probabilities?.buy ? pred.probabilities.buy * 100 : 50),
                    volatility: Math.round((pred.volatility?.atr_pct || 2) * 25),
                    volume: Math.round(Math.min((pred.confluence_score || 50), 100)),
                    overall: Math.round(pred.confidence || 50),
                },
                status: "active",
                // Trading-grade data (capped properly)
                qualityScore,
                marketRegime: pred.market_regime || "normal",
                regimeWarning: pred.regime_warning || null,
                fundingRate: pred.funding_rate ?? null,
                // v2 composite indicators
                confluenceScore: Math.round(pred.confluence_score || 0),
                exhaustionIndex: Math.round(pred.exhaustion_index || 0),
                trapRiskScore: Math.round(pred.trap_risk_score || 0),
                alphaFlow: Math.round(pred.alpha_flow || 0),
                smartMoneyPressure: Math.round(pred.smart_money_pressure || 0),
                dynamicThreshold: pred.dynamic_threshold || 60,
                confluenceFiltersPassed: pred.confluence_filters_passed || 0,
                accTier,
                version: pred.version || 'v1',
                volatility: {
                    atrPct: pred.volatility?.atr_pct || 0,
                    range24h: pred.volatility?.range_24h || 0,
                    regime: pred.volatility?.regime || "normal",
                    factor: pred.volatility?.factor || 1.0,
                },
                risk: {
                    slDistancePct: pred.risk?.sl_distance_pct || 0,
                    tp1DistancePct: pred.risk?.tp1_distance_pct || 0,
                    liquidationDistances: pred.risk?.liquidation_distances || {},
                    maxSafeLeverage: pred.risk?.max_safe_leverage || 20,
                },
                // ML-specific data
                mlData: {
                    signal: pred.signal,
                    buyProb: pred.probabilities?.buy || pred.probabilities?.long_win || 0.5,
                    sellProb: pred.probabilities?.sell || pred.probabilities?.short_win || 0.5,
                    agreement: pred.agreement || 0,
                    modelVotes: `${Math.max(buyVotes, totalVotes - buyVotes)}/${totalVotes}`,
                    models: pred.models || {},
                    modelAccuracies: pred.model_accuracies || {},
                    ensembleAccuracy: pred.ensemble_accuracy || 0,
                    highConfAccuracy: pred.high_conf_accuracy || 0,
                    veryHighConfAccuracy: pred.very_high_conf_accuracy || 0,
                    topFeatures: pred.top_features || {},
                    trainingData: pred.training_data || {},
                    calibration: pred.calibration || {},
                    confidenceThresholds: pred.confidence_thresholds || {},
                    method: pred.training_data?.method || 'unknown',
                },
                // ═══ NEW v2.1 Enhanced Fields ═══
                signalStrength: pred.signal_strength || 0,
                tradeGrade: pred.trade_grade || 'N/A',
                entryZone: pred.entry_zone || null,
                tpProbabilities: pred.tp_probabilities || null,
                expectedMove: pred.expected_move || null,
                timeframeBreakdown: pred.timeframe_breakdown || [],
                tfAlignment: pred.tf_alignment || '0/0',
                regimeDisplay: pred.regime_display || 'NORMAL',
                regimeConfidence: pred.regime_confidence || 'MODERATE',
                aiSummary: pred.ai_summary || '',
                keyReasons: pred.key_reasons || [],
                riskWarnings: pred.risk_warnings || [],
                // ═══ v2.2 Live Derivatives Data ═══
                signalType: pred.signal_type || 'trend-following',
                tradeDuration: pred.trade_duration || '4h – 12h',
                fundingStatus: pred.funding_status || null,
                openInterest: pred.open_interest || null,
                orderbookImbalance: pred.orderbook_imbalance || null,
                longShortRatio: pred.long_short_ratio || null,
                whaleActivity: pred.whale_activity || false,
                marketStructure: pred.market_structure || null,
                // ═══ v3 Institutional-Grade Fields ═══
                metaSuccessProb: pred.meta_success_prob || 0,
                tradeQualityScore: pred.trade_quality_score || 0,
                tradeRejected: pred.trade_rejected || false,
                rejectReasons: pred.reject_reasons || [],
                liquidityTargets: pred.liquidity_targets || null,
                slMethod: pred.sl_method || 'atr',
                slDetails: pred.sl_details || null,
                whaleBehavior: pred.whale_behavior || 'none',
                volatilityForecast: pred.volatility_forecast || null,
                // ═══ v3 Quantitative Fields ═══
                expectedValue: pred.expected_value || 0,
                evRMultiple: pred.ev_r_multiple || 0,
                evWeighted: pred.ev_weighted || 0,
                positionSizing: pred.position_sizing || null,
                performanceMetrics: pred.performance_metrics || null,
                signalRank: pred.signal_rank || 0,
                lowConviction: pred.low_conviction || false,
                regimeStrategy: pred.regime_strategy || 'default',
                // ═══ v3.1 Elite Features ═══
                timeToTp: pred.time_to_tp || null,
                signalRiskMeter: pred.signal_risk || null,
                signalReliability: pred.signal_reliability || null,
                signalExpiry: pred.signal_expiry || null,
                // ═══ v3.2 Liquidity + Orderbook + Volatility ═══
                liquidationClusters: pred.liquidation_clusters || null,
                deepOrderbook: pred.deep_orderbook || null,
                volatilityBreakout: pred.volatility_breakout || null,
                source: "ml_trained_v3",
            });
        }

        // Sort by quality score (best tradeable signals first)
        // Filter out HOLD signals (confidence=0) — only show real BUY/SELL signals
        const activeSignals = signals
            .filter(s => s.direction !== 'HOLD' && s.confidence > 0)
            .sort((a, b) => (b.qualityScore || 0) - (a.qualityScore || 0));

        const holdCount = signals.length - activeSignals.length;

        // Fetch sentiment, backtest, learning analytics, BTC gate, and layer scores
        let sentiment = null;
        let backtest = null;
        let learningData = null;
        let btcGateData = null;
        let layerScoresData = null;
        let activeSignalsData = null;
        try {
            const [sentRes, btRes, learnRes, btcGateRes, layerScoresRes, activeRes] = await Promise.all([
                fetch(`${AI_API}/api/sentiment`, { cache: "no-store", signal: AbortSignal.timeout(5000) }).catch(() => null),
                fetch(`${AI_API}/api/backtest`, { cache: "no-store", signal: AbortSignal.timeout(5000) }).catch(() => null),
                fetch(`${AI_API}/api/learning`, { cache: "no-store", signal: AbortSignal.timeout(5000) }).catch(() => null),
                fetch(`${AI_API}/api/btc-gate`, { cache: "no-store", signal: AbortSignal.timeout(5000) }).catch(() => null),
                fetch(`${AI_API}/api/layer-scores`, { cache: "no-store", signal: AbortSignal.timeout(5000) }).catch(() => null),
                fetch(`${AI_API}/api/active-signals`, { cache: "no-store", signal: AbortSignal.timeout(5000) }).catch(() => null),
            ]);
            if (sentRes?.ok) sentiment = await sentRes.json();
            if (btRes?.ok) backtest = await btRes.json();
            if (learnRes?.ok) {
                const learnJson = await learnRes.json();
                if (learnJson?.success) learningData = learnJson.data;
            }
            if (btcGateRes?.ok) {
                const btcGateJson = await btcGateRes.json();
                if (btcGateJson?.success) btcGateData = btcGateJson;
            }
            if (layerScoresRes?.ok) {
                const layerJson = await layerScoresRes.json();
                if (layerJson?.success) layerScoresData = layerJson.data;
            }
            if (activeRes?.ok) {
                const activeJson = await activeRes.json();
                if (activeJson?.success) activeSignalsData = activeJson;
            }
        } catch { /* optional endpoints */ }

        const btcPred = predictions["BTCUSDT"];

        // Add layer scores to each signal
        if (layerScoresData) {
            for (const sig of activeSignals) {
                const coinScores = layerScoresData[sig.symbol];
                if (coinScores) {
                    sig.layerScores = coinScores;
                    sig.layerTotalScore = coinScores.total_score || 0;
                    sig.layerPublish = coinScores.publish || false;
                    sig.layerDirection = coinScores.signal_direction || 'NO_SIGNAL';
                    sig.layerConfidence = coinScores.confidence_pct || 0;
                    sig.bullishLayers = coinScores.bullish_layers || 0;
                    sig.bearishLayers = coinScores.bearish_layers || 0;
                    sig.neutralLayers = coinScores.neutral_layers || 0;
                }
            }
        }

        return NextResponse.json({
            signals: activeSignals,
            sentiment: sentiment?.news || [],
            fearGreed: sentiment?.fear_greed || null,
            backtest: backtest?.data || {},
            learning: learningData,
            btcGate: btcGateData,
            layerScores: layerScoresData || {},
            activeSignalLimits: activeSignalsData ? {
                totalActive: activeSignalsData.total_active,
                totalCandidates: activeSignalsData.total_candidates,
                longCount: activeSignalsData.long_count,
                shortCount: activeSignalsData.short_count,
                maxConcurrent: activeSignalsData.max_concurrent,
                maxSameDirection: activeSignalsData.max_same_direction,
                btcGateStatus: activeSignalsData.btc_gate,
            } : null,
            meta: {
                engine: "NexusAI v3 — 10-Layer Signal Engine",
                features: "250+ features + 10-Layer Deep Analysis Framework",
                validation: "Purged Walk-Forward CV (5-fold, 12-candle embargo)",
                trainingData: "120 days hourly candles from Binance",
                calibration: "EV Engine + 10-Filter Pipeline (Dynamic Threshold + Confluence)",
                labeling: "Triple Barrier Method (2:1 R:R forced)",
                riskManagement: "Kelly Criterion + Volatility Scaling",
                signalEngine: "10-Layer Analysis Framework + BTC Gate + Concurrent Signal Limits",
                adaptiveLearning: learningData ? "Active — Self-improving from outcomes" : "Initializing...",
                btcGateStatus: btcGateData?.gate_status || 'unknown',
                ensembleAccuracy: btcPred ? `${(btcPred.ensemble_accuracy * 100).toFixed(1)}% (walk-forward)` : "N/A",
                lastUpdated: new Date().toISOString(),
                source: "ml_v3_signal_engine",
                signalCount: activeSignals.length.toString(),
                holdCount: holdCount.toString(),
                version: "v3.1",
            },
        });
    } catch (error) {
        console.error("AI signals error:", error);
        // Auto-start the AI server!
        tryStartAIServer();
        return fallbackResponse("AI server is starting automatically... Predictions will appear in ~90 seconds.");
    }
}

function fallbackResponse(reason: string) {
    const isStarting = aiServerStarting && Date.now() - aiServerStartedAt < 120000;
    return NextResponse.json({
        signals: [],
        sentiment: [],
        fearGreed: null,
        backtest: {},
        btcGate: null,
        layerScores: {},
        activeSignalLimits: null,
        meta: {
            engine: isStarting ? "AI Server Starting..." : "ML Server Offline",
            features: "N/A",
            validation: "N/A",
            trainingData: "N/A",
            ensembleAccuracy: "N/A",
            highConfAccuracy: "N/A",
            lastUpdated: new Date().toISOString(),
            note: reason,
            source: isStarting ? "starting" : "offline",
        },
    });
}

interface MLPrediction {
    symbol: string;
    signal: string;
    confidence: number;
    agreement: number;
    probabilities: { buy: number; sell: number };
    models: Record<string, { buy: number; sell: number }>;
    predictions: Record<string, number>;
    model_accuracies: Record<string, number>;
    ensemble_accuracy: number;
    high_conf_accuracy: number;
    very_high_conf_accuracy: number;
    calibration: Record<string, unknown>;
    confidence_thresholds: Record<string, unknown>;
    top_features: Record<string, number>;
    price: number;
    entry: number;
    stopLoss: number;
    tp1: number;
    tp2: number;
    tp3: number;
    riskReward: number;
    reasoning: Array<{ name: string; value: number; direction: string }>;
    horizon: string;
    timestamp: string;
    training_data: {
        rows: number;
        features: number;
        trained_at: string;
        walk_forward_splits: number;
    };
    // Trading-grade fields
    quality_score?: number;
    timeframe?: string;
    timeframe_label?: string;
    volatility?: {
        atr_14: number;
        atr_7: number;
        atr_pct: number;
        range_24h: number;
        regime: string;
        factor: number;
    };
    risk?: {
        sl_distance_pct: number;
        tp1_distance_pct: number;
        liquidation_distances: Record<string, number>;
        max_safe_leverage: number;
    };
}
