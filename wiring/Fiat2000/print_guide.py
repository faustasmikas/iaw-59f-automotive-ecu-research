"""Generate the A4 bench reference from the Fiat chart and project pin index."""
import csv
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

root = Path(__file__).resolve().parent
for face in ("Regular", "Semibold", "Bold"):
    pdfmetrics.registerFont(TTFont(face, "/usr/share/fonts/truetype/open-sans/OpenSans-" + face + ".ttf"))
with (root / "checks.csv").open(encoding="utf-8") as f:
    checks = list(csv.DictReader(f))

pdf = Canvas(str(root / "Pinout.pdf"), pagesize=A4, invariant=1)
pdf.setTitle("Fiat 2000 • Pin voltages and signals | Punto 59F comparison")
pdf.setAuthor("IAW 59F research project")
W, H = A4
ink, soft, teal, amber = "#142F41", "#375368", "#006B62", "#904114"
pale, gray, sand, white = "#E0F3EF", "#EFF4F7", "#FFF2DB", "#FFFFFF"
R, S, B = "Regular", "Semibold", "Bold"


def rect(x, t, w, h, color):
    pdf.setFillColor(HexColor(color))
    pdf.rect(x, H - t - h, w, h, fill=1, stroke=0)


def text(x, t, s, size=9, face=R, color=ink, limit=None, center=False):
    if limit:
        assert pdfmetrics.stringWidth(s, face, size) <= limit, (s, limit)
    pdf.setFont(face, size)
    pdf.setFillColor(HexColor(color))
    (pdf.drawCentredString if center else pdf.drawString)(x, H - t, s)


def para(t, s, x=32, width=W-64, size=10, color=ink):
    for line in simpleSplit(s, R, size, width):
        text(x, t, line, size, R, color, width)
        t += size * 1.41
    return t


def header(n, title, caption):
    rect(0, 0, W, 6, teal)
    text(32, 32, "IAW 59F    /    WIRING RESEARCH                                      FIAT  2000     •     MODEL UNSPECIFIED", 9, B, teal)
    text(525, 32, f"{n:02d} / 04", 9, B, soft)
    text(32, 63, title, 22, B, ink, W - 60)
    text(32, 83, caption, 10, R, soft, W - 62)
    rect(32, 795, W - 64, 1, "#B8CACE")
    text(32, 811, "Comparison target    /    Punto 188    •    IAW 59F.M3 HW303    •    1808-0MZ    •    Fiat 55181132", 8.5, S, soft)
    text(32, 825, "AI-assisted transcription. Verify against the donor loom. Typical readings cannot establish safe drive levels.", 8.3, R, amber)


def block(t, title, msg):
    text(32, t, title, 11, B, teal)
    return para(t + 16, msg, size=9.6) + 10


def connector(t, x, plug, wire):
    rows = [list(range(lo, hi + 1)) for lo, hi in [(1, 10), (11, 19), (20, 28), (29, 38)]]
    if plug == "B":
        rows.reverse()
    if (plug == "B") != wire:
        rows = [r[::-1] for r in rows]
    text(x, t, plug + ("   /   Engine" if plug == "A" else "   /   Body"), 9, B, soft)
    rect(x, t+7, 257, 99, ink)
    for j, row in enumerate(rows):
        for i, num in enumerate(row):
            cx = x + 128.5 + (i-(len(row)-1)/2)*24.8
            cy = t + 21.7 + 23.1*j
            known = any(r["Pin"] == plug + str(num) for r in checks)
            pdf.setFillColor(HexColor(pale if known else "#354E60"))
            pdf.circle(cx, H-cy, 10.1, stroke=0, fill=1)
            text(cx, cy+3, str(num), 8.4, B if known else R, ink if known else white, center=True)


header(1, "Connector views and pin checks", "The chart identifies Fiat and year 2000. It supplies no model, engine code or ECU version.")
rect(32, 101, W-64, 48, sand)
para(119, "Keep the chart’s orientation. Confirm the moulded corner numbers, face and keys on each plug before tracing. Isolate power and unplug the ECU and components before continuity checks.", 43, W-87, 9.5, amber)
for t, wire in [(176, False), (346, True)]:
    text(32, t, "Wire side   /   Sheet 2" if wire else "Terminal side   /   Sheet 1", 13, B)
    for i, plug in enumerate("AB" if wire else "BA"):
        connector(t + 21, 32 + i*274, plug, wire)
text(32, 492, "Light circles have a chart entry. Dark circles are unlisted. A blank entry leaves the connection unknown.", 9, S, soft)
t = block(521, "The two views are mirror images", "The chart reverses both the plug order and the direction of each row. Neither drawing identifies latch position. The older bench photo puts B1 at the upper right. Here B1 is at the bottom right on the terminal side and the bottom left on the wire side. Do not copy positions from one view into another.")
t = block(t, "What the 59F bench actually showed", "The 1808-0MZ answered diagnostics with B4 and B17 powered together, B16 to OBD 7 and B10, B34 and case grounded together. The chart omits B10 and calls B34 an oxygen sensor shield. No individual ground rating follows from that test.")
t = block(t, "Resolve the intake sensor first", "A13, A14 and A22 have MAP, intake temperature and 5 V roles here. The earlier Punto sheet called them speed sensor wires. Check the return against A20 and A29 separately. Neither the speed source nor CAN polarity is established.")
t = block(t, "Reading the tables", "Pages 2–4 cover all 71 chart rows. S is the source screenshot number in 1111.zip, ordered by filename. Scope columns give volts and time per division. # refers to a sketch on source sheets 5–6. A dash means no value given.")
assert t <= 802, t
pdf.showPage()

