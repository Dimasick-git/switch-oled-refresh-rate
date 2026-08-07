"""
Тайминги D-PHY по алгоритму L4T (drivers/video/tegra/dc/dsi.h).

Тот же алгоритм, которым считает драйвер Switch: его константы найдены в образе
nvservices по смещениям 0x3A090..0x3A17C.

Проверка: расчёт воспроизводит регистры живого железа побайтово на 60 и 64 Гц.
    60 Гц -> T0=06070603 T1=040A0E03
    64 Гц -> T0=06070704 T1=040A0F03
"""

BPP, LANES = 24, 4
H_TOTAL, V_TOTAL = 1000, 1300


def _rnd(a, b):
    return (a + b // 2) // b


def _conv(ps, bit_ps, hw_inc):
    """DSI_CONVERT_T_PHY_PS_TO_T_PHY: округление к ближайшему минус инкремент."""
    return _rnd(ps, bit_ps * 8) - hw_inc


def timings(hz):
    pclk = hz * H_TOTAL * V_TOTAL
    lane = pclk * BPP // LANES
    bit = round(1e12 / lane)

    hs_exit = _conv(120000, bit, 1)
    hs_trail = 3 + _conv(max(8 * bit, 60000 + 4 * bit), bit, 0)
    hs_zero = _conv(145000 + 5 * bit, bit, 3)
    hs_prep = _conv(65000 + 5 * bit, bit, 1)
    clk_trail = _conv(80000, bit, 1)
    clk_post = _conv(70000 + 52 * bit, bit, 1)
    clk_zero = _conv(260000, bit, 1)
    tlpx = _conv(60000, bit, 1)
    clk_prep = _conv(65000, bit, 1)
    wakeup = _conv(1970000, bit, 1)

    # BTA из наносекунд дерева устройства: taget 450, tasure 180, tago 360.
    taget = _conv(450000, bit, 1)
    tasure = _conv(180000, bit, 1)
    tago = _conv(360000, bit, 1)

    return {
        "lane_mbps": lane // 1000000,
        "bit_ps": bit,
        "T0": (hs_exit << 24) | (hs_trail << 16) | (hs_zero << 8) | hs_prep,
        "T1": (clk_trail << 24) | (clk_post << 16) | (clk_zero << 8) | tlpx,
        "T2": (clk_prep << 16) | (1 << 8) | wakeup,
        "BTA": (taget << 16) | (tasure << 8) | tago,
        "pclk_khz": pclk // 1000,
    }


if __name__ == "__main__":
    for hz in (60, 64, 65, 66, 90, 120):
        t = timings(hz)
        print("%3d Hz  pclk %6d kHz  lane %3d Mbps  bit %4d ps  "
              "T0=%08X T1=%08X T2=%06X BTA=%06X"
              % (hz, t["pclk_khz"], t["lane_mbps"], t["bit_ps"],
                 t["T0"], t["T1"], t["T2"], t["BTA"]))
    print()
    print("read from live hardware: 60 Hz -> T0=06070603 T1=040A0E03")
    print("                         64 Hz -> T0=06070704 T1=040A0F03")
