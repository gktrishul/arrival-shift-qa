"""Figure 1: SmolLM2 blank responses and batch ECE by cycle, plus teacher-answer counts."""
from statistics import mean

from .tables import ARMS, check, count, read

SEEDS = range(42, 47)
CYCLES = range(8)            # cycles 0-6 are TriviaQA, 7 is the SQuAD 2.0 arrival panel
TEACHER_CYCLES = range(15)
ROUTED = 14                  # round(0.3 * 48) teacher answers per cycle


def blank_counts(folder):
    rows = read(folder / 'smollm2_cycle_blanks.csv', 'seed arm cycle n blanks', 'seed arm cycle')
    data = {}
    for r in rows:
        c, n, b = count(r['cycle']), count(r['n']), count(r['blanks'])
        check(c in CYCLES and r['seed'] in SEEDS, 'Unexpected cycle or seed in blank counts')
        check(n == 48 and b <= n, 'Invalid blank count or batch size')
        data[r['seed'], r['arm'], c] = b
    check(data.keys() == {(s, a, c) for s in SEEDS for a in ARMS for c in CYCLES}, 'Incomplete blank-count roster')
    for s in SEEDS:
        check(data[s, 'live', 0] == data[s, 'frozen', 0], 'Arms differ before any update (cycle 0)')
    arrival = read(folder / 'smollm2_arrival.csv', 'seed arm nonempty_n nonempty_credit empty_n empty_credit blanks mean_confidence brier', 'seed arm')
    for r in arrival:
        check(data[r['seed'], r['arm'], 7] == count(r['blanks']), 'Cycle-7 blanks differ from Table 2')
    return data


def teacher_counts(folder):
    rows = read(folder / 'smollm2_teacher_answers.csv', 'seed arm cycle n blank refusal_like', 'seed arm cycle')
    data = {}
    for r in rows:
        c, n, b, ref = (count(r[k]) for k in ('cycle', 'n', 'blank', 'refusal_like'))
        check(c in TEACHER_CYCLES and r['seed'] in SEEDS, 'Unexpected cycle or seed in teacher counts')
        check(n == ROUTED and b <= n and ref <= n, 'Invalid teacher-answer count')
        data[r['seed'], r['arm'], c] = (n, b, ref)
    check(data.keys() == {(s, a, c) for s in SEEDS for a in ARMS for c in TEACHER_CYCLES}, 'Incomplete teacher-count roster')
    return data


def ece_by_cycle(folder):
    rows = read(folder / 'ece_cycles.csv', 'campaign model seed arm backend precision source target probe_n batch_n cycle is_ood ece', 'campaign model seed arm cycle')
    out = {}
    for r in rows:
        if (r['campaign'], r['model']) == ('historical', 'smollm2'):
            out.setdefault((r['arm'], count(r['cycle'])), []).append(float(r['ece']))
    check(all(len(out.get((a, c), [])) == len(SEEDS) for a in ARMS for c in range(1, 8)), 'Missing SmolLM2 ECE cycles')
    return {k: mean(v) for k, v in out.items()}


def figure(folder):
    blanks, ece = blank_counts(folder), ece_by_cycle(folder)
    lines = ['## Figure 1. SmolLM2-1.7B by cycle (means over five seeds)', '',
             '| Cycle | Stream | Blanks/48 frozen | Blanks/48 updated | ECE frozen | ECE updated |',
             '| --- | --- | --- | --- | --- | --- |']
    for c in CYCLES:
        b = [mean(blanks[s, a, c] for s in SEEDS) for a in ARMS]
        e = [f"{ece[a, c]:.3f}" if c else '' for a in ARMS]
        lines.append(f"| {c} | {'SQuAD 2.0' if c == 7 else 'TriviaQA'} | {b[0]:.1f} | {b[1]:.1f} | {e[0]} | {e[1]} |")
    return '\n'.join(lines)


def report(folder):
    blanks, teacher = blank_counts(folder), teacher_counts(folder)
    pre = range(1, 7)
    lines = ['## SmolLM2 blanks before the shift and teacher answers', '']
    c0 = [blanks[s, 'live', 0] for s in SEEDS]
    lines.append(f'- Cycle 0 (before any update), both arms: mean {mean(c0):.1f}/48 blanks, range {min(c0)} to {max(c0)}')
    for a in ARMS:
        first = sum(blanks[s, a, 1] for s in SEEDS)
        total = sum(blanks[s, a, c] for s in SEEDS for c in pre)
        lines.append(f'- {a}: {first}/240 blanks at cycle 1; {total}/1440 over cycles 1-6')
    for a in ARMS:
        n = sum(v[0] for (s, arm, c), v in teacher.items() if arm == a)
        b = sum(v[1] for (s, arm, c), v in teacher.items() if arm == a)
        ref = sum(v[2] for (s, arm, c), v in teacher.items() if arm == a)
        lines.append(f'- Teacher answers logged in the {a} arm, cycles 0-14: {n}; blank {b}; refusal-like {ref}')
    return '\n'.join(lines)
