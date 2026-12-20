// WEPPpy 32d8efa3, wepppy/wepp/interchange/*_interchange.py SCHEMA declarations.
// Preserve field order and spelling. Field definition revision 1 corrects legacy units.
use super::*;

// Keep the closed sets of labels compact in the batch spill stream. Only
// the Arrow projection needs the corresponding interchange strings.
macro_rules! labels {
    ($name:ident, $($variant:ident => $text:literal),+) => {
        #[derive(Clone, Copy, serde::Serialize, serde::Deserialize)]
        pub(crate) enum $name { $($variant),+ }
        impl Column for $name {
            const TYPE: DataType = DataType::Utf8;
            fn array(values: impl Iterator<Item = Self>) -> ArrayRef {
                <&str>::array(values.map(|v| match v { $(Self::$variant => $text),+ }))
            }
        }
    };
}
labels!(PassEvent, Event => "EVENT", Subevent => "SUBEVENT", None => "NO EVENT");
labels!(WqLevel, Hill => "hillslope", Ofe => "ofe", Layer => "soil_layer");

table! { #[cfg_attr(test, derive(Default))] #[derive(serde::Serialize, serde::Deserialize)] Wat, "H.wat.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    ofe_id: i16 => "ofe_id", "", "One-based overland flow element in flow order";
    year: i16 => "year", "", "Gregorian calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day";
    julian: i16 => "julian", "", "One-based day of year";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    water_year: i16 => "water_year", "", "Year ending September 30";
    ofe: i16 => "OFE", "", "Alias of ofe_id";
    p: f64 => "P", "mm", "Precipitation";
    rm: f64 => "RM", "mm", "Rainfall+Irrigation+Snowmelt";
    q: f64 => "Q", "mm", "Producer-normalized cumulative runoff; terminal Q is physical whole-hillslope depth for supported hillslope writers; do not area-scale terminal Q again";
    ep: f64 => "Ep", "mm", "Plant transpiration";
    es: f64 => "Es", "mm", "Soil evaporation";
    er: f64 => "Er", "mm", "Residue evaporation";
    dp: f64 => "Dp", "mm", "Deep percolation";
    upstrmq: f64 => "UpStrmQ", "mm", "Runon added to OFE";
    subrin: f64 => "SubRIn", "mm", "Subsurface runon added to OFE";
    latqcc: f64 => "latqcc", "mm", "Local OFE lateral outflow depth; whole-hill export uses terminal value times terminal area divided by full hill area";
    total_soil_water: f64 => "Total-Soil Water", "mm", "Unfrozen water in soil profile";
    frozwt: f64 => "frozwt", "mm", "Frozen water in soil profile";
    snow_water: f64 => "Snow-Water", "mm", "Water in surface snow";
    qofe: f64 => "QOFE", "mm", "Version-sensitive runoff diagnostic: historical local normalization or current Q alias; not a universal local depth";
    tile: f64 => "Tile", "mm", "Tile drainage";
    irr: f64 => "Irr", "mm", "Irrigation";
    area: f64 => "Area", "m^2", "Local OFE area; not the denominator of cumulative Q";
    soilwatertotal: f64 => "SoilWaterTotal", "mm", "Full-profile soil water depth (watcon + frozwt), optional producer-authoritative term";
    profiledepth: f64 => "ProfileDepth", "mm", "Full soil profile depth (solthk(nsl)), optional producer-authoritative term";
    profileporositycap: f64 => "ProfilePorosityCap", "mm", "Full-profile porosity storage capacity (sum(por * dg)), optional producer-authoritative term";
    profilefcstore: f64 => "ProfileFCStore", "mm", "Full-profile field-capacity storage (sum(thetfc * dg)), optional producer-authoritative term";
    profilewpstore: f64 => "ProfileWPStore", "mm", "Full-profile wilting-point storage (sum(thetdr * dg)), optional producer-authoritative term";
    interceptionstorage: f64 => "InterceptionStorage", "mm", "Plant/residue interception carryover storage (pintlv + resint), optional producer-authoritative term";
}

