import cv2
import numpy as np

def detect_holes(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    lower_red_1 = np.array([0, 80, 40])
    upper_red_1 = np.array([12, 255, 255])

    lower_red_2 = np.array([168, 80, 40])
    upper_red_2 = np.array([180, 255, 255])

    mask_1 = cv2.inRange(hsv, lower_red_1, upper_red_1)
    mask_2 = cv2.inRange(hsv, lower_red_2, upper_red_2)

    mask = cv2.bitwise_or(mask_1, mask_2)

    kernel = np.ones((2, 2), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        mask,
        connectivity=8
    )

    min_area = 3
    max_area = 500

    holes = []

    for label_id in range(1, num_labels):
        area = int(stats[label_id, cv2.CC_STAT_AREA])

        if area < min_area or area > max_area:
            continue

        x, y = centroids[label_id]

        left, top, width, height = stats[label_id, :4]
        ys, xs = np.where(labels[top:top+height, left:left+width] == label_id)
        xs += left
        ys += top
        points = np.column_stack((xs, ys)).astype(np.float32)

        _, radius_enclose = cv2.minEnclosingCircle(points)
        radius_area = np.sqrt(area / np.pi)

        holes.append({
            "x": float(x),
            "y": float(y),
            "area": area,
            "radius_area": float(radius_area),
            "radius_enclose": float(radius_enclose)
        })

    return holes, mask


PAIRS = [(442, 443), (444, 443), (444, 445), (447, 448)]


def landmarks(roi, mask):
    h, w = roi.shape
    # Central profile avoids the taper and both projecting flanges.
    core = roi[:, w // 3:2 * w // 3].mean(axis=1)
    inside = core < 140
    top, bottom = np.flatnonzero(inside)[[0, -1]]
    width = mask.sum(axis=1) / (255 * w)
    # Search for the lower dark seam independently of the nominal dimension.
    lo, hi = int(.78 * h), int(.97 * h)
    drop = core[:-1] - core[1:]
    seam = lo + int(drop[lo:hi].argmax()) + 1
    if drop[seam - 1] < 3:
        raise ValueError("weak seam")
    flange = np.flatnonzero(width > .94)
    start, end = flange[[0, -1]]
    neck = np.flatnonzero((np.arange(h) > end) & (width < .79))[0]
    second = np.flatnonzero((np.arange(h) > neck) & (width > .84))
    if not len(second) or not top < start < end < second[0] < seam < bottom:
        raise ValueError("invalid flange order")
    return {444: top, 443: bottom + 1, 442: seam, 445: start, 447: neck, 448: second[0]}
