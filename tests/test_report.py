"""Check the public data without needing a console or firmware."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from src.check_snapshot import ROOT, header_digest, sha, verify
from src.phy_timings import timings


class OledReport(unittest.TestCase):
    def test_model(self):
        for hz, t0, t1 in [(60, 0x06070603, 0x040A0E03),
                           (64, 0x06070704, 0x040A0F03),
                           (90, 0x0A090A05, 0x060C1604)]:
            t = timings(hz)
            self.assertEqual((t["T0"], t["T1"]), (t0, t1))
            self.assertEqual(t["pclk_khz"], 1300 * hz)
        self.assertEqual(timings(90)["lane_mbps"], 702)

    def test_measurements_include_outlier(self):
        events = (ROOT / "data/rcu-events.txt").read_text(encoding="utf-8")
        readings = re.findall(r"замер по кадрам: ([0-9.]+) Гц, задано 90", events)
        self.assertEqual(readings, ["90.061", "92.871", "89.973"])
        self.assertEqual([abs(float(x)-90) <= 2.25 for x in readings], [True, False, True])
        self.assertIn("90 Гц выстояли минуту", events)
        self.assertEqual(events.count("на экране 60"), 2)

    def test_report_line_periods(self):
        report = (ROOT / "README.md").read_text(encoding="utf-8")
        for hz in (60, 90, 120):
            rows = 1300 * hz
            frame_ms = f"{1000 / hz:.2f}".replace(".", ",")
            line_us = f"{1_000_000 / rows:.2f}".replace(".", ",")
            count = f"{rows:,}".replace(",", " ")
            self.assertIn(f"| {hz} Гц | {frame_ms} мс | {count} | {line_us} мкс |", report)
        self.assertIn("@Cooler3D", report)

    def test_headers(self):
        data = bytes(range(64))
        desc = dict(offset="0x0", stride=32, records=2, indices=[0, 1])
        self.assertEqual(header_digest(data, desc), sha(data[:12] + data[32:44]))
        with self.assertRaises(ValueError):
            header_digest(data[:-1], desc)
        with self.assertRaises(ValueError):
            header_digest(data, dict(desc, indices=[2]))

    def test_unknown_snapshot(self):
        manifest = json.loads((ROOT / "data/nvservices.json").read_text())
        self.assertEqual(sum(t["records"] for t in manifest["r53"]["tables"].values()), 78)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.bin"
            path.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "length"):
                verify(path)
            path.write_bytes(bytes(manifest["r53"]["size"]))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                verify(path)

    def test_document_links(self):
        for path in ROOT.rglob("*.md"):
            for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if not url.startswith(("http:", "https:", "#")):
                    self.assertTrue((path.parent / url.split("#")[0]).exists(), url)