table! { #[derive(serde::Serialize, serde::Deserialize)] Soil, "H.soil.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    ofe_id: i16 => "ofe_id", "", "One-based overland flow element in flow order";
    year: i16 => "year", "", "Gregorian calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day";
    julian: i16 => "julian", "", "One-based day of year";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    water_year: i16 => "water_year", "", "Year ending September 30";
    ofe: i16 => "OFE", "", "Alias of ofe_id";
    poros: f64 => "Poros", "%", "Soil porosity";
    keff: f64 => "Keff", "mm/hr", "Effective hydraulic conductivity";
    suct: f64 => "Suct", "mm", "Suction across wetting front";
    fc: f64 => "FC", "mm/mm", "Field capacity";
    wp: f64 => "WP", "mm/mm", "Wilting point";
    rough: f64 => "Rough", "mm", "Surface roughness";
    ki: f64 => "Ki", "frac", "Interrill erodibility adjustment factor";
    kr: f64 => "Kr", "frac", "Rill erodibility adjustment factor";
    tauc: f64 => "Tauc", "frac", "Critical shear stress adjustment factor";
    saturation: f64 => "Saturation", "frac", "Saturation of the upper 100 mm";
    tsw: f64 => "TSW", "mm", "Water in the upper 100 mm";
    tsmf: f64 => "TSMF", "frac", "True soil moisture fraction (full profile)";
}

table! { #[derive(serde::Serialize, serde::Deserialize)] Element, "H.element.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    ofe_id: i16 => "ofe_id", "", "One-based overland flow element in flow order";
    year: i16 => "year", "", "Gregorian calendar year";
    julian: i16 => "julian", "", "One-based day of year";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    water_year: i16 => "water_year", "", "Year ending September 30";
    ofe: i16 => "OFE", "", "Alias of ofe_id";
    precip: f64 => "Precip", "mm", "Event precipitation depth";
    runoff: f64 => "Runoff", "mm", "Cumulative runoff depth at this OFE";
    effint: f64 => "EffInt", "mm/h", "Effective rainfall intensity";
    peakro: f64 => "PeakRO", "mm/h", "Peak runoff rate";
    effdur: f64 => "EffDur", "h", "Effective runoff duration";
    enrich: f64 => "Enrich", "unitless", "Sediment enrichment ratio";
    keff: f64 => "Keff", "mm/h", "Effective hydraulic conductivity";
    sm: f64 => "Sm", "mm", "Unfrozen soil profile water depth";
    leafarea: f64 => "LeafArea", "m^2/m^2", "Leaf area index";
    canhgt: f64 => "CanHgt", "m", "Canopy height";
    cancov: f64 => "Cancov", "%", "Canopy cover";
    intcov: f64 => "IntCov", "%", "Interrill cover";
    rilcov: f64 => "RilCov", "%", "Rill cover";
    livbio: f64 => "LivBio", "kg/m^2", "Live biomass per ground area";
    deadbio: f64 => "DeadBio", "kg/m^2", "Dead biomass per ground area";
    ki: f64 => "Ki", "10^6 kg s/m^4", "Interrill erodibility";
    kr: f64 => "Kr", "10^-3 s/m", "Rill erodibility";
    tcrit: f64 => "Tcrit", "Pa", "Adjusted critical shear stress";
    rilwid: f64 => "RilWid", "m", "Rill width";
    sedleave: f64 => "SedLeave", "kg/m", "Sediment leaving the OFE per unit width";
    qrain: f64 => "QRain", "mm", "Rain component of OFE runoff";
    qsnow: f64 => "QSnow", "mm", "Melt component of OFE runoff";
}

