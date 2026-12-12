# Graded fallow contours

The two fallow files in the package differ only in the contour scenario and its yearly reference. The 98.4 scenario specifies a row grade of 0.005 m/m, ridge height of 0.10 m, row length of 20 m, and 1 m row spacing. Both simulations use the same 135.9 × 894 m field, soil, climate and five tillage operations.

A retained row collects from a strip with area equal to row length times spacing. Rust routes runoff and solves rill sediment continuity on the row grade and length. Interrill erosion uses the field grade, and subsurface drainage, water stocks and field export use the original field area. Export from each strip is multiplied by the number of strips contributing to the field.

The applicability test uses a triangular furrow tilted by the field grade, following the geometry of Forest TFAIL. At the lower ridge crest, calculate wetted area A and wetted perimeter P. Bankfull discharge is A × sqrt(8 g S A / (f P)), where S is the along-row grade and f the rill Darcy–Weisbach friction factor. Dividing this discharge by strip area gives the bankfull excess rate. A row as steep as the field, a field as steep as the ridge face, or a storm peak reaching bankfull selects downslope event routing. The test considers storm rainfall or snowmelt excess before the soil balance returns water to the surface. Each event begins with the scheduled geometry. Persistent breaches, intra-event split flow, saturation-driven breach, level basins, dated contour schedules and lateral runon from other OFEs are outside this implementation.

## Reproduction and independent checks

Run after staging the corpus with `replay.py`.

```sh
pkg=docs/work-packages/20261211_agricultural_management
cargo test --locked --lib triangular_furrow_capacity
python3 "$pkg/check_contour.py" /path/to/staged/corpus
```

- Lowering the ridge below the fall across half the row spacing reproduces every daily field of the un-contoured sibling. A production-function test exercises discharge both below and above the crest capacity.
- The stress test sets a 100 mm, half-hour warm storm on January 1 and 0.30 m ridges. A 20 m strip and a 135.9 m field returned the same depth (56.14244 mm) and peak (145.91138 mm/h). Export per metre of field width increased from 21.17037 kg/m to 143.85264 kg/m, matching their length ratio. The test also verifies that doubling field width doubles exported water volume and sediment mass.
- For the unmodified one-year contour deck, Rust produced 36.31119 mm runoff and Forest `273fb50d0` produced 36.34336 mm. The largest daily difference was on day 8 (7.72726 and 7.74338 mm). Rust's plain fallow sibling produced 35.96853 mm over the year. The largest daily peak difference from Forest ELEMENT was on day 342 (Rust 0.56249 and Forest 0.756 mm/h). Forest ELEMENT reports peaks at 0.001 mm/h. On day 314, Rust reported 0.002267 kg/m sediment with contours and 0.002102 kg/m without them. The tests use management behavior, geometry and conservation to judge the implementation.
