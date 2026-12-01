# KLayout batch helper for trial_layout.py.
#   klayout -b -rd mode=measure -rd jobs=<json> -rd output=<json> -r klayout_helper.py
#   klayout -b -rd mode=preview -rd jobs=<layout.json> -rd output=<gds> -r klayout_helper.py
import json

import pya

BLOCK_LAYER = (235, 0)   # marker layer for block outlines / labels in the preview


def measure(jobs_path, output_path):
    jobs = json.load(open(jobs_path))
    result = {}
    for job in jobs["projects"]:
        ly = pya.Layout()
        ly.read(job["gds_path"])
        tops = list(ly.top_cells())
        top = max(tops, key=lambda c: c.dbbox().area())
        pr = None
        li = ly.find_layer(0, 0)
        if li is not None:
            boxes = [s.dbbox() for s in top.shapes(li).each() if s.is_box() or (s.is_polygon() and s.polygon.is_box())]
            if len(boxes) == 1:
                b = boxes[0]
                pr = [round(v, 4) for v in (b.left, b.bottom, b.right, b.top)]
        bb = top.dbbox()
        result[job["team"]] = {
            "top_cell": top.name,
            "top_cells": [c.name for c in tops],
            "dbu": ly.dbu,
            "prboundary": pr,
            "bbox": [round(v, 4) for v in (bb.left, bb.bottom, bb.right, bb.top)],
            "has_subcells": top.child_cells() > 0,
        }
    json.dump(result, open(output_path, "w"), indent=2)


def quadrant_trans(quadrant, ox, oy, w, h):
    return {
        "NW": pya.DCplxTrans(1, 0, False, ox, oy),
        "NE": pya.DCplxTrans(1, 180, True, w - ox, oy),       # mirror about the chip Y axis
        "SE": pya.DCplxTrans(1, 180, False, w - ox, h - oy),  # 180 degree rotation
        "SW": pya.DCplxTrans(1, 0, True, ox, h - oy),         # mirror about the chip X axis
    }[quadrant]


def copy_in(target, path, cell_name=None, placeholder_ok=False):
    src = pya.Layout()
    src.read(path)
    tops = list(src.top_cells())
    top = src.cell(cell_name) if cell_name else max(tops, key=lambda c: c.dbbox().area())
    if top.child_cells() == 0 and not placeholder_ok:
        return None, False      # placeholder GDS (only a boundary box): leave it out
    dest = target.create_cell(top.name)
    dest.copy_tree(top)
    return dest, True


def preview(jobs_path, output_path):
    doc = json.load(open(jobs_path))
    x1, y1, x2, y2 = [float(v) for v in doc["diearea"]]
    w, h = x1 + x2, y1 + y2
    ly = pya.Layout()
    ly.dbu = 0.001
    chip = ly.create_cell(doc["chip"] + "_preview")
    ring, _ = copy_in(ly, doc["padring_gds"], placeholder_ok=True)
    chip.insert(pya.DCellInstArray(ring.cell_index(), pya.DTrans()))
    marker = ly.layer(*BLOCK_LAYER)
    for p in doc["projects"]:
        bx = [float(v) for v in p["block"]]
        chip.shapes(marker).insert(pya.DPath(
            [pya.DPoint(bx[0], bx[1]), pya.DPoint(bx[2], bx[1]), pya.DPoint(bx[2], bx[3]),
             pya.DPoint(bx[0], bx[3]), pya.DPoint(bx[0], bx[1])], 4))
        chip.shapes(marker).insert(pya.DText(
            "%s %s %s" % (p["team"], p["variant"], p["quadrant"]),
            pya.DTrans(bx[0] + 20, bx[3] - 40)))
        if not p.get("gds_path") or "does not fit" in p.get("gds_check", ""):
            continue
        cell, real = copy_in(ly, p["gds_path"], p.get("top_cell"))
        if not real:
            continue
        ox, oy = [float(v) for v in p["origin"]]
        chip.insert(pya.DCellInstArray(cell.cell_index(), quadrant_trans(p["quadrant"], ox, oy, w, h)))
    ly.write(output_path)


def texts(jobs_path, output_path):
    """Top-level text labels of each project GDS, with the edge they sit on."""
    jobs = json.load(open(jobs_path))
    result = {}
    for job in jobs["projects"]:
        ly = pya.Layout()
        ly.read(job["gds_path"])
        top = max(ly.top_cells(), key=lambda c: c.dbbox().area())
        li = ly.find_layer(0, 0)
        box = None
        if li is not None:
            boxes = [s.dbbox() for s in top.shapes(li).each() if s.is_box()]
            box = boxes[0] if len(boxes) == 1 else None
        box = box or top.dbbox()
        out = []
        for layer in ly.layer_indexes():
            for s in top.shapes(layer).each():
                if not s.is_text():
                    continue
                t = s.dtext
                d = {"W": t.x - box.left, "E": box.right - t.x, "S": t.y - box.bottom, "N": box.top - t.y}
                edge = min(d, key=d.get)
                out.append({"text": t.string, "x": round(t.x, 3), "y": round(t.y, 3),
                            "edge": edge if d[edge] <= 5 else "inside",
                            "layer": str(ly.get_info(layer))})
        result[job["team"]] = out
    json.dump(result, open(output_path, "w"), indent=1)


if mode == "measure":       # noqa: F821 - set with -rd
    measure(jobs, output)    # noqa: F821
elif mode == "texts":       # noqa: F821
    texts(jobs, output)      # noqa: F821
elif mode == "preview":     # noqa: F821
    preview(jobs, output)    # noqa: F821
else:
    raise RuntimeError("mode must be measure, texts or preview")
