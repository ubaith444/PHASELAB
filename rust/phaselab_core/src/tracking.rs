//! Tracking primitives for multi-object association.

/// Placeholder track identifier type.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct TrackId(pub u64);

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_track_id_equality() {
        assert_eq!(TrackId(1), TrackId(1));
        assert_ne!(TrackId(1), TrackId(2));
    }
}
