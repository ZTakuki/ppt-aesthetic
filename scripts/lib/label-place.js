/**
 * Collision-aware label placement.
 *
 * A label is not "placed" when its anchor point is chosen — it is placed when
 * the *box* does not sit on a line, a bar or another label. This helper tries
 * the four natural offsets around an anchor, scores each candidate by how much
 * it overlaps the obstacles, and falls back to the least-bad one.
 *
 * Obstacles are either rects ({x,y,w,h}) or segments ({x1,y1,x2,y2}) — the
 * segment form is what lets a label avoid a route line instead of merely
 * avoiding other text.
 */

const DEFAULT_GAP = 0.18;

function rectOf(cx, cy, w, h, dx, dy) {
  return { x: cx + dx - w / 2, y: cy + dy - h / 2, w, h };
}

function rectsOverlap(a, b) {
  const x = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x));
  const y = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
  return x * y;
}

function pointInRect(px, py, r, pad = 0) {
  return px >= r.x - pad && px <= r.x + r.w + pad && py >= r.y - pad && py <= r.y + r.h + pad;
}

function segmentHitsRect(seg, r, pad = 0) {
  const steps = 24;
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    const px = seg.x1 + (seg.x2 - seg.x1) * t;
    const py = seg.y1 + (seg.y2 - seg.y1) * t;
    if (pointInRect(px, py, r, pad)) return true;
  }
  return false;
}

/**
 * @param {object} opts
 * @param {number} opts.cx        anchor x (inches)
 * @param {number} opts.cy        anchor y (inches)
 * @param {number} opts.w         label width
 * @param {number} opts.h         label height
 * @param {object} opts.bounds    {x,y,w,h} field the label must stay inside
 * @param {Array}  opts.obstacles rects and/or segments to avoid
 * @param {Array}  [opts.offsets] candidate [dx,dy] pairs; default 4-way
 * @param {number} [opts.gap]
 * @returns {{x:number,y:number,score:number,offset:[number,number]}}
 */
function placeBox(opts) {
  const { cx, cy, w, h, bounds, obstacles = [], gap = DEFAULT_GAP } = opts;
  const offsets = opts.offsets || [
    [0, -(h / 2 + gap)],
    [0, h / 2 + gap],
    [-(w / 2 + gap), 0],
    [w / 2 + gap, 0],
    [0, -(h + gap * 1.6)],
    [0, h + gap * 1.6],
  ];
  let best = null;
  for (const [dx, dy] of offsets) {
    const r = rectOf(cx, cy, w, h, dx, dy);
    let score = 0;
    if (bounds) {
      const ox = Math.max(0, bounds.x - r.x) + Math.max(0, r.x + r.w - (bounds.x + bounds.w));
      const oy = Math.max(0, bounds.y - r.y) + Math.max(0, r.y + r.h - (bounds.y + bounds.h));
      score += (ox + oy) * 50;
    }
    for (const ob of obstacles) {
      if (ob.x !== undefined && ob.w !== undefined) {
        score += rectsOverlap(r, ob) * 12;
      } else if (ob.x1 !== undefined) {
        score += segmentHitsRect(ob, r, 0.04) ? 6 : 0;
      }
    }
    score += Math.abs(dx) * 0.05 + Math.abs(dy) * 0.05;
    if (!best || score < best.score) best = { x: r.x, y: r.y, score, offset: [dx, dy] };
  }
  return best;
}

module.exports = { placeBox, rectsOverlap, segmentHitsRect };
