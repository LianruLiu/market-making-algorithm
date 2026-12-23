"""Unit quotes, bounded position, stochastic fills and terminal flattening."""
import pandas as pd
import numpy as np


def _check_limit(limit):
    if isinstance(limit, bool) or not isinstance(limit, (int, np.integer)) or limit < 1:
        raise ValueError("Limit must be a positive whole number of units")


def quote(mid, position, limit=10, skew=1):
    """One unit on either side. Back away on the inventory-increasing side."""
    _check_limit(limit)
    if not isinstance(position, (int, np.integer)) or abs(position) > limit or not np.isfinite(skew) or skew < 0:
        raise ValueError("Invalid inventory or skew")
    penalty = int(np.floor(skew*abs(position)/3))
    bid = mid-1-(penalty if position > 0 else 0) if position < limit else None
    ask = mid+1+(penalty if position < 0 else 0) if position > -limit else None
    return bid, ask


def make_market(tape, limit=10, skew=1, fee=.05, touch_prob=.52):
    """External mid and trade stream never respond to our own unit orders.
    A simulated aggressor can reach deeper levels with decreasing probability.
    """
    _check_limit(limit)
    if len(tape) < 2 or not tape.side.isin([-1, 1]).all() or not tape.queue_u.between(0,1).all():
        raise ValueError("Supply at least two simulated events with valid signs and fill draws")
    if not 0 <= touch_prob <= 1 or not np.isfinite(fee) or fee < 0:
        raise ValueError("Check fee and fill probability")
    position, cash, rec = 0, 0., []
    mid = tape.mid.iloc[0]
    for event in tape.iloc[1:].itertuples():
        bid, ask = quote(mid, position, limit, skew)
        price = ask if event.side == 1 else bid
        fill, paid = 0, 0.
        if price is not None:
            prob = touch_prob * np.exp(-.95*(abs(price-mid)-1))
            if event.queue_u < prob:
                fill = -event.side
                paid = fee
                cash -= fill*price+paid
                position += fill
        assert abs(position) <= limit
        rec.append([event.Index, mid, bid, ask, event.side, fill, price if fill else np.nan,
                    paid, event.mid, position, cash, cash+position*event.mid])
        mid = event.mid
    hist = pd.DataFrame(rec, columns=["event","pre_mid","bid","ask","aggressor","fill",
                         "fill_price","fee","post_mid","inventory","cash","mtm"])
    # Flatten remaining units at one tick through reference mid plus fees.
    cost = abs(position)*(1+fee)
    net = hist.mtm.iloc[-1] - cost
    path = np.r_[0., hist.mtm, net]
    metrics = dict(fills=int(hist.fill.ne(0).sum()),mean_abs_inventory=hist.inventory.abs().mean(),
                   max_abs_inventory=hist.inventory.abs().max(), time_at_limit=hist.inventory.abs().eq(limit).mean(),
                   end_inventory=position, liquidation_cost=cost, net_ticks=net,
                   drawdown_ticks=(np.maximum.accumulate(path)-path).max())
    return hist, metrics


def fee_stress(paths, old_fee=.05, fees=(.05,.1)):
    """Reprice the same fills. No decision or fill probability depends on fees."""
    result = []
    for _, row in paths.iterrows():
        units = row.fills + abs(row.end_inventory)  # include final liquidation
        for fee in fees:
            if not np.isfinite(fee) or fee < 0:
                raise ValueError("Invalid fee")
            net = row.net_ticks - (fee-old_fee)*units
            result.append([int(row.seed), int(row["skew"]), fee, units, net])
    return pd.DataFrame(result, columns=["seed","skew","fee","charged_units","net_ticks"])
