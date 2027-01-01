"""Offline raster timing. All reported periods are host-derived."""
import argparse
import math


def timing(hz, rows=1300, clocks=1000):
    if not math.isfinite(hz) or hz <= 0 or rows <= 0 or clocks <= 0:
        raise ValueError("Rate, rows and clocks must be positive")
    lines = hz * rows
    return dict(frame_ms=1000 / hz, lines_hz=lines, line_us=1e6 / lines,
                pclk_mhz=clocks * lines / 1e6, lane_mbps=clocks * lines * 6 / 1e6)


def reduction(start_hz, end_hz, rows=1300):
    a, b = (timing(hz, rows)["line_us"] for hz in (start_hz, end_hz))
    return a - b, (a - b) * 100 / a


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rates", type=float, nargs="*", default=[60, 90, 120])
    parser.add_argument("--rows", type=int, default=1300)
    parser.add_argument("--clocks", type=int, default=1000)
    args = parser.parse_args()
    print("RGB888, 4 lanes. Host line period, not GOA pulse width.")
    print("       Hz   frame_ms     line_us    PCLK_MHz   Mbps/lane")
    for hz in args.rates:
        try:
            row = timing(hz, args.rows, args.clocks)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"{hz:9.3f} {row['frame_ms']:10.5f} {row['line_us']:11.5f} "
              f"{row['pclk_mhz']:11.4f} {row['lane_mbps']:11.4f}")
    for a, b in zip(args.rates, args.rates[1:]):
        delta, pct = reduction(a, b, args.rows)
        print(f"{a:g} -> {b:g} Hz: reduction {delta:.5f} us ({pct:.3f}%)")
