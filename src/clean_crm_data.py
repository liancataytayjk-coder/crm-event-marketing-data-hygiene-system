from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data_raw"
PROCESSED_DIR = ROOT / "data_processed"
DOCS_DIR = ROOT / "docs"
REPORTS_DIR = ROOT / "reports"

PLACEHOLDER_EMAILS = {"na@email.com", "test@test.com", "none@none.com", "n/a@email.com"}
CITY_REGION = {
    "Makati": ("Metro Manila", "NCR"),
    "Taguig": ("Metro Manila", "NCR"),
    "Quezon City": ("Metro Manila", "NCR"),
    "Pasig": ("Metro Manila", "NCR"),
    "Cebu City": ("Cebu", "Central Visayas"),
    "Mandaue": ("Cebu", "Central Visayas"),
    "Davao City": ("Davao del Sur", "Davao Region"),
    "Cagayan De Oro": ("Misamis Oriental", "Northern Mindanao"),
    "Bacolod": ("Negros Occidental", "Western Visayas"),
    "Iloilo City": ("Iloilo", "Western Visayas"),
    "Baguio": ("Benguet", "CAR"),
    "Santa Rosa": ("Laguna", "Calabarzon"),
    "Imus": ("Cavite", "Calabarzon"),
    "San Fernando": ("Pampanga", "Central Luzon"),
    "Angeles": ("Pampanga", "Central Luzon"),
}


def text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def clean_spaces(value: object) -> str:
    return re.sub(r"\s+", " ", text(value))


def proper(value: object) -> str:
    return clean_spaces(value).title()


def clean_email(value: object) -> str:
    return clean_spaces(value).lower()


def email_issue(email: str) -> str:
    if not email:
        return "Missing Email"
    if email in PLACEHOLDER_EMAILS:
        return "Placeholder Email"
    if "@" not in email:
        return "Missing @"
    local, _, domain = email.partition("@")
    if not local or not domain or "." not in domain:
        return "Invalid Domain"
    if domain.endswith(".invalid") or domain in {"email.com", "none.com"}:
        return "Invalid Domain"
    return "Valid"


def normalize_phone(value: object) -> str:
    raw = text(value)
    if not raw:
        return ""
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return ""
    if digits.startswith("09") and len(digits) == 11:
        return "+63" + digits[1:]
    if digits.startswith("639") and len(digits) == 12:
        return "+" + digits
    if digits.startswith("9") and len(digits) == 10:
        return "+63" + digits
    return digits


def phone_issue(clean_phone: str, raw_phone: object) -> str:
    raw = text(raw_phone)
    if not raw:
        return "Missing Phone"
    if not re.search(r"\d", raw):
        return "Text In Phone Field"
    if re.fullmatch(r"\+639\d{9}", clean_phone):
        return "Valid"
    if clean_phone.startswith("02") or clean_phone.startswith("028") or len(clean_phone) == 10 and clean_phone.startswith("2"):
        return "Landline Or Non-Mobile"
    if len(re.sub(r"\D", "", raw)) < 10:
        return "Too Short"
    if len(re.sub(r"\D", "", raw)) > 13:
        return "Too Long"
    return "Invalid Mobile Format"


def map_partner(value: object) -> str:
    v = clean_spaces(value).lower()
    if v in {"partner", "yes", "y", "existing partner"}:
        return "Partner"
    if v in {"non-partner", "non partner", "no", "n"}:
        return "Non-Partner"
    if v == "prospect":
        return "Prospect"
    return "Unknown"


def map_production(value: object) -> str:
    v = clean_spaces(value).lower()
    if "top" in v or "hot" in v:
        return "Top Producer"
    if "mid" in v:
        return "Mid Producer"
    if "emerging" in v:
        return "Emerging Producer"
    if "new" in v or "low" in v:
        return "New / Low Production"
    return "Unknown"


def map_attendance(value: object) -> str:
    v = clean_spaces(value).lower()
    if v in {"registered", "confirmed", "waitlisted"}:
        return "Registered"
    if v in {"attended", "yes", "checked in"}:
        return "Attended"
    if v in {"no show", "did not attend", "absent"}:
        return "No Show"
    if v == "cancelled":
        return "Cancelled"
    if v in {"not registered", ""}:
        return "Not Registered" if v == "not registered" else "Unknown"
    return "Unknown"


def map_sms(value: object) -> str:
    v = clean_spaces(value).lower()
    if v in {"interested", "hot", "hot lead", "high priority"}:
        return "Interested"
    if v in {"not interested", "cold", "low", "low priority"}:
        return "Not Interested"
    if v in {"needs follow-up", "needs follow up"}:
        return "Needs Follow-Up"
    if v == "invalid number":
        return "Invalid Number"
    return "No Response"


def contactability(email_valid: str, phone_valid: str) -> str:
    if email_valid == "Valid" and phone_valid == "Valid":
        return "Contactable by Email and SMS"
    if email_valid == "Valid":
        return "Contactable by Email Only"
    if phone_valid == "Valid":
        return "Contactable by SMS Only"
    if email_valid == "Missing Email" or phone_valid == "Missing Phone":
        return "Needs Manual Review"
    return "Not Contactable"


def recommended_fix(email_issue_type: str, phone_issue_type: str, duplicate: bool = False) -> str:
    if duplicate:
        return "Review duplicate record"
    if email_issue_type == "Missing Email":
        return "Verify missing email"
    if email_issue_type == "Placeholder Email":
        return "Remove placeholder email"
    if email_issue_type not in {"Valid", "Missing Email"}:
        return "Correct invalid email format"
    if phone_issue_type in {"Missing Phone", "Too Short", "Too Long", "Text In Phone Field", "Invalid Mobile Format"}:
        return "Confirm mobile number"
    return "Ask sales rep to update CRM"


