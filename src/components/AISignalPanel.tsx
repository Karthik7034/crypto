'use client';

import React from 'react';
import { useAIPrediction } from '@/hooks/useAIPrediction';

interface Props {
    symbol: string;
}

export default function AISignalPanel({ symbol }: Props) {
    const { prediction, loading, error } = useAIPrediction(symbol);

    if (error) {
        return (
            <div style={{
                background: 'var(--color-bg-card, #0b0e11)',
                border: '1px solid var(--color-border, #1e2329)',
                borderRadius: 'var(--radius-lg, 12px)',
                padding: 16,
            }}>
                <h3 style={{ fontSize: 14, fontWeight: 700, color: 'var(--color-text-primary, #fff)', marginBottom: 8 }}>🧠 AI Signal</h3>
                <p style={{ fontSize: 12, color: '#f59e0b', marginBottom: 8 }}>AI server not connected</p>
                <div style={{
                    background: 'var(--color-bg-secondary, #1e2329)',
                    borderRadius: 8,
                    padding: 10,
                    fontSize: 10,
                    color: 'var(--color-text-muted, #6b7280)',
                    fontFamily: 'var(--font-mono)',
                    lineHeight: 1.8,
                }}>
                    <div>cd ai</div>
                    <div>python train.py  # Train models first</div>
                    <div>python server.py # Start prediction server</div>
                </div>
            </div>
        );
    }

    if (loading || !prediction) {
        return (
            <div style={{
                background: 'var(--color-bg-card, #0b0e11)',
                border: '1px solid var(--color-border, #1e2329)',
                borderRadius: 'var(--radius-lg, 12px)',
                padding: 16,
            }}>
                <h3 style={{ fontSize: 14, fontWeight: 700, color: 'var(--color-text-primary, #fff)', marginBottom: 12 }}>🧠 AI Signal</h3>
                <div style={{ height: 32, background: 'var(--color-bg-secondary)', borderRadius: 8, marginBottom: 8, animation: 'pulse 2s infinite' }} />
                <div style={{ height: 16, background: 'var(--color-bg-secondary)', borderRadius: 4, width: '66%', animation: 'pulse 2s infinite' }} />
            </div>
        );
    }

    const signalConfig: Record<string, { color: string; bg: string; icon: string }> = {
        STRONG_BUY: { color: '#0ecb81', bg: 'rgba(14,203,129,0.1)', icon: '🟢' },
        BUY: { color: '#34d399', bg: 'rgba(52,211,153,0.1)', icon: '🟢' },
        HOLD: { color: '#f59e0b', bg: 'rgba(245,158,11,0.1)', icon: '🟡' },
        SELL: { color: '#f87171', bg: 'rgba(248,113,113,0.1)', icon: '🔴' },
        STRONG_SELL: { color: '#f6465d', bg: 'rgba(246,70,93,0.1)', icon: '🔴' },
    };

    const config = signalConfig[prediction.signal] || signalConfig.HOLD;

    return (
        <div style={{
            background: 'var(--color-bg-card, #0b0e11)',
            border: '1px solid var(--color-border, #1e2329)',
            borderRadius: 'var(--radius-lg, 12px)',
            overflow: 'hidden',
        }}>
            {/* Header */}
            <div style={{
                padding: '8px 12px',
                borderBottom: '1px solid var(--color-border)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
            }}>
                <span style={{ fontSize: 13, fontWeight: 700, color: 'var(--color-text-primary)' }}>🧠 AI Signal</span>
                <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                    <div className="live-dot" style={{ width: 5, height: 5 }} />
                    <span style={{ fontSize: 9, color: '#10b981' }}>Live</span>
                </div>
            </div>

            <div style={{ padding: 12, display: 'flex', flexDirection: 'column', gap: 12 }}>
                {/* Signal */}
                <div style={{
                    textAlign: 'center',
                    padding: 16,
                    borderRadius: 8,
                    background: config.bg,
                }}>
                    <div style={{ fontSize: 24, marginBottom: 4 }}>{config.icon}</div>
                    <div style={{ fontSize: 18, fontWeight: 800, color: config.color }}>
                        {prediction.signal.replace('_', ' ')}
                    </div>
                    <div style={{ fontSize: 11, color: 'var(--color-text-muted)', marginTop: 4 }}>
                        Confidence: <span style={{ color: 'var(--color-text-primary)', fontWeight: 700 }}>{prediction.confidence}%</span>
                    </div>
                </div>

                {/* Probability bar */}
                <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, marginBottom: 4 }}>
                        <span style={{ color: '#f6465d' }}>Sell {(prediction.probabilities.sell * 100).toFixed(1)}%</span>
                        <span style={{ color: '#0ecb81' }}>Buy {(prediction.probabilities.buy * 100).toFixed(1)}%</span>
                    </div>
                    <div style={{ height: 8, background: 'var(--color-bg-secondary)', borderRadius: 4, overflow: 'hidden', display: 'flex' }}>
                        <div style={{ width: `${prediction.probabilities.sell * 100}%`, background: '#f6465d', transition: 'width 0.5s' }} />
                        <div style={{ width: `${prediction.probabilities.buy * 100}%`, background: '#0ecb81', transition: 'width 0.5s' }} />
                    </div>
                </div>

                {/* Accuracy */}
                <div style={{ background: 'var(--color-bg-secondary)', borderRadius: 8, padding: 10, display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                        <span style={{ color: 'var(--color-text-muted)' }}>Ensemble Accuracy</span>
                        <span style={{ color: 'var(--color-text-primary)', fontWeight: 700 }}>{(prediction.ensemble_accuracy * 100).toFixed(1)}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                        <span style={{ color: 'var(--color-text-muted)' }}>High-Conf Accuracy</span>
                        <span style={{ color: '#60a5fa', fontWeight: 700 }}>{(prediction.high_conf_accuracy * 100).toFixed(1)}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                        <span style={{ color: 'var(--color-text-muted)' }}>Model Agreement</span>
                        <span style={{ color: 'var(--color-text-primary)' }}>{prediction.agreement}%</span>
                    </div>
                </div>

                {/* Individual models */}
                <div>
                    <div style={{ fontSize: 10, color: 'var(--color-text-muted)', marginBottom: 4, fontWeight: 600 }}>Model Predictions:</div>
                    {Object.entries(prediction.individual_models || {}).map(([name, probs]) => {
                        const isBuy = probs.buy > 0.5;
                        const acc = prediction.model_accuracies?.[name];
                        return (
                            <div key={name} style={{
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'space-between',
                                padding: '3px 0',
                                fontSize: 10,
                            }}>
                                <span style={{ color: 'var(--color-text-muted)', textTransform: 'capitalize' }}>
                                    {name.replace(/_/g, ' ')}
                                </span>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                                    {acc && <span style={{ color: '#6b7280', fontSize: 9 }}>{(acc * 100).toFixed(0)}%</span>}
                                    <span style={{
                                        padding: '1px 6px',
                                        borderRadius: 3,
                                        fontSize: 9,
                                        fontWeight: 600,
                                        color: isBuy ? '#0ecb81' : '#f6465d',
                                        background: isBuy ? 'rgba(14,203,129,0.1)' : 'rgba(246,70,93,0.1)',
                                    }}>
                                        {isBuy ? 'BUY' : 'SELL'} {(Math.max(probs.buy, probs.sell) * 100).toFixed(0)}%
                                    </span>
                                </div>
                            </div>
                        );
                    })}
                </div>

                {/* Reasoning */}
                <div>
                    <div style={{ fontSize: 10, color: 'var(--color-text-muted)', marginBottom: 4, fontWeight: 600 }}>AI Reasoning:</div>
                    {(prediction.reasoning || []).map((r, i) => (
                        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '2px 0', fontSize: 10 }}>
                            <span style={{
                                width: 6,
                                height: 6,
                                borderRadius: '50%',
                                flexShrink: 0,
                                background: r.direction === 'bullish' ? '#0ecb81' : r.direction === 'bearish' ? '#f6465d' : '#6b7280',
                            }} />
                            <span style={{ color: 'var(--color-text-muted)' }}>{r.factor}:</span>
                            <span style={{ color: 'var(--color-text-primary)' }}>{r.value}</span>
                        </div>
                    ))}
                </div>

                {/* Meta */}
                <div style={{ fontSize: 9, color: '#4b5563', display: 'flex', flexDirection: 'column', gap: 2 }}>
                    <div>Horizon: {prediction.horizon}</div>
                    <div>Updated: {new Date(prediction.timestamp).toLocaleTimeString()}</div>
                </div>
            </div>
        </div>
    );
}
