"""Every upstream data source, declared once. Investigations import from here.

Before adding a source: check its licence permits republishing derived data, and record the
citation the publisher asks for.
"""

from enviro.sources import Reference, Source

GISTEMP_GLOBAL = Source(
    id="nasa-gistemp-v4-global",
    name="GISTEMP v4 Global Land-Ocean Temperature Index",
    publisher="NASA GISS",
    url="https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv",  # type: ignore[arg-type]
    homepage="https://data.giss.nasa.gov/gistemp/",  # type: ignore[arg-type]
    licence="Public domain (US Government work)",
    citation=(
        "GISTEMP Team, 2026: GISS Surface Temperature Analysis (GISTEMP), version 4. "
        "NASA Goddard Institute for Space Studies. Lenssen, N., et al., 2019: Improvements in "
        "the GISTEMP uncertainty model. J. Geophys. Res. Atmos., 124, no. 12, 6307-6326."
    ),
    filename="GLB.Ts+dSST.csv",
)


# --- Atmospheric CO2 -------------------------------------------------------------------------

_NOAA_LICENCE = "Public domain (CC0-1.0), NOAA"
_NOAA_INSITU_CITATION = (
    "Pétron, G., et al. (2026), Atmospheric Carbon Dioxide Dry Air Mole Fractions from "
    "continuous measurements at Mauna Loa, Hawaii, Utqiaġvik, Alaska, American Samoa and South "
    "Pole, 1973-present. NOAA Global Monitoring Laboratory. https://doi.org/10.15138/yaf1-bk21"
)
_NOAA_INSITU_URL = (
    "https://gml.noaa.gov/aftp/data/trace_gases/co2/in-situ/surface/txt/"
    "co2_{site}_surface-insitu_1_ccgg_MonthlyData.txt"
)


def _noaa_insitu(site: str, place: str) -> Source:
    return Source(
        id=f"noaa-insitu-co2-{site}",
        name=f"In-situ CO2, {place}, monthly",
        publisher="NOAA GML",
        url=_NOAA_INSITU_URL.format(site=site),  # type: ignore[arg-type]
        homepage="https://gml.noaa.gov/ccgg/",  # type: ignore[arg-type]
        licence=_NOAA_LICENCE,
        citation=_NOAA_INSITU_CITATION,
        filename=f"co2_{site}_monthly.txt",
    )


NOAA_INSITU_BRW = _noaa_insitu("brw", "Utqiaġvik (Barrow), Alaska")
NOAA_INSITU_SMO = _noaa_insitu("smo", "American Samoa")
NOAA_INSITU_SPO = _noaa_insitu("spo", "South Pole")

_MLO_CITATION = (
    "Lan, X., NOAA Global Monitoring Laboratory (gml.noaa.gov/ccgg/trends/), and Keeling, R., "
    "Scripps Institution of Oceanography (scrippsco2.ucsd.edu). Mauna Loa CO2 record; data "
    "before May 1974 from C. D. Keeling, Scripps."
)
NOAA_MLO_MONTHLY = Source(
    id="noaa-mlo-co2-monthly",
    name="Mauna Loa CO2, monthly mean",
    publisher="NOAA GML / Scripps",
    url="https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv",  # type: ignore[arg-type]
    homepage="https://gml.noaa.gov/ccgg/trends/",  # type: ignore[arg-type]
    licence=_NOAA_LICENCE,
    citation=_MLO_CITATION,
    filename="co2_mm_mlo.csv",
)
NOAA_MLO_ANNUAL = Source(
    id="noaa-mlo-co2-annual",
    name="Mauna Loa CO2, annual mean",
    publisher="NOAA GML / Scripps",
    url="https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_mlo.csv",  # type: ignore[arg-type]
    homepage="https://gml.noaa.gov/ccgg/trends/",  # type: ignore[arg-type]
    licence=_NOAA_LICENCE,
    citation=_MLO_CITATION,
    filename="co2_annmean_mlo.csv",
)

