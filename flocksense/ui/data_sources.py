"""Where the app's data comes from: demo, upload, manual entry or local real data.

Each loader returns a validated ``Dataset`` or ``None``. Validation errors are
shown to the user as a plain list, so a farmer can fix their file.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from flocksense.config import get_settings
from flocksense.dataset import Dataset, dataset_from_frames, load_dataset_dir, read_raw_csv
from flocksense.paths import repo_path
from flocksense.predict import ResidualCalibration
from flocksense.schemas import Breed, DataValidationError
from flocksense.synthetic import SYNTHETIC_FILE_PREFIX

DEMO = "Practice flocks (synthetic)"
UPLOAD = "Upload my CSV files"
MANUAL = "Enter records by hand"
LOCAL_REAL = "Real farm data on this computer"

_MANUAL_RESULT = "manual_dataset"  # session key for the last analysed hand entry


def available_sources() -> list[str]:
    """Data sources to offer. Local real data only appears where the files exist."""
    sources = [DEMO, UPLOAD, MANUAL]
    if (repo_path(get_settings().paths.real_dir) / "flocks.csv").exists():
        sources.append(LOCAL_REAL)
    return sources


def default_source(sources: list[str]) -> str:
    """Open on the real farm when this computer has one; otherwise on practice flocks."""
    return LOCAL_REAL if LOCAL_REAL in sources else DEMO


@st.cache_resource
def demo_dataset() -> Dataset:
    folder = repo_path(get_settings().paths.synthetic_dir)
    return load_dataset_dir(folder, prefix=SYNTHETIC_FILE_PREFIX)


@st.cache_resource
def calibration() -> ResidualCalibration | None:
    return ResidualCalibration.load(repo_path(get_settings().paths.calibration_file))


def show_validation_error(error: DataValidationError) -> None:
    st.error(f"**{error.source}**: please fix these problems and try again.")
    st.markdown("\n".join(f"- {message}" for message in error.errors[:30]))


def template_downloads() -> None:
    folder = repo_path(get_settings().paths.templates_dir)
    col1, col2 = st.columns(2)
    for column, name in zip((col1, col2), ("flocks", "weekly_records"), strict=True):
        path = folder / f"{name}_template.csv"
        column.download_button(
            f"Template: {name}.csv",
            path.read_bytes(),
            file_name=f"{name}.csv",
            mime="text/csv",
            width="stretch",
        )


def upload_dataset() -> Dataset | None:
    st.caption("Upload both files. Download the templates if you need them.")
    template_downloads()
    flocks_file = st.file_uploader("flocks.csv", type="csv", key="flocks_upload")
    weekly_file = st.file_uploader("weekly_records.csv", type="csv", key="weekly_upload")
    if not (flocks_file and weekly_file):
        return None
    try:
        return dataset_from_frames(read_raw_csv(flocks_file), read_raw_csv(weekly_file))
    except DataValidationError as error:
        show_validation_error(error)
    except (pd.errors.ParserError, UnicodeDecodeError) as error:
        st.error(f"Could not read the file as CSV: {error}")
    return None


def manual_dataset() -> Dataset | None:
    """A form for one flock: details first, then a week-by-week table."""
    default_weeks = get_settings().defaults.target_sale_age_days // 7
    with st.form("manual_entry"):
        col1, col2 = st.columns(2)
        flock_id = col1.text_input("Flock name", value="MY_FLOCK")
        farm_code = col2.text_input("Farm code (no real names)", value="FARM_X")
        breed = col1.selectbox("Breed", [b.value for b in Breed])
        start = col2.date_input("Date chicks were placed", value=date.today())
        chicks = col1.number_input("Chicks placed", min_value=1, value=500, step=1)
        sale_age = col2.number_input(
            "Planned sale age (days)", min_value=7, max_value=84, value=default_weeks * 7, step=7
        )
        st.caption(
            "One row per week. Leave a cell empty if it was not recorded; type 0 only for zero. "
            "Delete rows for weeks that have not happened yet."
        )
        blank = pd.DataFrame(
            {
                "week": range(1, default_weeks + 1),
                "avg_weight_kg": None,
                "feed_kg": None,
                "deaths": None,
                "notes": None,
            }
        )
        weekly = st.data_editor(
            blank, num_rows="dynamic", width="stretch", hide_index=True, key="manual_weeks"
        )
        submitted = st.form_submit_button("Analyse", width="stretch")
    if not submitted:
        # Keep the last good entry so tapping around the app does not lose it.
        return st.session_state.get(_MANUAL_RESULT)

    weekly = weekly.dropna(subset=["feed_kg", "deaths"], how="all").assign(flock_id=flock_id)
    if weekly.empty:
        st.error("Fill in feed and deaths for at least one week.")
        return None
    flocks = pd.DataFrame(
        [
            {
                "flock_id": flock_id,
                "farm_code": farm_code,
                "breed": breed,
                "start_date": start.isoformat(),
                "chicks_placed": chicks,
                "target_sale_age_days": sale_age,
                "is_synthetic": False,
            }
        ]
    )
    try:
        dataset = dataset_from_frames(flocks, weekly)
    except DataValidationError as error:
        show_validation_error(error)
        return None
    st.session_state[_MANUAL_RESULT] = dataset
    return dataset


def local_real_dataset() -> Dataset | None:
    try:
        return load_dataset_dir(repo_path(get_settings().paths.real_dir))
    except DataValidationError as error:
        show_validation_error(error)
    return None


def load_source(source: str) -> Dataset | None:
    """Return the dataset for the chosen source (or None until it is ready)."""
    loaders = {
        DEMO: demo_dataset,
        UPLOAD: upload_dataset,
        MANUAL: manual_dataset,
        LOCAL_REAL: local_real_dataset,
    }
    return loaders[source]()
