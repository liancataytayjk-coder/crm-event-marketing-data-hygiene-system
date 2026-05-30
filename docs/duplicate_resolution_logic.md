# Duplicate Resolution Logic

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
