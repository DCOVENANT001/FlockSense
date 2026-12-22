# Public farm data (committed)

Real numbers shown in the online app, **published with the farmer's agreement**.
Made by `python scripts/publish_farm.py` from the private records; do not edit by hand.

- Only flocks listed under `privacy.public_flocks` in `config.yaml` are here.
- Only the columns the dashboard needs are copied. Record-book notes stay private.
- A blank cell means "not recorded".

If a farmer changes their mind, remove the flock from `config.yaml` and run the script
again (or delete these files if none is left), then commit. Older versions stay in the
git history unless that is cleaned too.