def completeness(row: pd.Series) -> int:
    fields = [
        row.get("email_valid_flag") == "Valid",
        row.get("phone_valid_flag") == "Valid",
        bool(row.get("clean_city")),
        row.get("clean_partner_status") != "Unknown",
        row.get("clean_production_tier") != "Unknown",
        row.get("clean_event_attendance_status") in {"Registered", "Attended", "No Show"},
        bool(clean_spaces(row.get("testimonial_text"))),
        bool(clean_spaces(row.get("referral_source"))),
    ]
    return int(sum(fields))


def call_priority(row: pd.Series) -> str:
    if row["email_valid_flag"] != "Valid" and row["phone_valid_flag"] != "Valid":
        return "Manual Review"
    if (
        row["clean_production_tier"] == "Top Producer"
        or row["clean_event_attendance_status"] == "Attended"
        or row["clean_sms_response"] == "Interested"
    ):
        return "High Priority"
    if row["clean_production_tier"] == "Mid Producer" or row["clean_event_attendance_status"] == "No Show":
        return "Medium Priority"
    return "Low Priority"


def script_angle(row: pd.Series) -> str:
    if row["call_priority"] == "Manual Review":
        return "Validate contact details first"
    if row["clean_event_attendance_status"] == "Attended":
        return "Follow up after attended event"
    if row["clean_event_attendance_status"] == "No Show":
        return "Re-engage no-show registrant"
    if clean_spaces(row.get("testimonial_text")) and row.get("consent_to_contact") in {"Yes", "Y"}:
        return "Request testimonial permission"
    if row["clean_partner_status"] == "Partner":
        return "Ask for referral"
    return "Invite to next event"


