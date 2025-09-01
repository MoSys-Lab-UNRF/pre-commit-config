# SPDX-License-Identifier: EUPL-1.2
# Copyright © 2025 GROWTH Consortium

"""
Variational Mode Decomposition (VMD) implementation for SRBM.

This module provides the core VMD algorithm for signal decomposition,
including configuration management, stopping criteria, and result handling.
"""

import logging
from enum import Enum
from typing import List, Optional, Tuple, Union
from uuid import uuid4

import numpy as np
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class StoppingCriteria(str, Enum):
    """Stopping criteria for VMD algorithm."""
    CONVERGENCE = "convergence"  # Stop when convergence threshold is met
    MAX_ITERATIONS = "max_iterations"  # Stop after maximum iterations
    RELATIVE_ERROR = "relative_error"  # Stop when relative error is below threshold


class VMDConfig(BaseModel):
    """Configuration for VMD algorithm."""
    
    # Algorithm parameters
    alpha: float = Field(default=2000.0, gt=0, description="Balancing parameter")
    tau: float = Field(default=0.0, description="Time-step parameter")
    k: int = Field(default=3, gt=0, description="Number of modes to extract")
    dc: bool = Field(default=False, description="Include DC component")
    init: int = Field(default=1, description="Initialization method")
    
    # Convergence parameters
    tol: float = Field(default=1e-7, gt=0, description="Convergence tolerance")
    max_iter: int = Field(default=500, gt=0, description="Maximum iterations")
    stopping_criteria: StoppingCriteria = Field(
        default=StoppingCriteria.CONVERGENCE,
        description="Stopping criteria"
    )
    
    # Deterministic behavior
    seed: Optional[int] = Field(default=None, description="Random seed for reproducibility")
    
    # Advanced parameters
    omega_init: Optional[np.ndarray] = Field(default=None, description="Initial frequencies")
    lambda_init: Optional[np.ndarray] = Field(default=None, description="Initial Lagrange multipliers")
    
    @validator('alpha')
    def validate_alpha(cls, v: float) -> float:
        """Validate alpha parameter."""
        if v <= 0:
            raise ValueError("Alpha must be positive")
        return v
    
    @validator('k')
    def validate_k(cls, v: int) -> int:
        """Validate number of modes."""
        if v <= 0:
            raise ValueError("Number of modes must be positive")
        return v
    
    @validator('tol')
    def validate_tol(cls, v: float) -> float:
        """Validate tolerance."""
        if v <= 0:
            raise ValueError("Tolerance must be positive")
        return v
    
    @validator('max_iter')
    def validate_max_iter(cls, v: int) -> int:
        """Validate maximum iterations."""
        if v <= 0:
            raise ValueError("Maximum iterations must be positive")
        return v


class VMDResult(BaseModel):
    """Result of VMD decomposition."""
    
    id: str = Field(default_factory=lambda: f"vmd_{uuid4().hex[:8]}")
    modes: np.ndarray = Field(description="Extracted modes")
    frequencies: np.ndarray = Field(description="Mode frequencies")
    convergence_history: List[float] = Field(description="Convergence history")
    iterations: int = Field(description="Number of iterations performed")
    converged: bool = Field(description="Whether algorithm converged")
    final_error: float = Field(description="Final reconstruction error")
    config: VMDConfig = Field(description="Configuration used")
    
    class Config:
        arbitrary_types_allowed = True
    
    def get_mode(self, index: int) -> np.ndarray:
        """Get a specific mode by index.
        
        Args:
            index: Mode index (0-based)
            
        Returns:
            Mode signal
        """
        if index < 0 or index >= self.modes.shape[0]:
            raise ValueError(f"Invalid mode index: {index}")
        return self.modes[index]
    
    def get_frequency(self, index: int) -> float:
        """Get frequency of a specific mode.
        
        Args:
            index: Mode index (0-based)
            
        Returns:
            Mode frequency
        """
        if index < 0 or index >= self.frequencies.shape[0]:
            raise ValueError(f"Invalid mode index: {index}")
        return float(self.frequencies[index])
    
    def reconstruct_signal(self, mode_indices: Optional[List[int]] = None) -> np.ndarray:
        """Reconstruct signal from selected modes.
        
        Args:
            mode_indices: Indices of modes to include (None for all)
            
        Returns:
            Reconstructed signal
        """
        if mode_indices is None:
            return np.sum(self.modes, axis=0)
        
        selected_modes = [self.modes[i] for i in mode_indices if 0 <= i < self.modes.shape[0]]
        if not selected_modes:
            raise ValueError("No valid mode indices provided")
        
        return np.sum(selected_modes, axis=0)
    
    def get_energy_ratio(self) -> List[float]:
        """Calculate energy ratio for each mode.
        
        Returns:
            List of energy ratios
        """
        total_energy = np.sum(self.modes ** 2, axis=1)
        total_signal_energy = np.sum(total_energy)
        
        if total_signal_energy == 0:
            return [0.0] * len(total_energy)
        
        return [float(energy / total_signal_energy) for energy in total_energy]


