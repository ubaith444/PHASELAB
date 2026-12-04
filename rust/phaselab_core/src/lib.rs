use numpy::{PyArray1, PyArray2, PyReadonlyArray1, PyReadonlyArray2, PyUntypedArrayMethods};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

pub mod geometry;
pub mod performance;
pub mod tracking;

#[pyfunction]
fn core_version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

#[pyfunction]
fn pairwise_iou<'py>(
    py: Python<'py>,
    boxes_a: PyReadonlyArray2<'py, f64>,
    boxes_b: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let shape_a = boxes_a.shape();
    let shape_b = boxes_b.shape();
    if shape_a[1] != 4 || shape_b[1] != 4 {
        return Err(PyValueError::new_err("boxes_a and boxes_b must have shape (N, 4) and (M, 4)"));
    }
    let n = shape_a[0];
    let m = shape_b[0];
    let slice_a = boxes_a.as_slice().map_err(|_| PyValueError::new_err("boxes_a must be contiguous"))?;
    let slice_b = boxes_b.as_slice().map_err(|_| PyValueError::new_err("boxes_b must be contiguous"))?;

    let out_vec = py.allow_threads(|| {
        let mut out = vec![0.0_f64; n * m];
        geometry::pairwise_iou_slice(slice_a, n, slice_b, m, &mut out);
        out
    });

    PyArray2::from_vec2_bound(
        py,
        &out_vec.chunks(m.max(1)).map(|c| c.to_vec()).collect::<Vec<_>>(),
    )
    .map_err(|e| PyValueError::new_err(format!("Failed to build output array: {e}")))
}

#[pyfunction]
fn nms<'py>(
    py: Python<'py>,
    boxes: PyReadonlyArray2<'py, f64>,
    scores: PyReadonlyArray1<'py, f64>,
    iou_threshold: f64,
) -> PyResult<Bound<'py, PyArray1<usize>>> {
    let shape_b = boxes.shape();
    if shape_b[1] != 4 {
        return Err(PyValueError::new_err("boxes must have shape (N, 4)"));
    }
    if shape_b[0] != scores.shape()[0] {
        return Err(PyValueError::new_err("boxes and scores must have the same length"));
    }
    let slice_b = boxes.as_slice().map_err(|_| PyValueError::new_err("boxes must be contiguous"))?;
    let slice_s = scores.as_slice().map_err(|_| PyValueError::new_err("scores must be contiguous"))?;

    let keep = py.allow_threads(|| geometry::nms_slice(slice_b, slice_s, iou_threshold));
    Ok(PyArray1::from_vec_bound(py, keep))
}

#[pyfunction]
fn batch_homography_transform<'py>(
    py: Python<'py>,
    points: PyReadonlyArray2<'py, f64>,
    homography: PyReadonlyArray2<'py, f64>,
) -> PyResult<Bound<'py, PyArray2<f64>>> {
    let sp = points.shape();
    let sh = homography.shape();
    if sp[1] != 2 || sh[0] != 3 || sh[1] != 3 {
        return Err(PyValueError::new_err("Expected points (N, 2) and homography (3, 3)"));
    }
    let n = sp[0];
    let slice_p = points.as_slice().map_err(|_| PyValueError::new_err("points must be contiguous"))?;
    let slice_h = homography.as_slice().map_err(|_| PyValueError::new_err("homography must be contiguous"))?;
    let h_arr: [f64; 9] = slice_h.try_into().map_err(|_| PyValueError::new_err("homography must have 9 elements"))?;

    let out_vec = py.allow_threads(|| {
        let mut out = vec![0.0_f64; n * 2];
        geometry::batch_homography_slice(slice_p, n, &h_arr, &mut out);
        out
    });

    PyArray2::from_vec2_bound(
        py,
        &out_vec.chunks(2).map(|c| c.to_vec()).collect::<Vec<_>>(),
    )
    .map_err(|e| PyValueError::new_err(format!("Failed to build output array: {e}")))
}

#[pymodule]
fn phaselab_core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(core_version, m)?)?;
    m.add_function(wrap_pyfunction!(pairwise_iou, m)?)?;
    m.add_function(wrap_pyfunction!(nms, m)?)?;
    m.add_function(wrap_pyfunction!(batch_homography_transform, m)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_core_version_non_empty() {
        assert!(!core_version().is_empty());
    }
}
