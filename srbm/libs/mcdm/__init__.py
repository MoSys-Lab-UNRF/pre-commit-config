# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Multi-Criteria Decision Making (MCDM) library for SRBM.

This module provides implementations of various MCDM methods including:
- Analytic Hierarchy Process (AHP)
- Technique for Order Preference by Similarity to Ideal Solution (TOPSIS)
- Utility functions for pairwise comparisons and consistency checks
"""

from .ahp import AHPProcessor, PairwiseMatrix, ConsistencyChecker
from .topsis import TOPSISProcessor, NormalizationMethod
from .base import MCDMProcessor, Criteria, Alternative, WeightSet

__version__ = "1.0.0"
__all__ = [
    "AHPProcessor",
    "PairwiseMatrix", 
    "ConsistencyChecker",
    "TOPSISProcessor",
    "NormalizationMethod",
    "MCDMProcessor",
    "Criteria",
    "Alternative",
    "WeightSet",
]
