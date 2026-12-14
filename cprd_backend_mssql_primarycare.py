"""
ehrQL backend for CPRD Aurum primary care data on Microsoft SQL Server,
without linked data (HES, IMD, rural/urban).

Use this to test against a database that only holds the CPRD Aurum primary
care tables. Only these tables are read:

    Patient, Practice, Staff, Observation, DrugIssue,
    MedicalDictionary, ProductDictionary

The primary care tables are reused unchanged from CPRDMSSQLBackend. The tables
that need linked data are replaced with empty tables of the same shape, so
dataset definitions that use them still run; the affected variables are NULL
(or zero/False for counts and exists_for_patient).

Usage:
    ehrql generate-dataset analysis/dataset_definition/dataset_definition_test_primarycare.py \\
        --output output/test_primarycare.csv \\
        --backend cprd_backend_mssql_primarycare.CPRDMSSQLPrimaryCareBackend

    (with the DSN in the DATABASE_URL environment variable; see cprd_backend_mssql.py)

Run from the root of this repository so Python can find this module.

Table mapping summary:
    patients, practice_registrations, clinical_events,
    clinical_events_ranges, medications,
    ons_deaths, household_memberships_2020
                                → as CPRDMSSQLBackend
    apcs                        → empty (needs HES APC)
    addresses                   → empty (needs IMD and rural/urban)
    ethnicity_from_sus          → empty (needs HES)
    emergency_care_attendances  → empty (needs HES A&E)
"""

from cprd_backend_mssql import CPRDMSSQLBackend
from ehrql.backends.base import QueryTable


class CPRDMSSQLPrimaryCareBackend(CPRDMSSQLBackend):
    display_name = "CPRD Aurum primary care only (MSSQL)"

    # ------------------------------------------------------------------
    # Primary care tables, reused from CPRDMSSQLBackend.
    # SQLBackend only registers tables defined on the class itself (via
    # vars(cls)), so inherited tables must be bound again here.
    # ------------------------------------------------------------------

    patients = CPRDMSSQLBackend.patients
    practice_registrations = CPRDMSSQLBackend.practice_registrations
    clinical_events = CPRDMSSQLBackend.clinical_events
    clinical_events_ranges = CPRDMSSQLBackend.clinical_events_ranges
    medications = CPRDMSSQLBackend.medications
    ons_deaths = CPRDMSSQLBackend.ons_deaths
    household_memberships_2020 = CPRDMSSQLBackend.household_memberships_2020

    # ------------------------------------------------------------------
    # Linked-data tables, replaced with empty tables.
    # Column names and types match CPRDMSSQLBackend.
    # ------------------------------------------------------------------

    apcs = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CAST(NULL AS BIGINT) AS apcs_ident,
            CAST(NULL AS DATE) AS admission_date,
            CAST(NULL AS DATE) AS discharge_date,
            CAST(NULL AS NVARCHAR(50)) AS discharge_destination,
            CAST(NULL AS NVARCHAR(10)) AS discharge_method,
            CAST(NULL AS NVARCHAR(50)) AS spell_core_hrg_sus,
            CAST(NULL AS NVARCHAR(10)) AS admission_method,
            CAST(NULL AS NVARCHAR(10)) AS primary_diagnosis,
            CAST(NULL AS NVARCHAR(10)) AS secondary_diagnosis,
            CAST(NULL AS NVARCHAR(MAX)) AS all_diagnoses,
            CAST(NULL AS NVARCHAR(MAX)) AS all_procedures,
            CAST(NULL AS INT) AS days_in_critical_care,
            CAST(NULL AS NVARCHAR(10)) AS patient_classification
        FROM Patient
        WHERE 1 = 0
    """)

    addresses = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CAST(NULL AS BIGINT) AS address_id,
            CAST(NULL AS DATE) AS start_date,
            CAST(NULL AS DATE) AS end_date,
            CAST(NULL AS INT) AS address_type,
            CAST(NULL AS INT) AS rural_urban_classification,
            CAST(NULL AS INT) AS imd_rounded,
            CAST(NULL AS NVARCHAR(10)) AS msoa_code,
            CAST(NULL AS BIT) AS has_postcode,
            CAST(NULL AS BIT) AS care_home_is_potential_match,
            CAST(NULL AS BIT) AS care_home_requires_nursing,
            CAST(NULL AS BIT) AS care_home_does_not_require_nursing
        FROM Patient
        WHERE 1 = 0
    """)

    ethnicity_from_sus = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CAST(NULL AS NVARCHAR(10)) AS code
        FROM Patient
        WHERE 1 = 0
    """)

    emergency_care_attendances = QueryTable("""
        SELECT
            CAST(patid AS BIGINT) AS patient_id,
            CAST(NULL AS BIGINT) AS id,
            CAST(NULL AS DATE) AS arrival_date,
            CAST(NULL AS NVARCHAR(50)) AS discharge_destination,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_01,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_02,
            CAST(NULL AS NVARCHAR(10)) AS diagnosis_03,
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
        FROM Patient
        WHERE 1 = 0
    """)
