import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import torch

import benchmark
import codec
import main as baseline


def machine_info():
    return dict(platform=platform.platform(), processor=platform.processor(),
                python=platform.python_version(), torch=str(torch.__version__),
                numpy=np.__version__, threads=torch.get_num_threads(),
                device=str(baseline.device))


def load_baseline(path, raw, machine):
    report = json.loads(path.read_text(encoding='utf-8-sig'))
    old_machine = report['machine']
    differences = [k for k, v in machine.items() if old_machine.get(k) != v]
    if differences:
        raise ValueError('Baseline environment differs: ' + ', '.join(differences)
                         + '. Run benchmark.py in this environment first.')
    rows = [r for r in report['results'] if r['version'] == 'Baseline']
    if len(rows) != 1:
        raise ValueError('Expected exactly one Baseline result')
    base = rows[0]
    if (base['original_bytes'] != len(raw) or not base['identical']
            or base['sha256'] != hashlib.sha256(raw).hexdigest()):
        raise ValueError('Baseline does not match the input file')
    if base['compressed_bytes'] <= 0 or base['total_s'] <= 0:
        raise ValueError('Invalid baseline size or time')
    return base


def candidates(best_config):
    batch, window, hidden, threshold, decay = best_config
    return [
        (batch, window, hidden, threshold, d)
        for d in (249, 251, 248, 252, 247, 253, 246, 254, 245, 255)
    ] + [
        (batch, window, hidden, t, decay) for t in (3, 5, 6, 8, 2)
    ] + [
        (batch, w, hidden, threshold, decay) for w in (3, 5, 6, 2, 8)
    ] + [
        (b, window, hidden, threshold, decay) for b in (48, 80, 32, 96)
    ] + [
        (batch, window, h, threshold, decay) for h in (192, 320, 384, 128)
    ]


def neighbours(config):
    batch, window, hidden, threshold, decay = config
    return [
        (batch, window, hidden, threshold, d)
        for d in (decay-1, decay+1, decay-2, decay+2) if 1 <= d <= 255
    ] + [
        (batch, window, hidden, t, decay)
        for t in (threshold-1, threshold+1) if 2 <= t <= 256
    ] + [
        (batch, w, hidden, threshold, decay)
        for w in (window-1, window+1) if 1 <= w <= 64
    ] + [
        (b, window, hidden, threshold, decay)
        for b in (batch-16, batch+16) if 1 <= b <= 128
    ] + [
        (batch, window, h, threshold, decay)
        for h in (hidden-64, hidden+64) if 16 <= h <= 768
    ]