seen = []


def table(order, spacing):
    rows = [r for p in order.split() for r in checks if r["Pin"] == p]
    seen.extend(rows)
    columns = [32, 68, 182, 322, 456, 544, 564]
    rect(32, 101, 532, 21, ink)
    for x, label in zip(columns, ["Pin", "Circuit", "Condition", "Typical", "V / time • #", "S"]):
        text(x+3, 115, label, 8.7, B, white)
    for j, r in enumerate(rows):
        y = 122 + j*spacing
        rect(32, y, 532, spacing, gray if j % 2 == 0 else white)
        wave = r["Wave"]
        sc = f'{r["Volts per div"]} / {r["Time per div"]}  #{wave}' if wave else "—"
        cond = r["Condition"] or "—"
        if wave == "26":
            cond += " · " + r["Note"]
        if r["Note"] == "Reversed":
            cond += " · reversed"
        for i, v in enumerate([r["Pin"], r["Circuit"], cond, r["Typical"] or "—", sc, r["Sheet"]]):
            size = 8.6
            width = columns[i+1] - columns[i] - 6
            face = [B, S, R, S, R, R][i]
            while pdfmetrics.stringWidth(v, face, size) > width:
                size -= 0.1
            assert size >= 7.3, (v, size)
            text(columns[i]+3, y + spacing/2 + 3, v, size, face, teal if i == 0 else ink, width)
    text(32, y+spacing+16, "Scope settings per division   /   V and time      •      # waveform sketch      •      S source sheet      •      — no value given", 8.5, S, soft)
    return y + spacing + 43


header(2, "A   /   Sensor inputs and references", "A22 and A32 are shown as 5 V outputs. The other voltage entries include inputs, returns and shields.")
t = table("A13 A14 A22 A20 A3 A32 A5 A29 A23 A25 A35 A34 A6 A15 A8", 19)
t = block(t, "Return paths   /   A20 and A29", "The chart repeats A20 for MAP, throttle and both shields. A29 shows a coolant ground symbol. The related Doblò diagram places the intake return at A29. Trace both with the loom isolated. Do not bridge them or add a chassis earth.")
t = block(t, "Crank and knock   /   A25, A35, A6 and A15", "The chart marks the A35 waveform reversed. The diagram does not establish absolute polarity or how AC voltage was measured. A34 and A8 are associated with screens. Keep them separate from power returns.")
t = block(t, "Variant check   /   A23 and A24", "The oil pressure switch description differs from the earlier oil level label. The chart omits A24, which the Punto PDF lists for the cam sensor. Check the fitted components before simplifying the harness.")
assert t < 805, t
pdf.showPage()

header(3, "A   /   Actuator outputs", "These are readings at the engine installation. An unloaded bench ECU may show different voltages.")
t = table("A28 A36 A37 A27 A38 A10 A9 A17 A18 A19 A26", 20)
t = block(t, "Driver outputs   /   Treat as inductive circuits", "The short key-on voltage can reflect the relay feed through the load. It cannot establish actuator operation. Ignition primary and injector transients can exceed 12 V. A scope setting gives no safe peak limit. Use correctly rated automotive probes and avoid grounding a driven terminal through a scope clip.")
t = block(t, "Idle stepper   /   Brackets need verification", "The source puts A9 with A18 and A17 with A19 in brackets. Earlier notes grouped A9 with A19 and A17 with A18. The source does not define the brackets. Measure the isolated motor winding pairs and trace each lead separately.")
t = block(t, "Injector pulse   /   3.2 ms", "The single idle example gives no battery compensation, pressure, temperature or definition of dead time. Do not use it as a fuel calibration target. The key-on rows are voltage observations.")
assert t < 805, t
pdf.showPage()

header(4, "B   /   Body wiring and ECU case", "B4 and B17 are feeds. B6, B8, B11, B12 and B18 control loads. B22 is the oxygen sensor input.")
t = table("B4 B17 Case B6 B8 B18 B12 B27 B28 B38 B16 B20 B29 B22 B32 B34 B11", 17.5)
t = block(t, "Relay control   /   B6, B8 and B18", "B6 briefly goes low at key-on, then stays low during cranking in this example. Check what the relay actually feeds. B8 controls the single fan relay without A/C. The two-speed example uses B8 for low and B18 for high.")
t = block(t, "Diagnostic link and CAN   /   B16, B20 and B29", "ECU B16 connected to OBD pin 7 in the bench test. OBD pin 16 is supply. The chart shows no digital test levels. B27, B28 and B38 have no direction specified. Leave unverified pins undriven.")
t = block(t, "Oxygen sensor   /   B22, B32, B34 and B11", "Keep the B32 return and B34 screen distinct. The heater percentage lacks a duty convention. The chart omits the second sensor pins B1, B21 and B31 listed by the earlier Punto PDF.")
assert t < 805, t
assert len(seen) == len(checks) == len(set(id(r) for r in seen)) == 71
pdf.showPage()
pdf.save()
