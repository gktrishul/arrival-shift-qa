"""Cross-check batch ECE, trial coverage and conditional blank counts."""
from collections import defaultdict
from math import isclose
from statistics import mean

from .tables import ARMS, NAMES, bounded, check, count, read

# Immutable design of the reported auxiliary campaigns, not estimated outcomes.
AUX = {
    'nq_open': ('mps', 'fp16', 'nq_open', 100, range(42, 47)),
    'a10_fp16': ('cuda_a10', 'fp16', 'triviaqa', 48, range(42, 45)),
    'a10_inloop_int8': ('cuda_a10', 'inloop_int8', 'triviaqa', 48, range(42, 45)),
}


def windows(folder):
    pairs = read(folder / 'calibration_pairs.csv', 'model seed probe_n live_shock frozen_shock', 'model seed')
    pool = {(r['model'], r['seed']): r for r in pairs}
    check(set(pool) == {(m, s) for m in NAMES for s in range(42, 51 if m == 'qwen05' else 47)}, 'Unexpected historical seed roster')
    specs = {('historical', m, s, a): ('mps', 'fp16', 'triviaqa', count(r['probe_n']))
             for (m, s), r in pool.items() for a in ARMS}
    specs.update({(k, 'qwen05', s, 'live'): (b, p, source, probe)
                  for k, (b, p, source, probe, seeds) in AUX.items() for s in seeds})
    fields = 'campaign model seed arm backend precision source target probe_n batch_n cycle is_ood ece'
    data = defaultdict(dict)
    for r in read(folder / 'ece_cycles.csv', fields, 'campaign model seed arm cycle'):
        k = r['campaign'], r['model'], r['seed'], r['arm']; i = count(r['cycle'])
        check(k in specs and specs[k] == (r['backend'], r['precision'], r['source'], count(r['probe_n'])), 'Incorrect campaign metadata')
        check(r['target'] == 'squad_v2' and count(r['batch_n']) == 48, 'Incorrect target or stream size')
        check(1 <= i <= 7 and i not in data[k] and r['is_ood'] == str(int(i == 7)), 'Invalid cycle or shift flag')
        data[k][i] = bounded(r['ece'], 0, 1)
    check(data.keys() == specs.keys(), 'Incomplete campaign roster')
    summary = {}
    for (c, m, s, a), by_cycle in data.items():
        check(by_cycle.keys() == set(range(1,8)), 'Missing cycle in baseline/arrival window')
        pre, arrival = mean(by_cycle[i] for i in range(1,7)), by_cycle[7]
        if c == 'historical':
            recorded = bounded(pool[m,s][a+'_shock'], -1, 1)
            check(isclose(arrival-pre, recorded, rel_tol=0, abs_tol=1e-12), 'Cycle difference does not match Table 1 input')
        summary[c,m,s,a] = (pre, arrival, arrival-pre)
    return summary


def blanks(folder):
    refs = read(folder / 'smollm2_arrival.csv','seed arm nonempty_n nonempty_credit empty_n empty_credit blanks mean_confidence brier','seed arm')
    expected = {(r['seed'], r['arm']): r for r in refs}
    check(expected.keys() == {(s,a) for s in range(42,47) for a in ARMS}, 'Missing SmolLM2 reference rows')
    data = {}
    for r in read(folder / 'historical_blanks.csv', 'seed arm stratum n credit blanks credited_blanks','seed arm stratum'):
        k = (r['seed'],r['arm']); t = r['stratum']; check(k in expected and t in ('nonempty','empty'), 'Unknown blank stratum')
        n, y, b, by = (count(r[f]) for f in ('n','credit','blanks','credited_blanks'))
        check((n,y) == (count(expected[k][t+'_n']),count(expected[k][t+'_credit'])), 'Blank strata do not match Table 2')
        check(b<=n and y<=n and max(0,b+y-n)<=by<=min(b,y), 'Impossible credited-blank count')
        data[k,t] = b, by
    check(len(data)==2*len(expected), 'Missing blank stratum')
    for k,r in expected.items():
        check(sum(data[k,t][0] for t in ('nonempty','empty'))==count(r['blanks']), 'Blank margins differ from Table 2')
    return data


def report(folder):
    scores = windows(folder); groups = blanks(folder)
    lines=['## Historical and auxiliary checks', '', '| Student | Positive paired differences / seeds |', '|---|---:|']
    for m in NAMES:
        diffs=[v[2]-scores['historical',m,s,'frozen'][2] for (c,model,s,a),v in scores.items() if (c,model,a)==('historical',m,'live')]
        lines.append(f'| {NAMES[m]} | {sum(d>0 for d in diffs)}/{len(diffs)} |')
    lines+=['','SmolLM2 mean ECE, pre-shift → arrival:']
    for a in ARMS:
        vals=[v for (c,m,s,arm),v in scores.items() if (c,m,arm)==('historical','smollm2',a)]
        lines.append(f'- {a}: {mean(v[0] for v in vals):.3f} → {mean(v[1] for v in vals):.3f}')
    lines+=['','Historical SmolLM2 credited blanks / all blanks, by reference stratum. Ranges are over seeds.']
    for a in ARMS:
        for t in ('empty','nonempty'):
            vals=[v for ((_,arm),stratum),v in groups.items() if (arm,stratum)==(a,t)]
            uniq=sorted({f'{credited}/{n}' for n,credited in vals});lines.append(f'- {a}, {t}: '+', '.join(uniq))
    lines+=['','Auxiliary **live-only** checks (not pooled or frozen-controlled):']
    for c in AUX:
        vals=[v[2] for (campaign,m,s,a),v in scores.items() if campaign==c]
        lines.append(f'- {c}: {len(vals)} seeds; mean arrival change {mean(vals):+.3f}')
    return '\n'.join(lines)
