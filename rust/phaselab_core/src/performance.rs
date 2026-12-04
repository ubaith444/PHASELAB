//! Performance-critical utilities and benchmarking helpers.

/// Returns the crate target pointer width in bits.
pub fn pointer_width_bits() -> usize {
    std::mem::size_of::<usize>() * 8
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_pointer_width() {
        assert!(pointer_width_bits() >= 32);
    }
}
