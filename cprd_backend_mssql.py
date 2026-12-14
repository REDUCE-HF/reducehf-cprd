"""
ehrQL backend for CPRD Aurum data on Microsoft SQL Server.

Maps ehrql.tables.tpp tables to a CPRD Aurum MSSQL database.

Usage:
    ehrql generate-dataset analysis/dataset_definition/dataset_definition_wp1_common.py \\
        --output output/data.arrow \\
        --backend cprd_backend_mssql.CPRDMSSQLBackend \\
        --dsn "mssql://DOMAIN%5Cuser:pass@server:1433/database"

Run from the root of this repository so Python can find this module.

ehrQL always connects via pymssql (it overrides the URL's driver), so ODBC
DSNs and ``?driver=...`` query parameters are not supported. Percent-encode
the domain backslash as %5C and any special characters in the password.
The DSN can instead be supplied via the DATABASE_URL environment variable.

On ORCHID, for example:
    mssql://orchid%5C<username>:<password>@phcsrv031.orchid.phc.ox.ac.uk:1433/CPRD21

Table mapping summary:
    patients                → CPRD Patient (yob+mob → date_of_birth, cprd_ddate → date_of_death)
    practice_registrations  → CPRD Patient + Practice (regstartdate/regenddate, region → practice_stp)
    clinical_events         → CPRD Observation + MedicalDictionary (snomedctconceptid as snomedct_code)
    clinical_events_ranges  → CPRD Observation + MedicalDictionary + Staff (with range bounds)
    medications             → CPRD DrugIssue + ProductDictionary (dmdid as dmd_code)
    ons_deaths              → empty (not available in CPRD)
    apcs                    → hes_hospital + hes_diagnosis + hes_procedure + hes_criticalcare
    addresses               → patient_imdcomposite + patient_urbanrural
    emergency_care_          → hesae_attendance + hesae_diagnosis
      attendances
    ethnicity_from_sus      → hes_patient.gen_ethnicity (mapped to NHS letter codes)
    household_memberships   → empty (not available in CPRD)
      _2020
"""

import ehrql.tables.core
from ehrql.backends.base import QueryTable, SQLBackend
from ehrql.query_engines.mssql import MSSQLQueryEngine


def _cprd_date(col):
    """Convert a dd/mm/YYYY column to a DATE, returning NULL for empty/NULL values."""
    # NULLIF is needed because SQL Server converts '' to 1900-01-01, not NULL
    return f"TRY_CONVERT(DATE, NULLIF({col}, ''), 103)"


