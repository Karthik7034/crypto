'use client';

import { useState, useEffect } from 'react';

export interface AIPrediction {
    symbol: string;
    signal: 'STRONG_BUY' | 'BUY' | 'HOLD' | 'SELL' | 'STRONG_SELL';
    confidence: number;
    agreement: number;
    probabilities: { buy: number; sell: number };
    individual_models: Record<string, { buy: number; sell: number }>;
    model_accuracies: Record<string, number>;
    ensemble_accuracy: number;
    high_conf_accuracy: number;
    price: number;
    reasoning: Array<{
        factor: string;
        value: string;
        direction: 'bullish' | 'bearish' | 'neutral';
        weight: number;
    }>;
    timestamp: string;
    horizon: string;
}

const AI_API = process.env.NEXT_PUBLIC_AI_URL || 'http://localhost:5000';

export function useAIPrediction(symbol: string) {
    const [prediction, setPrediction] = useState<AIPrediction | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (!symbol) return;

        const fetchPrediction = async () => {
            try {
                const res = await fetch(`${AI_API}/api/prediction/${symbol}`);
                if (res.ok) {
                    const data = await res.json();
                    if (data.success && data.data) {
                        const d = data.data;
                        // Map Python API field names to TypeScript interface
                        setPrediction({
                            ...d,
                            individual_models: d.individual_models || d.models || {},
                            model_accuracies: d.model_accuracies || {},
                            reasoning: (d.reasoning || []).map((r: { name?: string; factor?: string; value: unknown; direction: string; weight?: number }) => ({
                                factor: r.factor || r.name || '',
                                value: String(r.value ?? ''),
                                direction: r.direction || 'neutral',
                                weight: r.weight || 10,
                            })),
                        });
                        setError(null);
                    }
                }
            } catch {
                setError('AI server not running. Start with: cd ai && python server.py');
            } finally {
                setLoading(false);
            }
        };

        fetchPrediction();
        const interval = setInterval(fetchPrediction, 60000);
        return () => clearInterval(interval);
    }, [symbol]);

    return { prediction, loading, error };
}

export function useAllPredictions() {
    const [predictions, setPredictions] = useState<Record<string, AIPrediction>>({});
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchAll = async () => {
            try {
                const res = await fetch(`${AI_API}/api/predictions`);
                if (res.ok) {
                    const data = await res.json();
                    if (data.success) setPredictions(data.data);
                }
            } catch { /* server not running */ }
            setLoading(false);
        };

        fetchAll();
        const interval = setInterval(fetchAll, 60000);
        return () => clearInterval(interval);
    }, []);

    return { predictions, loading };
}
