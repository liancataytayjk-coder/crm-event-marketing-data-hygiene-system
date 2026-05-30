# Data Dictionary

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
