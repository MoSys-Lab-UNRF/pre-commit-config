# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Variational Mode Decomposition (VMD) library for SRBM.

This module provides VMD functionality for signal decomposition including:
- VMD algorithm implementation
- Mode extraction and analysis
- Stopping criteria and convergence checks
- Deterministic utilities with seed control
"""

from .vmd import VMDProcessor, VMDConfig, VMDResult, StoppingCriteria
from .utils import VMDUtils

__version__ = "1.0.0"
__all__ = [
    "VMDProcessor",
    "VMDConfig", 
    "VMDResult",
    "StoppingCriteria",
    "VMDUtils",
]
