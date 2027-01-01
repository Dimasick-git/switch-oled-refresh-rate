import csv
import unittest

from src.check_snapshot import ROOT
from src.line_time import timing, reduction


def read_csv(name):
    with (ROOT / 'data' / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


class LineTime(unittest.TestCase):
    def test_geometry(self):
        for hz, us, rate in [(60, 12.82051, 468), (90, 8.54701, 702), (120, 6.41026, 936)]:
            row = timing(hz)
            self.assertAlmostEqual(row['line_us'], us, places=5)
            self.assertEqual(row['lane_mbps'], rate)
        for a, b, percent in [(60, 90, 100/3), (90, 120, 25), (60, 120, 50)]:
            self.assertAlmostEqual(reduction(a, b)[1], percent)
        for invalid in [0, -60, float('nan'), float('inf')]:
            with self.assertRaises(ValueError):
                timing(invalid)

    def test_control_pair(self):
        rows = read_csv('r144.csv')
        self.assertEqual(len({r['journal_sha256'] for r in rows}), 9)
        for idx, us in [(1, 12.82051), (4, 10.25641)]:
            r = rows[idx]
            rate = timing(60, int(r['vtotal']), int(r['htotal']))
            self.assertEqual(rate['pclk_mhz'] * 1e6, int(r['pclk_hz']))
            self.assertAlmostEqual(rate['line_us'], us, places=5)

    def test_coverage(self):
        coverage = read_csv('coverage.csv')
        changed = read_csv('gate-comparison.csv')
        self.assertEqual(len(coverage), 8)
        for a, b in zip(coverage, changed, strict=True):
            for k in ('register_hex', 'offset_hex', 'bytes'):
                self.assertEqual(a[k], b[k])
            available = max(0, 64 - int(a['offset_hex'], 16))
            self.assertEqual(min(available, int(a['bytes'])), int(a['panel_dump_bytes']))
        for col, total in [('panel_dump_bytes', 4), ('r26_matches', 60),
                           ('r38_matches', 90), ('r39_matches', 66)]:
            self.assertEqual(sum(int(row[col]) for row in coverage), total)
        for col, total in [('bytes', 66), ('changed', 56), ('exact_half_nonzero', 8)]:
            self.assertEqual(sum(int(row[col]) for row in changed), total)