def save_trials(out, trials):
    fields = ['trial', 'batch', 'window', 'hidden', 'threshold', 'decay',
              'compressed_bytes', 'ratio', 'gain_pct', 'encode_s', 'decode_s',
              'total_s', 'time_growth_pct', 'identical', 'passes', 'status', 'error']
    with (out/'trials.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(trials)
    (out/'trials.json').write_text(json.dumps(trials, indent=2), encoding='utf-8')


def choose_output(path):
    path.mkdir(parents=True, exist_ok=True)
    if not any(path.iterdir()):
        return path
    i = 2
    while True:
        candidate = path.with_name(f'{path.name}_{i}')
        try:
            candidate.mkdir()
            return candidate
        except FileExistsError:
            i += 1


def rank(row):
    return (not row['passes'], row['compressed_bytes'], row['total_s'])


def main():
    p = argparse.ArgumentParser(description='Tune grouped LSTM without rerunning the baseline')
    p.add_argument('--input', type=Path, default=Path('data/enwik5'))
    p.add_argument('--baseline', type=Path, default=Path('results/benchmark.json'))
    p.add_argument('--out', type=Path, default=Path('results/tuning'))
    p.add_argument('--target-gain', type=float, default=10.5)
    p.add_argument('--max-trials', type=int, default=36)
    p.add_argument('--start-config', type=int, nargs=5, default=codec.DEFAULT,
                   metavar=('BATCH', 'WINDOW', 'HIDDEN', 'THRESHOLD', 'DECAY'))
    a = p.parse_args()
    if a.max_trials < 1 or not 10 <= a.target_gain < 10000:
        p.error('Require --max-trials >= 1 and --target-gain >= 10')
    with codec.neural.settings(a.start_config):
        pass
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    raw = a.input.read_bytes()
    if not raw:
        raise ValueError('Tuning requires a nonempty file')
    machine = machine_info()
    base = load_baseline(a.baseline, raw, machine)
    out = choose_output(a.out)
    base_size, base_time = base['compressed_bytes'], base['total_s']
    limit = base_size * 10 // 11
    print(f'Baseline: {base_size} bytes; {base_time:.3f}s', flush=True)
    print(f'Required: <= {limit} bytes; total <= {1.5*base_time:.3f}s', flush=True)
    print(f'Search target: {a.target_gain}% gain; up to {a.max_trials} trials', flush=True)
    print(f'Output: {out}', flush=True)
    start_config = tuple(a.start_config)
    queue = [start_config] + candidates(start_config)
    seen = set()
    refined = set()
    trials = []
    best = None
    best_config = None
    packed, restored = out/'trial.dat', out/'trial.restored'
    for i in range(1, a.max_trials+1):
        while queue and queue[0] in seen:
            queue.pop(0)
        if not queue:
            break
        config = queue.pop(0)
        seen.add(config)
        row = dict(zip(('batch', 'window', 'hidden', 'threshold', 'decay'), config))
        row['trial'] = i
        print(f'[{i}/{a.max_trials}] config={config}', flush=True)
        packed.unlink(missing_ok=True)
        restored.unlink(missing_ok=True)
        try:
            enc = benchmark.measure(codec.compress, a.input, packed, config)
            size = packed.stat().st_size
            gain = 100*(base_size/size-1)
            row.update(compressed_bytes=size, ratio=len(raw)/size, gain_pct=gain, encode_s=enc)
            print(f'  Encoding: {enc:.3f}s; {size} bytes; gain={gain:.5f}%', flush=True)
            worth_decoding = best is None or size < best['compressed_bytes'] or (
                not best['passes'] and size <= limit)
            if not worth_decoding:
                row['status'] = 'not_better_encoding_only'
            elif enc > 1.5*base_time:
                row['status'] = 'encoding_already_over_time_limit'
            else:
                dec = benchmark.measure(codec.decompress, packed, restored)
                result = benchmark.record('Weighted MTF + grouped LSTM (tuned)', a.input,
                                          packed, restored, enc, dec)
                result['gain_pct'] = gain
                result['time_growth_pct'] = 100*(result['total_s']/base_time-1)
                result['passes'] = size <= limit and result['total_s'] <= 1.5*base_time
                row.update({k: result[k] for k in ('decode_s', 'total_s', 'time_growth_pct', 'identical', 'passes')})
                row['status'] = 'verified'
                print(f'  Decoding: {dec:.3f}s; identical=True; passes={result["passes"]}', flush=True)
                if best is None or rank(result) < rank(best):
                    best, best_config = result, config
                    packed.replace(out/'best.dat')
                    restored.replace(out/'best.restored')
                    benchmark.save(out, [base, best], machine)
                    (out/'best.json').write_text(json.dumps({'config': list(best_config),
                        'result': best, 'baseline': base, 'machine': machine,
                        'target_gain': a.target_gain}, indent=2), encoding='utf-8')
                    print(f'  New verified best: {size} bytes', flush=True)
                    if config != start_config and config not in refined:
                        refined.add(config)
                        queue = neighbours(config) + queue
        except (OSError, ValueError, RuntimeError) as e:
            row['status'] = 'error'
            row['error'] = str(e)
            print(f'  ERROR: {e}', flush=True)
        finally:
            trials.append(row)
            save_trials(out, trials)
            packed.unlink(missing_ok=True)
            restored.unlink(missing_ok=True)
        if best and best['passes'] and best['gain_pct'] >= a.target_gain:
            print('Search target reached.', flush=True)
            break
    if best is None:
        print('No fully verified configuration found. See trials.csv.', flush=True)
        return 1
    print('\nBest verified configuration:', *best_config, flush=True)
    print(best, flush=True)
    print(f'Files: {out}/best.json, benchmark.csv, benchmark.json, trials.csv', flush=True)
    print('Repeat with: python codec.py both --config ' + ' '.join(map(str, best_config)), flush=True)
    if not best['passes']:
        print('Laboratory thresholds not reached.', flush=True)
        return 1
    if best['gain_pct'] < a.target_gain:
        print('Laboratory thresholds reached, but requested safety margin not reached.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