def deduplicate(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    work = df.copy()
    email_dupes = work["clean_email"].where(work["email_valid_flag"].eq("Valid") & work["clean_email"].duplicated(keep=False), "")
    phone_dupes = work["clean_mobile_number"].where(
        work["phone_valid_flag"].eq("Valid") & work["clean_mobile_number"].duplicated(keep=False), ""
    )
    name_city = (work["clean_agent_name"] + "|" + work["clean_city"]).where(
        work["clean_agent_name"].ne("") & work["clean_city"].ne(""), ""
    )
    name_city_dupes = name_city.where(name_city.ne("") & name_city.duplicated(keep=False), "")
    keys = []
    match_types = []
    for e, p, nc in zip(email_dupes, phone_dupes, name_city_dupes):
        if e and p:
            keys.append("EMAIL_PHONE|" + e + "|" + p)
            match_types.append("Email and phone match")
        elif e:
            keys.append("EMAIL|" + e)
            match_types.append("Exact email match")
        elif p:
            keys.append("PHONE|" + p)
            match_types.append("Exact phone match")
        elif nc:
            keys.append("NAME_CITY|" + nc)
            match_types.append("Fuzzy name + city match")
        else:
            keys.append("UNIQUE|" + str(len(keys)))
            match_types.append("Unique")
    work["duplicate_key"] = keys
    work["duplicate_match_type"] = match_types
    work["record_completeness_score"] = work.apply(completeness, axis=1)
    work["updated_dt"] = pd.to_datetime(work["updated_at"], errors="coerce")
    group_ids = {key: f"DUP{idx:04d}" for idx, key in enumerate(sorted(work["duplicate_key"].unique()), start=1)}
    work["possible_duplicate_group_id"] = work["duplicate_key"].map(group_ids)
    work["email_match_flag"] = work["duplicate_match_type"].isin(["Exact email match", "Email and phone match"])
    work["phone_match_flag"] = work["duplicate_match_type"].isin(["Exact phone match", "Email and phone match"])
    work["name_city_match_flag"] = work["duplicate_match_type"].eq("Fuzzy name + city match")
    keep_idx = []
    for _, group in work.groupby("duplicate_key", sort=False):
        if len(group) == 1:
            keep_idx.append(group.index[0])
            continue
        ranked = group.assign(
            has_event=group["clean_event_attendance_status"].isin(["Registered", "Attended", "No Show"]).astype(int),
            has_partner=group["clean_partner_status"].ne("Unknown").astype(int),
            has_testimonial=group["testimonial_text"].fillna("").astype(str).str.strip().ne("").astype(int),
        ).sort_values(
            ["record_completeness_score", "updated_dt", "has_event", "has_partner", "has_testimonial"],
            ascending=[False, False, False, False, False],
        )
        keep_idx.append(ranked.index[0])
    keep_set = set(keep_idx)
    work["latest_update_flag"] = work.groupby("duplicate_key")["updated_dt"].transform("max").eq(work["updated_dt"])
    work["keep_or_remove"] = work.index.map(lambda idx: "Keep" if idx in keep_set else "Remove")
    work["duplicate_resolution_reason"] = work.apply(
        lambda r: "Unique record"
        if r["duplicate_match_type"] == "Unique"
        else (
            "Kept best record using valid contact fields, completeness score, updated date, event data, partner status, and testimonial/referral data"
            if r["keep_or_remove"] == "Keep"
            else "Removed lower-ranked duplicate after email, phone, or name-city match"
        ),
        axis=1,
    )
    duplicate_table = work[
        [
            "contact_id",
            "possible_duplicate_group_id",
            "duplicate_match_type",
            "email_match_flag",
            "phone_match_flag",
            "name_city_match_flag",
            "record_completeness_score",
            "latest_update_flag",
            "keep_or_remove",
            "duplicate_resolution_reason",
        ]
    ].rename(columns={"contact_id": "original_contact_id"})
    master = work[work["keep_or_remove"].eq("Keep")].drop(columns=["duplicate_key", "updated_dt"]).copy()
    return master, duplicate_table


def clean_crm() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(RAW_DIR / "raw_messy_crm_export.csv", dtype=str).fillna("")
    df["clean_agent_name"] = df["agent_name"].map(proper)
    df["clean_first_name"] = df["first_name"].map(proper)
    df["clean_last_name"] = df["last_name"].map(proper)
    df["clean_email"] = df["email"].map(clean_email)
    df["email_domain"] = df["clean_email"].str.split("@").str[-1].where(df["clean_email"].str.contains("@"), "")
    df["email_issue_type"] = df["clean_email"].map(email_issue)
    df["email_valid_flag"] = df["email_issue_type"].map(lambda x: "Valid" if x == "Valid" else "Invalid")
    df["clean_mobile_number"] = df["mobile_number"].map(normalize_phone)
    df["phone_issue_type"] = df.apply(lambda r: phone_issue(r["clean_mobile_number"], r["mobile_number"]), axis=1)
    df["phone_valid_flag"] = df["phone_issue_type"].map(lambda x: "Valid" if x == "Valid" else "Invalid")
    df["clean_city"] = df["city"].map(proper)
    df["clean_province"] = df.apply(
        lambda r: CITY_REGION.get(r["clean_city"], (proper(r["province"]), proper(r["region"])))[0], axis=1
    )
    df["clean_region"] = df.apply(
        lambda r: CITY_REGION.get(r["clean_city"], (proper(r["province"]), proper(r["region"])))[1], axis=1
    )
    df["clean_partner_status"] = df["partner_status"].map(map_partner)
    df["clean_production_tier"] = df["production_tier"].map(map_production)
    df["clean_event_attendance_status"] = df["event_attendance_status"].map(map_attendance)
    df["clean_sms_response"] = df["sms_response"].map(map_sms)
    master, duplicate_table = deduplicate(df)
    duplicate_ids = set(duplicate_table.loc[duplicate_table["keep_or_remove"].eq("Remove"), "original_contact_id"])
    master["contactability_status"] = master.apply(
        lambda r: contactability(r["email_issue_type"], r["phone_issue_type"]), axis=1
    )
    master["call_priority"] = master.apply(call_priority, axis=1)
    master["recommended_script_angle"] = master.apply(script_angle, axis=1)
    audit = df[
        [
            "contact_id",
            "agent_name",
            "clean_email",
            "clean_mobile_number",
            "email_valid_flag",
            "phone_valid_flag",
            "email_issue_type",
            "phone_issue_type",
        ]
    ].copy()
    audit["contactability_status"] = audit.apply(
        lambda r: contactability(
            "Valid" if r["email_valid_flag"] == "Valid" else r["email_issue_type"],
            "Valid" if r["phone_valid_flag"] == "Valid" else r["phone_issue_type"],
        ),
        axis=1,
    )
    audit["recommended_fix"] = audit.apply(
        lambda r: recommended_fix(r["email_issue_type"], r["phone_issue_type"], r["contact_id"] in duplicate_ids), axis=1
    )
    return master, duplicate_table, audit


def build_segments(master: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cols = [
        "clean_city",
        "clean_region",
        "assigned_sales_rep",
        "clean_agent_name",
        "clean_mobile_number",
        "clean_email",
        "clean_partner_status",
        "clean_production_tier",
        "call_priority",
        "recommended_script_angle",
    ]
    by_location = master[cols].sort_values(["clean_region", "clean_city", "call_priority"]).rename(
        columns={
            "clean_city": "city",
            "clean_region": "region",
            "clean_agent_name": "agent_name",
            "clean_partner_status": "partner_status",
            "clean_production_tier": "production_tier",
        }
    )
    by_partner = by_location.copy()
    by_partner["segment"] = by_partner["partner_status"].map(
        {"Partner": "Existing Partners", "Non-Partner": "Non-Partner Leads", "Prospect": "Prospects"}
    ).fillna("Unknown Status")
    by_partner = by_partner[["segment"] + [c for c in by_partner.columns if c != "segment"]].sort_values(
        ["segment", "call_priority", "city"]
    )
    by_tier = by_location.copy()
    by_tier["segment"] = by_tier["production_tier"]
    by_tier = by_tier[["segment"] + [c for c in by_tier.columns if c != "segment"]].sort_values(
        ["segment", "call_priority", "city"]
    )
    return by_location, by_partner, by_tier


def build_event_tracker(master: pd.DataFrame) -> pd.DataFrame:
    events = pd.read_csv(RAW_DIR / "raw_event_registration_export.csv", dtype=str).fillna("")
    events["clean_email"] = events["email"].map(clean_email)
    events["clean_mobile_number"] = events["mobile_number"].map(normalize_phone)
    m = master[
        [
            "contact_id",
            "clean_agent_name",
            "clean_email",
            "clean_mobile_number",
            "clean_city",
            "clean_partner_status",
            "clean_production_tier",
            "assigned_sales_rep",
            "email_valid_flag",
            "phone_valid_flag",
        ]
    ].copy()
    email_map = m[m["clean_email"].ne("")].drop_duplicates("clean_email").set_index("clean_email")
    phone_map = m[m["clean_mobile_number"].ne("")].drop_duplicates("clean_mobile_number").set_index("clean_mobile_number")
    rows = []
    for _, row in events.iterrows():
        match = None
        if row["clean_email"] in email_map.index:
            match = email_map.loc[row["clean_email"]]
        elif row["clean_mobile_number"] in phone_map.index:
            match = phone_map.loc[row["clean_mobile_number"]]
        attended = "Yes" if str(row["attended_flag"]).strip().lower() in {"yes", "true", "1"} else "No"
        reg_status = clean_spaces(row["registration_status"]).title()
        invalid = match is None
        if invalid:
            priority = "Manual Review"
            action = "Validate contact details"
            owner = "Ops Review"
        elif attended == "Yes":
            priority = "High"
            action = "Send thank-you message"
            owner = match["assigned_sales_rep"]
        elif reg_status in {"Registered", "Confirmed"}:
            priority = "Medium"
            action = "Send event recording"
            owner = match["assigned_sales_rep"]
        else:
            priority = "Low"
            action = "Invite to consultation"
            owner = match["assigned_sales_rep"] if match is not None else "Ops Review"
        due = pd.to_datetime(row["event_date"], errors="coerce")
        due_date = (due + timedelta(days=2)).date().isoformat() if not pd.isna(due) else ""
        rows.append(
            {
                "event_name": row["event_name"],
                "event_date": row["event_date"],
                "registration_id": row["registration_id"],
                "contact_id": "" if match is None else match["contact_id"],
                "agent_name": proper(row["agent_name"]) if match is None else match["clean_agent_name"],
                "clean_email": row["clean_email"],
                "clean_mobile_number": row["clean_mobile_number"],
                "city": proper(row["city"]) if match is None else match["clean_city"],
                "partner_status": "Unknown" if match is None else match["clean_partner_status"],
                "production_tier": "Unknown" if match is None else match["clean_production_tier"],
                "registration_status": reg_status,
                "attended_flag": attended,
                "check_in_time": row["check_in_time"],
                "follow_up_priority": priority,
                "follow_up_owner": owner,
                "follow_up_due_date": due_date,
                "follow_up_status": "Invalid Contact" if invalid else "Not Started",
                "recommended_next_action": action,
            }
        )
    tracker = pd.DataFrame(rows).drop_duplicates(["event_name", "clean_email", "clean_mobile_number"], keep="first")
    return tracker


def referral_quality(row: pd.Series) -> int:
    score = 0
    if normalize_phone(row.get("referral_contact")) and phone_issue(normalize_phone(row.get("referral_contact")), row.get("referral_contact")) == "Valid":
        score += 30
    if row.get("clean_partner_status") == "Partner":
        score += 20
    if row.get("clean_production_tier") == "Top Producer":
        score += 20
    if proper(row.get("referral_city")) in CITY_REGION:
        score += 15
    if str(row.get("permission_to_use_testimonial", "")).strip().lower() in {"yes", "y"}:
        score += 10
    if not text(row.get("referral_contact")):
        score -= 20
    return max(0, min(100, score))


def build_referral_and_testimonials(master: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    refs = pd.read_csv(RAW_DIR / "raw_referral_testimonial_export.csv", dtype=str).fillna("")
    refs["clean_email"] = refs["email"].map(clean_email)
    refs["clean_mobile_number"] = refs["mobile_number"].map(normalize_phone)
    m = master[
        ["contact_id", "clean_agent_name", "clean_email", "clean_mobile_number", "clean_partner_status", "clean_production_tier", "assigned_sales_rep"]
    ]
    email_map = m[m["clean_email"].ne("")].drop_duplicates("clean_email").set_index("clean_email")
    phone_map = m[m["clean_mobile_number"].ne("")].drop_duplicates("clean_mobile_number").set_index("clean_mobile_number")
    referral_rows = []
    testimonial_rows = []
    for _, row in refs.iterrows():
        match = None
        if row["clean_email"] in email_map.index:
            match = email_map.loc[row["clean_email"]]
        elif row["clean_mobile_number"] in phone_map.index:
            match = phone_map.loc[row["clean_mobile_number"]]
        source_contact = "" if match is None else match["contact_id"]
        partner = "Unknown" if match is None else match["clean_partner_status"]
        tier = "Unknown" if match is None else match["clean_production_tier"]
        assigned = "Ops Review" if match is None else match["assigned_sales_rep"]
        enriched = row.to_dict() | {"clean_partner_status": partner, "clean_production_tier": tier}
        quality = referral_quality(pd.Series(enriched))
        consent = "Consent Granted" if str(row["permission_to_use_testimonial"]).strip().lower() in {"yes", "y"} else "No Consent"
        submitted = pd.to_datetime(row["submitted_at"], errors="coerce")
        due = (submitted + timedelta(days=3)).date().isoformat() if not pd.isna(submitted) else ""
        next_action = "Contact referral" if quality >= 50 and consent != "No Consent" else "Validate consent and contact details"
        referral_rows.append(
            {
                "referral_id": row["testimonial_id"].replace("TST", "REF"),
                "source_contact_id": source_contact,
                "source_agent_name": proper(row["agent_name"]),
                "referral_name": proper(row["referral_name"]),
                "referral_contact": normalize_phone(row["referral_contact"]),
                "referral_city": proper(row["referral_city"]),
                "referral_status": clean_spaces(row["referral_status"]).title(),
                "referral_quality_score": quality,
                "consent_status": consent,
                "assigned_sales_rep": assigned,
                "follow_up_due_date": due,
                "follow_up_status": "Not Started" if quality >= 40 else "Needs Manual Review",
                "next_action": next_action,
            }
        )
        clean_text = clean_spaces(row["testimonial_text"])
        permission = "Yes" if str(row["permission_to_use_testimonial"]).strip().lower() in {"yes", "y"} else "No"
        theme = testimonial_theme(clean_text)
        canva_quote = canva_quote_text(clean_text)
        approved = "Yes" if permission == "Yes" and canva_quote != "Needs manual review." else "No"
        testimonial_rows.append(
            {
                "testimonial_id": row["testimonial_id"],
                "contact_id": source_contact,
                "agent_name": proper(row["agent_name"]),
                "preferred_display_name": clean_spaces(row["preferred_display_name"]) or "Anonymous",
                "clean_testimonial_text": clean_text,
                "testimonial_theme": theme,
                "permission_to_use_testimonial": permission,
                "canva_ready_quote": canva_quote,
                "suggested_design_style": "Professional dark blue card",
                "suggested_caption": caption_for(theme, canva_quote),
                "use_in_marketing_flag": approved,
            }
        )
    return (
        pd.DataFrame(referral_rows).drop_duplicates(["source_agent_name", "referral_name", "referral_contact"], keep="first"),
        pd.DataFrame(testimonial_rows).drop_duplicates(["contact_id", "clean_testimonial_text"], keep="first"),
    )


def testimonial_theme(value: str) -> str:
    low = value.lower()
    if not low:
        return "Other"
    if "event" in low:
        return "Event Experience"
    if "pipeline" in low or "growth" in low:
        return "Business Growth"
    if "partner" in low or "partnership" in low:
        return "Partnership Value"
    if "responsive" in low or "team" in low:
        return "Customer Support"
    if "training" in low or "scripts" in low:
        return "Training Quality"
    if "network" in low:
        return "Networking"
    return "Other"


def canva_quote_text(value: str) -> str:
    value = clean_spaces(value)
    if len(value) < 35:
        return "Needs manual review."
    if len(value) <= 145:
        return value
    return value[:142].rsplit(" ", 1)[0] + "..."


def caption_for(theme: str, quote: str) -> str:
    if quote == "Needs manual review.":
        return "Review the original testimonial before using in marketing."
    return f"A quick note from our agent community on {theme.lower()}."


def summary_tables(master: pd.DataFrame, audit: pd.DataFrame, event_tracker: pd.DataFrame, referrals: pd.DataFrame, testimonials: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "contacts_by_region": master["clean_region"].value_counts().rename_axis("region").reset_index(name="contacts"),
        "contacts_by_partner_status": master["clean_partner_status"].value_counts().rename_axis("partner_status").reset_index(name="contacts"),
        "contacts_by_production_tier": master["clean_production_tier"].value_counts().rename_axis("production_tier").reset_index(name="contacts"),
        "event_attendance_by_city": event_tracker.groupby(["city", "attended_flag"]).size().reset_index(name="registrations"),
        "follow_up_priority_by_sales_rep": event_tracker.groupby(["follow_up_owner", "follow_up_priority"]).size().reset_index(name="registrations"),
        "invalid_contact_issues": audit.groupby(["email_issue_type", "phone_issue_type"]).size().reset_index(name="records"),
        "referrals_by_status": referrals["referral_status"].value_counts().rename_axis("referral_status").reset_index(name="referrals"),
        "testimonials_by_theme": testimonials["testimonial_theme"].value_counts().rename_axis("testimonial_theme").reset_index(name="testimonials"),
    }


def write_docs(metrics: dict) -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    readme = f"""# CRM & Event Marketing Data Hygiene System

## Project Overview

Built an Excel-based CRM data hygiene and event marketing workflow to clean duplicate records, validate contact fields, segment lead lists, and prepare post-event follow-up datasets for marketing and sales teams.

## Business Problem

Marketing and sales teams often work from CRM exports that contain duplicate contacts, invalid emails, inconsistent phone formats, incomplete event records, and scattered referral or testimonial data. Those issues create duplicate outreach, missed follow-ups, low campaign accuracy, and unreliable reporting.

## Dataset Description

This repository uses synthetic data only. The workflow starts with {metrics['raw_crm_records']:,} raw CRM records, {metrics['event_registrations']:,} event registration rows, and {metrics['referral_submissions']:,} referral or testimonial rows. The data intentionally includes missing values, placeholder emails, mixed phone formats, inconsistent category labels, duplicate CRM records, duplicate event registrations, and duplicate referral submissions.

## Cleaning Workflow

The pipeline standardizes names, emails, mobile numbers, locations, partner statuses, production tiers, event attendance labels, and SMS responses. It then scores record completeness, identifies duplicate groups, keeps the highest-quality record, and outputs a cleaned master database.

## Duplicate Resolution Logic

Records are grouped by normalized email, normalized mobile number, or a name and city fallback. The retained record is selected by valid email and phone, completeness score, most recent update date, event attendance data, partner status, and testimonial or referral data.

## Contact Validation Logic

Email validation flags missing emails, placeholder emails, missing `@` signs, and invalid-looking domains. Phone validation normalizes Philippine mobile numbers into `+63` format where possible and flags missing, too-short, too-long, landline, and text-only values.

## Event Registration Workflow

The event tracker matches registrations back to cleaned contacts, removes duplicate event rows, assigns follow-up owners, calculates follow-up priority, sets due dates, and recommends next actions.

## Referral and Testimonial Workflow

Referral records are scored based on contact completeness, source contact value, target market, and consent. Testimonials are cleaned, themed, converted into Canva-ready quote extracts, and marked for marketing use only when permission and quality are sufficient.

## Dashboard Summary

The workbook includes KPI cards and pivot-style summary tables for regions, partner status, production tiers, event attendance, follow-up priorities, invalid contact issues, referrals, and testimonials.

## Key Outputs

- Cleaned unique contacts: {metrics['cleaned_unique_contacts']:,}
- Duplicate records removed: {metrics['duplicates_removed']:,}
- Invalid emails flagged: {metrics['invalid_emails']:,}
- Invalid phone numbers flagged: {metrics['invalid_phones']:,}
- Contactable leads: {metrics['contactable_leads']:,}
- Event attendees tracked: {metrics['event_attendees']:,}
- Referrals prepared for follow-up: {metrics['referrals_prepared']:,}
- Testimonials approved for use: {metrics['testimonials_approved']:,}

## Business Value

The workflow improves CRM reliability, reduces duplicate outreach, helps sales representatives prioritize high-value contacts, supports post-event follow-up, organizes referrals, and prepares testimonial content for marketing review.

## Tools Used

Excel, Google Sheets-compatible formulas, Power Query-style cleaning logic, XLOOKUP, VLOOKUP, INDEX-MATCH, PivotTables, conditional formatting, data validation, and Python/Pandas for reproducible synthetic data generation.

## How To Run

```bash
pip install -r requirements.txt
python src/generate_synthetic_crm_data.py
python src/clean_crm_data.py
python src/create_excel_workbook.py
```

## Portfolio Summary

CRM & Event Marketing Data Hygiene System: Built an Excel-based CRM data hygiene and event marketing workflow to clean duplicate records, validate contact fields, segment lead lists, and prepare post-event follow-up datasets for marketing and sales teams.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")

    (DOCS_DIR / "data_dictionary.md").write_text(
        """# Data Dictionary

## Raw CRM Export

Core source table containing contact identity, contact channels, location, segmentation, event history, sales ownership, notes, consent, and timestamps.

## Cleaned Master Database

Deduplicated contact table with normalized name, email, mobile, location, partner status, production tier, event attendance, SMS response, contactability status, call priority, and recommended script angle fields.

## Duplicate Resolution Table

Audit table listing original contact ID, duplicate group, match type, email and phone flags, record completeness score, latest update flag, keep/remove decision, and resolution reason.

## Invalid Contact Audit

Operational exception table for records with missing, invalid, duplicate, or manually reviewable contact details.

## Event Registration Tracker

Post-event follow-up table that joins registration data to cleaned contacts and assigns priority, owner, due date, status, and recommended action.

## Referral and Testimonial Tables

Referral tracker scores referrals for follow-up readiness. Testimonial formatting prepares consented quote extracts for marketing review.
""",
        encoding="utf-8",
    )
    (DOCS_DIR / "cleaning_rules_documentation.md").write_text(
        """# Cleaning Rules Documentation

## Power Query-Style Workflow

1. Import raw CRM export.
2. Remove blank rows.
3. Trim and clean text columns.
4. Standardize capitalization for names and locations.
5. Normalize email addresses by trimming, lowercasing, and splitting domains.
6. Normalize phone values by removing punctuation and converting Philippine mobile formats to `+63`.
7. Replace inconsistent category values for partner status, production tier, event attendance, and SMS response.
8. Merge with event registration export using normalized email and mobile number.
9. Merge with referral and testimonial export using normalized email and mobile number.
10. Add validation columns for email, phone, contactability, and manual review needs.
11. Add duplicate group identifiers using email, phone, and name-city matching.
12. Sort by completeness score, update date, event data, partner status, and testimonial/referral data.
13. Keep the best record per duplicate group.
14. Load the cleaned master table, audit table, segmented call lists, and dashboard summaries.

## Pseudo M Code

```powerquery
Source = Csv.Document(File.Contents("raw_messy_crm_export.csv"), [Delimiter=",", Encoding=65001]),
PromotedHeaders = Table.PromoteHeaders(Source),
TrimmedText = Table.TransformColumns(PromotedHeaders, TextColumns, each Text.Trim(Text.Clean(_))),
ProperNames = Table.TransformColumns(TrimmedText, NameColumns, each Text.Proper(_)),
LowerEmail = Table.TransformColumns(ProperNames, {{"email", each Text.Lower(Text.Trim(_)), type text}}),
EmailFlags = Table.AddColumn(LowerEmail, "email_valid_flag", each if Text.Contains([email], "@") and Text.Contains([email], ".") then "Valid" else "Invalid"),
PhoneDigits = Table.AddColumn(EmailFlags, "phone_digits", each Text.Select([mobile_number], {"0".."9"})),
NormalizedPhone = Table.AddColumn(PhoneDigits, "clean_mobile_number", each NormalizePhilippineMobile([phone_digits])),
StandardCategories = Table.ReplaceValue(NormalizedPhone, each [partner_status], each StandardizePartner([partner_status]), Replacer.ReplaceValue, {"partner_status"}),
MergedEvents = Table.NestedJoin(StandardCategories, {"clean_email"}, EventRegistrations, {"clean_email"}, "Events", JoinKind.LeftOuter),
MergedReferrals = Table.NestedJoin(MergedEvents, {"clean_email"}, Referrals, {"clean_email"}, "Referrals", JoinKind.LeftOuter),
CompletenessScore = Table.AddColumn(MergedReferrals, "record_completeness_score", each ScoreRecord(_)),
DuplicateGroups = Table.Group(CompletenessScore, {"duplicate_key"}, {{"Rows", each Table.Sort(_, {{"record_completeness_score", Order.Descending}, {"updated_at", Order.Descending}})}}),
BestRecord = Table.TransformColumns(DuplicateGroups, {"Rows", each Table.FirstN(_, 1)}),
CleanedMaster = Table.ExpandTableColumn(BestRecord, "Rows", Table.ColumnNames(CompletenessScore))
```
""",
        encoding="utf-8",
    )
    (DOCS_DIR / "duplicate_resolution_logic.md").write_text(
        """# Duplicate Resolution Logic

Duplicate groups are identified in this order:

1. Email and phone match.
2. Exact normalized email match.
3. Exact normalized phone match.
4. Fuzzy fallback using cleaned agent name plus cleaned city.

The keep record is selected by:

1. Valid email and valid phone.
2. Highest record completeness score.
3. Most recent `updated_at`.
4. Presence of event attendance data.
5. Presence of partner status.
6. Presence of testimonial or referral data.

All lower-ranked records are marked `Remove` in the duplicate resolution table so the decision remains auditable.
""",
        encoding="utf-8",
    )
    (DOCS_DIR / "portfolio_case_study.md").write_text(
        f"""# CRM & Event Marketing Data Hygiene System

## Context

Marketing and sales teams often rely on CRM exports with duplicate records, invalid contact details, inconsistent segmentation fields, and incomplete event follow-up data. These issues reduce campaign accuracy, waste sales time, and make post-event engagement harder to manage.

## Objective

Build a practical Excel-based workflow that cleans CRM records, removes duplicates, validates emails and phone numbers, segments leads, tracks event registrations, and prepares referral/testimonial data for follow-up.

## What I Built

- Raw messy CRM export.
- Cleaned master contact database.
- Duplicate-removal logic.
- Invalid email/contact audit.
- Segmented call lists.
- Event registration tracker.
- Referral tracker.
- Testimonial formatting sheet.
- Dashboard summary.

## Tools Used

Excel, Power Query-style cleaning logic, XLOOKUP, VLOOKUP, INDEX-MATCH, PivotTables, conditional formatting, and Python/Pandas for synthetic data generation.

## Key Results

- Raw records processed: {metrics['raw_crm_records']:,}
- Unique contacts retained: {metrics['cleaned_unique_contacts']:,}
- Duplicates removed: {metrics['duplicates_removed']:,}
- Invalid emails flagged: {metrics['invalid_emails']:,}
- Invalid phone numbers flagged: {metrics['invalid_phones']:,}
- Contactable leads identified: {metrics['contactable_leads']:,}
- Event attendees tracked: {metrics['event_attendees']:,}
- Referrals prepared for follow-up: {metrics['referrals_prepared']:,}
- Testimonials approved for marketing use: {metrics['testimonials_approved']:,}

## Business Value

The workflow reduces duplicate outreach, improves contactability, prioritizes high-value leads, supports event follow-up, organizes referrals, prepares marketing-ready testimonials, and improves CRM reliability.

## Limitations

- Dataset is synthetic.
- Validation rules are simplified.
- Real CRM implementation would require live integrations and human review.
- Phone and email validation would be stronger with third-party validation APIs.

## Next Steps

- Connect to real CRM exports.
- Automate recurring cleanup.
- Add an email verification API.
- Add a CRM upload template.
- Add a Power BI dashboard.
- Add sales rep performance tracking.

## LinkedIn/GitHub Positioning Copy

Title: CRM & Event Marketing Data Hygiene System

Short description: Built an Excel-based CRM data hygiene and event marketing workflow to clean duplicate records, validate contact fields, segment lead lists, and prepare post-event follow-up datasets for marketing and sales teams.

Bullet points:

- Cleaned and standardized messy CRM exports with duplicate, invalid, and incomplete contact records.
- Built duplicate-resolution logic using normalized email, mobile number, and name-location matching.
- Created segmented call lists by city, partner status, production tier, and follow-up priority.
- Designed event registration, referral tracking, and testimonial formatting sheets for post-event marketing workflows.
- Documented Excel formulas, Power Query-style cleaning steps, and dashboard-ready summary tables.

Tools: Excel, Google Sheets, Power Query, XLOOKUP, VLOOKUP, INDEX-MATCH, PivotTables, conditional formatting, Python/Pandas.
""",
        encoding="utf-8",
    )
    (DOCS_DIR / "canva_testimonial_mockup_brief.md").write_text(
        """# Canva Testimonial Mockup Brief

## Canvas Size Recommendation

Use a 1080 x 1080 px square canvas for LinkedIn and Instagram feed reuse. For carousel posts, duplicate the same layout across 3 to 5 cards.

## Brand Colors

- Dark blue: `#17375E`
- White: `#FFFFFF`
- Light gray: `#F3F6FA`
- Accent blue: `#2F75B5`

## Font Style Suggestion

Use a clean sans-serif font such as Inter, Arial, Aptos, or Canva Sans. Use bold weight for the quote lead-in and regular weight for attribution.

## Layout Guide

1. Add a dark blue background or a white card on a dark blue frame.
2. Place the `canva_ready_quote` in the center with generous spacing.
3. Add `preferred_display_name` below the quote.
4. Add a small theme label such as Event Experience or Partnership Value.
5. Keep the design minimal and quote-focused.

## Fields To Copy From Excel

- `canva_ready_quote`
- `preferred_display_name`
- `testimonial_theme`
- `suggested_caption`
- `permission_to_use_testimonial`
- `use_in_marketing_flag`

## Example Testimonial Card Copy

"The event helped me organize my client follow up and referral conversations."

Display name: Mika S.

Theme: Event Experience

## Example LinkedIn Caption

A quick note from our agent community on event experience.

## Screenshot Placeholder Instructions

After creating the Canva mockup, export a PNG and replace `assets/testimonial_mockup_placeholder.png`. Use the dashboard and cleaned table screenshots to replace the remaining placeholder PNGs.
""",
        encoding="utf-8",
    )
    (REPORTS_DIR / "executive_summary.md").write_text(
        f"""# Executive Summary

The workflow converted a messy CRM export into a cleaned master contact database by standardizing names, emails, phone numbers, locations, partner statuses, event attendance labels, and production tiers. Duplicate records were resolved using email, mobile number, and name-location matching. Invalid contact records were flagged for manual review, while valid contacts were segmented into location-based, partner-based, and production-tier-based call lists.

## Results

- Raw CRM records processed: {metrics['raw_crm_records']:,}
- Cleaned unique contacts retained: {metrics['cleaned_unique_contacts']:,}
- Duplicate records removed: {metrics['duplicates_removed']:,}
- Invalid emails flagged: {metrics['invalid_emails']:,}
- Invalid phone numbers flagged: {metrics['invalid_phones']:,}
- Contactable leads identified: {metrics['contactable_leads']:,}
- Event registrants tracked: {metrics['event_registrations']:,}
- Event attendees tracked: {metrics['event_attendees']:,}
- Referrals prepared for follow-up: {metrics['referrals_prepared']:,}
- Testimonials approved for marketing use: {metrics['testimonials_approved']:,}

## Sales and Marketing Impact

The final lists support cleaner campaign targeting, faster sales follow-up, better prioritization of high-value leads, and more organized event and referral workflows.

## Recommended Next Steps

1. Connect the workflow to recurring CRM exports.
2. Add third-party email and phone validation.
3. Create a CRM re-upload template for cleaned records.
4. Build a Power BI dashboard from the processed CSV outputs.
5. Add sales rep follow-up performance tracking.
""",
        encoding="utf-8",
    )
    (REPORTS_DIR / "marketing_follow_up_recommendations.md").write_text(
        """# Marketing Follow-Up Recommendations

## High Priority

Contact top producers, event attendees, and interested SMS responders within two business days. Use a consultative script focused on next events, partnership value, and referrals.

## Medium Priority

Follow up with mid producers and no-show registrants using event recordings, recap emails, and a second invitation.

## Low Priority

Re-engage low-production or unknown-status leads through nurture campaigns before assigning direct sales time.

## Manual Review

Route records with invalid contact details to operations for email and phone correction before sales outreach.
""",
        encoding="utf-8",
    )


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    master, duplicate_table, audit = clean_crm()
    by_location, by_partner, by_tier = build_segments(master)
    event_tracker = build_event_tracker(master)
    referral_tracker, testimonial_formatting = build_referral_and_testimonials(master)
    tables = summary_tables(master, audit, event_tracker, referral_tracker, testimonial_formatting)

    master.to_csv(PROCESSED_DIR / "cleaned_master_contact_database.csv", index=False)
    duplicate_table.to_csv(PROCESSED_DIR / "duplicate_resolution_table.csv", index=False)
    audit.to_csv(PROCESSED_DIR / "invalid_contact_audit_table.csv", index=False)
    by_location.to_csv(PROCESSED_DIR / "segmented_call_list_location.csv", index=False)
    by_partner.to_csv(PROCESSED_DIR / "segmented_call_list_partner_status.csv", index=False)
    by_tier.to_csv(PROCESSED_DIR / "segmented_call_list_production_tier.csv", index=False)
    event_tracker.to_csv(PROCESSED_DIR / "final_event_registration_tracker.csv", index=False)
    referral_tracker.to_csv(PROCESSED_DIR / "final_post_event_referral_tracker.csv", index=False)
    testimonial_formatting.to_csv(PROCESSED_DIR / "formatted_testimonial_extracts.csv", index=False)
    for name, table in tables.items():
        table.to_csv(PROCESSED_DIR / f"summary_{name}.csv", index=False)

    metrics = {
        "raw_crm_records": int(pd.read_csv(RAW_DIR / "raw_messy_crm_export.csv").shape[0]),
        "cleaned_unique_contacts": int(master.shape[0]),
        "duplicates_removed": int((duplicate_table["keep_or_remove"] == "Remove").sum()),
        "invalid_emails": int((audit["email_valid_flag"] == "Invalid").sum()),
        "invalid_phones": int((audit["phone_valid_flag"] == "Invalid").sum()),
        "contactable_leads": int(master["contactability_status"].str.startswith("Contactable by").sum()),
        "event_registrations": int(event_tracker.shape[0]),
        "event_attendees": int((event_tracker["attended_flag"] == "Yes").sum()),
        "referral_submissions": int(pd.read_csv(RAW_DIR / "raw_referral_testimonial_export.csv").shape[0]),
        "referrals_prepared": int(referral_tracker.shape[0]),
        "testimonials_approved": int((testimonial_formatting["use_in_marketing_flag"] == "Yes").sum()),
    }
    (PROCESSED_DIR / "project_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_docs(metrics)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
