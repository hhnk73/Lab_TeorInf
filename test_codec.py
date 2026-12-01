import random
import tempfile
import unittest
from pathlib import Path

import torch
import codec
import bwt
import weighted_changes


class CodecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)

    def test_transforms(self):
        rng = random.Random(123)
        for raw in (b'', b'x'*1000, bytes(range(256)), bytes(rng.randrange(256) for _ in range(1024))):
            with self.subTest(length=len(raw)):
                transformed, primary = bwt.encode(raw)
                self.assertEqual(bwt.decode(transformed, primary), raw)
                ranks = weighted_changes.transform(transformed, 250)
                self.assertEqual(weighted_changes.transform(ranks, 250, True), transformed)
                self.assertEqual(bwt.zero_run_decode(bwt.zero_run_encode(ranks), len(ranks)), ranks)

    def test_round_trip(self):
        rng = random.Random(42)
        cases = [b'', b'\0', b'x'*100, b'ABCABC'*30, 'Проверка UTF-8'.encode(), bytes(range(256)), bytes(rng.randrange(256) for _ in range(300))]
        with tempfile.TemporaryDirectory() as directory:
            source, packed, restored = (Path(directory)/name for name in ('source', 'packed', 'restored'))
            for raw in cases:
                with self.subTest(length=len(raw)):
                    source.write_bytes(raw)
                    codec.compress(source, packed)
                    codec.decompress(packed, restored)
                    self.assertEqual(raw, restored.read_bytes())

    def test_invalid_archive_preserves_output(self):
        with tempfile.TemporaryDirectory() as directory:
            packed = Path(directory) / 'bad.dat'
            restored = Path(directory) / 'restored'
            packed.write_bytes(b'')
            with self.assertRaises(ValueError):
                codec.decompress(packed, restored)
            self.assertFalse(restored.exists())
            restored.write_bytes(b'previous result')
            with self.assertRaises(ValueError):
                codec.decompress(packed, restored)
            self.assertEqual(restored.read_bytes(), b'previous result')

    def test_same_path_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source'
            source.write_bytes(b'keep me')
            with self.assertRaises(ValueError):
                codec.compress(source, source)
            with self.assertRaises(ValueError):
                codec.decompress(source, source)
            self.assertEqual(source.read_bytes(), b'keep me')

    def test_baseline_empty_archive_rejected(self):
        import main as baseline
        old = baseline.path_to_file, baseline.path_to_compressed, baseline.path_to_decompressed
        try:
            with tempfile.TemporaryDirectory() as directory:
                baseline.path_to_file = str(Path(directory) / 'source')
                baseline.path_to_compressed = str(Path(directory) / 'packed')
                baseline.path_to_decompressed = str(Path(directory) / 'restored')
                Path(baseline.path_to_compressed).write_bytes(b'')
                with self.assertRaises(ValueError):
                    baseline.decompression()
                self.assertFalse(Path(baseline.path_to_decompressed).exists())
        finally:
            baseline.path_to_file, baseline.path_to_compressed, baseline.path_to_decompressed = old

    def test_header(self):
        import io
        for value in (0, 127, 128, 16383, 16384, 100000, 2**64-1):
            s = io.BytesIO()
            codec.write_uint(s, value)
            s.seek(0)
            self.assertEqual(codec.read_uint(s), value)


if __name__ == '__main__':
    unittest.main()
