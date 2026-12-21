"""FlockSense: weekly broiler records to metrics, benchmarks, forecasts and alerts.

The package is split into small modules with one job each:

- ``schemas``:     pydantic row models and human-readable input validation
- ``dataset``:     loading validated CSVs into ``FlockData`` objects
- ``config``:      typed access to ``config.yaml``
- ``metrics``:     performance metrics (livability, FCR, ADG, EPEF, ...)
- ``standards``:   breed growth standards and PCHIP interpolation
- ``growth``:      the Gompertz growth curve and its fitting
- ``predict``:     sale-weight forecasts behind one interface
- ``alerts``:      rule-based, explainable early warnings
- ``validate``:    leave-future-out backtest
- ``synthetic``:   reproducible synthetic flocks (tests and demo only)
- ``report``:      one-page flock report (CSV and PDF)
"""

__version__ = "0.1.0"
