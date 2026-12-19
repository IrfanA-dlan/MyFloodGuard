"""Service layer: FIS metadata, cached surfaces and historical backtest data.

Data access goes through this package so a future live-fetching provider
(for example Open-Meteo / JPS clients) can be added behind the same API
without changing the frontend.
"""
