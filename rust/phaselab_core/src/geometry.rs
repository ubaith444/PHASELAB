//! Bounding-box geometry, pairwise IoU, and greedy NMS kernels.

/// Compute Intersection-over-Union between two `[x1, y1, x2, y2]` boxes.
#[inline]
pub fn box_iou(a: &[f64; 4], b: &[f64; 4]) -> f64 {
    let x1 = a[0].max(b[0]);
    let y1 = a[1].max(b[1]);
    let x2 = a[2].min(b[2]);
    let y2 = a[3].min(b[3]);

    let iw = (x2 - x1).max(0.0);
    let ih = (y2 - y1).max(0.0);
    let inter = iw * ih;
    if inter <= 0.0 {
        return 0.0;
    }

    let area_a = (a[2] - a[0]).max(0.0) * (a[3] - a[1]).max(0.0);
    let area_b = (b[2] - b[0]).max(0.0) * (b[3] - b[1]).max(0.0);
    let union = area_a + area_b - inter;
    if union <= 0.0 {
        0.0
    } else {
        inter / union
    }
}

/// Compute pairwise IoU matrix for `boxes_a` (N x 4) and `boxes_b` (M x 4) into `out` (N * M).
pub fn pairwise_iou_slice(boxes_a: &[f64], n: usize, boxes_b: &[f64], m: usize, out: &mut [f64]) {
    for i in 0..n {
        let a = [
            boxes_a[i * 4],
            boxes_a[i * 4 + 1],
            boxes_a[i * 4 + 2],
            boxes_a[i * 4 + 3],
        ];
        let row_offset = i * m;
        for j in 0..m {
            let b = [
                boxes_b[j * 4],
                boxes_b[j * 4 + 1],
                boxes_b[j * 4 + 2],
                boxes_b[j * 4 + 3],
            ];
            out[row_offset + j] = box_iou(&a, &b);
        }
    }
}

/// Greedy Non-Maximum Suppression returning kept indices sorted by descending score.
pub fn nms_slice(boxes: &[f64], scores: &[f64], iou_threshold: f64) -> Vec<usize> {
    let n = scores.len();
    if n == 0 {
        return Vec::new();
    }

    let mut order: Vec<usize> = (0..n).collect();
    order.sort_unstable_by(|&i, &j| {
        scores[j]
            .partial_cmp(&scores[i])
            .unwrap_or(std::cmp::Ordering::Equal)
    });

    let mut suppressed = vec![false; n];
    let mut keep = Vec::with_capacity(n);

    for idx_pos in 0..n {
        let i = order[idx_pos];
        if suppressed[i] {
            continue;
        }
        keep.push(i);
        let box_i = [
            boxes[i * 4],
            boxes[i * 4 + 1],
            boxes[i * 4 + 2],
            boxes[i * 4 + 3],
        ];
        for j_pos in (idx_pos + 1)..n {
            let j = order[j_pos];
            if suppressed[j] {
                continue;
            }
            let box_j = [
                boxes[j * 4],
                boxes[j * 4 + 1],
                boxes[j * 4 + 2],
                boxes[j * 4 + 3],
            ];
            if box_iou(&box_i, &box_j) > iou_threshold {
                suppressed[j] = true;
            }
        }
    }

    keep
}

/// Apply 3x3 homography `h` (len 9) to `points` (N x 2) into `out` (N x 2).
pub fn batch_homography_slice(points: &[f64], n: usize, h: &[f64; 9], out: &mut [f64]) {
    for i in 0..n {
        let x = points[i * 2];
        let y = points[i * 2 + 1];
        let w = h[6] * x + h[7] * y + h[8];
        if w.abs() > 1e-9 {
            out[i * 2] = (h[0] * x + h[1] * y + h[2]) / w;
            out[i * 2 + 1] = (h[3] * x + h[4] * y + h[5]) / w;
        } else {
            out[i * 2] = f64::NAN;
            out[i * 2 + 1] = f64::NAN;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_is_finite_point() {
        assert!(0.0_f64.is_finite());
    }

    #[test]
    fn test_box_iou_exact_and_disjoint() {
        let a = [0.0, 0.0, 10.0, 10.0];
        let b = [0.0, 0.0, 10.0, 10.0];
        let c = [20.0, 20.0, 30.0, 30.0];
        assert!((box_iou(&a, &b) - 1.0).abs() < 1e-12);
        assert_eq!(box_iou(&a, &c), 0.0);
    }

    #[test]
    fn test_nms_suppresses_overlapping() {
        let boxes = [
            0.0, 0.0, 10.0, 10.0,
            1.0, 1.0, 11.0, 11.0,
            50.0, 50.0, 60.0, 60.0,
        ];
        let scores = [0.9, 0.8, 0.7];
        let keep = nms_slice(&boxes, &scores, 0.5);
        assert_eq!(keep, vec![0, 2]);
    }
}
