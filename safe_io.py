"""Write completed output atomically; do not expose partial or empty files."""
import contextlib
import os
import tempfile
from pathlib import Path


def require_distinct(*paths):
    resolved = [Path(p).resolve() for p in paths]
    for i, first in enumerate(resolved):
        for second in resolved[:i]:
            if first == second or (first.exists() and second.exists() and first.samefile(second)):
                raise ValueError(f'Input and output paths must be different: {first}')


@contextlib.contextmanager
def atomic_output(target):
    target = Path(target).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f'.{target.name}.', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            yield stream
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def write_verified(target, raw):
    with atomic_output(target) as stream:
        stream.write(raw)
