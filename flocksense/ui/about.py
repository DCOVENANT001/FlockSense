"""Who built this and how it works: the footer on every screen."""

from __future__ import annotations

from flocksense.ui import html as h

BUILT_BY = "Built by Covenant Ademola, animal scientist and AI engineer, Nigeria"
METHOD = (
    "Method: weekly weights are compared with the official Ross 308 and Cobb 500 targets (2022) "
    "to estimate the selling weight. A Gompertz growth curve can be used after 3 weigh-ins."
)
LINKS = {
    "GitHub": "https://github.com/DCOVENANT001/FlockSense",
    "LinkedIn": "https://www.linkedin.com/in/covenant-ademola-2359a42a5/",
}


def footer() -> str:
    return h.footer(BUILT_BY, METHOD, LINKS)
