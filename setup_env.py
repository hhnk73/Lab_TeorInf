"""Create the pinned CPU environment and optionally run a full codec check."""
import argparse
import hashlib
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / '.venv'
PYTHON = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
CHECK = (
    'import torch, numpy; '
    'assert torch.__version__.split("+")[0] == "2.10.0", torch.__version__; '
    'assert torch.version.cuda is None and torch.version.hip is None, "CPU build required"; '
    'assert numpy.__version__ == "2.3.5", numpy.__version__; '
    'print("Ready:", torch.__version__, numpy.__version__, flush=True)'
)


def run(*args):
    subprocess.run([str(x) for x in args], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Run tests and a full enwik5 round trip after setup')
    args = parser.parse_args()
    if not ((3, 11) <= sys.version_info[:2] <= (3, 14)):
        raise RuntimeError('Install 64-bit Python 3.13 or 3.14 (3.11–3.14 accepted by this installer).')
    if sys.maxsize <= 2**32:
        raise RuntimeError('64-bit Python is required')
    if args.run:
        raw = (ROOT / 'data/enwik5').read_bytes()
        if len(raw) != 100000 or hashlib.sha256(raw).hexdigest() != '581bee9758c531de3795885a1adb331b9c51bfdeefd9a63407815479e22a9072':
            raise RuntimeError('data/enwik5 is missing or incorrect; download the original file from the repository.')
    if not PYTHON.is_file():
        print(f'Creating environment: {ENV}', flush=True)
        venv.EnvBuilder(with_pip=True).create(ENV)
    if subprocess.run([str(PYTHON), '-c', CHECK], cwd=ROOT).returncode:
        print('Installing pinned NumPy and CPU PyTorch ...', flush=True)
        run(PYTHON, '-m', 'pip', 'install', 'numpy==2.3.5')
        if sys.platform == 'darwin':
            run(PYTHON, '-m', 'pip', 'install', 'torch==2.10.0')
        else:
            run(PYTHON, '-m', 'pip', 'install', 'torch==2.10.0+cpu', '--index-url', 'https://download.pytorch.org/whl/cpu')
        run(PYTHON, '-c', CHECK)
    print(f'Environment ready: {PYTHON}', flush=True)
    if args.run:
        run(PYTHON, '-m', 'unittest', '-v', 'test_codec.py')
        run(PYTHON, 'codec.py', 'both')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'Setup failed: {exc}', file=sys.stderr, flush=True)
        raise SystemExit(1) from exc
