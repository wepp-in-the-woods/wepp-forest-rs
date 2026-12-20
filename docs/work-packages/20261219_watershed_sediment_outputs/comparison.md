# Paired runtime and memory measurements

A is optimized main. B adds the daily channel writer. C also routes hillslope sources and consumes the annual totals with a checksum. D publishes both files. CPU combines user and system time. The nominal deck includes 438,000 channel-days, three years, 1,000 hills and 400 reaches. Each nominal cell summarizes three executions. Differences between medians can be smaller than timing variation. See the [individual timings, CPU components, file sizes and executable hashes](timings.csv). The 50,000-hill, 20,000-reach watershed spans three years. The 1,740-hill, 723-reach archive spans 1980–2025. Each large case uses one full process run per build.

| Watershed | Build | Wall s, median [range] | CPU s | Peak MiB | Wall s / million channel-days |
| --- | --- | ---: | ---: | ---: | ---: |
| Nominal hourly | A | 16.50 [15.56–18.28] | 98.58 [98.17–108.15] | 160.6 [159.6–161.2] | 37.67 |
| Nominal hourly | B | 16.48 [15.98–18.20] | 99.00 [98.86–108.16] | 163.0 [161.2–163.8] | 37.63 |
| Nominal hourly | C | 17.77 [16.88–17.80] | 103.94 [103.91–104.46] | 181.9 [181.4–182.3] | 40.57 |
| Nominal hourly | D | 17.40 [16.46–17.96] | 104.33 [103.89–104.46] | 181.0 [180.2–182.2] | 39.73 |
| Nominal daily | A | 10.38 [9.39–10.43] | 58.36 [57.97–58.40] | 145.4 [144.5–145.6] | 23.70 |
| Nominal daily | B | 10.29 [9.86–10.41] | 57.82 [57.74–58.09] | 147.1 [146.8–147.4] | 23.49 |
| Nominal daily | C | 10.40 [9.53–10.88] | 58.62 [57.82–59.86] | 147.9 [147.3–148.3] | 23.74 |
| Nominal daily | D | 10.19 [9.62–10.89] | 58.71 [58.58–58.76] | 146.7 [146.7–146.8] | 23.26 |
| 50,000 hills | A | 628.46 | 5,894.37 | 4,729.4 | 28.70 |
| 50,000 hills | D | 725.42 | 7,088.37 | 6,046.5 | 33.12 |
| 46 years | A | 624.57 | 7,121.59 | 1,194.0 | 51.41 |
| 46 years | D | 1166.65 | 10,777.04 | 1,285.5 | 96.04 |

| Watershed | Builds | Wall s | CPU s | Peak MiB |
| --- | --- | ---: | ---: | ---: |
| Nominal hourly | A → D | +0.90 (+5.5%) | +5.75 (+5.8%) | +20.40 (+12.7%) |
| Nominal hourly | A → B | -0.02 (-0.1%) | +0.42 (+0.4%) | +2.32 (+1.4%) |
| Nominal hourly | B → C | +1.29 (+7.8%) | +4.94 (+5.0%) | +18.98 (+11.6%) |
| Nominal hourly | C → D | -0.37 (-2.1%) | +0.39 (+0.4%) | -0.89 (-0.5%) |
| Nominal daily | A → D | -0.19 (-1.8%) | +0.35 (+0.6%) | +1.37 (+0.9%) |
| Nominal daily | A → B | -0.09 (-0.9%) | -0.54 (-0.9%) | +1.74 (+1.2%) |
| Nominal daily | B → C | +0.11 (+1.1%) | +0.80 (+1.4%) | +0.79 (+0.5%) |
| Nominal daily | C → D | -0.21 (-2.0%) | +0.09 (+0.2%) | -1.16 (-0.8%) |
| 50,000 hills | A → D | +96.96 (+15.4%) | +1,194.00 (+20.3%) | +1,317.07 (+27.8%) |
| 46 years | A → D | +542.08 (+86.8%) | +3,655.45 (+51.3%) | +91.48 (+7.7%) |