table! { #[derive(serde::Serialize, serde::Deserialize)] Event, "H.ebe.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    year: i16 => "year", "", "Gregorian calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    julian: i16 => "julian", "", "One-based day of year";
    water_year: i16 => "water_year", "", "Year ending September 30";
    precip: f64 => "Precip", "mm", "Storm precipitation depth";
    runoff: f64 => "Runoff", "mm", "Runoff depth scaled by effective flow length";
    ir_det: f64 => "IR-det", "kg/m^2", "Weighted interrill detachment over the hillslope";
    av_det: f64 => "Av-det", "kg/m^2", "Average soil detachment across detachment regions";
    mx_det: f64 => "Mx-det", "kg/m^2", "Maximum soil detachment across detachment regions";
    det_point: f64 => "Det-point", "m", "Location of maximum soil detachment along hillslope";
    av_dep: f64 => "Av-dep", "kg/m^2", "Average sediment deposition across deposition regions";
    max_dep: f64 => "Max-dep", "kg/m^2", "Maximum sediment deposition across deposition regions";
    dep_point: f64 => "Dep-point", "m", "Location of maximum sediment deposition along hillslope";
    sed_del: f64 => "Sed.Del", "kg/m", "Storm sediment load per unit width at hillslope outlet";
    er: f64 => "ER", "unitless", "Specific surface enrichment ratio for event sediment";
    det_len: Option<f64> => "Det-Len", "m", "Effective detachment flow length";
    dep_len: Option<f64> => "Dep-Len", "m", "Effective deposition flow length";
}

table! { #[derive(serde::Serialize, serde::Deserialize)] Pass, "H.pass.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    event: PassEvent => "event", "", "Record type: EVENT, SUBEVENT, NO EVENT";
    year: i16 => "year", "", "Gregorian calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day since start year";
    julian: i16 => "julian", "", "One-based day of year";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    water_year: i16 => "water_year", "", "Year ending September 30";
    dur: f64 => "dur", "s", "Storm duration";
    tcs: f64 => "tcs", "h", "Overland flow time of concentration";
    oalpha: f64 => "oalpha", "unitless", "Overland flow alpha parameter";
    runoff: f64 => "runoff", "m", "EVENT terminal depth on the producer flow basis. Use runvol for area aggregation";
    runvol: f64 => "runvol", "m^3", "Exported PASS surface volume including admitted submillimetre flow";
    sbrunf: f64 => "sbrunf", "m", "Exported subsurface volume divided by total pass area";
    sbrunv: f64 => "sbrunv", "m^3", "Exported terminal subsurface volume";
    drainq: f64 => "drainq", "m/day", "Drainage flux";
    drrunv: f64 => "drrunv", "m^3", "Tile Drainage volume";
    peakro: f64 => "peakro", "m^3/s", "Peak runoff rate";
    tdet: f64 => "tdet", "kg", "Total detachment";
    tdep: f64 => "tdep", "kg", "Total deposition, negative for Forest source passes";
    sedcon_1: f64 => "sedcon_1", "kg/m^3", "Sediment concentration 1";
    sedcon_2: f64 => "sedcon_2", "kg/m^3", "Sediment concentration 2";
    sedcon_3: f64 => "sedcon_3", "kg/m^3", "Sediment concentration 3";
    sedcon_4: f64 => "sedcon_4", "kg/m^3", "Sediment concentration 4";
    sedcon_5: f64 => "sedcon_5", "kg/m^3", "Sediment concentration 5";
    clot: f64 => "clot", "frac", "Clay sediment fraction";
    slot: f64 => "slot", "frac", "Silt sediment fraction";
    saot: f64 => "saot", "frac", "Small aggregate sediment fraction";
    laot: f64 => "laot", "frac", "Large aggregate sediment fraction";
    sdot: f64 => "sdot", "frac", "Sand sediment fraction";
    gwbfv: f64 => "gwbfv", "m^3", "Daily groundwater baseflow volume";
    gwdsv: f64 => "gwdsv", "m^3", "Daily groundwater deep-seepage volume";
}

table! { #[derive(serde::Serialize, serde::Deserialize)] Loss, "H.loss.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    class_id: i8 => "class_id", "", "One-based particle class identifier";
    class: i8 => "Class", "", "Sediment particle size class";
    diameter: f64 => "Diameter", "mm", "Representative particle diameter";
    specific_gravity: f64 => "Specific Gravity", "unitless", "Particle density relative to water";
    sand: f64 => "% Sand", "%", "Sand content by mass";
    silt: f64 => "% Silt", "%", "Silt content by mass";
    clay: f64 => "% Clay", "%", "Clay content by mass";
    o_m: f64 => "% O.M.", "%", "Organic matter content by mass";
    sediment_fraction: f64 => "Sediment Fraction", "frac", "Class fraction of source sediment";
    in_flow_exiting: f64 => "In Flow Exiting", "frac", "Class fraction of sediment exported over the simulation";
}

