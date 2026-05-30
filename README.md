# CRM & Event Marketing Data Hygiene System

## Project Overview

Built an Excel-based CRM data hygiene and event marketing workflow to clean duplicate records, validate contact fields, segment lead lists, and prepare post-event follow-up datasets for marketing and sales teams.

## Business Problem

Marketing and sales teams often work from CRM exports that contain duplicate contacts, invalid emails, inconsistent phone formats, incomplete event records, and scattered referral or testimonial data. Those issues create duplicate outreach, missed follow-ups, low campaign accuracy, and unreliable reporting.

## Dataset Description

This repository uses synthetic data only. The workflow starts with 1,500 raw CRM records, 512 event registration rows, and 345 referral or testimonial rows. The data intentionally includes missing values, placeholder emails, mixed phone formats, inconsistent category labels, duplicate CRM records, duplicate event registrations, and duplicate referral submissions.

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

- Cleaned unique contacts: 1,187
- Duplicate records removed: 313
- Invalid emails flagged: 469
- Invalid phone numbers flagged: 283
- Contactable leads: 1,124
- Event attendees tracked: 107
- Referrals prepared for follow-up: 310
- Testimonials approved for use: 89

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
