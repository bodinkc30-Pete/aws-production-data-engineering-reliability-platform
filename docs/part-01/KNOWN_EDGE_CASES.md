# Part 1 Known Edge Cases

The source layer preserves NULL/missing, empty string, whitespace-only, legitimate zero, UNKNOWN, NOT_APPLICABLE, NOT_COLLECTED, SOURCE_DELAYED, INVALID, REDACTED, ESTIMATED and SYNTHETIC states.

The 15 mandatory failure fixtures cover missing critical values, parse-to-NULL, missing columns, late data, replay duplicates, reference gaps, equal-row-count missingness mismatch, rate spikes and estimated-as-actual governance failure.

Canonical invariants: Observed ≠ Estimated; Missing ≠ Zero; Unknown ≠ False; Empty String ≠ NULL; Not Applicable ≠ Missing Error; Invalid ≠ Missing; Redacted ≠ Unknown; Synthetic ≠ Real; Technical SUCCESS ≠ Data SUCCESS.