table! { ChannelSediment, "sediment.channel.daily.parquet",
    year: i16 => "year", "", "Calendar year";
    julian: i16 => "julian", "", "Day of year";
    wepp_id: i32 => "wepp_id", "", "Channel network element ID";
    export: f64 => "sediment_export_kg", "kg", "Sediment crossing the reach outlet";
    deposited: f64 => "bed_deposition_kg", "kg", "Gross dry sediment deposited";
    released: Option<f64> => "bed_remobilization_kg", "kg", "Gross pickup from loose deposits";
    closing: Option<f64> => "bed_storage_end_kg", "kg", "Loose bed stock at day end";
}

table! { WatershedEvent, "ebe_pw0.parquet",
    year: i16 => "year", "", "Calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day";
    simulation_year: i16 => "simulation_year", "", "WEPP simulation year reported in output";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    julian: i16 => "julian", "", "Julian day from WEPP output";
    water_year: i16 => "water_year", "", "Water year derived from year/julian";
    precip: f64 => "precip", "mm", "Watershed precipitation depth for the event";
    runoff_volume: f64 => "runoff_volume", "m^3", "Watershed runoff volume for the event";
    peak_runoff: f64 => "peak_runoff", "m^3/s", "Peak watershed discharge";
    sediment_yield: f64 => "sediment_yield", "kg", "Sediment yield at the watershed outlet";
    soluble_pollutant: Option<f64> => "soluble_pollutant", "kg", "Soluble pollutant mass delivered at watershed outlet";
    particulate_pollutant: Option<f64> => "particulate_pollutant", "kg", "Particulate pollutant mass delivered at watershed outlet";
    total_pollutant: Option<f64> => "total_pollutant", "kg", "Total pollutant mass delivered (soluble + particulate)";
    element_id: i32 => "element_id", "", "Channel element identifier (Elmt_ID)";
}

table! { Balance, "chanwb.parquet",
    year: i16 => "year", "", "Calendar year";
    simulation_year: i16 => "simulation_year", "", "Simulation year from chanwb.out";
    julian: i16 => "julian", "", "Julian day reported by WEPP";
    month: i8 => "month", "", "Calendar month derived from Julian day";
    day_of_month: i8 => "day_of_month", "", "Calendar day-of-month derived from Julian day";
    water_year: i16 => "water_year", "", "Water year computed from Julian day";
    elmt_id: i32 => "Elmt_ID", "", "Channel element identifier";
    chan_id: i32 => "Chan_ID", "", "Channel ID reported by WEPP";
    inflow: f64 => "Inflow (m^3)", "m^3", "Total inflow above channel outlet, includes baseflow, all sources";
    outflow: f64 => "Outflow (m^3)", "m^3", "Water flow out of channel outlet";
    storage: f64 => "Storage (m^3)", "m^3", "Water surface storage at the end of the day";
    baseflow: f64 => "Baseflow (m^3)", "m^3", "Portion of inflow from baseflow";
    loss: f64 => "Loss (m^3)", "m^3", "Transmission loss in channel, infiltration";
    balance: f64 => "Balance (m^3)", "m^3", "Water balance error at end of day (inflow - outflow - loss - Δstorage)";
}

