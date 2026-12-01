# Per terminal: slot, cell terminal, kind, wanted span on edge, current label pos, metal at wanted spot?
import pya, os, yaml
gds, iface = os.environ["GDS"], os.environ["IFACE"]
LAY = {"Metal1": 34, "Metal2": 36, "Metal3": 42, "Metal4": 46, "Metal5": 81}
ly = pya.Layout(); ly.read(gds); top = ly.top_cells()[0]
W, H = top.dbbox().width(), top.dbbox().height()
texts = {}
for li in ly.layer_indexes():
    info = ly.get_info(li)
    for s in top.shapes(li).each():
        if s.is_text():
            texts.setdefault(s.text_string, []).append((s.dtext.x, s.dtext.y, f"{info.layer}/{info.datatype}"))
m2 = pya.Region(top.begin_shapes_rec(ly.find_layer(36, 0)))
def edge(x0, y0, x1, y1):
    if x0 <= 0.01: return "W"
    if y1 >= H - 0.01: return "N"
    if x1 >= W - 0.01: return "E"
    if y0 <= 0.01: return "S"
    return "inside"
def kind(t):
    if t in ("A", "Y", "ASIG5V"): return "signal"
    if t in ("DVDD", "DVSS"): return "power"
    return "control"
pins = yaml.safe_load(open(iface))["pins"]
print(f"# {os.path.basename(gds)} {top.name} {W:.1f}x{H:.1f}; {len(pins)} terminals; {len(texts)} distinct top-level labels")
for p in pins:
    rs = [[v / 200 for v in r["translated_user"]] for r in p["rectangles"]]
    e = edge(*rs[0])
    if e == "W": span = f"y {min(r[1] for r in rs):.2f}-{max(r[3] for r in rs):.2f}"
    elif e == "N": span = f"x {min(r[0] for r in rs):.2f}-{max(r[2] for r in rs):.2f}"
    else: span = str(rs[0])
    hit = any(not (m2 & pya.Region(pya.Box(int(round(r[0]/ly.dbu)), int(round(r[1]/ly.dbu)), int(round(r[2]/ly.dbu)), int(round(r[3]/ly.dbu))))).is_empty() for r in rs)
    t = texts.get(p["project_pin"])
    if t:
        x, y, l = t[0]
        cur = f"({x:.2f},{y:.2f}) {edge(x, y, x, y)} [{l}]"
    else:
        cur = "NONE"
    print("\t".join([p["physical_pad_slot"], p["project_pin"], p["cell"].replace("gf180mcu_fd_io__", ""), p["cell_terminal"], kind(p["cell_terminal"]), f"{e} {span}", cur, "M2@pad" if hit else "-", str(len(rs))]))
