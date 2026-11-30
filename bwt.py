import numpy as np


def encode(raw):
    n = len(raw)
    if n == 0:
        return b'', 0
    data = np.frombuffer(raw, dtype=np.uint8)
    order = np.argsort(data, kind='stable')
    ranks = np.empty(n, dtype=np.int64)
    ranks[order] = np.cumsum(np.r_[True, data[order[1:]] != data[order[:-1]]]) - 1
    step = 1
    while step < n and ranks[order[-1]] < n - 1:
        second = np.roll(ranks, -step)
        order = np.lexsort((second, ranks))
        first_sorted, second_sorted = ranks[order], second[order]
        distinct = np.r_[True, (first_sorted[1:] != first_sorted[:-1]) | (second_sorted[1:] != second_sorted[:-1])]
        new_ranks = np.empty(n, dtype=np.int64)
        new_ranks[order] = np.cumsum(distinct) - 1
        ranks = new_ranks
        step *= 2
    primary = int(np.flatnonzero(order == 0)[0])
    return data[(order - 1) % n].tobytes(), primary


def decode(transformed, primary):
    n = len(transformed)
    if n == 0:
        if primary != 0:
            raise ValueError('Invalid BWT primary index')
        return b''
    if not 0 <= primary < n:
        raise ValueError('Invalid BWT primary index')
    counts = [0] * 256
    occurrences = []
    for value in transformed:
        occurrences.append(counts[value])
        counts[value] += 1
    starts = [0] * 256
    for i in range(1, 256):
        starts[i] = starts[i - 1] + counts[i - 1]
    output = bytearray(n)
    row = primary
    for i in range(n - 1, -1, -1):
        value = transformed[row]
        output[i] = value
        row = starts[value] + occurrences[row]
    return bytes(output)


def mtf_encode(raw):
    alphabet = list(range(256))
    result = bytearray()
    for value in raw:
        index = alphabet.index(value)
        result.append(index)
        alphabet.pop(index)
        alphabet.insert(0, value)
    return bytes(result)


def mtf_decode(raw):
    alphabet = list(range(256))
    result = bytearray()
    for index in raw:
        value = alphabet.pop(index)
        result.append(value)
        alphabet.insert(0, value)
    return bytes(result)


def zero_run_encode(raw):
    output = []
    run = 0
    for value in raw:
        if value == 0:
            run += 1
            continue
        while run:
            run -= 1
            output.append(run % 2)
            run //= 2
        output.append(value + 1)
    while run:
        run -= 1
        output.append(run % 2)
        run //= 2
    return output


def zero_run_decode(symbols, original_length):
    output = bytearray()
    run = 0
    weight = 1
    for value in symbols:
        if value in (0, 1):
            run += (value + 1) * weight
            weight *= 2
            if run > original_length - len(output):
                raise ValueError('Invalid zero run')
        else:
            if not 2 <= value <= 256:
                raise ValueError('Invalid run symbol')
            output.extend(b'\0' * run)
            output.append(value - 1)
            run, weight = 0, 1
            if len(output) > original_length:
                raise ValueError('Invalid expanded length')
    output.extend(b'\0' * run)
    if len(output) != original_length:
        raise ValueError('Invalid expanded length')
    return bytes(output)