table! { Discharge, "chan.out.parquet",
    year: i16 => "year", "", "Calendar year";
    simulation_year: i16 => "simulation_year", "", "Simulation year from chan.out";
    julian: i16 => "julian", "", "Julian day reported by WEPP";
    month: i8 => "month", "", "Calendar month derived from Julian day";
    day_of_month: i8 => "day_of_month", "", "Calendar day-of-month derived from Julian day";
    water_year: i16 => "water_year", "", "Water year computed from Julian day";
    elmt_id: i32 => "Elmt_ID", "", "Channel element identifier";
    chan_id: i32 => "Chan_ID", "", "Channel ID reported by WEPP";
    time: f64 => "Time (s)", "s", "Time to peak discharge";
    peak_discharge: f64 => "Peak_Discharge (m^3/s)", "m^3/s", "Peak discharge within the reporting interval";
}
table! { ChannelWater, "chnwb.parquet",
    wepp_id: i32 => "wepp_id", "", "Channel (OFE) identifier";
    julian: i16 => "julian", "", "Julian day";
    year: i16 => "year", "", "Calendar year";
    simulation_year: i16 => "simulation_year", "", "Simulation year value from input file";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    water_year: i16 => "water_year", "", "Computed water year";
    ofe: i16 => "OFE", "", "Channel OFE index";
    j: i16 => "J", "", "Julian day as reported";
    y: i16 => "Y", "", "Simulation year as reported";
    p: f64 => "P (mm)", "mm", "precipitation";
    rm: f64 => "RM (mm)", "mm", "rainfall + irrigation + snowmelt";
    q: f64 => "Q (mm)", "mm", "daily runoff over effective length";
    ep: f64 => "Ep (mm)", "mm", "plant transpiration";
    es: f64 => "Es (mm)", "mm", "soil evaporation";
    er: f64 => "Er (mm)", "mm", "residue evaporation";
    dp: f64 => "Dp (mm)", "mm", "deep percolation";
    upstrmq: f64 => "UpStrmQ (mm)", "mm", "Runon added to OFE";
    subrin: f64 => "SubRIn (mm)", "mm", "Subsurface runon added to OFE";
    latqcc: f64 => "latqcc (mm)", "mm", "lateral subsurface flow";
    total_soil_water: f64 => "Total Soil Water (mm)", "mm", "Unfrozen water in soil profile";
    frozwt: f64 => "frozwt (mm)", "mm", "Frozen water in soil profile";
    snow_water: f64 => "Snow Water (mm)", "mm", "Water in surface snow";
    qofe: f64 => "QOFE (mm)", "mm", "Daily runoff scaled to single OFE";
    tile: f64 => "Tile (mm)", "mm", "Tile drainage";
    irr: f64 => "Irr (mm)", "mm", "Irrigation";
    surf: f64 => "Surf (mm)", "mm", "Surface storage";
    base: f64 => "Base (mm)", "mm", "Portion of runon from external baseflow";
    area: f64 => "Area (m^2)", "m^2", "Area that depths apply over";
}

table! { ChannelSoil, "soil_pw0.parquet",
    wepp_id: i32 => "wepp_id", "", "WEPP channel identifier";
    ofe_id: i16 => "ofe_id", "", "Channel plane identifier";
    year: i16 => "year", "", "Gregorian calendar year";
    day: i16 => "day", "", "One-based day of year";
    julian: i16 => "julian", "", "One-based day of year";
    month: i8 => "month", "", "Calendar month";
    day_of_month: i8 => "day_of_month", "", "Calendar day of month";
    water_year: i16 => "water_year", "", "Year ending September 30";
    ofe: i16 => "OFE", "", "Alias of ofe_id";
    poros: f64 => "Poros", "%", "Soil porosity";
    keff: f64 => "Keff", "mm/hr", "Effective hydraulic conductivity";
    suct: f64 => "Suct", "mm", "Suction across wetting front";
    fc: f64 => "FC", "mm/mm", "Field capacity";
    wp: f64 => "WP", "mm/mm", "Wilting point";
    rough: f64 => "Rough", "mm", "Surface roughness";
    ki: Option<f64> => "Ki", "frac", "Interrill erodibility adjustment factor";
    kr: Option<f64> => "Kr", "frac", "Rill erodibility adjustment factor";
    tauc: Option<f64> => "Tauc", "frac", "Critical shear stress adjustment factor";
    saturation: f64 => "Saturation", "frac", "Saturation as fraction";
    tsw: f64 => "TSW", "mm", "Water in the upper 100 mm";
    tsmf: f64 => "TSMF", "frac", "True soil moisture fraction (full profile)";
}

table! { OutletTiming, "tc_out.parquet",
    day: i16 => "day", "", "Julian day from tc_out.txt";
    year: i16 => "year", "", "Calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day";
    julian: i16 => "julian", "", "Julian day from tc_out.txt (alias of day)";
    concentration: f64 => "Time of Conc (hr)", "hr", "Event time of concentration at the outlet channel";
    duration: f64 => "Storm Duration (hr)", "hr", "Storm duration for the event";
    peak: f64 => "Storm Peak (hr)", "hr", "Time to storm peak for the event";
}