ICE_CORE_CO2_800K = Source(
    id="bereiter-2015-ice-core-co2",
    name="Antarctic ice core CO2 composite, 800,000 years (revised)",
    publisher="Bereiter et al. 2015 / NOAA NCEI",
    url="https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/antarctica2015co2composite.txt",  # type: ignore[arg-type]
    homepage="https://www.ncei.noaa.gov/access/paleo-search/study/17975",  # type: ignore[arg-type]
    licence="Public domain (NOAA NCEI World Data Service for Paleoclimatology)",
    citation=(
        "Bereiter, B., et al. (2015), Revision of the EPICA Dome C CO2 record from 800 to 600 kyr "
        "before present. Geophysical Research Letters, 42, 542-549. "
        "https://doi.org/10.1002/2014GL061957"
    ),
    filename="antarctica2015co2composite.txt",
)

OWID_CO2 = Source(
    id="owid-co2",
    name="CO2 and greenhouse gas emissions (Global Carbon Budget, processed by OWID)",
    publisher="Global Carbon Budget / Our World in Data",
    url="https://nyc3.digitaloceanspaces.com/owid-public/data/co2/owid-co2-data.csv",  # type: ignore[arg-type]
    homepage="https://github.com/owid/co2-data",  # type: ignore[arg-type]
    licence="CC BY 4.0",
    citation=(
        "Global Carbon Budget (Friedlingstein et al.), with major processing by Our World in "
        "Data. https://ourworldindata.org/co2-and-greenhouse-gas-emissions"
    ),
    filename="owid-co2-data.csv",
)

# --- Fingerprints ----------------------------------------------------------------------------

_SCRIPPS_LICENCE = "Freely available with attribution (Scripps CO2 / O2 Programs, UC San Diego)"

SCRIPPS_C13_MLO = Source(
    id="scripps-d13c-mlo",
    name="δ13C of atmospheric CO2, Mauna Loa, monthly flask",
    publisher="Scripps CO2 Program",
    url="https://keelinglabsites.ucsd.edu/websitedataco2/monthly_flask_c13_mlo.csv",  # type: ignore[arg-type]
    homepage="https://scrippsco2.ucsd.edu/",  # type: ignore[arg-type]
    licence=_SCRIPPS_LICENCE,
    citation=(
        "Keeling, C. D., et al. (2005), Atmospheric CO2 and 13CO2 exchange with the terrestrial "
        "biosphere and oceans from 1978 to 2000: observations and carbon cycle implications, "
        "pp. 83-113 in A History of Atmospheric CO2 and its Effects on Plants, Animals, and "
        "Ecosystems (Ehleringer, Cerling, Dearing, eds.), Springer."
    ),
    filename="monthly_flask_c13_mlo.csv",
)


def _scripps_o2(site: str, place: str) -> Source:
    return Source(
        id=f"scripps-o2-{site}",
        name=f"Atmospheric O2/N2, {place}, monthly",
        publisher="Scripps O2 Program",
        url=f"https://keelinglabsites.ucsd.edu/websitedatao2/monthly_o2_{site}.csv",  # type: ignore[arg-type]
        homepage="https://scrippso2.ucsd.edu/",  # type: ignore[arg-type]
        licence=_SCRIPPS_LICENCE,
        citation=(
            "Scripps O2 Program (R. F. Keeling), Scripps Institution of Oceanography. See Keeling, "
            "R. F. and Manning, A. C. (2014), Studies of recent changes in atmospheric O2 content, "
            "Treatise on Geochemistry (2nd ed.), 5, 385-404."
        ),
        filename=f"monthly_o2_{site}.csv",
    )


SCRIPPS_O2_ALT = _scripps_o2("alt", "Alert, Canada")
SCRIPPS_O2_CGO = _scripps_o2("cgo", "Cape Grim, Australia")

