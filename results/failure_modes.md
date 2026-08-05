# Failure Mode Testing

## Scenario: Flat Terrain (Ocean)
- **Expected behaviour**: The system should not crash. It should report low/no NCC confidence due to zero variance and continue using INS prediction.
- **Observed behaviour**: Crashed with exception: observed_patch has near-zero variance — cannot compute NCC (flat patch with no terrain features).
- **Failure reason**: NCC requires variance in the patch to compute correlation. Flat terrain has zero variance.
- **Recovery behaviour**: The `compute_ncc` function handles this gracefully or returns empty candidates. The Kalman filter predict step continues unaffected since no measurement update occurs.
- **Recommendations**: In production, implement a pre-check on patch variance. If variance < epsilon, skip NCC and rely purely on INS to save compute cycles.
