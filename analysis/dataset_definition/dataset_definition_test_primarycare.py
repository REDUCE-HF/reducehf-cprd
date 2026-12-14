"""
Simple smoke test for the CPRD backends, using primary care data only.

Each variable checks one part of the backend mapping:

    sex, age, date_of_death      Patient (yob/mob, gender, cprd_ddate)
    practice_id, region          Practice join in practice_registrations
    n_events_1y, latest_event_*  Observation dates and MedicalDictionary SNOMED codes
    has_hf_code                  SNOMED codelist matching (heart failure)
    latest_sbp                   Observation numeric values (systolic BP)
    n_meds_1y                    DrugIssue dates
    has_antihypertensive_1y      ProductDictionary dm+d codelist matching
    n_admissions_1y              Linked HES table (0 with the primary-care-only backend)

Run from the root of this repository:

    ehrql generate-dataset analysis/dataset_definition/dataset_definition_test_primarycare.py \\
        --output output/test_primarycare.csv \\
        --backend cprd_backend_mssql_primarycare.CPRDMSSQLPrimaryCareBackend
"""

from ehrql import codelist_from_csv, create_dataset, years
from ehrql.tables.tpp import (
    apcs,
    clinical_events,
    medications,
    patients,
    practice_registrations,
)

index_date = "2020-01-01"
start_date = "2019-01-01"  # one year before index_date

hf_codes = codelist_from_csv(
    "codelists/nhsd-primary-care-domain-refsets-hf_cod.csv", column="code"
)
sbp_codes = codelist_from_csv(
    "codelists/opensafely-systolic-blood-pressure-qof.csv", column="code"
)
antihypertensive_codes = codelist_from_csv(
    "codelists/user-elsie_horne-hypertension_drugs_dmd.csv", column="dmd_id"
)

dataset = create_dataset()
dataset.configure_dummy_data(population_size=1000)

# Population: registered with a practice on the index date
registration = practice_registrations.for_patient_on(index_date)
dataset.define_population(registration.exists_for_patient())

# Patient table
dataset.sex = patients.sex
dataset.age = patients.age_on(index_date)
dataset.date_of_death = patients.date_of_death

# Practice registration
dataset.practice_id = registration.practice_pseudo_id
dataset.region = registration.practice_stp

# Clinical events (Observation + MedicalDictionary)
events_1y = clinical_events.where(
    clinical_events.date.is_on_or_between(start_date, index_date)
)
latest_event = events_1y.sort_by(clinical_events.date).last_for_patient()
dataset.n_events_1y = events_1y.count_for_patient()
dataset.latest_event_date = latest_event.date
dataset.latest_event_code = latest_event.snomedct_code

dataset.has_hf_code = (
    clinical_events.where(clinical_events.snomedct_code.is_in(hf_codes))
    .where(clinical_events.date.is_on_or_before(index_date))
    .exists_for_patient()
)

dataset.latest_sbp = (
    events_1y.where(events_1y.snomedct_code.is_in(sbp_codes))
    .sort_by(events_1y.date)
    .last_for_patient()
    .numeric_value
)

# Medications (DrugIssue + ProductDictionary)
meds_1y = medications.where(medications.date.is_on_or_between(start_date, index_date))
dataset.n_meds_1y = meds_1y.count_for_patient()
dataset.has_antihypertensive_1y = meds_1y.where(
    meds_1y.dmd_code.is_in(antihypertensive_codes)
).exists_for_patient()

# Linked HES data: always 0 with the primary-care-only backend
dataset.n_admissions_1y = apcs.where(
    apcs.admission_date.is_on_or_between(start_date, index_date)
).count_for_patient()
