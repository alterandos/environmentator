"""Every upstream data source, declared once. Investigations import from here.

Before adding a source: check its licence permits republishing derived data, and record the
citation the publisher asks for.
"""

from enviro.sources import Source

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
