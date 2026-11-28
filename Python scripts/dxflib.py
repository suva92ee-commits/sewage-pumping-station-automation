"""Small drawing helper library on top of ezdxf (A3 sheets, symbols, title block)."""
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

AL = {"BL": TA.BOTTOM_LEFT, "BC": TA.BOTTOM_CENTER, "BR": TA.BOTTOM_RIGHT, "C": TA.MIDDLE_CENTER,
      "ML": TA.MIDDLE_LEFT, "MR": TA.MIDDLE_RIGHT, "TL": TA.TOP_LEFT, "TC": TA.TOP_CENTER}

LAYERS = {"BORDER": 7, "TEXT": 7, "POWER": 1, "CONTROL": 5, "WIRE": 3, "SYMBOL": 4,
          "DEVICE": 6, "DIM": 2, "NOTE": 8, "EARTH": 3}

PROJECT = "SEWAGE PUMPING STATION AUTOMATION (2 x 7.5 kW)"


def new_doc():
    doc = ezdxf.new("R2013", setup=True)
    doc.units = 4  # mm
    for n, c in LAYERS.items():
        doc.layers.add(n, color=c)
    return doc, doc.modelspace()


def T(m, s, x, y, h=2.5, layer="TEXT", al="BL", rot=0):
    e = m.add_text(str(s), height=h, rotation=rot, dxfattribs={"layer": layer})
    e.set_placement((x, y), align=AL[al])
    return e


def L(m, p1, p2, layer="WIRE", dashed=False):
    a = {"layer": layer}
    if dashed:
        a["linetype"] = "DASHED"; a["ltscale"] = 0.6
    return m.add_line(p1, p2, dxfattribs=a)


def PL(m, pts, layer="WIRE", closed=False, dashed=False):
    a = {"layer": layer}
    if dashed:
        a["linetype"] = "DASHED"; a["ltscale"] = 0.6
    return m.add_lwpolyline(pts, close=closed, dxfattribs=a)


def R(m, x, y, w, h, layer="SYMBOL", dashed=False):
    return PL(m, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], layer, True, dashed)


def C(m, x, y, r, layer="SYMBOL"):
    return m.add_circle((x, y), r, dxfattribs={"layer": layer})


def dot(m, x, y, layer="WIRE", r=0.8):
    h = m.add_hatch(color=LAYERS[layer], dxfattribs={"layer": layer})
    h.paths.add_edge_path().add_arc((x, y), r, 0, 360)


def terminal(m, x, y, label=None, side="R", layer="SYMBOL"):
    C(m, x, y, 1.1, layer)
    if label:
        if side == "R":
            T(m, label, x + 2, y - 1, 2, al="BL")
        elif side == "L":
            T(m, label, x - 2, y - 1, 2, al="BR")
        else:
            T(m, label, x, y + 2, 2, al="BC")


# ------------------------------------------------------------------ sheet frame
def sheet(doc, m, dwg_no, title, sheet_no, total, scale="NTS"):
    R(m, 0, 0, 420, 297, "BORDER")
    R(m, 10, 10, 400, 277, "BORDER")
    # zone marks
    for i in range(1, 8):
        x = 10 + i * 400 / 8
        L(m, (x, 287), (x, 291), "BORDER"); L(m, (x, 10), (x, 6), "BORDER")
    # title block 190 x 40 at bottom right
    x0, y0, w, h = 220, 10, 190, 42
    R(m, x0, y0, w, h, "BORDER")
    L(m, (x0, y0 + 30), (x0 + w, y0 + 30), "BORDER")
    L(m, (x0, y0 + 20), (x0 + w, y0 + 20), "BORDER")
    L(m, (x0, y0 + 10), (x0 + w, y0 + 10), "BORDER")
    L(m, (x0 + 120, y0), (x0 + 120, y0 + 20), "BORDER")
    L(m, (x0 + 150, y0), (x0 + 150, y0 + 20), "BORDER")
    T(m, PROJECT, x0 + 3, y0 + 36, 3.2, "TEXT")
    T(m, title, x0 + 3, y0 + 23.5, 3.2, "TEXT")
    T(m, "DWG NO.", x0 + 3, y0 + 17, 1.9, "NOTE"); T(m, dwg_no, x0 + 3, y0 + 12, 3.2)
    T(m, "SHEET", x0 + 123, y0 + 17, 1.9, "NOTE"); T(m, f"{sheet_no} of {total}", x0 + 123, y0 + 12, 2.8)
    T(m, "REV", x0 + 153, y0 + 17, 1.9, "NOTE"); T(m, "A", x0 + 153, y0 + 12, 3.2)
    T(m, "DRAWN: __________   CHECKED: __________", x0 + 3, y0 + 4.5, 2.2)
    T(m, f"DATE 2026-11-28   SCALE {scale}", x0 + 123, y0 + 4.5, 2.0)
    T(m, "REV A - Issued for portfolio review. Assumed design data, not for construction.", 14, 13, 2.0, "NOTE")


