"""Copy a project DEF for LibreLane's FP_DEF_TEMPLATE: every SIGNAL pin with several
Metal2 rectangles (asig_5p0 fingers) becomes one rectangle, their bounding box.
TritonRoute rejects a signal bterm with several pins (DRT-0302). Power pins are kept."""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
out, block = [], []
def flush():
    if not block: return
    head = block[0]
    rects = [l for l in block if l.strip().startswith('+ LAYER')]
    if 'USE SIGNAL' in head and len(rects) > 1:
        nums = [list(map(int, re.findall(r'-?\d+', r))) for r in rects]
        x0 = min(n[1] for n in nums); y0 = min(n[2] for n in nums)
        x1 = max(n[3] for n in nums); y1 = max(n[4] for n in nums)
        layer = rects[0].split()[2]
        rest = [l for l in block[1:] if not l.strip().startswith('+ LAYER')]
        out.extend([head, f'  + LAYER {layer} ( {x0} {y0} ) ( {x1} {y1} )\n'] + rest)
        print(f'merged {head.split()[1]}: {len(rects)} rects -> ({x0/200} {y0/200}) ({x1/200} {y1/200}) um')
    else:
        out.extend(block)
    block.clear()
for line in open(src):
    if line.startswith('- '):
        flush(); block.append(line)
    elif block:
        block.append(line)
        if line.rstrip().endswith(';'): flush()
    else:
        out.append(line)
flush()
open(dst, 'w').writelines(out)
