# MyFloodGuard calibration and testing datasets

The two CSVs pair observed JPS gauge levels with hourly Open-Meteo model precipitation at two Klang Valley stations. A row represents one station and one hour. Timestamps are in Malaysia time (UTC+08:00) and mark the end of the precipitation hour.

| Dataset | Dates in 2026 | Jalan Ang Seng | USJ 1 | Total station-hours | At or above JPS Danger |
| --- | --- | ---: | ---: | ---: | ---: |
| [Calibration](calibration.csv) | 26 June to 25 December | 4,372 | 1,458 | 5,830 | 49 |
| [Held-out testing](testing.csv) | 17 November and 23 December | 15 | 15 | 30 | 8 |

The testing file reserves two high-water windows at both gauges, 17 November 16:00–23:00 and 23 December 08:00–14:00. It contains 16 below-Alert, four Alert, two Warning, and eight Danger readings. This gives a 30-row check of rising and falling water at USJ 1 alongside readings from Jalan Ang Seng. The windows were chosen using gauge readings, so the sample overrepresents elevated water. Use the results as a targeted check of these two windows.

Calibration contains every other row from the previous split, including hours adjacent to the two testing windows. When tuning rules, skip calibration rows within 12 hours before and after either window. This keeps the rolling rainfall inputs from overlapping the testing windows and reduces the influence of nearby readings from the same event.

Both JPS source tables cover 26 June through 25 December. Jalan Ang Seng had two blank readings. The USJ 1 source had 2,916 blank hours, with the first available reading at 15:00 on 14 October. The raw files retain blank gauge values. The matched CSVs omit these hours. This leaves less USJ 1 coverage in the calibration period.

## Columns

| Column | Meaning |
| --- | --- |
| `timestamp` | ISO 8601 in Malaysia time |
| `rainfall_intensity` | Open-Meteo total precipitation in the hour ending at the timestamp (mm/h) |
| `cumulative_rain` | Total precipitation over that hour and the two previous hours (mm) |
| `water_level` | Percentage of the JPS Normal-to-Danger span, clipped to 0–120 |
| `water_level_m` | Original JPS gauge reading (m) |
| `jps_report_id` | Station selector ID in the JPS time-series report |
| `station_name` | JPS station name |

The first four columns match MyFloodGuard's backtest schema. Filter by `jps_report_id` to plot or replay one station at a time. Both stations can have a reading at the same timestamp.

The selected Open-Meteo grids had zero model snowfall over the collection. Total precipitation therefore includes liquid rain and showers. The JPS Normal-to-Danger percentage is calculated as `100 × (reading − Normal) / (Danger − Normal)`. The published station thresholds at collection were applied to the series.

| Station | JPS report ID | Normal (m) | Alert (m) | Warning (m) | Danger (m) | Open-Meteo grid center |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Sg. Klang di Jalan Ang Seng (F2) | 26350 | 21.00 | 23.50 | 24.50 | 25.60 | 3.1282952, 101.68548 |
| Sg. Klang di USJ 1 (F2) | 27877 | 7.02 | 12.00 | 13.00 | 13.50 | 3.0579963, 101.60354 |

Jalan Ang Seng peaked at 23.14 m and stayed below Alert. USJ 1 peaked at 15.89 m in calibration and 16.22 m in testing. The Danger counts describe gauge threshold crossings. Independent records of when and where flooding occurred would be needed to measure flood-detection accuracy.

## Sources and extracts

- JPS used the Raw Water Level report at a 60-minute frequency. The public report date selector allowed a six-month span when collected on 25 December 2026. [Jalan Ang Seng extract](../raw/jps-jalan-ang-seng-2026-jun-dec-hourly.csv) · [USJ 1 extract](../raw/jps-usj-1-2026-jun-dec-hourly.csv) · [JPS time-series report](https://publicinfobanjir.water.gov.my/laporan-harian/?lang=en)
- Jalan Ang Seng thresholds and station code 0232131WL came from the Bukit Bintang district table. USJ 1 thresholds came from the Selangor station table. [JPS Kuala Lumpur Water Level](https://infobanjirjpskl.water.gov.my/WaterLevel/District/7) · [JPS Selangor Water Level](https://publicinfobanjir.water.gov.my/aras-air/data-paras-air/?lang=en&state=SEL)
- Open-Meteo Historical Forecast API, 25 June to 25 December, including an extra day to calculate the first three-hour total. The Kuala Lumpur request used the project reference point (3.1412, 101.6865). The USJ 1 request used the USJ 1 locality reference point (3.0568, 101.6099) from the JPS flood report. [Kuala Lumpur extract](../raw/open-meteo-kl-2026-jun-dec-hourly.csv) · [USJ 1 extract](../raw/open-meteo-usj-1-2026-jun-dec-hourly.csv) · [Kuala Lumpur API request](https://historical-forecast-api.open-meteo.com/v1/forecast?latitude=3.1412&longitude=101.6865&hourly=precipitation,rain,showers,snowfall&timezone=Asia%2FKuala_Lumpur&start_date=2026-06-25&end_date=2026-12-25) · [USJ 1 API request](https://historical-forecast-api.open-meteo.com/v1/forecast?latitude=3.0568&longitude=101.6099&hourly=precipitation,snowfall&timezone=Asia%2FKuala_Lumpur&start_date=2026-06-25&end_date=2026-12-25) · [JPS flood report](https://jps.perak.gov.my/images/pdffiles/penerbitan/LBT_2022.pdf#page=179)
