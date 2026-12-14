import os

# ── Paths ─────────────────────────────────────────────────────────────────────
# Derive absolute paths from the Snakefile's location so the workflow can be
# invoked from any working directory (e.g. snakemake --snakefile reducehf/Snakefile).

_here         = os.path.dirname(os.path.abspath(workflow.snakefile))

EHRQL_DIR = os.path.normpath(os.path.join(_here, "ehrql"))
SYNTHETIC_DB  = os.path.normpath(os.path.join(_here, "synthetic_cprd_sqlite.db"))
DIABETES_ALGO_DIR = os.path.normpath(os.path.join(_here, "diabetes-algo"))
_ABS_OUTPUT   = os.path.join(_here, "output")

# ── Settings ──────────────────────────────────────────────────────────────────
# User-editable values live in config.yaml, next to the Snakefile.
# Anything passed with --config on the command line overrides the file.

configfile: os.path.join(_here, "config.yaml")

# One time-dependent dataset per cohort year
COHORT_YEARS    = config["cohort_years"]
INDEX_MONTH_DAY = config["cohort_index_month_day"]

# ── Database source ───────────────────────────────────────────────────────────
# In order of precedence:
#   1. dsn from config.yaml or the command line (snakemake --config dsn=...)
#   2. the DATABASE_URL environment variable (preferred for real databases,
#      as it keeps credentials out of the shell commands Snakemake logs)
#   3. the local synthetic SQLite database
# When 2 is used, --dsn is omitted and ehrQL reads DATABASE_URL itself.

_config_dsn = config.get("dsn")
_env_dsn    = os.environ.get("DATABASE_URL")
DSN         = _config_dsn or _env_dsn or f"sqlite:////{SYNTHETIC_DB}"
_db_input   = [] if (_config_dsn or _env_dsn) else [SYNTHETIC_DB]
_DSN_ARG    = "" if (_env_dsn and not _config_dsn) else f" --dsn '{DSN}'"

# Backend: use config["backend"] if set, otherwise choose from the DSN scheme
BACKEND = config.get("backend") or (
    "cprd_backend_mssql.CPRDMSSQLBackend"
    if DSN.startswith("mssql")
    else "cprd_backend_sqlite.CPRDBackend"
)

# ── Shell fragments ───────────────────────────────────────────────────────────
_ENV = (
    f"PYTHONPATH=. SQLITE_TMPDIR={config['tmp_dir']} TMPDIR={config['tmp_dir']}"
    f" EHRQL_MAX_JOIN_COUNT={config['max_join_count']}"
    f" UV_PROJECT_ENVIRONMENT={config['venv_dir']}"
)
_EHRQL = f"uv run --project {EHRQL_DIR} python -m ehrql generate-dataset"
_BKND  = f"--backend {BACKEND}" + _DSN_ARG
_LOG = " > {log} 2>&1"

# Column renames needed because REDUCE-HF uses ctv3 suffix; diabetes-algo expects primarycare
_CTXV3 = (
    " --tmp_t1dm_primarycare_date tmp_t1dm_ctv3_date"
    " --tmp_t2dm_primarycare_date tmp_t2dm_ctv3_date"
    " --tmp_poccdm_primarycare_count_num tmp_poccdm_ctv3_count_num"
)
_DIABETES_ALGO = (
    f"cd {DIABETES_ALGO_DIR} && Rscript analysis/data_process.R"
    f" --input_dir ../output --output_dir ../output"
    " --birth_date dob --ethnicity_cat ethnicity_cat"
    + _CTXV3
)
