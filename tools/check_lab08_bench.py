"""Reproduce the two Lab 0.8 echo checks and independently decode three CH1 files.

Requires Python 3.10+. The scope exports do not specify samples per second.
Use --sample-rate only with an explicit assumption or a known acquisition rate.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from statistics import median, linear_regression

DATA = Path(__file__).resolve().parents[1] / "bench/lab08"
PATTERN = bytes.fromhex("55 " * 16 + "33 CC 55 AA 33 CC 55 AA")
HEAD = ["#CHANNEL:CH1", "#CLOCK=5.00mS", "#SIZE=3750", "#UNITS:V", ""]


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def check_echo(powered):
    path = DATA / ("echo-powered.json" if powered else "echo-usb.json")
    r = json.loads(path.read_text(encoding="utf-8"))
    rates = [10400, 38400, 62000] if powered else [10400]
    check(r["Tool"] == "59F Lab 0.8" and r["ManualScope"] == [], path)
    check(r["Restored"] and r["Closed"], path)
    check(r["Status"] == ("PASS" if powered else "STOPPED"), path)
    check([s["Requested"] for s in r["Steps"]] == rates, path)
    for s in r["Steps"]:
        check(s["Requested"] == s["Reported"] and s["Sent"] == len(PATTERN), path)
        check(s["Received"] == s["MatchedPrefix"] == (len(PATTERN) if powered else 0), path)
        check(s["Result"] == ("Exact echo" if powered else "No echo"), path)
        print(path.name, s["Requested"], s["MatchedPrefix"], "matched,", s["ElapsedMs"], "ms host time")


def decode(v, threshold):
    """Fit the alternating preamble, then sample each 8N1 bit including the suffix."""
    e = [i-1 + (threshold-v[i-1])/(v[i]-v[i-1]) for i in range(1, len(v))
         if (v[i] > threshold) != (v[i-1] > threshold)]
    check(v[0] > threshold and v[-1] > threshold, "Missing idle level")
    check(len(e) >= 160, "Incomplete preamble")
    bit, offset = linear_regression(range(0, 160, 2), e[:160:2])
    mids = [round(offset + (i + 0.5)*bit) for i in range(10*len(PATTERN))]
    check(mids[-1] < len(v), "Capture truncated")
    bits = [int(v[i] > threshold) for i in mids]
    data = bytearray()
    for pos in range(0, len(bits), 10):
        frame = bits[pos:pos+10]
        check(frame[0] == 0 and frame[9] == 1, f"Bad framing at bit {pos}")
        data.append(sum(b << n for n, b in enumerate(frame[1:9])))
    check(data == PATTERN, f"Unexpected 8N1 data {data.hex()}")
    transitions = [i for i, b in enumerate(bits) if b != (bits[i-1] if i else 1)]
    check(len(e) == len(transitions) == 216, "Extra or missing edges")
    residual = max(abs(at - offset - i * bit) for i, at in zip(transitions, e))
    return bit, e, residual


def plot(rows):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 2, figsize=(12, 5.2), width_ratios=(1.68, 1))
    fig.subplots_adjust(left=.095, right=.97, top=.75, bottom=.17, wspace=.16, hspace=.36)
    dark = "#142e43"
    fig.text(.028, .925, "59F Lab 0.8   /   Three captures of the same 24-byte burst",
             fontsize=18, color=dark, weight="bold")
    fig.text(.029, .86, "CH1 voltage   •   3,750 samples per recording   •   216 transitions each   •   Time per sample unconfirmed",
             fontsize=11, color="#475d6b")
    axes[0, 0].set_title("Full record, in original sample order", loc="left", fontsize=11, color=dark)
    axes[0, 1].set_title("First 40 bits, aligned at the first falling edge", loc="left", fontsize=11, color=dark)
    for i, (v, start, bit) in enumerate(rows):
        color = ("#007971", "#315eac", "#a24a19")[i]
        for j, ax in enumerate(axes[i]):
            ax.plot([x - start if j else x for x in range(len(v))], v, color=color, lw=1.1 if j else .57)
            ax.set(ylim=(-1.5, 16), yticks=[0, 13], xlim=(-8, 290) if j else (0, 3750))
            ax.grid(color="#dce6ed", lw=.6)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=4, colors="#475d6b", labelsize=9, labelbottom=i==2)
            ax.set_facecolor("#f6f9fc")
            if j == 0:
                ax.set_ylabel(f"CH1 / {i+1}", color=color, fontsize=11, weight="bold", labelpad=10)
                ax.text(.98, .5, f"{bit:.4f} samples/bit", transform=ax.transAxes,
                        ha="right", va="center", color=color, weight="bold", fontsize=10)
    axes[2, 0].set_xlabel("Sample index", color=dark)
    axes[2, 1].set_xlabel("Samples since first edge", color=dark)
    fig.savefig(DATA / "captures.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-rate", type=float, help="Assumed samples per second")
    parser.add_argument("--plot", action="store_true", help="Regenerate captures.png using matplotlib")
    args = parser.parse_args()
    check_echo(False)
    check_echo(True)
    rows, seen = [], set()
    for n in (1, 2, 3):
        path = DATA / f"scope-{n}.txt"
        lines = path.read_text().splitlines()
        check(lines[:5] == HEAD and len(lines) == 3755, path)
        v = list(map(float, lines[5:]))
        seen.add(sha256('\n'.join(lines[5:]).encode()).hexdigest())
        for threshold in (3.5, 9.9, 6.7):
            bit, e, residual = decode(v, threshold)
            check(residual < 1.6, "Excess edge residual in samples")
            check(7.20 < bit < 7.23, f"Unexpected sampling ratio for {path.name}")
        low = median(x for x in v if x <= threshold)
        high = median(x for x in v if x > threshold)
        print(f"{path.name} 24/24 decoded at all thresholds. At 6.7 V: {len(e)} edges "
              f"from {e[0]:.2f} to {e[-1]:.2f}, {bit:.6f} samples/bit, "
              f"max residual {residual:.3f} samples, median low/high {low:.3f}/{high:.3f} V, "
              f"extrema {min(v):.3f}/{max(v):.3f} V")
        if args.sample_rate is not None:
            check(args.sample_rate > 0, "Invalid sample rate")
            print(f"  If {args.sample_rate:g} Sa/s: {args.sample_rate/bit:.2f} baud, "
                  f"{1e7*bit/args.sample_rate:.2f} us per five cycles")
        rows.append((v, e[0], bit))
    check(len(seen) == 3, "Duplicate analog sample sequences")
    if args.plot:
        plot(rows)


if __name__ == "__main__":
    main()
