# SPDX-License-Identifier: EUPL-1.2
# © 2025 GROWTH Consortium
import numpy as np
import pandas as pd


def synthetic_market(commodity="olive_oil", days=365, seed=42):
    """Generate synthetic market price data.
    
    Args:
        commodity: Commodity name
        days: Number of days to generate
        seed: Random seed for reproducibility
        
    Returns:
        DataFrame with timestamp, commodity, and price columns
    """
    rng = np.random.default_rng(seed)
    t = np.arange(days)
    trend = 0.001 * t
    season = 0.05 * np.sin(2 * np.pi * t / 90)
    noise = rng.normal(0, 0.02, days)
    price = 3.0 + trend + season + noise
    return pd.DataFrame({
        "ts": pd.date_range("2024-01-01", periods=days, freq="D"),
        "commodity": commodity,
        "price": price
    })


def synthetic_env(days=365, seed=7):
    """Generate synthetic environmental data.
    
    Args:
        days: Number of days to generate
        seed: Random seed for reproducibility
        
    Returns:
        DataFrame with timestamp, drought_index, and soil_degradation columns
    """
    rng = np.random.default_rng(seed)
    drought_idx = np.clip(
        rng.beta(2, 5, days) + 0.2 * np.sin(2 * np.pi * np.arange(days) / 180), 
        0, 1
    )
    soil_deg = np.clip(rng.normal(0.4, 0.1, days), 0, 1)
    return pd.DataFrame({
        "ts": pd.date_range("2024-01-01", periods=days, freq="D"),
        "drought_index": drought_idx,
        "soil_degradation": soil_deg
    })


if __name__ == "__main__":
    m = synthetic_market()
    e = synthetic_env()
    m.to_csv("market_prices.csv", index=False)
    e.to_csv("env_indices.csv", index=False)
    print("Wrote market_prices.csv and env_indices.csv")
