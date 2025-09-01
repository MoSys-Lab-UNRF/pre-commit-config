# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Utility functions for Variational Mode Decomposition (VMD).

This module provides utility functions for VMD analysis including:
- Deterministic signal generation
- Mode analysis and visualization
- Signal processing helpers
- Performance metrics
"""

import logging
from typing import List, Optional, Tuple, Union
from uuid import uuid4

import numpy as np
from pydantic import BaseModel, Field

from .vmd import VMDConfig, VMDResult, StoppingCriteria

logger = logging.getLogger(__name__)


class ModeAnalysis(BaseModel):
    """Analysis results for a VMD mode."""
    
    mode_index: int = Field(description="Mode index")
    frequency: float = Field(description="Mode frequency")
    energy_ratio: float = Field(description="Energy ratio")
    bandwidth: float = Field(description="Spectral bandwidth")
    center_frequency: float = Field(description="Center frequency")
    quality_factor: float = Field(description="Quality factor")
    
    class Config:
        arbitrary_types_allowed = True


class VMDUtils:
    """Utility class for VMD operations."""
    
    @staticmethod
    def generate_test_signal(
        length: int = 1000,
        frequencies: List[float] = [1.0, 5.0, 10.0],
        amplitudes: List[float] = [1.0, 0.5, 0.3],
        noise_level: float = 0.1,
        seed: Optional[int] = None
    ) -> np.ndarray:
        """Generate a deterministic test signal for VMD.
        
        Args:
            length: Signal length
            frequencies: List of frequencies to include
            amplitudes: List of amplitudes for each frequency
            noise_level: Noise level (standard deviation)
            seed: Random seed for reproducibility
            
        Returns:
            Generated test signal
        """
        if seed is not None:
            np.random.seed(seed)
        
        t = np.linspace(0, 2 * np.pi, length)
        signal = np.zeros(length)
        
        # Add sinusoidal components
        for freq, amp in zip(frequencies, amplitudes):
            signal += amp * np.sin(freq * t)
        
        # Add noise
        if noise_level > 0:
            noise = np.random.normal(0, noise_level, length)
            signal += noise
        
        return signal
    
    @staticmethod
    def analyze_modes(vmd_result: VMDResult) -> List[ModeAnalysis]:
        """Analyze extracted modes.
        
        Args:
            vmd_result: VMD decomposition result
            
        Returns:
            List of mode analysis results
        """
        analyses = []
        
        for i in range(vmd_result.modes.shape[0]):
            mode = vmd_result.modes[i]
            frequency = vmd_result.frequencies[i]
            
            # Calculate energy ratio
            total_energy = np.sum(vmd_result.modes ** 2, axis=1)
            energy_ratio = total_energy[i] / np.sum(total_energy)
            
            # Calculate spectral properties
            fft_mode = np.fft.fft(mode)
            freqs = np.fft.fftfreq(len(mode))
            
            # Spectral bandwidth
            power_spectrum = np.abs(fft_mode) ** 2
            center_freq = np.sum(freqs * power_spectrum) / np.sum(power_spectrum)
            bandwidth = np.sqrt(np.sum((freqs - center_freq) ** 2 * power_spectrum) / np.sum(power_spectrum))
            
            # Quality factor
            quality_factor = abs(center_freq) / bandwidth if bandwidth > 0 else 0
            
            analysis = ModeAnalysis(
                mode_index=i,
                frequency=float(frequency),
                energy_ratio=float(energy_ratio),
                bandwidth=float(bandwidth),
                center_frequency=float(center_freq),
                quality_factor=float(quality_factor)
            )
            analyses.append(analysis)
        
        return analyses
    
    @staticmethod
    def find_optimal_modes(
        signal: np.ndarray,
        max_modes: int = 10,
        alpha_range: List[float] = [1000, 2000, 5000],
        seed: Optional[int] = None
    ) -> Tuple[int, float, VMDResult]:
        """Find optimal number of modes and alpha parameter.
        
        Args:
            signal: Input signal
            max_modes: Maximum number of modes to try
            alpha_range: Range of alpha values to test
            seed: Random seed for reproducibility
            
        Returns:
            Tuple of (optimal_k, optimal_alpha, best_result)
        """
        best_result = None
        best_score = float('inf')
        optimal_k = 3
        optimal_alpha = 2000.0
        
        for k in range(2, max_modes + 1):
            for alpha in alpha_range:
                config = VMDConfig(
                    k=k,
                    alpha=alpha,
                    seed=seed,
                    stopping_criteria=StoppingCriteria.CONVERGENCE
                )
                
                processor = VMDProcessor(config)
                result = processor.decompose(signal)
                
                # Calculate score based on reconstruction error and number of modes
                # Penalize too many modes to avoid overfitting
                score = result.final_error + 0.01 * k
                
                if score < best_score:
                    best_score = score
                    best_result = result
                    optimal_k = k
                    optimal_alpha = alpha
        
        return optimal_k, optimal_alpha, best_result
    
    @staticmethod
    def calculate_mode_correlation(modes: np.ndarray) -> np.ndarray:
        """Calculate correlation matrix between modes.
        
        Args:
            modes: Array of modes (k x N)
            
        Returns:
            Correlation matrix (k x k)
        """
        k = modes.shape[0]
        correlation_matrix = np.zeros((k, k))
        
        for i in range(k):
            for j in range(k):
                if i == j:
                    correlation_matrix[i, j] = 1.0
                else:
                    # Calculate correlation coefficient
                    mode_i = modes[i]
                    mode_j = modes[j]
                    
                    # Normalize modes
                    mode_i_norm = (mode_i - np.mean(mode_i)) / np.std(mode_i)
                    mode_j_norm = (mode_j - np.mean(mode_j)) / np.std(mode_j)
                    
                    correlation = np.corrcoef(mode_i_norm, mode_j_norm)[0, 1]
                    correlation_matrix[i, j] = correlation
        
        return correlation_matrix
    
    @staticmethod
    def detect_mode_overlap(
        vmd_result: VMDResult,
        correlation_threshold: float = 0.8
    ) -> List[Tuple[int, int]]:
        """Detect overlapping modes based on correlation.
        
        Args:
            vmd_result: VMD decomposition result
            correlation_threshold: Threshold for overlap detection
            
        Returns:
            List of overlapping mode pairs
        """
        correlation_matrix = VMDUtils.calculate_mode_correlation(vmd_result.modes)
        overlapping_pairs = []
        
        for i in range(correlation_matrix.shape[0]):
            for j in range(i + 1, correlation_matrix.shape[1]):
                if abs(correlation_matrix[i, j]) > correlation_threshold:
                    overlapping_pairs.append((i, j))
        
        return overlapping_pairs
    
    @staticmethod
    def filter_modes_by_frequency(
        vmd_result: VMDResult,
        min_frequency: float = 0.0,
        max_frequency: float = float('inf')
    ) -> List[int]:
        """Filter modes by frequency range.
        
        Args:
            vmd_result: VMD decomposition result
            min_frequency: Minimum frequency threshold
            max_frequency: Maximum frequency threshold
            
        Returns:
            List of mode indices within frequency range
        """
        selected_modes = []
        
        for i, freq in enumerate(vmd_result.frequencies):
            if min_frequency <= freq <= max_frequency:
                selected_modes.append(i)
        
        return selected_modes
    
    @staticmethod
    def filter_modes_by_energy(
        vmd_result: VMDResult,
        min_energy_ratio: float = 0.01
    ) -> List[int]:
        """Filter modes by energy ratio.
        
        Args:
            vmd_result: VMD decomposition result
            min_energy_ratio: Minimum energy ratio threshold
            
        Returns:
            List of mode indices above energy threshold
        """
        energy_ratios = vmd_result.get_energy_ratio()
        selected_modes = []
        
        for i, ratio in enumerate(energy_ratios):
            if ratio >= min_energy_ratio:
                selected_modes.append(i)
        
        return selected_modes
    
    @staticmethod
    def calculate_reconstruction_quality(
        original: np.ndarray,
        reconstructed: np.ndarray
    ) -> dict:
        """Calculate reconstruction quality metrics.
        
        Args:
            original: Original signal
            reconstructed: Reconstructed signal
            
        Returns:
            Dictionary of quality metrics
        """
        # Mean squared error
        mse = np.mean((original - reconstructed) ** 2)
        
        # Root mean squared error
        rmse = np.sqrt(mse)
        
        # Mean absolute error
        mae = np.mean(np.abs(original - reconstructed))
        
        # Signal-to-noise ratio
        signal_power = np.mean(original ** 2)
        noise_power = mse
        snr = 10 * np.log10(signal_power / noise_power) if noise_power > 0 else float('inf')
        
        # Correlation coefficient
        correlation = np.corrcoef(original, reconstructed)[0, 1]
        
        # Normalized root mean squared error
        nrmse = rmse / (np.max(original) - np.min(original))
        
        return {
            "mse": float(mse),
            "rmse": float(rmse),
            "mae": float(mae),
            "snr": float(snr),
            "correlation": float(correlation),
            "nrmse": float(nrmse)
        }
    
    @staticmethod
    def validate_signal(signal: np.ndarray) -> bool:
        """Validate input signal for VMD processing.
        
        Args:
            signal: Input signal
            
        Returns:
            True if signal is valid
        """
        # Check dimensionality
        if signal.ndim != 1:
            logger.error("Signal must be 1-dimensional")
            return False
        
        # Check length
        if len(signal) < 2:
            logger.error("Signal must have at least 2 samples")
            return False
        
        # Check for finite values
        if not np.all(np.isfinite(signal)):
            logger.error("Signal contains non-finite values")
            return False
        
        # Check for constant signal
        if np.std(signal) == 0:
            logger.warning("Signal is constant")
            return False
        
        return True
    
    @staticmethod
    def preprocess_signal(
        signal: np.ndarray,
        detrend: bool = True,
        normalize: bool = True
    ) -> np.ndarray:
        """Preprocess signal for VMD analysis.
        
        Args:
            signal: Input signal
            detrend: Whether to remove linear trend
            normalize: Whether to normalize signal
            
        Returns:
            Preprocessed signal
        """
        processed = signal.copy()
        
        # Remove linear trend
        if detrend:
            x = np.arange(len(processed))
            coeffs = np.polyfit(x, processed, 1)
            trend = np.polyval(coeffs, x)
            processed = processed - trend
        
        # Normalize
        if normalize:
            processed = (processed - np.mean(processed)) / np.std(processed)
        
        return processed
