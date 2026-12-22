# Fixed snow albedo

Verified locally on December 21 PST against main cad39231. The [optional TOML key](../../run-files/v1/README.md) scales only solar melt as documented in Forest melt.for. The bounds represent no reflection and total reflection. Both roles use the same winter calculation. Existing pass files remain independent of watershed settings.

Cargo workspace tests passed (616 tests). The public reader tests cover both roles, omitted and invalid fractions. The winter test separates other heat sources from a known daily solar input with a ripe pack.

Rebuilt the parent and candidate in release mode. Converted openWEPP 6a5da664 fixture tests/fixtures/snotel_observed/snotel_mica_creek_st_joe_id/p1.run and replayed all 14,245 days from 1986. The parent, omitted and explicit 0.50 H.wat.parquet SHA-256 all equal 973dcd1588da73e3eceefa89af3c94e77be996a71a7aee49927d6748327c7fc9. At 0.70 the largest increase in daily SWE was 86.226 mm on day 155 of 2002 and the mean increase was 3.733 mm. No release published.
