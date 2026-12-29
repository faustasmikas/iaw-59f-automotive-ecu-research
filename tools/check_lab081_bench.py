"""Reproduce the 59F Lab 0.8.1 pin 7 evidence. No serial port or ECU access.

Python 3.10+. Timing assumes a 10-division Hantek 1008C record. The original
TXT exports contain a timebase and sample count but no explicit sample rate.
"""
import argparse
import json
from pathlib import Path
from statistics import median

from check_lab08_bench import PATTERN, check, decode

DATA = Path(__file__).resolve().parents[1] / "bench/lab081"
# Each tuple gives the expected header, division in microseconds and host times.
CASES = {38400: ("1.00mS", 1000, (66, 81)), 62000: ("500uS", 500, (82, 65))}


def check_report(report, baud, elapsed):
    check(report["Tool"] == "59F Lab 0.8.1" and report["Mode"] == str(baud), "Wrong mode")
    check(report["Status"] == "PASS" and report["ManualScope"] == [], "Unexpected status")
    check(report["Restored"] is True and report["Closed"] is True, "Serial cleanup")
    check(len(report["Steps"]) == 1, "Expected a single burst")
    s = report["Steps"][0]
    check(s["Requested"] == s["Reported"] == baud, "Driver rate")
    check(s["Sent"] == s["Received"] == s["MatchedPrefix"] == len(PATTERN), "Echo counts")
    check(s["ElapsedMs"] == elapsed and s["Result"] == "Exact echo", "Echo result")


def nominal_decode(v, start, samples_per_bit, threshold):
    """Use only the first crossing and the nominal bit period. No clock refit."""
    data = bytearray()
    for pos in range(0, 10 * len(PATTERN), 10):
        indexes = [round(start + (pos + i + 0.5) * samples_per_bit) for i in range(10)]
        check(indexes[-1] < len(v), "Missing end of nominal-rate burst")
        frame = [v[i] > threshold for i in indexes]
        check(not frame[0] and frame[9], f"Nominal framing error on byte {pos//10}")
        data.append(sum(frame[n + 1] << n for n in range(8)))
    check(data == PATTERN, "Nominal-rate data mismatch")


def analyze(rows, baud):
    clock, div_us, _ = CASES[baud]
    check(rows[:5] == ["#CHANNEL:CH1", f"#CLOCK={clock}", "#SIZE=4000", "#UNITS:V", ""],
          "Unexpected channel, timebase or record format")
    v = list(map(float, rows[5:]))
    check(len(v) == 4000 and all(-1 < x < 16 for x in v), "Unexpected samples")
    dt_us = 10 * div_us / len(v)
    nominal = 1e6 / baud / dt_us
    # The original 0.8 test used a sample-count bound for its lower sampling
    # density. Here compare the crossing error to the duration of a bit.
    for threshold in (3.5, 9.9, 6.7):
        bit, edges, residual = decode(v, threshold)
        check(residual < 0.25 * bit, "Transition outside a quarter bit")
        nominal_decode(v, edges[0], nominal, threshold)
    period = bit * dt_us
    low = median(x for x in v if x <= threshold)
    high = median(x for x in v if x > threshold)
    print(f"  {bit:.6f} samples/bit, {1e6/period:.3f} baud, {period:.5f} us/bit, "
          f"{10*period:.3f} us/5 cycles, {240*period/1000:.5f} ms/24 bytes, "
          f"{low:.4f}/{high:.4f} V, max edge error at 6.7 V {residual/bit:.2%} bit")
    return v, dt_us, edges[0], period


def plot(groups):
    import matplotlib.pyplot as plt
    dark, muted = "#173044", "#436076"
    fig, axes = plt.subplots(2, 1, figsize=(11, 5.7))
    fig.subplots_adjust(left=.085, right=.965, top=.765, bottom=.185, hspace=.65)
    fig.text(.028, .925, "KKL transmission on OBD pin 7", color=dark, fontsize=18, weight="bold")
    fig.text(.029, .867, "Hantek 1008C   /   CH1 to bench ground   /   First 300 µs after the first falling edge",
             color=muted, fontsize=11)
    for ax, (baud, runs) in zip(axes, groups.items()):
        five = 10 * sum(row[3] for row in runs) / len(runs)
        ax.axvspan(0, five, color="#e1eff5")
        for i, (v, dt, start, _) in enumerate(runs):
            ax.plot([(x-start)*dt for x in range(len(v))], v, color=["#006562", "#b74216"][i],
                    lw=[1.9, 1.4][i], ls=["-", "--"][i], label=f"Run {i+1}")
        ax.axvline(five, ls=":", lw=1.6, color=muted)
        ax.set_title(f"{baud:,} baud     /     Five cycles ≈ {five:.1f} µs", loc="left",
                     color=dark, fontsize=11.5, pad=9, weight="bold")
        ax.set(xlim=(-6, 300), ylim=(-1, 16), yticks=(0, 5, 10, 15), ylabel="Volts")
        ax.set_xticks(range(0, 301, 25))
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=5, colors=muted, labelsize=9)
        ax.set_facecolor("#f6f9fb")
        ax.grid(color="#ccdbe2", lw=.55)
    axes[0].legend(loc="lower right", bbox_to_anchor=(1, 1.01), ncol=2, frameon=False, fontsize=10)
    axes[1].set_xlabel("Time from first crossing (µs)", color=dark, labelpad=8)
    fig.text(.03, .028, "Shading spans five cycles from the fitted bit periods. Timing assumes ten divisions per TXT record.",
             color=muted, fontsize=9.5)
    fig.savefig(DATA / "pin7.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true", help="Regenerate pin7.png with Matplotlib")
    args = parser.parse_args()
    groups = {}
    seen = set()
    for baud, (_, _, times) in CASES.items():
        groups[baud] = []
        for run, elapsed in enumerate(times, 1):
            tag = f"{baud}-{run}"
            report = json.loads((DATA / f"echo-{tag}.json").read_text(encoding="utf-8"))
            check_report(report, baud, elapsed)
            rows = (DATA / f"pin7-{tag}.txt").read_text().splitlines()
            print(f"{tag} ({elapsed} ms host elapsed)")
            result = analyze(rows, baud)
            seen.add(tuple(result[0]))
            groups[baud].append(result)
    check(len(seen) == 4, "Duplicate analog capture")
    print("4 distinct captures. 96/96 bytes echoed and decoded at fitted and nominal rates.")
    if args.plot:
        plot(groups)


if __name__ == "__main__":
    main()
