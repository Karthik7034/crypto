"""
NexusAI v5.0 — Wyckoff Analysis Engine
LAYER 3: HIGH WEIGHT (Score: +1 / 0 / -1)
Covers: Accumulation/Distribution, Spring/UTAD, Effort vs Result, Composite Man
"""
import numpy as np, requests, time
from datetime import datetime, timezone

_wyck_cache = {}
WYCK_CACHE_TTL = 180

def _fetch_klines(symbol, interval, limit=200):
    ck = f'wyck_{symbol}_{interval}_{limit}'
    now = time.time()
    c = _wyck_cache.get(ck)
    if c and (now - c['ts']) < WYCK_CACHE_TTL:
        return c['data']
    try:
        r = requests.get('https://api.binance.com/api/v3/klines',
                         params={'symbol': symbol, 'interval': interval, 'limit': limit}, timeout=10)
        r.raise_for_status()
        data = [{'ts': int(k[0]), 'open': float(k[1]), 'high': float(k[2]),
                 'low': float(k[3]), 'close': float(k[4]), 'volume': float(k[5])} for k in r.json()]
        _wyck_cache[ck] = {'data': data, 'ts': now}
        return data
    except Exception as e:
        print(f'  [wyckoff] fetch err {symbol} {interval}: {e}')
        return []

def _find_swings(highs, lows, lb=5):
    n = len(highs)
    sh, sl = [], []
    for i in range(lb, n - lb):
        if highs[i] == np.max(highs[max(0, i-lb):i+lb+1]):
            sh.append((i, float(highs[i])))
        if lows[i] == np.min(lows[max(0, i-lb):i+lb+1]):
            sl.append((i, float(lows[i])))
    return sh, sl

