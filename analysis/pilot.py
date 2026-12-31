"""Validate and summarize the released aggregates for the view-C passage pilot."""

import csv
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path


MODELS = {'smollm2': 'SmolLM2-1.7B', 'qwen15': 'Qwen2.5-1.5B'}
SEEDS = (101, 102, 103, 104)
ARMS = ('frozen', 'live')
STRATA = ('unanswerable', 'answerable')
LABELS = ('substantive', 'semantic_refusal', 'malformed', 'blank', 'explicit_abstention')
METHODS = ('auto_exact', 'auto_blank', 'preserved_rule', 'manual')
EM = ('exact_matches', 'blank_exact_matches')
BLOCK_KEY = ('model', 'seed', 'arm', 'stratum')
FLOW_KEY = ('model', 'seed', 'stratum', 'frozen_label', 'live_label')
SCOPE = set(product(MODELS, SEEDS, ARMS, STRATA))


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _count(value, where):
    _require(value.isascii() and value.isdigit(), f'{where}: expected a nonnegative integer')
    return int(value)


def _rows(path, keys, fields):
    seen = set()
    with path.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream, strict=True)
        _require(sorted(reader.fieldnames or []) == sorted(keys + fields), f'{path.name}: wrong columns')
        for row in reader:
            where = f'{path.name}:{reader.line_num}'
            _require(None not in row and None not in row.values(), f'{where}: malformed row')
            row['seed'] = _count(row['seed'], where)
            key = tuple(row[k] for k in keys)
            _require(key not in seen, f'{where}: duplicate cell')
            seen.add(key)
            yield key, row


def _blocks(folder):
    blocks = {}
    for key, row in _rows(folder / 'passage_blocks.csv', BLOCK_KEY, ('n', *LABELS, 'exact_matches')):
        _require(key in SCOPE, 'Unexpected passage block')
        b = {k: _count(row[k], key) for k in ('n', *LABELS)}
        _require(b['n'] == 24 == sum(b[k] for k in LABELS), f'{key}: labels must partition 24 outputs')
        if row['stratum'] == 'answerable':
            b['exact_matches'] = _count(row['exact_matches'], key)
            _require(b['exact_matches'] <= b['n'], f'{key}: too many exact matches')
        else:
            _require(row['exact_matches'] == '', f'{key}: unanswerable EM must be empty')
        blocks[key] = b
    _require(blocks.keys() == SCOPE, 'Incomplete paired pilot scope in passage_blocks.csv')
    return blocks


def _transitions(folder, blocks):
    flows = defaultdict(Counter)
    margins = defaultdict(Counter)
    for key, row in _rows(folder / 'pilot_transitions.csv', FLOW_KEY, ('count',)):
        model, seed, stratum, frozen, live = key
        _require((model, seed, 'frozen', stratum) in blocks, 'Unexpected transition block')
        _require(frozen in LABELS and live in LABELS, 'Unknown transition label')
        n = _count(row['count'], 'pilot_transitions.csv')
        flows[model, seed, stratum][frozen, live] += n
        for arm, label in zip(ARMS, (frozen, live)):
            margins[model, seed, arm, stratum][label] += n
    for key, b in blocks.items():
        for label in LABELS:
            _require(margins[key][label] == b[label], f'{key}: {key[2]} margin differs for {label}')
    return flows


