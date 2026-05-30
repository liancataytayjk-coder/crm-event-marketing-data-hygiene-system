from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data_raw"
SEED = 42


FIRST_NAMES = [
    "Mika",
    "Carlo",
    "Ana",
    "Ramon",
    "Lia",
    "Jose",
    "Nina",
    "Paolo",
    "Mara",
    "Luis",
    "Iris",
    "Toni",
    "Bea",
    "Marco",
    "Dina",
    "Rafa",
    "Gela",
    "Noel",
    "Kaye",
    "Enzo",
]

LAST_NAMES = [
    "Santos",
    "Reyes",
    "Cruz",
    "Garcia",
    "Mendoza",
    "Torres",
    "Flores",
    "Ramos",
    "Bautista",
    "Villanueva",
    "Aquino",
    "Castillo",
    "Rivera",
    "Navarro",
    "Dela Cruz",
]

CITIES = [
    ("Makati", "Metro Manila", "NCR"),
    ("Taguig", "Metro Manila", "NCR"),
    ("Quezon City", "Metro Manila", "NCR"),
    ("Pasig", "Metro Manila", "NCR"),
    ("Cebu City", "Cebu", "Central Visayas"),
    ("Mandaue", "Cebu", "Central Visayas"),
    ("Davao City", "Davao del Sur", "Davao Region"),
    ("Cagayan de Oro", "Misamis Oriental", "Northern Mindanao"),
    ("Bacolod", "Negros Occidental", "Western Visayas"),
    ("Iloilo City", "Iloilo", "Western Visayas"),
    ("Baguio", "Benguet", "CAR"),
    ("Santa Rosa", "Laguna", "Calabarzon"),
    ("Imus", "Cavite", "Calabarzon"),
    ("San Fernando", "Pampanga", "Central Luzon"),
    ("Angeles", "Pampanga", "Central Luzon"),
]

DOMAINS = ["example.com", "broker.test", "property.invalid", "events.example", "mail.test"]
LEAD_SOURCES = ["Event Booth", "Facebook Lead Ad", "Referral", "Webinar", "Website", "Partner Intro", "Cold List"]
SALES_REPS = ["Rep A", "Rep B", "Rep C", "Rep D", "Rep E", "Rep F"]
EVENTS = [
    ("Agent Growth Summit 2026", "2026-02-12"),
    ("Referral Builder Workshop", "2026-03-18"),
    ("Broker Partner Mixer", "2026-04-22"),
    ("Digital Lead Gen Masterclass", "2026-05-16"),
]

TESTIMONIAL_SENTENCES = [
    "The event helped me organize my client follow up and referral conversations.",
    "I liked the practical scripts and the simple CRM tracking ideas.",
    "The partnership session gave me clearer next steps for growing my pipeline.",
    "The team was responsive and the training felt useful for daily sales work.",
    "The networking session helped me reconnect with other agents in my area.",
    "",
]


def messy_case(value: str, rng: random.Random) -> str:
    value = value.strip()
    roll = rng.random()
    if roll < 0.18:
        return value.upper()
    if roll < 0.36:
        return value.lower()
    if roll < 0.50:
        return f"  {value}  "
    return value


def make_email(first: str, last: str, idx: int, rng: random.Random) -> str:
    base = f"{first}.{last}.{idx}".lower().replace(" ", "")
    email = f"{base}@{rng.choice(DOMAINS)}"
    roll = rng.random()
    if roll < 0.045:
        return ""
    if roll < 0.075:
        return rng.choice(["na@email.com", "test@test.com", "none@none.com"])
    if roll < 0.105:
        return email.replace("@", "")
    if roll < 0.135:
        return email.replace(".", "", 1)
    if roll < 0.23:
        return email.upper()
    if roll < 0.32:
        return f"  {email} "
    return email


def make_phone(idx: int, rng: random.Random) -> str:
    number = f"9{rng.randint(10_000_000, 99_999_999)}{idx % 10}"
    roll = rng.random()
    if roll < 0.05:
        return ""
    if roll < 0.08:
        return "call office"
    if roll < 0.11:
        return number[:7]
    if roll < 0.16:
        return f"(02) 8{rng.randint(100, 999)}-{rng.randint(1000, 9999)}"
    if roll < 0.38:
        return f"09{number[1:]}"
    if roll < 0.60:
        return f"+63 {number[:3]} {number[3:6]} {number[6:]}"
    if roll < 0.82:
        return f"639{number[1:]}"
    return f"09{number[1:4]}-{number[4:7]}-{number[7:]}"


