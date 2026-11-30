import contextlib
import math

import torch
import main as baseline


@contextlib.contextmanager
def settings(config):
    if baseline.params != baseline.DEFAULT_PARAMS:
        raise ValueError('Remove params.json before running this codec')
    batch, window, hidden, threshold, decay = config
    if not (1 <= batch <= 128 and 1 <= window <= 64 and 16 <= hidden <= 768
            and 2 <= threshold <= 256 and 1 <= decay <= 255):
        raise ValueError('Invalid configuration')
    names = ('batch_size', 'seq_length', 'rnn_units', 'start_learning_rate', 'end_learning_rate')
    old = [getattr(baseline, name) for name in names]
    for name, value in zip(names, (batch, window, hidden, .003, .001)):
        setattr(baseline, name, value)
    try:
        yield
    finally:
        for name, value in zip(names, old):
            setattr(baseline, name, value)


def process(compress, data, vocab_size, coder, config):
    if not data:
        return
    with settings(config):
        baseline.reset_seed()
        batch, window, hidden_size, _, _ = config
        model = baseline.NeuralByteModel(vocab_size, baseline.embedding_size, hidden_size, baseline.num_layers)
        model = model.to(baseline.device)
        optimizer = torch.optim.Adam(model.parameters(), lr=.003, betas=(.5, .99), eps=1e-5)
        length = len(data)
        split = math.ceil(length / batch)
        uniform_freq = baseline.make_uniform_freqs(vocab_size)
        symbols = [baseline.get_symbol(i * split, length, uniform_freq, coder, compress, data) for i in range(batch)]
        seq_input = torch.tensor(symbols, dtype=torch.long, device=baseline.device).view(batch, 1).repeat(1, window)
        hidden = model.init_hidden(batch)
        for pos in range(split):
            seq_input, hidden, _, _ = baseline.train_step(pos, seq_input, length, vocab_size, coder, model, optimizer, compress, data, hidden)
        if compress:
            coder.finish()
