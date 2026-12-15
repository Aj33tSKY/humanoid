"""out/mv/venv/bin/python blender/exploded_label.py : draws titles, part labels and 'goes here' arrows on the exploded views."""
import json, os, sys, cv2, numpy as np
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out', 'print', 'img'); F = cv2.FONT_HERSHEY_SIMPLEX
SRC = (sys.argv[1] if len(sys.argv) > 1 else 'explode') + '.json'
for m in json.load(open(os.path.join(D, SRC))):
    im = cv2.imread(os.path.join(D, m['file'])); H, W = im.shape[:2]; boxes = []
    cv2.putText(im, m['title'], (24, 44), F, 1.0 if len(m['title']) < 60 else 0.7, (30, 30, 30), 2, cv2.LINE_AA)
    for j, (nm, pc) in enumerate(m.get('parts', [])):                   # colour key for the parts in a close-up
        y0 = 70 + j * 30; cv2.rectangle(im, (24, y0), (46, y0 + 20), tuple(int(255 * c) for c in pc[::-1]), -1); cv2.rectangle(im, (24, y0), (46, y0 + 20), (90, 90, 90), 1)
        cv2.putText(im, nm, (54, y0 + 16), F, 0.6, (30, 30, 30), 2, cv2.LINE_AA)
    for g in m['groups']:
        a = (int(g['a'][0] * W), int(g['a'][1] * H)); b = (int(g['b'][0] * W), int(g['b'][1] * H)); col = tuple(int(255 * c * 0.8) for c in g['col'][::-1])
        n = max(2, int(np.hypot(a[0] - b[0], a[1] - b[1]) / 14))
        for k in range(0, n - 1, 2):                                   # dashed line from the part to where it goes
            p = (int(b[0] + (a[0] - b[0]) * k / n), int(b[1] + (a[1] - b[1]) * k / n)); q = (int(b[0] + (a[0] - b[0]) * (k + 1) / n), int(b[1] + (a[1] - b[1]) * (k + 1) / n))
            cv2.line(im, p, q, col, 2, cv2.LINE_AA)
        cv2.circle(im, a, 6, col, -1, cv2.LINE_AA); cv2.circle(im, a, 6, (255, 255, 255), 1, cv2.LINE_AA)
        for a2, b2 in g.get('more', []):                              # the other items of the same kind: line + dot, no label
            p2 = (int(a2[0] * W), int(a2[1] * H)); q2 = (int(b2[0] * W), int(b2[1] * H)); cv2.line(im, p2, q2, col, 1, cv2.LINE_AA); cv2.circle(im, p2, 5, col, -1, cv2.LINE_AA)
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 12: b = (a[0] + 90, a[1] - 60); cv2.line(im, a, b, col, 1, cv2.LINE_AA)
        if not m['labels']: continue
        (tw, th), _ = cv2.getTextSize(g['label'], F, 0.62, 2); d = np.array([b[0] - a[0], b[1] - a[1]], float); d /= max(1.0, np.linalg.norm(d))
        x = int(b[0] + d[0] * 50 - tw / 2); y = int(b[1] + d[1] * 50 + th / 2)
        for _ in range(40):                                            # nudge down until it overlaps no earlier label
            x = min(max(6, x), W - tw - 6); y = min(max(70, y), H - 10)
            if not any(x < X1 and x + tw > X0 and y - th < Y1 and y > Y0 for X0, Y0, X1, Y1 in boxes): break
            y += th + 10
        boxes.append((x - 6, y - th - 6, x + tw + 6, y + 6))
        cv2.rectangle(im, (x - 5, y - th - 5), (x + tw + 5, y + 6), (255, 255, 255), -1); cv2.rectangle(im, (x - 5, y - th - 5), (x + tw + 5, y + 6), col, 2)
        cv2.putText(im, g['label'], (x, y), F, 0.62, (20, 20, 20), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(D, m['file'][:-4] + '.jpg'), im, [cv2.IMWRITE_JPEG_QUALITY, 88])        # the .png stays as the unlabelled render (git-ignored)
print('labelled')