def _detect_accumulation(c, h, l, v):
    n = len(c)
    if n < 50:
        return {'detected': False, 'phase': 'N/A', 'phase_name': 'N/A'}
    lb = min(100, n)
    cc, hh, ll, vv = c[-lb:], h[-lb:], l[-lb:], v[-lb:]
    ln = len(cc)
    rh = float(np.max(hh[:ln*2//3]))
    rl = float(np.min(ll[:ln*2//3]))
    rs = rh - rl
    if rs <= 0:
        return {'detected': False, 'phase': 'N/A', 'phase_name': 'N/A'}
    cp = float(cc[-1])
    av = float(np.mean(vv))
    # Phase A: Selling Climax + Auto Rally
    pa, sc_i, ar_i = False, 0, 0
    for i in range(5, ln//3):
        if ll[i] <= rl*1.005 and vv[i] > av*1.5:
            sc_i = i
            for j in range(i+1, min(i+15, ln)):
                if cc[j] > cc[i] + rs*0.3:
                    ar_i = j; pa = True; break
            if pa: break
    # Phase B: Range + declining vol
    pb, vd = False, False
    if pa and ar_i > 0:
        rs2, re = ar_i, min(ar_i + ln//3, ln-5)
        if re > rs2 + 10:
            rv = vv[rs2:re]
            sir = all(rl*0.98 <= cc[i] <= rh*1.02 for i in range(rs2, re))
            fhv = float(np.mean(rv[:len(rv)//2]))
            shv = float(np.mean(rv[len(rv)//2:]))
            vd = shv < fhv * 0.85
            pb = sir and vd
    # Phase C: Spring
    pc, sp, sp_i = False, False, 0
    if pb:
        for i in range(max(ar_i+10, ln//2), ln-2):
            if ll[i] < rl and cc[i] > rl:
                sp = True; sp_i = i; pc = True; break
    # Phase D: SOS
    pd, sos = False, False
    if sp and sp_i > 0:
        for i in range(sp_i+1, ln):
            if cc[i] > rh and vv[i] > av*1.2:
                sos = True; pd = True; break
    pe = cp > rh * 1.02
    if pe and pd: phase, pn = 'E', 'Markup'
    elif pd: phase, pn = 'D', 'Sign of Strength (SOS)'
    elif pc: phase, pn = 'C', 'Spring (BUY SIGNAL)'
    elif pb: phase, pn = 'B', 'Range Building (Absorption)'
    elif pa: phase, pn = 'A', 'Selling Climax + Auto Rally'
    else: phase, pn = 'N/A', 'No accumulation'
    return {'detected': pa, 'schematic': 'accumulation', 'phase': phase, 'phase_name': pn,
            'range_high': round(rh, 8), 'range_low': round(rl, 8),
            'spring_detected': sp, 'sos_detected': sos, 'volume_declining': vd,
            'current_price': round(cp, 8), 'above_range': cp > rh}

def _detect_distribution(c, h, l, v):
    n = len(c)
    if n < 50:
        return {'detected': False, 'phase': 'N/A', 'phase_name': 'N/A'}
    lb = min(100, n)
    cc, hh, ll, vv = c[-lb:], h[-lb:], l[-lb:], v[-lb:]
    ln = len(cc)
    rh = float(np.max(hh[:ln*2//3]))
    rl = float(np.min(ll[:ln*2//3]))
    rs = rh - rl
    if rs <= 0:
        return {'detected': False, 'phase': 'N/A', 'phase_name': 'N/A'}
    cp = float(cc[-1])
    av = float(np.mean(vv))
    pa, bc_i, ar_i = False, 0, 0
    for i in range(5, ln//3):
        if hh[i] >= rh*0.995 and vv[i] > av*1.5:
            bc_i = i
            for j in range(i+1, min(i+15, ln)):
                if cc[j] < cc[i] - rs*0.3:
                    ar_i = j; pa = True; break
            if pa: break
    pb, vd = False, False
    if pa and ar_i > 0:
        rs2, re = ar_i, min(ar_i + ln//3, ln-5)
        if re > rs2 + 10:
            rv = vv[rs2:re]
            sir = all(rl*0.98 <= cc[i] <= rh*1.02 for i in range(rs2, re))
            fhv = float(np.mean(rv[:len(rv)//2]))
            shv = float(np.mean(rv[len(rv)//2:]))
            vd = shv < fhv * 0.85
            pb = sir and vd
    pc, ut, ut_i = False, False, 0
    if pb:
        for i in range(max(ar_i+10, ln//2), ln-2):
            if hh[i] > rh and cc[i] < rh:
                ut = True; ut_i = i; pc = True; break
    pd, sow = False, False
    if ut and ut_i > 0:
        for i in range(ut_i+1, ln):
            if cc[i] < rl and vv[i] > av*1.2:
                sow = True; pd = True; break
    pe = cp < rl * 0.98
    if pe and pd: phase, pn = 'E', 'Markdown'
    elif pd: phase, pn = 'D', 'Sign of Weakness (SOW)'
    elif pc: phase, pn = 'C', 'UTAD (SELL SIGNAL)'
    elif pb: phase, pn = 'B', 'Range Building (Distribution)'
    elif pa: phase, pn = 'A', 'Buying Climax + Auto Reaction'
    else: phase, pn = 'N/A', 'No distribution'
    return {'detected': pa, 'schematic': 'distribution', 'phase': phase, 'phase_name': pn,
            'range_high': round(rh, 8), 'range_low': round(rl, 8),
            'utad_detected': ut, 'sow_detected': sow, 'volume_declining': vd,
            'current_price': round(cp, 8), 'below_range': cp < rl}

def _effort_vs_result(closes, volumes, lb=20):
    n = len(closes)
    if n < lb + 5:
        return {'status': 'insufficient_data', 'interpretation': ''}
    rc, rv = closes[-lb:], volumes[-lb:]
    pc = abs(float(rc[-1] - rc[0]))
    ap = float(np.mean(rc))
    pcp = pc / (ap + 1e-10) * 100
    arv = float(np.mean(rv))
    apv = float(np.mean(volumes[-(lb*2):-lb])) if n >= lb*2 else arv
    vr = arv / (apv + 1e-10)
    hv, lv = vr > 1.3, vr < 0.7
    bm, sm = pcp > 3.0, pcp < 1.0
    if hv and sm: s, interp = 'absorption', 'High effort, small result - absorption'
    elif hv and bm: s, interp = 'genuine_breakout', 'High effort, big result - genuine move'
    elif lv and bm: s, interp = 'weak_move', 'Low effort, big result - likely reversal'
    elif lv and sm: s, interp = 'consolidation', 'Low effort, small result - waiting'
    else: s, interp = 'normal', 'Normal effort/result'
    d = 'up' if rc[-1] > rc[0] else 'down'
    return {'status': s, 'interpretation': interp, 'vol_ratio': round(vr, 3),
            'price_change_pct': round(pcp, 2), 'direction': d}

def _composite_man(accum, distrib, evr, closes, volumes):
    bias, conf, reasons = 'neutral', 0, []
    ap = accum.get('phase', 'N/A')
    dp = distrib.get('phase', 'N/A')
    if ap in ('C','D','E') and accum.get('detected'):
        bias = 'bullish'; conf += 30; reasons.append(f'Accumulation Phase {ap}')
    elif dp in ('C','D','E') and distrib.get('detected'):
        bias = 'bearish'; conf += 30; reasons.append(f'Distribution Phase {dp}')
    elif ap == 'B' and accum.get('volume_declining'):
        bias = 'slightly_bullish'; conf += 15; reasons.append('Accumulation Phase B absorption')
    elif dp == 'B' and distrib.get('volume_declining'):
        bias = 'slightly_bearish'; conf += 15; reasons.append('Distribution Phase B')
    es = evr.get('status', 'normal')
    if es == 'genuine_breakout':
        conf += 20
        ed = evr.get('direction', 'up')
        if ed == 'up' and bias != 'bearish': bias = 'bullish'
        elif ed == 'down' and bias != 'bullish': bias = 'bearish'
        reasons.append(f'Genuine breakout {ed}')
    elif es == 'weak_move':
        conf += 10; reasons.append(f'Weak move {evr.get("direction","?")}')
    n = len(closes)
    if n >= 30:
        uv, dv, uc, dc = 0., 0., 0, 0
        for i in range(max(0, n-30), n):
            if closes[i] > closes[max(0, i-1)]:
                uv += volumes[i]; uc += 1
            else:
                dv += volumes[i]; dc += 1
        if uc > 0 and dc > 0:
            r = (uv/uc) / (dv/dc + 1e-10)
            if r > 1.3:
                conf += 15
                if bias in ('neutral', 'slightly_bullish'): bias = 'bullish'
                reasons.append(f'Higher vol on up candles ({r:.2f}x)')
            elif r < 0.7:
                conf += 15
                if bias in ('neutral', 'slightly_bearish'): bias = 'bearish'
                reasons.append(f'Higher vol on down candles ({r:.2f}x)')
    return {'bias': bias, 'confidence': min(90, conf), 'reasons': reasons}

class WyckoffAnalyzer:
    def __init__(self, symbol):
        self.symbol = symbol

    def analyze(self, klines_4h=None, klines_daily=None):
        if klines_4h is None:
            klines_4h = _fetch_klines(self.symbol, '4h', 200)
        if klines_daily is None:
            klines_daily = _fetch_klines(self.symbol, '1d', 100)
        klines = klines_4h if klines_4h and len(klines_4h) > 50 else klines_daily
        if not klines or len(klines) < 30:
            return self._empty('Insufficient data')
        closes = np.array([k['close'] for k in klines])
        highs = np.array([k['high'] for k in klines])
        lows = np.array([k['low'] for k in klines])
        vols = np.array([k['volume'] for k in klines])
        accum = _detect_accumulation(closes, highs, lows, vols)
        distrib = _detect_distribution(closes, highs, lows, vols)
        evr = _effort_vs_result(closes, vols)
        cm = _composite_man(accum, distrib, evr, closes, vols)
        score, reasoning = self._score(accum, distrib, evr, cm)
        return {'layer': 3, 'name': 'Wyckoff Analysis', 'weight': 'HIGH',
                'score': score, 'reasoning': reasoning,
                'accumulation': accum, 'distribution': distrib,
                'effort_vs_result': evr, 'composite_man': cm,
                'timestamp': datetime.now(timezone.utc).isoformat()}

    def _score(self, accum, distrib, evr, cm):
        reasons, score = [], 0
        if accum.get('detected'):
            p = accum.get('phase', 'N/A')
            if p in ('C','D','E'):
                score = 1; reasons.append(f'Accumulation {p}: {accum["phase_name"]}')
                if accum.get('spring_detected'): reasons.append('Spring confirmed')
            elif p in ('A','B'): reasons.append(f'Accumulation forming ({p})')
        if distrib.get('detected'):
            p = distrib.get('phase', 'N/A')
            if p in ('C','D','E'):
                score = -1; reasons.append(f'Distribution {p}: {distrib["phase_name"]}')
                if distrib.get('utad_detected'): reasons.append('UTAD confirmed')
            elif p in ('A','B'): reasons.append(f'Distribution forming ({p})')
        if score == 0 and cm.get('confidence', 0) >= 30:
            b = cm.get('bias', 'neutral')
            if b == 'bullish': score = 1; reasons.append(f'Composite Man BULLISH ({cm["confidence"]}%)')
            elif b == 'bearish': score = -1; reasons.append(f'Composite Man BEARISH ({cm["confidence"]}%)')
        es = evr.get('status', 'normal')
        if es == 'weak_move': reasons.append(f'Weak {evr.get("direction","?")} move - reversal risk')
        elif es == 'absorption': reasons.append('Absorption detected')
        for r in cm.get('reasons', []):
            if r not in reasons: reasons.append(r)
        return score, '; '.join(reasons[:4]) if reasons else 'No clear Wyckoff setup'

    def _empty(self, reason):
        return {'layer': 3, 'name': 'Wyckoff Analysis', 'weight': 'HIGH', 'score': 0,
                'reasoning': reason, 'accumulation': {'detected': False},
                'distribution': {'detected': False}, 'effort_vs_result': {},
                'composite_man': {'bias': 'neutral'},
                'timestamp': datetime.now(timezone.utc).isoformat()}

if __name__ == '__main__':
    print("=" * 60)
    print("  NexusAI v5.0 - Wyckoff Engine Test")
    print("=" * 60)
    for sym in ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']:
        print(f'\n  {sym}')
        r = WyckoffAnalyzer(sym).analyze()
        s = r['score']
        label = 'BULLISH' if s > 0 else 'BEARISH' if s < 0 else 'NEUTRAL'
        print(f'  Score: {s} ({label})')
        print(f'  Reasoning: {r["reasoning"][:120]}')
        acc = r.get('accumulation', {})
        if acc.get('detected'): print(f'  Accum: Phase {acc["phase"]} | Spring: {acc["spring_detected"]}')
        dist = r.get('distribution', {})
        if dist.get('detected'): print(f'  Distrib: Phase {dist["phase"]} | UTAD: {dist["utad_detected"]}')
        evr = r.get('effort_vs_result', {})
        print(f'  EvR: {evr.get("status","?")} | CM: {r["composite_man"]["bias"]}')
