# AURELIA

A portfolio project: a web app that analyses a small business's data and gives
recommendations backed by evidence.

> **The sample data is FAKE.** Creekside Coffee does not exist, and every figure in
> `sample_data/` is invented. It shows the method, not real savings.

**Status:** step 2 of 10. The app loads sales and item costs and reports missing data.
No profit figures or recommendations yet.

## Run it (Windows)

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python -m streamlit run app.py --server.address localhost
```

Uploading your own files is off by default. To turn it on for your own computer only,
copy `local_settings.example.toml` to `local_settings.toml`.

## Tests

```powershell
.venv\Scripts\python -m pytest
```
