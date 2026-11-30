"""Tiny SVG toolkit for the study guide / final report: boxes, arrows, sequence diagrams, bar charts. Pure strings, no dependencies."""
import html

GREEN, GREEN_L, GREEN_XL, AMBER, AMBER_L, BLUE, BLUE_L, RED, RED_L, INK, MUTED, LINE = (
    "#1d5a3a", "#ddebdd", "#eef5ee", "#d9992b", "#f8eac8", "#2f5d8a", "#dce8f3", "#a83a2b", "#f6ddd7", "#1b2a22", "#55655b", "#cfc8b4")


def esc(s):
    return html.escape(str(s), quote=True)


def svg(w, h, body, cls="fig"):
    defs = (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0 L10 5 L0 10 z" fill="{MUTED}"/></marker><marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0 L10 5 L0 10 z" fill="{GREEN}"/></marker></defs>')
    return f'<svg class="{cls}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img">{defs}{body}</svg>'


def text(x, y, t, fs=12, anchor="middle", fill=INK, weight="400", italic=False):
    lines = str(t).split("\n")
    out = []
    for i, ln in enumerate(lines):
        out.append(f'<text x="{x}" y="{y + i * (fs + 3)}" font-size="{fs}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}"'
                   f'{" font-style=\'italic\'" if italic else ""}>{esc(ln)}</text>')
    return "".join(out)


def box(x, y, w, h, label, fill=GREEN_XL, stroke=GREEN, fs=12, weight="600", sub=None, rx=8, tcolor=INK):
    lines = str(label).split("\n")
    total = len(lines) * (fs + 3) + (fs if sub else 0)
    ty = y + (h - total) / 2 + fs
    body = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
    body += text(x + w / 2, ty, label, fs, "middle", tcolor, weight)
    if sub:
        body += text(x + w / 2, ty + len(lines) * (fs + 3) + 1, sub, fs - 2, "middle", MUTED)
    return body


def arrow(x1, y1, x2, y2, label="", color=MUTED, dash=False, fs=10, lx=None, ly=None, marker="ah", bend=0):
    d = f'M{x1} {y1} L{x2} {y2}' if not bend else f'M{x1} {y1} Q{(x1 + x2) / 2 + bend} {(y1 + y2) / 2 + bend} {x2} {y2}'
    body = f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.5" {"stroke-dasharray=\'5 4\'" if dash else ""} marker-end="url(#{marker})"/>'
    if label:
        cx = lx if lx is not None else (x1 + x2) / 2
        cy = ly if ly is not None else (y1 + y2) / 2 - 5
        lines = str(label).split("\n")
        w = max(len(l) for l in lines) * fs * 0.52 + 8
        h = len(lines) * (fs + 3) + 3
        body += f'<rect x="{cx - w / 2}" y="{cy - fs - 1}" width="{w}" height="{h}" rx="3" fill="#ffffff" fill-opacity="0.92"/>'
        body += text(cx, cy, label, fs, "middle", INK)
    return body


def pill(x, y, w, h, label, fill=AMBER_L, stroke=AMBER, fs=11):
    return box(x, y, w, h, label, fill, stroke, fs, "600", rx=h / 2)


# ------------------------------------------------------------------ sequence diagram
def sequence(actors, messages, width=640, step=30, top=52, fs=11):
    """actors: [name]; messages: [(from_idx, to_idx, label, kind)] kind: '->' solid, '-->' dashed (reply), 'note' (text over from..to)."""
    n = len(actors)
    gap = width / n
    xs = [gap * (i + 0.5) for i in range(n)]
    h = top + step * (len(messages) + 1) + 10
    body = ""
    for i, a in enumerate(actors):
        body += box(xs[i] - 52, 6, 104, 30, a, GREEN_XL, GREEN, fs, "700")
        body += f'<line x1="{xs[i]}" y1="36" x2="{xs[i]}" y2="{h - 6}" stroke="{LINE}" stroke-width="1.2" stroke-dasharray="3 3"/>'
    y = top + 10
    for m in messages:
        a, b, label, kind = m
        if kind == "note":
            x1, x2 = min(xs[a], xs[b]) - 40, max(xs[a], xs[b]) + 40
            body += f'<rect x="{x1}" y="{y - 14}" width="{x2 - x1}" height="22" rx="5" fill="{AMBER_L}" stroke="{AMBER}"/>' + text((x1 + x2) / 2, y + 1, label, fs - 1)
        else:
            dash = kind == "-->"
            body += arrow(xs[a], y, xs[b], y, "", GREEN if not dash else MUTED, dash, marker="ag" if not dash else "ah")
            body += text((xs[a] + xs[b]) / 2, y - 5, label, fs - 1, "middle", INK)
        y += step
    return svg(width, h, body)


# ------------------------------------------------------------------ state machine (row of boxes + labelled arrows)
def states(nodes, edges, width=640, height=150, fs=11):
    """nodes: {id: (x, y, w, h, label, fill, stroke)}; edges: [(from, to, label, dash, bend)]"""
    body = ""
    anchor = {}
    for k, (x, y, w, h, label, fill, stroke) in nodes.items():
        anchor[k] = (x, y, w, h)
        body += box(x, y, w, h, label, fill, stroke, fs, "700")
    for e in edges:
        a, b, label, dash = e[0], e[1], e[2], e[3]
        bend = e[4] if len(e) > 4 else 0
        ax, ay, aw, ah_ = anchor[a]
        bx, by, bw, bh = anchor[b]
        acx, acy, bcx, bcy = ax + aw / 2, ay + ah_ / 2, bx + bw / 2, by + bh / 2
        if abs(bcx - acx) >= abs(bcy - acy):
            x1 = ax + aw if bcx > acx else ax
            x2 = bx if bcx > acx else bx + bw
            y1, y2 = acy, bcy
        else:
            y1 = ay + ah_ if bcy > acy else ay
            y2 = by if bcy > acy else by + bh
            x1, x2 = acx, bcx
        body += arrow(x1, y1, x2, y2, label, GREEN, dash, 10, bend=bend)
    return svg(width, height, body)


# ------------------------------------------------------------------ charts
def hbar(title, rows, width=640, label_w=170, unit="", colors=None, fmt="{:g}", note="", max_v=None):
    """rows: [(label, value)] or [(label, [v1, v2])] (grouped). Returns svg."""
    colors = colors or [GREEN, AMBER, BLUE, RED]
    multi = isinstance(rows[0][1], (list, tuple))
    k = len(rows[0][1]) if multi else 1
    mx = max_v or max((max(v) if multi else v) for _, v in rows) or 1
    bh = 14 if k > 1 else 18
    rh = k * bh + 12
    h = 30 + len(rows) * rh + 10
    body = text(0, 16, title, 13, "start", INK, "700")
    for i, (lab, v) in enumerate(rows):
        vals = list(v) if multi else [v]
        y = 30 + i * rh
        body += text(label_w - 8, y + (k * bh) / 2 + 4, lab, 11, "end")
        for j, val in enumerate(vals):
            w = max(2, (width - label_w - 70) * (val / mx))
            body += f'<rect x="{label_w}" y="{y + j * bh}" width="{w}" height="{bh - 2}" rx="3" fill="{colors[j % len(colors)]}"/>'
            body += text(label_w + w + 5, y + j * bh + bh - 4, fmt.format(val) + unit, 10, "start", MUTED)
    return svg(width, h + (14 if note else 0), body + (text(0, h + 6, note, 10, "start", MUTED, italic=True) if note else ""))


def vbar(title, labels, series, names, width=640, height=240, colors=None, fmt="{:g}", note=""):
    """Grouped vertical bars. series: [[v for each label] per series]"""
    colors = colors or [GREEN, AMBER, BLUE, RED]
    L, B, T = 46, 40, 30
    ph = height - B - T
    mx = max(max(s) for s in series) * 1.12 or 1
    gw = (width - L - 10) / len(labels)
    bw = min(34, (gw - 14) / len(series))
    body = text(0, 16, title, 13, "start", INK, "700")
    for g in range(5):
        yy = T + ph - ph * g / 4
        body += f'<line x1="{L}" y1="{yy}" x2="{width - 6}" y2="{yy}" stroke="{LINE}" stroke-width="0.8"/>' + text(L - 6, yy + 3, f"{mx * g / 4:.0f}", 9, "end", MUTED)
    for i, lab in enumerate(labels):
        gx = L + gw * i + (gw - bw * len(series)) / 2
        for j, s in enumerate(series):
            hh = ph * s[i] / mx
            body += f'<rect x="{gx + j * bw}" y="{T + ph - hh}" width="{bw - 2}" height="{hh}" rx="2" fill="{colors[j % len(colors)]}"/>'
            body += text(gx + j * bw + bw / 2 - 1, T + ph - hh - 3, fmt.format(s[i]), 8, "middle", MUTED)
        body += text(L + gw * i + gw / 2, height - B + 14, lab, 10)
    lx = L
    for j, nm in enumerate(names):
        body += f'<rect x="{lx}" y="{height - 14}" width="10" height="10" rx="2" fill="{colors[j % len(colors)]}"/>' + text(lx + 14, height - 5, nm, 10, "start")
        lx += 14 + 7 * len(nm) + 22
    return svg(width, height + (12 if note else 0), body + (text(0, height + 8, note, 9, "start", MUTED, italic=True) if note else ""))


def donut(title, parts, width=420, height=190, colors=None):
    import math
    colors = colors or [GREEN, AMBER, BLUE, RED, "#6f8f7a", "#8f5a0b"]
    tot = sum(v for _, v in parts) or 1
    cx, cy, r, r2 = 90, 105, 68, 40
    body = text(0, 16, title, 13, "start", INK, "700")
    a0 = -math.pi / 2
    for i, (lab, v) in enumerate(parts):
        a1 = a0 + 2 * math.pi * v / tot
        large = 1 if a1 - a0 > math.pi else 0
        p = (f"M{cx + r * math.cos(a0)} {cy + r * math.sin(a0)} A{r} {r} 0 {large} 1 {cx + r * math.cos(a1)} {cy + r * math.sin(a1)} "
             f"L{cx + r2 * math.cos(a1)} {cy + r2 * math.sin(a1)} A{r2} {r2} 0 {large} 0 {cx + r2 * math.cos(a0)} {cy + r2 * math.sin(a0)} Z")
        body += f'<path d="{p}" fill="{colors[i % len(colors)]}" stroke="#fff" stroke-width="2"/>'
        body += f'<rect x="190" y="{40 + i * 22}" width="11" height="11" rx="2" fill="{colors[i % len(colors)]}"/>' + text(206, 50 + i * 22, f"{lab}: {v}", 11, "start")
        a0 = a1
    body += text(cx, cy + 5, str(tot), 16, "middle", INK, "700")
    return svg(width, height, body)
