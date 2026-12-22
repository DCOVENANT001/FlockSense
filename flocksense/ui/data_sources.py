"""Where the app's data comes from: a real farm, upload, manual entry or practice flocks.

Each loader returns a validated ``Dataset`` or ``None``. Validation errors are
shown to the user as a plain list, so a farmer can fix their file.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from flocksense.config import get_settings
from flocksense.dataset import Dataset, dataset_from_frames, load_dataset_dir, read_raw_csv
from flocksense.paths import repo_path
from flocksense.predict import ResidualCalibration
from flocksense.schemas import Breed, DataValidationError
from flocksense.synthetic import SYNTHETIC_FILE_PREFIX

# The labels on the "Whose birds?" switch: one or two words each, so they fit a phone.
REAL = "Real farm"
DEMO = "Practice"
UPLOAD = "Add files"
MANUAL = "Type in"

_BREED_NAMES = {
    Breed.UNKNOWN.value: "Not sure",
    Breed.ROSS_308.value: "Ross 308",
    Breed.COBB_500.value: "Cobb 500",
}

_MANUAL_FLOCK_ID = "MY_FLOCK"
_MANUAL_RESULT = "manual_dataset"  # session key for the last analysed hand entry


def real_data_dir() -> Path | None:
    """The private records on this computer, else the published ones, else None."""
    paths = get_settings().paths
    folders = (repo_path(paths.real_dir), repo_path(paths.public_dir))
    return next((f for f in folders if (f / "flocks.csv").exists()), None)


def available_sources() -> list[str]:
    """Data sources to offer; the app opens on the first one.

    Practice flocks are only a stand-in, for a copy with no real farm to show.
    """
    return [REAL if real_data_dir() else DEMO, UPLOAD, MANUAL]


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
            f"Get blank {name.replace('_', ' ')}",
            path.read_bytes(),
            file_name=f"{name}.csv",
            mime="text/csv",
            width="stretch",
        )


def upload_dataset() -> Dataset | None:
    st.caption("Get the two blank files, fill them in, then add them here.")
    template_downloads()
    flocks_file = st.file_uploader("Your flocks file", type="csv", key="flocks_upload")
    weekly_file = st.file_uploader("Your weekly records file", type="csv", key="weekly_upload")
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
    with st.form("manual_entry", border=False):
        farm_name = st.text_input("Farm name", placeholder="My farm")
        left, right = st.columns(2)  # one pair of columns per row keeps the boxes level
        chicks = left.number_input("How many chicks", min_value=1, value=500, step=1)
        breed = right.selectbox("Breed", list(_BREED_NAMES), format_func=_BREED_NAMES.get)
        left, right = st.columns(2)
        start = left.date_input("Day the chicks came", value=date.today(), format="DD/MM/YYYY")
        sale_age = right.number_input(
            "Sell at (days old)", min_value=7, max_value=84, value=default_weeks * 7, step=7
        )
        st.caption(
            "One row for each week. Leave a box empty if you did not write it down. "
            "Type 0 only if it was really zero."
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
            blank,
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            placeholder="",
            key="manual_weeks",
            column_config={
                "week": st.column_config.NumberColumn("Week", width="small"),
                "avg_weight_kg": st.column_config.NumberColumn("Weight, kg"),
                "feed_kg": st.column_config.NumberColumn("Feed, kg"),
                "deaths": st.column_config.NumberColumn("Died"),
                "notes": st.column_config.TextColumn("Notes"),
            },
        )
        submitted = st.form_submit_button("Show my birds", type="primary", width="stretch")
    if not submitted:
        # Keep the last good entry so tapping around the app does not lose it.
        return st.session_state.get(_MANUAL_RESULT)

    weekly = weekly.dropna(subset=["feed_kg", "deaths"], how="all").assign(
        flock_id=_MANUAL_FLOCK_ID
    )
    if weekly.empty:
        st.error("Fill in feed and deaths for at least one week.")
        return None
    flocks = pd.DataFrame(
        [
            {
                "flock_id": _MANUAL_FLOCK_ID,
                "farm_code": "MY_FARM",
                "farm_name": farm_name.strip() or "My farm",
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


def real_dataset() -> Dataset | None:
    try:
        return load_dataset_dir(real_data_dir())
    except DataValidationError as error:
        show_validation_error(error)
    return None


def load_source(source: str) -> Dataset | None:
    """Return the dataset for the chosen source (or None until it is ready)."""
    loaders = {
        DEMO: demo_dataset,
        UPLOAD: upload_dataset,
        MANUAL: manual_dataset,
        REAL: real_dataset,
    }
    return loaders[source]()
