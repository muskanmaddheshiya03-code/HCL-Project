// =============================================================================
// Project 14: Hospital Admissions and Bed Occupancy Dashboard
// File: powerbi/PowerQuery_M.pq
// Purpose: Power Query M script for raw EHR CSV date normalization & LOS
// =============================================================================

let
    Source = Csv.Document(
        File.Contents("data/raw/hospital_admissions_raw.csv"),
        [Delimiter=",", Columns=17, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    DeduplicatedIDs = Table.Distinct(PromotedHeaders, {"admission_id"}),
    CleanText = Table.TransformColumns(
        DeduplicatedIDs,
        {
            {"department_name", each Text.Proper(Text.Trim(_)), type text},
            {"patient_id", each Text.Trim(_), type text},
            {"discharge_status", each Text.Trim(_), type text}
        }
    ),
    ParseAdmissionDate = Table.AddColumn(
        CleanText,
        "admission_date_clean",
        each try Date.FromText([admission_date], "en-US")
             otherwise try Date.FromText([admission_date], "en-GB")
             otherwise try DateTime.Date(DateTime.FromText([admission_date]))
             otherwise null,
        type date
    ),
    ParseDischargeDate = Table.AddColumn(
        ParseAdmissionDate,
        "discharge_date_clean",
        each if Text.Trim([discharge_date]) = "" or [discharge_date] = null then null
             else try Date.FromText([discharge_date], "en-US")
             otherwise try Date.FromText([discharge_date], "en-GB")
             otherwise try DateTime.Date(DateTime.FromText([discharge_date]))
             otherwise null,
        type date
    ),
    FilterValidDates = Table.SelectRows(
        ParseDischargeDate,
        each [admission_date_clean] <> null
             and [patient_id] <> ""
             and [admission_date_clean] >= #date(2025, 1, 1)
             and [admission_date_clean] <= #date(2025, 12, 31)
             and ([discharge_date_clean] = null or [discharge_date_clean] >= [admission_date_clean])
             and not ([discharge_date_clean] = null and ([discharge_status] <> "Admitted" or [admission_date_clean] < #date(2025, 11, 15)))
    ),
    AddEffectiveDischarge = Table.AddColumn(
        FilterValidDates,
        "effective_discharge_date",
        each if [discharge_date_clean] = null then #date(2025, 12, 31) else [discharge_date_clean],
        type date
    ),
    AddLOS = Table.AddColumn(
        AddEffectiveDischarge,
        "los_days",
        each Duration.Days([effective_discharge_date] - [admission_date_clean]),
        Int64.Type
    ),
    AddSameDayFlag = Table.AddColumn(
        AddLOS,
        "same_day_flag",
        each if [discharge_date_clean] <> null and [discharge_date_clean] = [admission_date_clean] then 1 else 0,
        Int64.Type
    )
in
    AddSameDayFlag
