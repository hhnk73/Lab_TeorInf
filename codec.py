import argparse
import contextlib
import hashlib
import io
import time
from pathlib import Path

import numpy as np
import torch

import bwt
import weighted_changes
import neural
from ArithmeticCoder import ArithmeticEncoder, ArithmeticDecoder, BitOutputStream, BitInputStream

MAGIC = b'WGC2'
DEFAULT = (80, 4, 320, 4, 251)


class KeepOpen(io.BytesIO):
    def close(self):
        pass


def write_uint(stream, value):
    if value < 0:
        raise ValueError('Negative integer')
    while value >= 128:
        stream.write(bytes([(value & 127) | 128]))
        value >>= 7
    stream.write(bytes([value]))


def read_exact(stream, n):
    result = stream.read(n)
    if len(result) != n:
        raise ValueError('Truncated file')
    return result


def read_uint(stream):
    value = 0
    for shift in range(0, 70, 7):
        byte = read_exact(stream, 1)[0]
        value |= (byte & 127) << shift
        if byte < 128:
            return value
    raise ValueError('Integer is too large')


def groups(threshold):
    buckets = [[v] for v in range(threshold)]
    start, width = threshold, 2
    while start <= 256:
        buckets.append(list(range(start, min(start + width, 257))))
        start += width
        width *= 2
    return buckets


def offsets(coder, labels, buckets, values=None):
    counts = [np.ones(len(bucket), dtype=np.int64) for bucket in buckets]
    result = []
    for i, label in enumerate(labels):
        bucket, frequency = buckets[label], counts[label]
        if len(bucket) == 1:
            result.append(bucket[0])
            continue
        cumulative = np.cumsum(frequency)
        if values is None:
            index = coder.read(cumulative)
        else:
            index = values[i] - bucket[0]
            coder.write(cumulative, index)
        frequency[index] += 1
        result.append(bucket[index])
    return result


def compress(source, target, config=DEFAULT):
    with neural.settings(config):
        pass
    if torch.get_num_threads() != 1:
        raise ValueError('Use torch.set_num_threads(1) for reproducible coding')
    raw = Path(source).read_bytes()
    transformed, primary = bwt.encode(raw)
    ranks = weighted_changes.transform(transformed, config[4])
    values = bwt.zero_run_encode(ranks)
    buckets = groups(config[3])
    lookup = {value: label for label, bucket in enumerate(buckets) for value in bucket}
    labels = [lookup[value] for value in values]
    buffer = KeepOpen()
    if labels:
        with contextlib.closing(BitOutputStream(buffer)) as stream:
            neural.process(True, labels, len(buckets), ArithmeticEncoder(32, stream), config)
    payload = buffer.getvalue()
    with open(target, 'wb') as out:
        out.write(MAGIC)
        for value in (len(raw), len(values), primary, *config, len(payload)):
            write_uint(out, value)
        out.write(hashlib.sha256(raw).digest())
        out.write(payload)
        with contextlib.closing(BitOutputStream(out)) as stream:
            coder = ArithmeticEncoder(32, stream)
            offsets(coder, labels, buckets, values)
            coder.finish()


def decompress(source, target):
    if torch.get_num_threads() != 1:
        raise ValueError('Use torch.set_num_threads(1) for reproducible coding')
    with open(source, 'rb') as inp:
        if read_exact(inp, 4) != MAGIC:
            raise ValueError('Invalid signature')
        original_size, count, primary = (read_uint(inp) for _ in range(3))
        config = tuple(read_uint(inp) for _ in range(5))
        payload_size = read_uint(inp)
        digest = read_exact(inp, 32)
        if not 0 <= count <= original_size or bool(count) != bool(original_size):
            raise ValueError('Invalid size')
        if not (0 <= primary < original_size if original_size else primary == 0):
            raise ValueError('Invalid BWT index')
        with neural.settings(config):
            pass
        payload = read_exact(inp, payload_size)
        buckets = groups(config[3])
        labels = [0] * count
        if count:
            with contextlib.closing(BitInputStream(io.BytesIO(payload))) as stream:
                neural.process(False, labels, len(buckets), ArithmeticDecoder(32, stream), config)
        with contextlib.closing(BitInputStream(inp)) as stream:
            values = offsets(ArithmeticDecoder(32, stream), labels, buckets)
    ranks = bwt.zero_run_decode(values, original_size)
    transformed = weighted_changes.transform(ranks, config[4], inverse=True)
    raw = bwt.decode(transformed, primary)
    if hashlib.sha256(raw).digest() != digest:
        raise ValueError('SHA-256 mismatch')
    Path(target).write_bytes(raw)


def cli():
    parser = argparse.ArgumentParser(description='BWT + weighted MTF + RLE + grouped LSTM arithmetic coding')
    parser.add_argument('mode', choices=['compress', 'decompress', 'both'])
    parser.add_argument('--input', default='data/enwik5')
    parser.add_argument('--compressed', default='data/enwik5_improved.dat')
    parser.add_argument('--output', default='data/enwik5_restored')
    parser.add_argument('--config', nargs=5, type=int, default=DEFAULT, metavar=('BATCH', 'WINDOW', 'HIDDEN', 'THRESHOLD', 'DECAY'))
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    if args.mode in ('compress', 'both'):
        start = time.perf_counter()
        compress(args.input, args.compressed, args.config)
        print(f'Encoding: {time.perf_counter()-start:.3f} s; {Path(args.compressed).stat().st_size} bytes', flush=True)
    if args.mode in ('decompress', 'both'):
        start = time.perf_counter()
        decompress(args.compressed, args.output)
        print(f'Decoding: {time.perf_counter()-start:.3f} s', flush=True)
    if args.mode == 'both':
        if Path(args.input).read_bytes() != Path(args.output).read_bytes():
            raise RuntimeError('Round trip failed')
        print('Identical', flush=True)


if __name__ == '__main__':
    cli()
