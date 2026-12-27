"""Reproduce the 1812 fuel lookup example. No file edits or ECU access."""
from replay import case, coordinate, data, items, replay


def main():
    loads, speeds, fuel = data["load"], data["rpm"], data["fuel"]
    stride = 2 * len(loads)
    grid = items["fuel"][0] - 0x40000
    assert (grid, stride, len(speeds)) == (0x6BA0, 24, 24)
    assert loads[:3] == (1000, 1500, 2000)
    for row, rpm in enumerate(speeds):
        y = coordinate("rpm", rpm)
        for col, load in enumerate(loads):
            x = coordinate("load", load)
            value = replay(0x35720, grid, x, y, stride)
            assert value == fuel[row * len(loads) + col], (rpm, load, value)
            if col < 3:
                assert value == 1000, (rpm, load, value)
    print("288 grid cells verified. All 72 low-load cells equal 1000.")

    # The model accepts pressure in tenths of a kPa and temperatures in °C.
    rpm = 5600
    load, x, y = case(rpm, 300, 20, 90, 1010)
    assert (load, x, y) == (1745, 0x017D, 0x1400)
    base = replay(0x35720, grid, x, y, stride)
    print(f"{rpm} RPM, load {load}, weights {256 - x % 256}/256 and {x % 256}/256")

    # Addresses above 0xC000 in replay() read a Python dictionary. The example
    # substitutes only the table supplied to the unsigned interpolation helper.
    start = 0xC100
    mem = {start + 2 * i: value for i, value in enumerate(fuel)}
    row_start = start + stride * speeds.index(rpm)
    for left, right, expected in [(1000, 1000, 1000), (1000, 950, 975), (950, 950, 950)]:
        mem[row_start + 2 * loads.index(1500)] = left
        mem[row_start + 2 * loads.index(2000)] = right
        result = replay(0x35720, start, x, y, stride, mem=mem)
        assert result == expected, (left, right, result)
        print(f"{left} and {right} give {result}, inverse term {base / result - 1:+.2%}")


if __name__ == "__main__":
    main()
