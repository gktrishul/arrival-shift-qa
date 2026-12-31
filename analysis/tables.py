"""Reconstruct the three main paper tables from aggregate CSV files (offline)."""
import csv
from itertools import groupby
import math
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parents[1] / 'data'
NAMES = dict(qwen05='Qwen2.5-0.5B', qwen15='Qwen2.5-1.5B', qwen3b='Qwen2.5-3B', smollm2='SmolLM2-1.7B', olmo2='OLMo-2-0425-1B')
ARMS = ('frozen', 'live')
STRATA = ('unanswerable', 'answerable')
CATEGORIES = ('substantive', 'semantic_refusal', 'malformed', 'blank', 'explicit_abstention')


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def count(x):
    check(x.isascii() and x.isdigit(), f'Invalid nonnegative count: {x!r}')
    return int(x)


def bounded(x, lo, hi):
    v = float(x)
    check(math.isfinite(v) and lo <= v <= hi, f'Number outside [{lo}, {hi}]: {x!r}')
    return v


def read(path, fields, keys):
    with path.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        check(reader.fieldnames and sorted(reader.fieldnames) == sorted(fields.split()), f'{path.name}: unexpected header')
        rows = list(reader)
    check(rows and all(None not in r and None not in r.values() for r in rows), f'{path.name}: empty file or malformed row')
    seen = set()
    for r in rows:
        r['seed'] = count(r['seed']); ident = tuple(r[k] for k in keys.split())
        check(ident not in seen, f'{path.name}: duplicate {ident}'); seen.add(ident)
        if 'model' in r:
            check(r['model'] in NAMES, f'{path.name}: unknown model')
        if 'arm' in r:
            check(r['arm'] in ARMS, f'{path.name}: unknown arm')
    return rows


def grouped(rows, key):
    return [(v, list(g)) for v, g in groupby(sorted(rows, key=key), key=key)]


def calibration(folder):
    rows = read(folder / 'calibration_pairs.csv', 'model seed probe_n live_shock frozen_shock', 'model seed'); out = []
    for model in NAMES:
        subset = sorted((r for r in rows if r['model'] == model), key=lambda r:r['seed'])
        if not subset:
            continue
        probes = {count(r['probe_n']) for r in subset}; check(len(probes) == 1 and min(probes) > 0, 'Inconsistent probe sizes')
        live, frozen = ([bounded(r[k], -1, 1) for r in subset] for k in ('live_shock', 'frozen_shock'))
        diffs = [a-b for a,b in zip(live, frozen)]
        out.append((NAMES[model], len(subset), probes.pop(), f'{mean(live):.3f}', f'{mean(frozen):.3f}', f'{mean(diffs):+.3f}', f'[{min(diffs):+.3f},{max(diffs):+.3f}]'))
    return ('Student','Pairs','Probe','Live S','Frozen S','Mean D','Range of D'), out


def smol(folder):
    rows = read(folder / 'smollm2_arrival.csv','seed arm nonempty_n nonempty_credit empty_n empty_credit blanks mean_confidence brier','seed arm'); out = []
    for seed, pair in grouped(rows, lambda r:r['seed']):
        check({r['arm'] for r in pair} == set(ARMS), f'Incomplete arm pair at seed {seed}')
        check(len({(r['nonempty_n'],r['empty_n']) for r in pair})==1, f'Strata differ between arms at seed {seed}')
    for r in sorted(rows,key=lambda r:(ARMS.index(r['arm']),r['seed'])):
        n,a,e,b,blanks = (count(r[k]) for k in ('nonempty_n','nonempty_credit','empty_n','empty_credit','blanks'))
        check(n+e > 0 and a<=n and b<=e and blanks<=n+e,'Invalid reference stratum counts')
        conf, br = (bounded(r[k],0,1) for k in ('mean_confidence','brier'))
        out.append((r['arm'],r['seed'],f'{a}/{n}',f'{b}/{e}',blanks,f'{conf:.3f}',f'{br:.3f}'))
    return ('Arm','Seed','Nonempty credit','Empty credit','Blanks','Mean p','Brier'), out


def passage(folder):
    rows=read(folder/'passage_blocks.csv','model seed arm stratum n '+' '.join(CATEGORIES)+' exact_matches','model seed arm stratum'); out=[]
    for model, records in grouped(rows,lambda r:r['model']):
        totals={(a,s):[0,0] for a in ARMS for s in STRATA}
        for seed, block in grouped(records,lambda r:r['seed']):
            check({(r['arm'],r['stratum']) for r in block}==totals.keys(), f'{model}/{seed}: incomplete or unexpected cell')
            sizes={}
            for r in block:
                arm,s = r['arm'],r['stratum']; n=count(r['n']); check(n>0 and n==sum(count(r[k]) for k in CATEGORIES),'Categories must partition a nonempty stratum')
                check(sizes.setdefault(s,n)==n,'Unmatched arm denominators')
                if s=='answerable':
                    y=count(r['exact_matches']); check(y<=n,'Too many exact matches')
                else:
                    check(r['exact_matches']=='','Exact match must be empty for unanswerable items'); y=count(r['substantive'])
                totals[arm,s][0]+=y; totals[arm,s][1]+=n
        cells=[]
        for s in STRATA:
            (f,nf),(u,nu)=[totals[arm,s] for arm in ARMS]; cells.extend([f'{f}/{nf}',f'{u}/{nu}',f'{100*(u/nu-f/nf):+.1f}'])
        out.append((NAMES[model],*cells))
    return ('Student','Unanswerable: frozen','Updated','Difference (pp)','Answerable EM: frozen','Updated','Difference (pp)'),out


TABLES = {'1':('Calibration at arrival',calibration),'2':('SmolLM2 reference strata at arrival',smol),'3':('Passage pilot at arrival',passage)}


def render(folder, keys):
    blocks=[]
    for k in keys:
        title, func=TABLES[k]; header, rows=func(folder)
        lines=[' | '.join(map(str,row)) for row in [header,['---']*len(header),*rows]]
        blocks.append(f'## Table {k}. {title}\n\n'+'\n'.join('| '+line+' |' for line in lines))
    return '\n\n'.join(blocks)


