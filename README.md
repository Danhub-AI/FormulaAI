# Formula AI

**Predicting next-lap pace to support Formula 1 pit-window decisions.**

An SA04 Machine Learning project at Zuyd University of Applied Sciences. We use historical race data to predict a driver's next-lap time, then explore **pit now**, **continue** or **reassess** under explicit pit-loss and post-stop pace assumptions.

The project is at the setup stage. The CSV filename/header checker works; data analysis, training and the decision-support prototype are still to be implemented. No model results are claimed.

## Structure

The repository is the `git/` folder inside your local `Formula AI` folder. Run the commands below **inside `git/`**. Reports, the action plan, the contract, course materials and the cover image stay in the parent folder, outside the repository.

| Location | What goes here |
| --- | --- |
| `data/` | Local CSVs and derived datasets; contents are ignored by Git |
| `notebooks/` | Exploration, experiments and visualizations |
| `src/` | Reusable Python scripts; currently `check_data.py` |
| `requirements.txt` | Python dependencies |

Start analysis in a notebook such as `notebooks/01_exploration.ipynb`. Move reusable logic into `src/` as it develops. Add more folders when there is actual work to put in them.

## Setup

Use **Python 3.13**, with **3.13.7** as the local reference version verified on 2026-12-11. Python is installed separately; `requirements.txt` installs the project libraries. Open a terminal in this `git/` folder.

macOS / Linux:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install -r requirements.txt
python -m pip check
```

Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r requirements.txt
python -m pip check
```

If activation is blocked in PowerShell, use `.\.venv\Scripts\python.exe` instead of `python`.

Open notebooks with:

```bash
python -m jupyterlab
```

The direct dependencies are pinned to stable releases checked on [PyPI](https://pypi.org/) on 2026-12-11. Their dependencies are still resolved by pip, so this is not a complete environment lock. Record `python --version` and `python -m pip freeze` alongside experiments when comparing results. The Python version check should show `3.13.7` to match the verified local interpreter exactly.

Verified on macOS ARM64 with Python 3.13.7: clean virtual-environment installation, `pip check`, JupyterLab's version command, CSV loading, a small regression pipeline and Seaborn/Matplotlib rendering. These are environment checks, not Formula AI model evaluation results. Windows installation has not been tested.

## Data

Place the agreed historical dataset directly in `data/`:

`races.csv`, `circuits.csv`, `drivers.csv`, `constructors.csv`, `lap_times.csv`, `pit_stops.csv`, `results.csv`, and `status.csv`.

`qualifying.csv` is optional at this stage. Record the dataset source URL, version, download date, licence and coverage in your analysis notebook. Keep original CSVs unchanged and give derived files distinct names. No data is bundled or downloaded automatically.

Check filenames and required headers:

```bash
python src/check_data.py
```

The checker uses only Python's standard library and does not change files. Missing files or invalid headers produce exit code 1; success produces 0. Before the dataset is added, missing-file messages are expected. This is a header check, not a complete data-quality audit.

To check another directory:

```bash
python src/check_data.py --data-dir /path/to/csvs
```

## Modelling approach

1. Audit coverage, joins, timing units and missing or abnormal laps.
2. Predict lap t+1 in seconds using only information available through the end of lap t.
3. Compare regression models against last-valid-lap and rolling-mean baselines.
4. Keep complete races together during validation; reserve later races or seasons for testing where coverage permits. Fit preprocessing on training data only.
5. Report MAE and RMSE in seconds, then explore conditional pit-window recommendations with visible assumptions.

Historical pit stops are not labels for an optimal strategy. Stationary pit-service duration is not total pit-lane loss. Choose eligibility rules, splits and scenario assumptions after inspecting the data.

## GitHub

The repository is connected to [Danhub-AI/FormulaAI](https://github.com/Danhub-AI/FormulaAI). For a fresh checkout:

```bash
git clone https://github.com/Danhub-AI/FormulaAI.git
cd FormulaAI
```

Use short feature branches and pull requests for team changes. Before committing, review the staged files:

```bash
git status --short
git diff --cached --stat
```

Authenticate using your normal GitHub account. Automated CI can be added when there is a pipeline and tests to run.

Local datasets, environments, credentials and model files are ignored. Review notebook outputs before committing. The team has not chosen a software licence; dataset and course-material permissions are separate.

## Team

| Member | Primary responsibility |
| --- | --- |
| Daniels Larionovs | Coordination, client communication, evaluation and reporting |
| Kamil Grzeskiewicz | Research, data understanding and preparation |
| Rostyk Klevetenko | Modelling, pipeline implementation and prototype |
