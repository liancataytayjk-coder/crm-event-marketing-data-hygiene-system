# Cleaning Rules Documentation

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