# ------------------------------------------------------------------ power symbols
def pole_device(m, x, ytop, n, pitch, kind, tag, rating, layer="POWER", label_left=True):
    """n poles starting at x. kind: brk (breaker), mpcb, kct (contactor). Height 30. Returns bottom y."""
    for j in range(n):
        px = x + j * pitch
        L(m, (px, ytop), (px, ytop - 6), layer)
        L(m, (px, ytop - 6), (px - 3.5, ytop - 20), layer)           # open blade
        if kind == "mpcb":
            L(m, (px, ytop - 20), (px, ytop - 22), layer)
            R(m, px - 1.5, ytop - 27, 3, 5, layer)                   # thermal element
            L(m, (px, ytop - 27), (px, ytop - 30), layer)
        else:
            L(m, (px, ytop - 20), (px, ytop - 30), layer)
        if kind in ("brk", "mpcb"):                                  # breaker cross
            L(m, (px - 1.4, ytop - 7.4), (px + 1.4, ytop - 4.6), layer)
            L(m, (px - 1.4, ytop - 4.6), (px + 1.4, ytop - 7.4), layer)
        if kind == "kct":                                            # contactor arc
            m.add_arc((px, ytop - 6), 1.8, 180, 360, dxfattribs={"layer": layer})
    L(m, (x - 3.5 * 0.9 - 0.5, ytop - 13), (x + (n - 1) * pitch - 1.7, ytop - 13), layer, dashed=True)
    xl = x - 5
    T(m, tag, xl, ytop - 12, 3.2, "TEXT", "BR")
    T(m, rating, xl, ytop - 17, 2.0, "NOTE", "BR")
    return ytop - 30


def motor(m, cx, cy, tag, line1, line2, layer="POWER"):
    C(m, cx, cy, 10, layer)
    T(m, "M", cx, cy + 1.5, 6, "TEXT", "C")
    T(m, "3~", cx, cy - 4.5, 3, "TEXT", "C")
    T(m, tag, cx + 13, cy + 4, 3.2, "TEXT", "ML")
    T(m, line1, cx + 13, cy - 0.5, 2.0, "NOTE", "ML")
    T(m, line2, cx + 13, cy - 4, 2.0, "NOTE", "ML")


def earth(m, x, y, layer="EARTH"):
    L(m, (x, y), (x, y - 4), layer)
    for i, w in enumerate((4, 2.6, 1.2)):
        L(m, (x - w, y - 4 - i * 1.6), (x + w, y - 4 - i * 1.6), layer)


# ------------------------------------------------------------------ ladder (control) symbols
def contact(m, x, y, nc, tag, layer="CONTROL"):
    """vertical-bar contact symbol on a horizontal rung, centre (x,y)."""
    L(m, (x - 6, y), (x - 2, y), layer); L(m, (x + 2, y), (x + 6, y), layer)
    L(m, (x - 2, y - 3.5), (x - 2, y + 3.5), layer); L(m, (x + 2, y - 3.5), (x + 2, y + 3.5), layer)
    if nc:
        L(m, (x - 3.5, y - 3.5), (x + 3.5, y + 3.5), layer)
    T(m, tag, x, y + 5.5, 2.4, "TEXT", "BC")


def coil(m, x, y, tag, layer="CONTROL"):
    L(m, (x - 8, y), (x - 6, y), layer); L(m, (x + 6, y), (x + 8, y), layer)
    R(m, x - 6, y - 3.5, 12, 7, layer)
    T(m, tag, x, y + 5.5, 2.4, "TEXT", "BC")
    T(m, "A1", x - 5.5, y + 0.5, 1.6, "NOTE", "BL"); T(m, "A2", x + 5.5, y + 0.5, 1.6, "NOTE", "BR")


def box_on_rung(m, x, y, w, h, tag, sub=None, layer="CONTROL"):
    L(m, (x - w / 2 - 4, y), (x - w / 2, y), layer); L(m, (x + w / 2, y), (x + w / 2 + 4, y), layer)
    R(m, x - w / 2, y - h / 2, w, h, layer)
    T(m, tag, x, y + h / 2 + 1.5, 2.4, "TEXT", "BC")
    if sub:
        T(m, sub, x, y - 0.5, 1.9, "NOTE", "C")


def lamp(m, x, y, tag, layer="CONTROL"):
    C(m, x, y, 3.2, layer)
    L(m, (x - 2.2, y - 2.2), (x + 2.2, y + 2.2), layer); L(m, (x - 2.2, y + 2.2), (x + 2.2, y - 2.2), layer)
    T(m, tag, x, y + 5.5, 2.4, "TEXT", "BC")


def module(m, x, y, w, h, title, sub=None, layer="DEVICE"):
    R(m, x, y, w, h, layer)
    T(m, title, x + w / 2, y + h + 2, 2.8, "TEXT", "BC")
    if sub:
        T(m, sub, x + w / 2, y + h - 4, 2.0, "NOTE", "C")