// Forest Rust extension. Keep all WEPPpy 1.2 interchange schemas unchanged.
table! { #[derive(serde::Serialize, serde::Deserialize)] Peak, "H.peak.parquet",
    wepp_id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    year: i16 => "year", "", "Gregorian calendar year";
    sim_day_index: i32 => "sim_day_index", "", "1-indexed simulation day";
    julian: i16 => "julian", "", "One-based day of year";
    peak_5min_mm_h: Option<f64> => "peak_5min_mm_h", "mm/h", "P6b maximum rolling 300 s mean direct runoff rate excluding soil return";
    peak_5min_m3_s: Option<f64> => "peak_5min_m3_s", "m^3/s", "P6b peak rate times hillslope area";
    start_s: Option<f64> => "peak_5min_start_s", "s", "Start of the earliest maximum window in seconds from midnight, null without a positive estimate";
}

// WQ has a fixed key followed by a generation-specific projection. Keep
// the enclosing interchange at 1.2 while versioning this layout separately.
#[derive(serde::Serialize, serde::Deserialize)]
pub(crate) struct Wq {
    pub id: i32,
    pub date: chrono::NaiveDate,
    pub level: WqLevel,
    pub area: f64,
    pub ofe: Option<i16>,
    pub local: Option<f64>,
    pub layer: Option<i16>,
    pub bottom: Option<f64>,
    pub values: Vec<Option<f64>>,
}

impl Table<Wq> {
    pub(crate) fn chemistry<'a>(
        dataset: &Dataset,
        measures: impl Iterator<Item = (&'a str, &'a str, &'a str)>,
    ) -> Result<Self> {
        let mut fields = Wq::fields();
        fields.extend(measures.map(|(name, units, description)| {
            field(name, DataType::Float64, Some(units), description)
        }));
        Self::with_fields(
            dataset,
            fields,
            &[
                ("schema_version", "2"),
                ("wq_schema", "wepp-forest-wq-daily-v2"),
            ],
        )
    }
}

impl Row for Wq {
    const FILE: &'static str = "H.wq.daily.parquet";
    fn fields() -> Vec<Field> {
        use DataType::*;
        vec![
            field("wepp_id", Int32, None, "WEPP hillslope ID").with_nullable(false),
            field("date", Date32, None, "Physical Gregorian date").with_nullable(false),
            field(
                "level",
                Utf8,
                None,
                "Select one level only (hillslope, ofe, soil_layer)",
            )
            .with_nullable(false),
            field(
                "area_ha",
                Float64,
                Some("ha"),
                "Total modeled hillslope area",
            )
            .with_nullable(false),
            field("ofe_id", Int16, None, "One-based OFE in flow order"),
            field("ofe_area_ha", Float64, Some("ha"), "Local modeled OFE area"),
            field(
                "soil_layer",
                Int16,
                None,
                "One-based physical soil layer from surface",
            ),
            field(
                "bottom_mm",
                Float64,
                Some("mm"),
                "Depth to lower face of this layer",
            ),
        ]
    }
    fn columns(rows: &[Self]) -> Vec<ArrayRef> {
        use arrow_array::{Date32Array, types::Date32Type};
        let mut columns = vec![
            i32::array(rows.iter().map(|r| r.id)),
            Arc::new(Date32Array::from_iter_values(
                rows.iter().map(|r| Date32Type::from_naive_date(r.date)),
            )),
            WqLevel::array(rows.iter().map(|r| r.level)),
            f64::array(rows.iter().map(|r| r.area)),
            Option::<i16>::array(rows.iter().map(|r| r.ofe)),
            Option::<f64>::array(rows.iter().map(|r| r.local)),
            Option::<i16>::array(rows.iter().map(|r| r.layer)),
            Option::<f64>::array(rows.iter().map(|r| r.bottom)),
        ];
        columns.extend(
            (0..rows[0].values.len())
                .map(|i| Option::<f64>::array(rows.iter().map(|r| r.values[i]))),
        );
        columns
    }
}