def make_base_records(n: int, rng: random.Random) -> list[dict]:
    records: list[dict] = []
    start = datetime(2025, 7, 1)
    for idx in range(1, n + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        if rng.random() < 0.08:
            first = f"{first} ({rng.choice(['Bong', 'Jun', 'Mhay', 'CJ'])})"
        if rng.random() < 0.06:
            last = f"{last} {rng.choice(['A.', 'M.', 'R.'])}"
        city, province, region = rng.choice(CITIES)
        created = start + timedelta(days=rng.randint(0, 250))
        updated = created + timedelta(days=rng.randint(0, 120))
        event = rng.choice(EVENTS + [("", "")])
        attendance = rng.choice(
            ["Registered", "Attended", "No Show", "Cancelled", "Not Registered", "Yes", "Checked In", "Absent", ""]
        )
        partner_status = rng.choice(["Partner", "partner", "PARTNER", "Yes", "Y", "Non-partner", "No", "N", "Prospect", ""])
        production = rng.choice(
            ["Top Producer", "top producer", "Mid Producer", "Emerging", "New", "Low", "Unknown", "HOT LEAD", ""]
        )
        sms = rng.choice(["Interested", "Not Interested", "Needs Follow-Up", "No Response", "Invalid Number", "HOT LEAD", "Low", ""])
        testimonial = rng.choice(TESTIMONIAL_SENTENCES)
        records.append(
            {
                "contact_id": f"CRM{idx:05d}",
                "agent_name": messy_case(f"{first} {last}", rng),
                "first_name": messy_case(first, rng),
                "last_name": messy_case(last, rng),
                "email": make_email(first, last, idx, rng),
                "mobile_number": make_phone(idx, rng),
                "alternate_phone": make_phone(idx + 10000, rng) if rng.random() < 0.28 else "",
                "city": messy_case(city, rng) if rng.random() > 0.04 else "",
                "province": messy_case(province, rng) if rng.random() > 0.06 else "",
                "region": messy_case(region, rng) if rng.random() > 0.06 else "",
                "partner_status": partner_status,
                "production_tier": production,
                "lead_source": rng.choice(LEAD_SOURCES),
                "referral_source": rng.choice(["Agent Referral", "Client Referral", "Event Speaker", "", "Partner"]),
                "event_attendance_status": attendance,
                "last_event_attended": event[0],
                "event_registration_date": event[1],
                "sms_response": sms,
                "email_opt_in": rng.choice(["Yes", "No", "Y", "N", ""]),
                "call_status": rng.choice(["Not Called", "Left VM", "Connected", "Wrong Number", "Follow Up", ""]),
                "assigned_sales_rep": rng.choice(SALES_REPS),
                "last_contact_date": (updated - timedelta(days=rng.randint(0, 40))).date().isoformat(),
                "notes": rng.choice(["Asked for more info", "Prefers SMS", "Interested in referral program", "", "Needs updated number"]),
                "testimonial_text": testimonial,
                "consent_to_contact": rng.choice(["Yes", "No", "Y", "N", ""]),
                "created_at": created.date().isoformat(),
                "updated_at": updated.date().isoformat(),
            }
        )
    return records


def add_duplicate_records(records: list[dict], target_total: int, rng: random.Random) -> list[dict]:
    output = records.copy()
    next_id = len(records) + 1
    while len(output) < target_total:
        base = rng.choice(records).copy()
        dup_type = rng.choice(["email", "phone", "name_city", "event"])
        base["contact_id"] = f"CRM{next_id:05d}"
        base["updated_at"] = (datetime.fromisoformat(base["updated_at"]) + timedelta(days=rng.randint(1, 60))).date().isoformat()
        if dup_type == "email":
            base["agent_name"] = base["agent_name"].replace("a", "ah", 1) if "a" in base["agent_name"].lower() else base["agent_name"]
            base["mobile_number"] = make_phone(next_id, rng)
        elif dup_type == "phone":
            base["email"] = make_email(str(base["first_name"]).split()[0], str(base["last_name"]).split()[0], next_id, rng)
        elif dup_type == "name_city":
            base["email"] = ""
            base["mobile_number"] = make_phone(next_id, rng) if rng.random() < 0.5 else ""
        else:
            base["event_attendance_status"] = rng.choice(["Attended", "Checked In", "Registered"])
            base["last_event_attended"] = rng.choice(EVENTS)[0]
        output.append(base)
        next_id += 1
    return output


def generate_event_registrations(crm: pd.DataFrame, rng: random.Random) -> pd.DataFrame:
    rows = []
    sampled = crm.sample(n=520, random_state=SEED)
    for idx, row in enumerate(sampled.itertuples(index=False), start=1):
        event_name, event_date = rng.choice(EVENTS)
        status = rng.choice(["Registered", "Confirmed", "Cancelled", "Waitlisted", "Attended", "No Show"])
        attended = "Yes" if status in {"Attended", "Confirmed"} and rng.random() < 0.72 else "No"
        rows.append(
            {
                "registration_id": f"REG{idx:05d}",
                "event_name": event_name,
                "event_date": event_date,
                "agent_name": row.agent_name,
                "email": row.email,
                "mobile_number": row.mobile_number,
                "city": row.city,
                "registration_status": status,
                "attended_flag": attended,
                "check_in_time": f"{rng.randint(8, 11)}:{rng.choice(['00', '15', '30', '45'])}" if attended == "Yes" else "",
                "session_interest": rng.choice(["Lead Gen", "Referrals", "CRM Cleanup", "Partnerships", "Training"]),
                "follow_up_priority": rng.choice(["High", "Medium", "Low", ""]),
                "source_campaign": rng.choice(["Email Invite", "SMS Blast", "Facebook", "Partner Referral", "Walk-in"]),
            }
        )
    for extra in range(1, 55):
        dup = rng.choice(rows).copy()
        dup["registration_id"] = f"REG{len(rows) + 1:05d}"
        dup["registration_status"] = rng.choice(["Registered", "Confirmed", dup["registration_status"]])
        rows.append(dup)
    return pd.DataFrame(rows)


def generate_referrals(crm: pd.DataFrame, rng: random.Random) -> pd.DataFrame:
    rows = []
    sampled = crm.sample(n=310, random_state=SEED + 1)
    for idx, row in enumerate(sampled.itertuples(index=False), start=1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        event_name, _ = rng.choice(EVENTS)
        rows.append(
            {
                "testimonial_id": f"TST{idx:05d}",
                "agent_name": row.agent_name,
                "email": row.email,
                "mobile_number": row.mobile_number,
                "referral_name": f"{first} {last}",
                "referral_contact": make_phone(idx + 20000, rng) if rng.random() > 0.18 else "",
                "referral_city": rng.choice(CITIES)[0],
                "referral_status": rng.choice(["New Referral", "Contacted", "Qualified", "Converted", "Not Qualified", "Invalid Contact", "No Consent"]),
                "testimonial_text": rng.choice(TESTIMONIAL_SENTENCES),
                "permission_to_use_testimonial": rng.choice(["Yes", "No", "Y", "N", ""]),
                "preferred_display_name": rng.choice([row.first_name, row.agent_name, "Anonymous", ""]),
                "event_name": event_name,
                "submitted_at": (datetime(2026, 2, 1) + timedelta(days=rng.randint(0, 120))).date().isoformat(),
            }
        )
    for _ in range(35):
        dup = rng.choice(rows).copy()
        dup["testimonial_id"] = f"TST{len(rows) + 1:05d}"
        rows.append(dup)
    return pd.DataFrame(rows)


def main() -> None:
    rng = random.Random(SEED)
    np.random.seed(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    base = make_base_records(1250, rng)
    crm = pd.DataFrame(add_duplicate_records(base, 1500, rng))
    events = generate_event_registrations(crm, rng)
    referrals = generate_referrals(crm, rng)
    crm.to_csv(RAW_DIR / "raw_messy_crm_export.csv", index=False)
    events.to_csv(RAW_DIR / "raw_event_registration_export.csv", index=False)
    referrals.to_csv(RAW_DIR / "raw_referral_testimonial_export.csv", index=False)
    print(f"Generated {len(crm)} CRM records, {len(events)} registrations, {len(referrals)} referrals/testimonials.")


if __name__ == "__main__":
    main()
