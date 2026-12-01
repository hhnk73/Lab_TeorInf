import argparse
import csv
import hashlib
import json
import platform
import time
from pathlib import Path

import torch
import numpy as np
import main as baseline
import codec


def measure(fn, *args):
    start = time.perf_counter()
    fn(*args)
    return time.perf_counter() - start


def record(name, source, packed, restored, encode_s, decode_s):
    raw = source.read_bytes()
    if raw != restored.read_bytes():
        raise RuntimeError(f'{name}: restored bytes differ')
    size = packed.stat().st_size
    return dict(version=name, original_bytes=len(raw), compressed_bytes=size,
                ratio=len(raw)/size, encode_s=encode_s, decode_s=decode_s,
                total_s=encode_s+decode_s, identical=True,
                sha256=hashlib.sha256(raw).hexdigest())


def save(directory, rows, machine):
    fields = ['version', 'original_bytes', 'compressed_bytes', 'ratio', 'encode_s', 'decode_s', 'total_s', 'identical', 'sha256', 'gain_pct', 'time_growth_pct', 'passes']
    with (directory/'benchmark.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    (directory/'benchmark.json').write_text(json.dumps({'machine': machine, 'results': rows}, indent=2), encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description='Sequential same-device benchmark')
    p.add_argument('--input', type=Path, default=Path('data/enwik5'))
    p.add_argument('--out', type=Path, default=Path('results'))
    a = p.parse_args()
    if baseline.params != baseline.DEFAULT_PARAMS:
        raise ValueError('Remove params.json')
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    a.out.mkdir(parents=True, exist_ok=True)
    machine = dict(platform=platform.platform(), processor=platform.processor(), python=platform.python_version(), torch=str(torch.__version__), numpy=np.__version__, threads=1, device=str(baseline.device))
    print(machine, flush=True)
    packed, restored = a.out/'baseline.dat', a.out/'baseline.restored'
    baseline.path_to_file, baseline.path_to_compressed, baseline.path_to_decompressed = map(str, (a.input, packed, restored))
    print('Baseline encoding started ...', flush=True)
    enc = measure(baseline.compression)
    print(f'Baseline encoding: {enc:.3f}s; {packed.stat().st_size} bytes', flush=True)
    print('Baseline decoding started ...', flush=True)
    dec = measure(baseline.decompression)
    base = record('Baseline', a.input, packed, restored, enc, dec)
    print(base, flush=True)
    save(a.out, [base], machine)
    packed, restored = a.out/'improved.dat', a.out/'improved.restored'
    print('Improved encoding started ...', flush=True)
    enc = measure(codec.compress, a.input, packed)
    print(f'Improved encoding: {enc:.3f}s; {packed.stat().st_size} bytes', flush=True)
    print('Improved decoding started ...', flush=True)
    dec = measure(codec.decompress, packed, restored)
    improved = record('Weighted MTF + grouped LSTM', a.input, packed, restored, enc, dec)
    improved['gain_pct'] = 100*(improved['ratio']/base['ratio']-1)
    improved['time_growth_pct'] = 100*(improved['total_s']/base['total_s']-1)
    improved['passes'] = improved['gain_pct'] >= 10 and improved['time_growth_pct'] <= 50
    save(a.out, [base, improved], machine)
    print(improved, flush=True)


if __name__ == '__main__':
    main()
