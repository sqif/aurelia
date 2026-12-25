# AURELIA

A portfolio project: a web app that analyses a small business's data and gives
recommendations backed by evidence.

> **The sample data is FAKE.** Creekside Coffee does not exist, and every figure in
> `sample_data/` is invented. It shows the method, not real savings.

**Status:** step 7 of 10. The app loads sales, item costs, expenses, stock counts, loyalty members and
shifts, reports missing data, shows gross and operating profit with charts, and lists ranked problems with their evidence. The owner approves
or rejects each one. That only saves the decision, and changes nothing else. The rules for an optional AI
analyst are built and tested with a stand-in AI. It has no screen yet and has not been tried with a real AI.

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

To print the fake café's profit figures:

```powershell
.venv\Scripts\python show_figures.py
```

To see the AI analyst's rules at work, for free, with a stand-in instead of a real AI:

```powershell
.venv\Scripts\python show_analyst.py
```

## Tests

```powershell
.venv\Scripts\python -m pytest
```