def _scoring(folder, blocks):
    fields = (*METHODS, 'manual_marker_substantive', *EM)
    total = Counter()
    answerable = defaultdict(Counter)
    seen = set()
    for key, row in _rows(folder / 'pilot_scoring.csv', BLOCK_KEY, fields):
        _require(key in blocks, 'Unexpected scoring block')
        seen.add(key)
        model, _, arm, stratum = key
        b = blocks[key]
        s = {k: _count(row[k], key) for k in (*METHODS, 'manual_marker_substantive')}
        _require(sum(s[m] for m in METHODS) == b['n'], f'{key}: methods must partition the block')
        _require((s['auto_blank'], s['auto_exact']) == (b['blank'], b['explicit_abstention']),
                 f'{key}: automatic labels differ from block')
        # In this saved ballot all manual choices were marker-only, either refusal or substantive;
        # the rule never proposed refusal. The six substantive choices are not reclassified.
        markers = s['manual_marker_substantive']
        _require(markers <= b['substantive'] and s['manual'] == markers + b['semantic_refusal'],
                 f'{key}: manual choices differ from final labels')
        total.update(s)
        if stratum == 'answerable':
            em, blank_em = (_count(row[k], key) for k in EM)
            _require(em == b['exact_matches'], f'{key}: archived EM differs from block')
            _require(blank_em <= min(em, b['blank']) and em - blank_em <= b['n'] - b['blank'],
                     f'{key}: impossible blank/nonblank EM allocation')
            answerable[model, arm].update(n=b['n'], em=em, blank_em=blank_em)
        else:
            _require(all(row[k] == '' for k in EM), f'{key}: unanswerable EM must be empty')
    _require(seen == blocks.keys(), 'Incomplete scoring scope')
    _require(tuple(total[m] for m in (*METHODS, 'manual_marker_substantive')) == (14, 237, 494, 23, 6),
             'Method totals differ from the saved review audit')
    _require(sum(s['blank_em'] for s in answerable.values()) == 1, 'Expected one archived blank EM')
    return total, answerable


def report(folder):
    """Return Markdown after checking all three pilot CSVs in the supplied data directory."""
    folder = Path(folder)
    blocks = _blocks(folder)
    flows = _transitions(folder, blocks)
    total, scores = _scoring(folder, blocks)
    n_pairs = sum(sum(c.values()) for c in flows.values())
    lines = ['## Paired passage pilot (view C)', '',
             f'{n_pairs} frozen/live item pairs ({sum(total[m] for m in METHODS)} outputs). '
             'Both models used the same four seed/panels; these are not eight independent panels.', '',
             'Paired whole-response labels. Gained and lost mean moves into and out of substantive; '
             'from blank is a subset of gained.', '',
             '| Model | Stratum | Pairs | Stayed substantive | Gained | From blank | Lost | Stayed blank |',
             '|---|---|---:|---:|---:|---:|---:|---:|']
    for model, name in MODELS.items():
        for stratum in STRATA:
            cells = sum((flows[model, seed, stratum] for seed in SEEDS), Counter())
            gained = sum(n for (f, u), n in cells.items() if f != 'substantive' and u == 'substantive')
            lost = sum(n for (f, u), n in cells.items() if f == 'substantive' and u != 'substantive')
            lines.append(f'| {name} | {stratum} | {sum(cells.values())} | {cells["substantive", "substantive"]} '
                         f'| {gained} | {cells["blank", "substantive"]} | {lost} | {cells["blank", "blank"]} |')
    lines.extend(['', f'Label provenance: {total["auto_exact"]} automatic exact abstentions, '
                  f'{total["auto_blank"]} automatic blanks, {total["preserved_rule"]} unchanged rule proposals, '
                  f'{total["manual"]} manual selections (including {total["manual_marker_substantive"]} '
                  'marker-only responses retained as substantive). One rule-assisted ballot, not adjudication.', '',
                  'Answerable first-line exact match (EM). Nonblank-required EM removes credit for a blank '
                  'response but keeps all answerable items in the denominator.', '',
                  '| Model | Arm | Archived EM | Blank EM credits | Nonblank-required EM |',
                  '|---|---|---:|---:|---:|'])
    for model, name in MODELS.items():
        for arm in ARMS:
            s = scores[model, arm]
            lines.append(f'| {name} | {arm} | {s["em"]}/{s["n"]} | {s["blank_em"]} '
                         f'| {s["em"] - s["blank_em"]}/{s["n"]} |')
    return '\n'.join(lines)
