# Market Making Algorithm

**Python · pandas · NumPy · Matplotlib**

Can inventory-aware quoting reduce exposure? Two unit-quote policies - fixed
quotes one tick either side of mid, and an inventory-aware variant that backs
away on the side that would add exposure - replay identical synthetic flow,
price shocks and fill random numbers, so the comparison is paired path by path.

This is an AI-assisted educational reference implementation: an event simulator
with stated assumptions, not a trading system. No exchange data, broker
connection, live performance or competition entry is involved.

## Key finding

Across 100 additional synthetic paths, inventory-aware quotes reduced mean
absolute inventory from **5.72 to 2.70 units**. Doubling fees reversed the sign
of average P&L. These simulations support a comparison of inventory policies
under stated assumptions; they provide no evidence of real-market profitability.

## Method

- Quote one unit, one tick either side of the last mid. Both policies turn off
  a side at the +/-10 inventory cap. The inventory-aware policy adds one tick
  of distance per three inventory units to the side that would add exposure
  (a teaching heuristic, not a reproduction of Avellaneda and Stoikov).
- An incoming buyer can lift the ask and an incoming seller can hit the bid.
  Fill probability is 0.52 at the nearest quote, decaying by exp(-0.95) per
  extra tick. One pre-generated uniform draw per event is shared by both
  policies.
- Each path replays the final 4,800 observations of a 24,000-event synthetic
  stream, with the first setting the initial mid. Cash and signed inventory are
  marked after every event. Trading costs are 0.05 ticks per unit, with
  terminal flattening at a one-tick penalty plus fees. The replay CSVs end
  **before** flattening; net ticks include the final cost and drawdown includes
  the final mark.
- No predictive input is used, isolating the quoting rule.

## Results

Over 20 paired seeds (42-61), mean absolute inventory fell from **5.82 to 2.70
units**, while average fills fell from 2,231 to 1,979. Average terminal P&L
was **-541.73 vs +26.43 ticks**; the inventory-aware policy still lost money on
8 of 20 paths. Ledgers: [outputs/fixed.csv](outputs/fixed.csv) and
[outputs/skewed.csv](outputs/skewed.csv); all paths in
[outputs/paired_paths.csv](outputs/paired_paths.csv).

## Robustness: fees and more paths

Repricing is exact in this simulation because orders and fills do not depend on
the fee parameter; the fee increase is charged on unit fills **plus** the
absolute final position, and a regression test compares this with a full
re-run at the higher fee.

| Seeds | Policy | Mean absolute units | Fee per unit | Mean net ticks | Losing runs |
|---|---|---:|---:|---:|---:|
| 42-61 | Fixed | 5.82 | 0.05 | -541.73 | 17/20 |
| 42-61 | Inventory-aware | 2.70 | 0.05 | +26.43 | 8/20 |
| 42-61 | Inventory-aware | 2.70 | 0.10 | -72.65 | 11/20 |
| 100-199 | Fixed | 5.72 | 0.05 | -429.31 | 82/100 |
| 100-199 | Inventory-aware | 2.70 | 0.05 | +32.86 | 50/100 |
| 100-199 | Inventory-aware | 2.70 | 0.10 | -66.43 | 66/100 |

The additional 100 inventory-aware runs have a P&L standard deviation of
231.71 ticks at the lower fee; the sample mean alone conceals this dispersion.
Absolute inventory measures position size, not every kind of risk. Source:
[outputs/fee_stress.csv](outputs/fee_stress.csv) and
[outputs/extra_paths.csv](outputs/extra_paths.csv).

## Limitations

The assumed fill curve, exogenous price impact and absence of a queue or
latency model make P&L particularly sensitive to assumptions. Historical
execution would require a calibrated fill model, synchronized quotes, queue
rules and latency. Parameters are in tick units.

## Reproduce

Use Python 3.12. From this directory, in a fresh virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.
`run.py` refreshes `outputs/` (CSVs, `result.png`, and `environment.json`). The
figure is regenerated locally rather than checked in.

## Suggested extension

Make the fill model sensitive to queue depth and compare at several fee levels.