class VMDProcessor:
    """Variational Mode Decomposition processor."""
    
    def __init__(self, config: VMDConfig):
        """Initialize VMD processor.
        
        Args:
            config: VMD configuration
        """
        self.config = config
        
        # Set random seed for deterministic behavior
        if config.seed is not None:
            np.random.seed(config.seed)
            logger.info(f"VMD processor initialized with seed: {config.seed}")
    
    def decompose(self, signal: np.ndarray) -> VMDResult:
        """Decompose signal into modes using VMD.
        
        Args:
            signal: Input signal (1D numpy array)
            
        Returns:
            VMD result with extracted modes
        """
        if signal.ndim != 1:
            raise ValueError("Signal must be 1-dimensional")
        
        if len(signal) < 2:
            raise ValueError("Signal must have at least 2 samples")
        
        logger.info(f"Starting VMD decomposition with {self.config.k} modes")
        
        # Initialize variables
        N = len(signal)
        f_mirror = np.concatenate([signal, signal[::-1]])
        f_mirror = f_mirror[:N]
        
        # Frequency domain
        freqs = 2 * np.pi * np.arange(N) / N
        
        # Initialize modes and frequencies
        u_hat = self._initialize_modes(N)
        omega = self._initialize_frequencies(N)
        
        # Initialize Lagrange multipliers
        lambda_hat = np.zeros((self.config.k, N), dtype=complex)
        
        # Convergence tracking
        convergence_history = []
        converged = False
        
        # Main iteration loop
        for iteration in range(self.config.config.max_iter):
            # Update modes
            u_hat = self._update_modes(f_mirror, u_hat, omega, lambda_hat, freqs)
            
            # Update frequencies
            omega = self._update_frequencies(u_hat, freqs)
            
            # Update Lagrange multipliers
            lambda_hat = self._update_lagrange_multipliers(f_mirror, u_hat, lambda_hat)
            
            # Check convergence
            error = self._calculate_error(f_mirror, u_hat)
            convergence_history.append(error)
            
            logger.debug(f"Iteration {iteration + 1}: error = {error:.2e}")
            
            # Check stopping criteria
            if self._should_stop(iteration, error, convergence_history):
                converged = True
                break
        
        # Convert back to time domain
        modes = self._convert_to_time_domain(u_hat)
        
        # Calculate final error
        final_error = self._calculate_reconstruction_error(signal, modes)
        
        logger.info(f"VMD completed after {iteration + 1} iterations")
        logger.info(f"Final error: {final_error:.2e}")
        
        return VMDResult(
            modes=modes,
            frequencies=omega,
            convergence_history=convergence_history,
            iterations=iteration + 1,
            converged=converged,
            final_error=final_error,
            config=self.config
        )
    
    def _initialize_modes(self, N: int) -> np.ndarray:
        """Initialize modes in frequency domain.
        
        Args:
            N: Signal length
            
        Returns:
            Initialized modes
        """
        if self.config.init == 1:
            # Random initialization
            u_hat = np.random.randn(self.config.k, N) + 1j * np.random.randn(self.config.k, N)
        else:
            # Zero initialization
            u_hat = np.zeros((self.config.k, N), dtype=complex)
        
        return u_hat
    
    def _initialize_frequencies(self, N: int) -> np.ndarray:
        """Initialize frequencies.
        
        Args:
            N: Signal length
            
        Returns:
            Initialized frequencies
        """
        if self.config.omega_init is not None:
            return self.config.omega_init.copy()
        
        # Initialize frequencies evenly distributed
        omega = np.linspace(0, np.pi, self.config.k)
        return omega
    
    def _update_modes(self, f: np.ndarray, u_hat: np.ndarray, omega: np.ndarray, 
                     lambda_hat: np.ndarray, freqs: np.ndarray) -> np.ndarray:
        """Update modes in frequency domain.
        
        Args:
            f: Input signal in frequency domain
            u_hat: Current modes
            omega: Current frequencies
            lambda_hat: Lagrange multipliers
            freqs: Frequency array
            
        Returns:
            Updated modes
        """
        f_hat = np.fft.fft(f)
        
        # Calculate denominator
        denom = 1 + 2 * self.config.alpha * (freqs - omega[:, np.newaxis]) ** 2
        
        # Update each mode
        for k in range(self.config.k):
            # Sum of other modes
            sum_other_modes = np.sum(u_hat, axis=0) - u_hat[k]
            
            # Update formula
            u_hat[k] = (f_hat - sum_other_modes + lambda_hat[k] / 2) / denom[k]
        
        return u_hat
    
    def _update_frequencies(self, u_hat: np.ndarray, freqs: np.ndarray) -> np.ndarray:
        """Update frequencies.
        
        Args:
            u_hat: Current modes
            freqs: Frequency array
            
        Returns:
            Updated frequencies
        """
        omega = np.zeros(self.config.k)
        
        for k in range(self.config.k):
            # Calculate weighted average frequency
            numerator = np.sum(freqs * np.abs(u_hat[k]) ** 2)
            denominator = np.sum(np.abs(u_hat[k]) ** 2)
            
            if denominator > 0:
                omega[k] = numerator / denominator
            else:
                omega[k] = 0
        
        return omega
    
    def _update_lagrange_multipliers(self, f: np.ndarray, u_hat: np.ndarray, 
                                   lambda_hat: np.ndarray) -> np.ndarray:
        """Update Lagrange multipliers.
        
        Args:
            f: Input signal
            u_hat: Current modes
            lambda_hat: Current Lagrange multipliers
            
        Returns:
            Updated Lagrange multipliers
        """
        f_hat = np.fft.fft(f)
        residual = f_hat - np.sum(u_hat, axis=0)
        
        lambda_hat += self.config.tau * residual
        
        return lambda_hat
    
    def _calculate_error(self, f: np.ndarray, u_hat: np.ndarray) -> float:
        """Calculate reconstruction error.
        
        Args:
            f: Input signal
            u_hat: Current modes
            
        Returns:
            Reconstruction error
        """
        f_hat = np.fft.fft(f)
        reconstructed = np.sum(u_hat, axis=0)
        
        error = np.mean(np.abs(f_hat - reconstructed) ** 2)
        return float(error)
    
    def _should_stop(self, iteration: int, error: float, 
                    convergence_history: List[float]) -> bool:
        """Check if algorithm should stop.
        
        Args:
            iteration: Current iteration
            error: Current error
            convergence_history: History of errors
            
        Returns:
            True if algorithm should stop
        """
        if self.config.stopping_criteria == StoppingCriteria.MAX_ITERATIONS:
            return iteration >= self.config.max_iter - 1
        
        elif self.config.stopping_criteria == StoppingCriteria.CONVERGENCE:
            if iteration < 2:
                return False
            
            # Check if error is below tolerance
            if error < self.config.tol:
                return True
            
            # Check if error is not decreasing significantly
            if len(convergence_history) >= 3:
                recent_errors = convergence_history[-3:]
                if all(abs(recent_errors[i] - recent_errors[i-1]) < self.config.tol 
                       for i in range(1, len(recent_errors))):
                    return True
        
        elif self.config.stopping_criteria == StoppingCriteria.RELATIVE_ERROR:
            if iteration < 2:
                return False
            
            # Check relative error improvement
            if len(convergence_history) >= 2:
                relative_improvement = abs(convergence_history[-1] - convergence_history[-2]) / convergence_history[-2]
                if relative_improvement < self.config.tol:
                    return True
        
        return False
    
    def _convert_to_time_domain(self, u_hat: np.ndarray) -> np.ndarray:
        """Convert modes from frequency to time domain.
        
        Args:
            u_hat: Modes in frequency domain
            
        Returns:
            Modes in time domain
        """
        modes = np.zeros((self.config.k, u_hat.shape[1]))
        
        for k in range(self.config.k):
            # Take real part and convert to time domain
            mode_freq = np.real(u_hat[k])
            mode_time = np.fft.ifft(mode_freq)
            modes[k] = np.real(mode_time)
        
        return modes
    
    def _calculate_reconstruction_error(self, original: np.ndarray, modes: np.ndarray) -> float:
        """Calculate final reconstruction error.
        
        Args:
            original: Original signal
            modes: Extracted modes
            
        Returns:
            Reconstruction error
        """
        reconstructed = np.sum(modes, axis=0)
        error = np.mean((original - reconstructed) ** 2)
        return float(error)
