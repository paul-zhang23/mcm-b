# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Mathematical Contest in Modeling (MCM) Python simulation comparing three lunar cargo transport scenarios:
- **Scenario A**: Space Elevator with 3 Galactic Harbours
- **Scenario B**: Traditional Rockets with 10 launch sites
- **Scenario C**: Hybrid system (elevator + rockets)

Goal: Transport 100 million tons to the Moon starting from 2050.

## Running the Code

```bash
# Run full simulation and generate all plots
python main.py

# Output: 12 PNG files in outputs/ directory
```

No build step, test suite, or package manager is used. Dependencies are standard scientific Python libraries.

## Architecture

### Configuration (`config.py`)
Centralized configuration using frozen dataclasses:
- `ScenarioAConfig`: Space elevator parameters (capacity growth, costs, 3-port weights)
- `ScenarioBConfig`: Rocket parameters (launch sites, payload, costs)
- `SimulationConfig`: Global settings (start_year=2050, target=100M tons)

Key parameters use Logistic growth curves for capacity modeling and exponential decay for OPEX reduction over time.

### Core Models (`models.py`)
Three system classes with consistent interfaces:
- `ElevatorSystem`: Capacity via Logistic or linear growth, 3-port allocation, lift+transfer costs
- `RocketSystem`: Capacity via launch frequency × payload, site-based costing
- `HybridSystem`: Pluggable allocation strategy, delegates to elevator/rocket subsystems

All models implement: `get_capacity(year)`, `calculate_opex(year, mass)`, `calculate_tco(year, mass)`, `opex_breakdown(year, mass)`

### Simulation Flow (`simulation.py`)
`run_simulation(config)` runs all three scenarios year-by-year until target reached or max_years=500. Returns a pandas DataFrame with columns: Year, Scenario, Annual_Mass, Cumulative_Mass, OPEX, TCO, Capacity, plus OPEX breakdown columns.

### Analysis Modules
- `analysis.py`: Port allocation breakdown (Scenario A) and uncertainty analysis (Scenario B payload/sites)
- `optimization.py`: Pareto frontier analysis scanning rocket intensity (0.0-1.0) for time-cost tradeoffs
- `robustness.py`: Sensitivity analysis (one-at-a-time) and Monte Carlo simulation with ±15% parameter variation

### Visualization (`visualize.py`)
12 plotting functions using matplotlib/seaborn. All functions accept optional `ax` parameter for subplot composition. Plots use colorblind-friendly palettes and consistent styling via `_ensure_style()`.

### Entry Point (`main.py`)
`main()` orchestrates the full pipeline:
1. Run base simulation
2. Run analyses (ports, uncertainty, Pareto, sensitivity, Monte Carlo)
3. Generate all plots and save to `outputs/`

## Key Design Patterns

**Strategy Pattern**: Hybrid allocation uses injectable strategy functions with signature `(year, demand, elevator_cap, rocket_cap) -> (elevator_mass, rocket_mass)`

**Knee Point Selection**: `_select_recommended_intensity()` in `main.py` uses normalized distance-to-line method to find the Pareto frontier point with best time-cost tradeoff.

**Immutability**: All config dataclasses are frozen; parameter variations use `dataclasses.replace()`.

## Data Conventions

- Mass: tons
- Cost: USD (raw floats, formatted as $X.XB or $X.XT in plots)
- Years: absolute years (e.g., 2050, 2051)
- DataFrames: Usually indexed by Year for time-series plots