class CPRDMSSQLBackend(SQLBackend):
    display_name = "CPRD Aurum (MSSQL)"
    query_engine_class = MSSQLQueryEngine
    patient_join_column = "patient_id"
    implements = [ehrql.tables.core]

    # ------------------------------------------------------------------
    # Core tables (validated against ehrql.tables.core)
    # ------------------------------------------------------------------

    patients = QueryTable(f"""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            DATEFROMPARTS(CAST(yob AS INT), CAST(mob AS INT), 1) AS date_of_birth,
            CASE CAST(gender AS INT)
                WHEN 1 THEN 'male'
                WHEN 2 THEN 'female'
                ELSE 'unknown'
            END AS sex,
            {_cprd_date('cprd_ddate')} AS date_of_death
        FROM Patient
        WHERE acceptable = 1
    """)

    practice_registrations = QueryTable(f"""
        SELECT
            CAST(p.patid AS BIGINT) AS patient_id,
            {_cprd_date('p.regstartdate')} AS start_date,
            {_cprd_date('p.regenddate')} AS end_date,
            CAST(p.pracid AS INT) AS practice_pseudo_id,
            CAST(pr.region AS NVARCHAR(50)) AS practice_stp,
            CAST(NULL AS NVARCHAR(50)) AS practice_nuts1_region_name,
            CAST(NULL AS DATE) AS practice_systmone_go_live_date
        FROM Patient p
        LEFT JOIN Practice pr ON p.pracid = pr.pracid
        -- Exclude patients CPRD flags as not research-acceptable, matching patients
        WHERE p.acceptable = 1
    """)

    clinical_events = QueryTable(f"""
        SELECT
            CAST(o.patid AS BIGINT) AS patient_id,
            {_cprd_date('o.obsdate')} AS date,
            CAST(md.snomedctconceptid AS NVARCHAR(50)) AS snomedct_code,
            CAST(NULL AS NVARCHAR(50)) AS ctv3_code,
            CAST(o.value AS FLOAT) AS numeric_value,
            CAST(o.consid AS BIGINT) AS consultation_id,
            CAST(o.staffid AS BIGINT) AS staffid,
            CAST(s.jobcatid AS INT) AS jobcatid
        FROM Observation o
        LEFT JOIN MedicalDictionary md ON o.medcodeid = md.medcodeid
        LEFT JOIN Staff s ON o.staffid = s.staffid AND o.pracid = s.pracid
    """)

    medications = QueryTable(f"""
        SELECT
            CAST(di.patid AS BIGINT) AS patient_id,
            {_cprd_date('di.issuedate')} AS date,
            CAST(pd.dmdid AS NVARCHAR(50)) AS dmd_code
        FROM DrugIssue di
        LEFT JOIN ProductDictionary pd ON di.prodcodeid = pd.prodcodeid
    """)

    # ONS death data is not linked in CPRD — return empty table.
    ons_deaths = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CAST(NULL AS DATE) AS date,
            CAST(NULL AS NVARCHAR(10)) AS underlying_cause_of_death,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_01,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_02,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_03,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_04,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_05,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_06,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_07,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_08,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_09,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_10,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_11,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_12,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_13,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_14,
            CAST(NULL AS NVARCHAR(10)) AS cause_of_death_15,
            CAST(NULL AS NVARCHAR(50)) AS place
        FROM Patient
        WHERE 1 = 0
    """)

    # ------------------------------------------------------------------
    # TPP-specific tables (not validated, but used by REDUCE-HF queries)
    # ------------------------------------------------------------------

    clinical_events_ranges = QueryTable(f"""
        SELECT
            CAST(o.patid AS BIGINT) AS patient_id,
            {_cprd_date('o.obsdate')} AS date,
            CAST(md.snomedctconceptid AS NVARCHAR(50)) AS snomedct_code,
            CAST(NULL AS NVARCHAR(50)) AS ctv3_code,
            CAST(o.value AS FLOAT) AS numeric_value,
            CAST(o.consid AS BIGINT) AS consultation_id,
            CAST(o.numrangelow AS FLOAT) AS lower_bound,
            CAST(o.numrangehigh AS FLOAT) AS upper_bound,
            CAST(NULL AS NVARCHAR(10)) AS comparator,
            CAST(o.staffid AS BIGINT) AS staffid,
            CAST(s.jobcatid AS INT) AS jobcatid
        FROM Observation o
        LEFT JOIN MedicalDictionary md ON o.medcodeid = md.medcodeid
        LEFT JOIN Staff s ON o.staffid = s.staffid AND o.pracid = s.pracid
    """)

    # HES Admitted Patient Care: hospital + diagnosis + procedure + critical care tables.
    # all_diagnoses is formatted as ||code1 ,code2 ,code3|| to match the TPP convention.
    apcs = QueryTable(f"""
        SELECT
            CAST(h.patid AS BIGINT) AS patient_id,
            CAST(h.epikey AS BIGINT) AS apcs_ident,
            {_cprd_date('h.admidate')} AS admission_date,
            {_cprd_date('h.discharged')} AS discharge_date,
            CAST(NULL AS NVARCHAR(50)) AS discharge_destination,
            CAST(h.dismeth AS NVARCHAR(10)) AS discharge_method,
            CAST(NULL AS NVARCHAR(50)) AS spell_core_hrg_sus,
            CAST(h.admimeth AS NVARCHAR(10)) AS admission_method,
            h.diag_01 AS primary_diagnosis,
            CAST(NULL AS NVARCHAR(10)) AS secondary_diagnosis,
            '||' + COALESCE(diag.all_diagnoses, h.diag_01) + '||' AS all_diagnoses,
            '||' + COALESCE(proc.all_procedures, '') + '||' AS all_procedures,
            CAST(COALESCE(cc.cclev2days, 0) AS INT) AS days_in_critical_care,
            CAST(h.classpat AS NVARCHAR(10)) AS patient_classification
        FROM hes_hospital h
        LEFT JOIN (
            SELECT epikey, STRING_AGG(ICD, ' ,') AS all_diagnoses
            FROM hes_diagnosis
            GROUP BY epikey
        ) diag ON h.epikey = diag.epikey
        LEFT JOIN (
            SELECT epikey, STRING_AGG(OPCS, ',') AS all_procedures
            FROM hes_procedure
            GROUP BY epikey
        ) proc ON h.epikey = proc.epikey
        LEFT JOIN (
            SELECT epikey, SUM(CAST(cclev2days AS INT)) AS cclev2days
            FROM hes_criticalcare
            GROUP BY epikey
        ) cc ON h.epikey = cc.epikey
    """)

    # Addresses: derived from small-area IMD and urban/rural tables.
    # imd_rounded is approximated from the IMD decile (1=most deprived → 0,
    # 10=least deprived → 32800), rounded to the nearest 100 as required.
    # rural_urban_classification: 1=Urban → 3 (Urban city and town),
    #                              2=Rural → 7 (Rural village and dispersed).
    addresses = QueryTable(f"""
        SELECT
            CAST(i.patid AS BIGINT) AS patient_id,
            CAST(i.patid AS BIGINT) AS address_id,
            {_cprd_date('p.regstartdate')} AS start_date,
            {_cprd_date('p.regenddate')} AS end_date,
            0 AS address_type,
            CASE CAST(u.e2011_urbanrural AS INT)
                WHEN 1 THEN 3
                WHEN 2 THEN 7
                ELSE NULL
            END AS rural_urban_classification,
            CAST(ROUND((CAST(i.e2019_imd_10 AS INT) - 1) * 32800.0 / 9, -2) AS INT)
                AS imd_rounded,
            CAST(NULL AS NVARCHAR(10)) AS msoa_code,
            0 AS has_postcode,
            0 AS care_home_is_potential_match,
            CAST(NULL AS BIT) AS care_home_requires_nursing,
            CAST(NULL AS BIT) AS care_home_does_not_require_nursing
        FROM patient_imdcomposite i
        JOIN Patient p ON i.patid = p.patid AND i.pracid = p.pracid
        LEFT JOIN patient_urbanrural u ON i.patid = u.patid AND i.pracid = u.pracid
    """)

    # Ethnicity derived from gen_ethnicity in the HES APC patient table.
    # gen_ethnicity category labels are mapped to NHS single-letter ethnicity codes.
    ethnicity_from_sus = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CASE gen_ethnicity
                WHEN 'White'            THEN 'A'
                WHEN 'Mixed'            THEN 'D'
                WHEN 'Indian'           THEN 'H'
                WHEN 'Pakistani'        THEN 'J'
                WHEN 'Bangladeshi'      THEN 'K'
                WHEN 'Other_Asian'      THEN 'L'
                WHEN 'Black_Caribbean'  THEN 'M'
                WHEN 'Black_African'    THEN 'N'
                WHEN 'Black_Other'      THEN 'P'
                WHEN 'Chinese'          THEN 'R'
                WHEN 'Other'            THEN 'S'
                ELSE NULL
            END AS code
        FROM hes_patient
        WHERE gen_ethnicity IS NOT NULL
            AND gen_ethnicity != ''
            AND gen_ethnicity != 'Unknown'
    """)

    # Household membership is not available in CPRD — return empty table.
    household_memberships_2020 = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CAST(NULL AS BIGINT) AS household_pseudo_id,
            CAST(NULL AS INT) AS household_size
        FROM Patient
        WHERE 1 = 0
    """)

    # HES A&E emergency care attendances.
    # Diagnoses are pivoted from hesae_diagnosis (up to 3 per attendance in
    # the synthetic data); columns diagnosis_04 through diagnosis_24 are NULL.
    emergency_care_attendances = QueryTable(f"""
        SELECT
            CAST(a.patid AS BIGINT) AS patient_id,
            CAST(a.aekey AS BIGINT) AS id,
            {_cprd_date('a.arrivaldate')} AS arrival_date,
            CAST(NULL AS NVARCHAR(50)) AS discharge_destination,
            MAX(CASE WHEN d.diag_order = 1 THEN d.diag END) AS diagnosis_01,
            MAX(CASE WHEN d.diag_order = 2 THEN d.diag END) AS diagnosis_02,
            MAX(CASE WHEN d.diag_order = 3 THEN d.diag END) AS diagnosis_03,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_04,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_05,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_06,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_07,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_08,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_09,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_10,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_11,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_12,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_13,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_14,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_15,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_16,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_17,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_18,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_19,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_20,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_21,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_22,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_23,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_24
        FROM hesae_attendance a
        LEFT JOIN hesae_diagnosis d ON a.aekey = d.aekey
        GROUP BY a.aekey, a.patid, a.arrivaldate
    """)
