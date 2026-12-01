# KLayout batch part of make_padded.py:  klayout -b -rd jobs=<json> -r padded_klayout.py
# For each job: cut the project's padring cells out of the chip padring GDS, place them next to
# the project GDS in the project's own frame, label the bond pads, and check every terminal.
import json

import pya

M2, M2_LBL, M5, M5_LBL = (36, 0), (36, 10), (81, 0), (81, 10)
BAND = 2.0          # um from the block edge used for the short check
DEF_DEPTH = 1.0     # project DEF pins: 1 um deep from the block edge


def quadrant_trans(quadrant, ox, oy, w=2935.0, h=2935.0):
    """Block frame -> chip, as build_chip.py places the project GDS."""
    return {
        "NW": pya.DCplxTrans(1, 0, False, ox, oy),
        "NE": pya.DCplxTrans(1, 180, True, w - ox, oy),
        "SE": pya.DCplxTrans(1, 180, False, w - ox, h - oy),
        "SW": pya.DCplxTrans(1, 0, True, ox, h - oy),
    }[quadrant]


def centre(box):
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def copy_in(target, src_layout, cell, name):
    dest = target.create_cell(name)
    dest.copy_tree(cell)
    return dest


def run(job, padring_gds, bond_pad):
    team = job["team"]
    W, H = job["block_size"]
    ox, oy = (float(v) for v in job["origin"])
    to_local = quadrant_trans(job["quadrant"], ox, oy).inverted()

    # 1. the project's padring cells, in chip coordinates
    ring = pya.Layout()
    ring.read(padring_gds)
    rtop = ring.top_cell()
    want = [(macro, centre(box)) for macro, box in job["span_cells"]]
    pads_at = [(centre(p["box"]), p) for p in job["pads"]]

    def near(a, b):
        return abs(a[0] - b[0]) < 1.0 and abs(a[1] - b[1]) < 1.0
    pad_inst = {}
    kept = 0
    for inst in list(rtop.each_inst()):
        name = ring.cell(inst.cell_index).name
        c = (inst.dbbox().center().x, inst.dbbox().center().y)
        if any(m == name and near(c, w) for m, w in want):
            kept += 1
            p = next((p for w, p in pads_at if near(c, w)), None)
            if p is not None:
                pad_inst[p["instance"]] = pya.DCplxTrans(inst.dcplx_trans)
        else:
            inst.delete()
    if kept != len(job["span_cells"]):
        raise RuntimeError(f"{team}: matched {kept} of {len(job['span_cells'])} padring cells")
    for li in ring.layer_indexes():
        rtop.shapes(li).clear()          # chip-level pin shapes / labels of the padring
    for c in list(ring.top_cells()):
        if c.cell_index() != rtop.cell_index():
            ring.prune_cell(c.cell_index(), -1)

    # 2. padded layout: project at (0,0) + padring part mapped into the block frame
    ly = pya.Layout()
    ly.dbu = 0.001
    top = ly.create_cell(f"{team}_padded")
    part = copy_in(ly, ring, rtop, f"{team}_padring_part")
    src = pya.Layout()
    src.read(job["gds_path"])
    ptop = src.cell(job["top_cell"])
    proj = copy_in(ly, src, ptop, job["top_cell"])
    renamed = sorted({c.name for c in src.each_cell()} - {c.name for c in ly.each_cell()})
    top.insert(pya.DCellInstArray(proj.cell_index(), pya.DTrans()))
    top.insert(pya.DCellInstArray(part.cell_index(), to_local))

    # 3. port labels, each with a small box of the same layer under it so extractors attach it.
    #    Digital pads (bi_t, in_c, in_s): "<pin>_PAD" on the Metal5 PAD pin.
    #    Analog, power and ground pads: the pin name on the pad's own core-side Metal2 terminal
    #    (ASIG5V / DVDD / DVSS), the last 1 um inside the pad cell. The bond pad is the same net
    #    inside these cells, and an abstract (LEF) view of them has no pin on the bond pad.
    m5, m5l, m2, m2l = ly.layer(*M5), ly.layer(*M5_LBL), ly.layer(*M2), ly.layer(*M2_LBL)
    bondpads = []
    part_m5 = pya.Region(part.begin_shapes_rec(m5)).transformed(to_local.to_itrans(ly.dbu))
    for p in job["pads"]:
        t = to_local * pad_inst[p["instance"]]
        if p["io_type"] in ("analog", "power", "ground"):
            r = p["terminals"][0]["rects"][0]
            box = t * pya.DBox(r[0], r[3] - 1.0, r[2], r[3])
            layer, lbl, lname = m2, m2l, "Metal2 36/10"
        else:
            box = t * pya.DBox(*bond_pad)
            if (part_m5 & pya.Region(box.to_itype(ly.dbu))).is_empty():
                raise RuntimeError(f"{team} {p['slot']}: no Metal5 under the PAD label")
            layer, lbl, lname = m5, m5l, "Metal5 81/10"
        c = box.center()
        top.shapes(layer).insert(box)
        top.shapes(lbl).insert(pya.DText(p["bond"], pya.DTrans(c.x, c.y)))
        bondpads.append({"label": p["bond"], "slot": p["slot"], "chip_slot": p["chip_slot"],
                         "cell": p["cell"], "x": c.x, "y": c.y, "layer": lname})

    # 4. terminals: project Metal2 inside the DEF rectangle, labels there, shorts in the edge band
    band_boxes = [pya.DBox(0, 0, BAND, H), pya.DBox(0, H - BAND, W, H)]
    band = pya.Region()
    for b in band_boxes:
        band += pya.Region(proj.begin_shapes_rec_overlapping(m2, b.to_itype(ly.dbu))) & pya.Region(b.to_itype(ly.dbu))
    band.merge()
    polys = list(band.each())
    texts = []
    for li in ly.layer_indexes():
        for s in proj.shapes(li).each():
            if s.is_text():
                texts.append((s.dtext.string, s.dtext.x, s.dtext.y))
    terms, touch = [], {}
    for p in job["pads"]:
        t = to_local * pad_inst[p["instance"]]
        for term in p["terminals"]:
            for r in term["rects"]:
                lr = t * pya.DBox(*r)
                if abs(lr.right) < 0.01:
                    edge, dr = "W", pya.DBox(0, lr.bottom, DEF_DEPTH, lr.top)
                elif abs(lr.bottom - H) < 0.01:
                    edge, dr = "N", pya.DBox(lr.left, H - DEF_DEPTH, lr.right, H)
                else:
                    edge, dr = "?", lr
                rr = pya.Region(dr.to_itype(ly.dbu))
                metal = not (pya.Region(proj.begin_shapes_rec_overlapping(m2, dr.to_itype(ly.dbu))) & rr).is_empty()
                grown = dr.enlarged(0.5, 0.5)
                found = sorted({s for s, x, y in texts if grown.contains(pya.DPoint(x, y))})
                net = term["project_pin"]
                idx = [i for i, poly in enumerate(polys) if not (pya.Region(poly) & rr).is_empty()]
                for i in idx:
                    touch.setdefault(i, set()).add(net)
                terms.append({"slot": p["slot"], "chip_slot": p["chip_slot"], "cell": p["cell"],
                              "terminal": term["terminal"], "project_pin": net, "edge": edge,
                              "rect": [dr.left, dr.bottom, dr.right, dr.top], "metal2": metal,
                              "label": " ".join(found), "polys": idx,
                              "wrong_labels": [s for s in found if s.lower() != net.lower()]})
    for tr in terms:
        other = set()
        for i in tr.pop("polys"):
            other |= touch[i] - {tr["project_pin"]}
        tr["short_with"] = sorted(other | set(tr.pop("wrong_labels")))
        tr["label"] = tr["label"] if tr["project_pin"].lower() in tr["label"].lower().split() else (
            ("other: " + tr["label"]) if tr["label"] else "")
    ly.write(job["out_gds"])
    json.dump({"terminals": terms, "bondpads": bondpads, "renamed_cells": renamed,
               "padring_cells": kept}, open(job["result"], "w"), indent=1)


doc = json.load(open(jobs))  # noqa: F821 - set with -rd
for j in doc["jobs"]:
    run(j, doc["padring_gds"], doc["bond_pad"])
