"""Synthetic trade tape shared by the order-flow and market-making studies."""
import numpy as np
import pandas as pd


def synthetic_tape(n=24000, seed=42, linked=True):
    """Each event: aggressor trades, then the reference mid moves one tick.
    Persistent hidden buy/sell pressure creates structure ON PURPOSE.
    No future event is observable by the strategies. queue_u is for fills only.
    """
    rng = np.random.default_rng(seed)
    hidden = np.cumprod(np.where(rng.random(n) < .065, -1, 1))
    side = hidden * np.where(rng.random(n) < .72, 1, -1)
    size = rng.integers(1, 11, n)
    move = side * np.where(rng.random(n) < (.76 if linked else .5), 1, -1)
    return pd.DataFrame({"side":side, "size":size, "mid":10000+move.cumsum(),
                         "queue_u":rng.random(n)})

