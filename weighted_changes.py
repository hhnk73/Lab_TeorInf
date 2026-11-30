import numpy as np


def transform(data, decay=250, inverse=False):
    scores = np.zeros(256, dtype=np.int64)
    alphabet = list(range(256))
    previous = None
    output = bytearray()

    for item in data:
        if inverse:
            rank = item
            value = alphabet[rank]
            output.append(value)
        else:
            value = item
            rank = alphabet.index(value)
            output.append(rank)

        alphabet.pop(rank)
        scores = (scores * decay) >> 8
        if value != previous:
            scores[value] += 1048576

        if previous is not None and previous != value:
            alphabet.pop(0)
            lo, hi = 0, len(alphabet)
            while lo < hi:
                mid = (lo + hi) // 2
                if scores[alphabet[mid]] >= scores[previous]:
                    lo = mid + 1
                else:
                    hi = mid
            alphabet.insert(lo, previous)

        alphabet.insert(0, value)
        previous = value

    return bytes(output)