HOT_SURFACE_CO2 = Source(
    id="hot-surface-co2",
    name="Hawaii Ocean Time-series surface CO2 system (Station ALOHA)",
    publisher="University of Hawaiʻi (HOT)",
    url="https://hahana.soest.hawaii.edu/hot/hotco2/HOT_surface_CO2.txt",  # type: ignore[arg-type]
    homepage="https://hahana.soest.hawaii.edu/hot/hotco2/hotco2.html",  # type: ignore[arg-type]
    licence="Freely available with citation",
    citation=(
        "Adapted from Dore, J. E., Lukas, R., Sadler, D. W., Church, M. J., and Karl, D. M. "
        "(2009), Physical and biogeochemical modulation of ocean acidification in the central "
        "North Pacific. PNAS 106, 12235-12240."
    ),
    filename="HOT_surface_CO2.txt",
)

# --- Literature references (cited values, not downloads) -------------------------------------

GERLACH_2011_VOLCANIC_CO2 = Reference(
    id="gerlach-2011-volcanic-co2",
    name="Volcanic versus anthropogenic carbon dioxide",
    publisher="Gerlach (2011), Eos",
    homepage="https://doi.org/10.1029/2011EO240001",  # type: ignore[arg-type]
    citation=(
        "Gerlach, T. (2011), Volcanic versus anthropogenic carbon dioxide. Eos, Transactions "
        "AGU, 92(24), 201-202."
    ),
    note=(
        "Global volcanic CO2 emissions (on land and undersea): preferred estimate 0.26 Gt CO2 per "
        "year; published estimates range 0.13-0.44 Gt per year."
    ),
)

GVP_ERUPTIONS = Reference(
    id="smithsonian-gvp",
    name="Volcanoes of the World (eruption dates)",
    publisher="Smithsonian Global Volcanism Program",
    homepage="https://volcano.si.edu/",  # type: ignore[arg-type]
    citation=(
        "Global Volcanism Program, Volcanoes of the World (database). Smithsonian Institution."
    ),
    note="Start dates of the Agung 1963, El Chichón 1982, Pinatubo 1991 and Mauna Loa 2022 eruptions.",
)

GCB_PPM_CONVERSION = Reference(
    id="gcb-ppm-conversion",
    name="Global Carbon Budget unit conversions",
    publisher="Friedlingstein et al. (2023), ESSD",
    homepage="https://doi.org/10.5194/essd-15-5301-2023",  # type: ignore[arg-type]
    citation=(
        "Friedlingstein, P., et al. (2023), Global Carbon Budget 2023. Earth System Science Data, "
        "15, 5301-5369."
    ),
    note="1 ppm of atmospheric CO2 = 2.124 Gt carbon; 1 Gt carbon = 3.664 Gt CO2 (Table 1).",
)


# --- Inequality and footprints ---------------------------------------------------------------

WID_ALL = Source(
    id="wid-all",
    name="World Inequality Database, full bulk dataset (all countries and regions)",
    publisher="World Inequality Lab (WID.world)",
    url="https://wid.world/bulk_download/wid_all_data.zip",  # type: ignore[arg-type]
    homepage="https://wid.world/data/",  # type: ignore[arg-type]
    # WID publishes no licence text (its terms-of-use page returned 404 in Dec 2026). Confirm
    # republishing terms with WID before this investigation is published widely.
    licence="Free to download; reuse terms unconfirmed (see investigations/emissions_by_income)",
    citation=(
        "World Inequality Database, WID.world (2026). Carbon footprints by income group follow "
        "Chancel, L. (2022), Global carbon inequality over 1990-2019. Nature Sustainability, 5, "
        "931-938. https://doi.org/10.1038/s41893-022-00955-z"
    ),
    filename="wid_all_data.zip",
)

CHANCEL_2022 = Reference(
    id="chancel-2022",
    name="Global carbon inequality over 1990-2019",
    publisher="Chancel (2022), Nature Sustainability",
    homepage="https://doi.org/10.1038/s41893-022-00955-z",  # type: ignore[arg-type]
    citation=(
        "Chancel, L. (2022), Global carbon inequality over 1990-2019. Nature Sustainability, 5, "
        "931-938. https://doi.org/10.1038/s41893-022-00955-z"
    ),
    note=(
        "Abstract: in 2019 the bottom 50% of the world population emit 12% of global emissions "
        "and the top 10% emit 48%; 63% of global inequality in individual emissions is within "
        "countries. Only these values are used, as a cross-check on our own rebuild."
    ),
)
