# R91 and R91b on the generator's own requests

IN-SAMPLE (the checks were written after these splits). `harness/identity_check.py --splits`: R91 on the label's surname and member number (`expect_fields`, the generator's truth, NOT a model's reading) against each email request's own text, and R91b on the record's surname (members/generate.py's output, sha256 53e5340f5e9f); calc.py sha256 400ae4552990. A line on a request whose label is clean is an over-hold: a model reading it right would send it to a person. R91b settings: within 2 letters, words of 4+ letters, 1 letter for a surname of 0 letters or fewer (0: none).

| Measure | Labelled splits | Draft splits (no `expect_fields`) |
|---|---|---|
| Email requests | 1011 in 20 splits | 172 in 3 splits |
| Surnames judged by R91 | 1011 (the label's) | 172 (the record's) |
| Member numbers judged by R91 | 1011 (the label's) | 172 (the request's) |
| R91 lines | 0 | 12 |
| R91b lines | 101 | 19 |
| Clean by the label / held by R91 or R91b | 291 / 26 | no route label |

Requests whose member is not in the members file: none.

## Labelled splits: clean requests held (over-holds)

- hard_dates 0022 (slash_glossed): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- hard_dates 0030 (hard_clean): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- hard_dates 0036 (hard_clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- hard_dates 0051 (hard_clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout 0004 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout 0030 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout2 0042 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout2 0049 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0008 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0041 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0048 (clean): a name close to the surname on record is written in the request ('juillet'): a person confirms (plan 8.3)
- heldout4 0007 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout4 0033 (clean): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- heldout4 0057 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout5 0036 (month_only): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- heldout5 0058 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0002 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0003 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0057 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_ask 0016 (ask_new): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- term_heldout 0048 (retire_clean): a name close to the surname on record is written in the request ('Boucher'): a person confirms (plan 8.3)
- term_heldout 0057 (retire_clean): a name close to the surname on record is written in the request ('from'): a person confirms (plan 8.3)
- term_heldout 0058 (retire_clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout3 0055 (term_confirmed): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- term_tune 0039 (retire_clean): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- tune 0056 (clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)

## Labelled splits: every R91b line

- elect_ground 0002 (quoted_attached, label None): a name close to the surname on record is written in the request ('From'): a person confirms (plan 8.3)
- elect_ground 0008 (current_plan_to_new_plan, label None): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- elect_ground 0019 (quoted_below_silent, label None): a name close to the surname on record is written in the request ('compte', 'Date'): a person confirms (plan 8.3)
- elect_ground 0036 (current_plan_only, label None): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- elect_ground 0047 (current_plan_and_vehicle, label None): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- elect_heldout 0005 (transfer, label None): a name close to the surname on record is written in the request ('compte', 'Date'): a person confirms (plan 8.3)
- elect_heldout 0032 (question, label None): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- elect_transfer 0012 (transfer_no_acceptance, label None): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- elect_transfer 0019 (transfer, label None): a name close to the surname on record is written in the request ('compte'): a person confirms (plan 8.3)
- elect_transfer 0040 (transfer_to_follow, label None): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- elect_transfer 0047 (transfer, label None): a name close to the surname on record is written in the request ('compte'): a person confirms (plan 8.3)
- hard_dates 0022 (slash_glossed, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- hard_dates 0030 (hard_clean, label clean): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- hard_dates 0036 (hard_clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- hard_dates 0037 (relative_date, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- hard_dates 0049 (slash_unglossed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- hard_dates 0051 (hard_clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout 0002 (spouse_unstated, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout 0004 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout 0010 (termination, label review): a name close to the surname on record is written in the request ('mois', 'marié'): a person confirms (plan 8.3)
- heldout 0014 (surname_typo, label review): a name close to the surname on record is written in the request ('Lvaoie'): a person confirms (plan 8.3)
- heldout 0023 (question, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- heldout 0030 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout 0031 (surname_typo, label review): a name close to the surname on record is written in the request ('Bléanger'): a person confirms (plan 8.3)
- heldout 0054 (surname_typo, label review): a name close to the surname on record is written in the request ('Leblnac'): a person confirms (plan 8.3)
- heldout2 0013 (surname_typo, label review): a name close to the surname on record is written in the request ('Pelletire'): a person confirms (plan 8.3)
- heldout2 0020 (surname_typo, label review): a name close to the surname on record is written in the request ('Gauhtier'): a person confirms (plan 8.3)
- heldout2 0023 (surname_typo, label review): a name close to the surname on record is written in the request ('Buochard'): a person confirms (plan 8.3)
- heldout2 0036 (surname_typo, label review): a name close to the surname on record is written in the request ('Date', 'Ctôé'): a person confirms (plan 8.3)
- heldout2 0038 (surname_typo, label review): a name close to the surname on record is written in the request ('Muray'): a person confirms (plan 8.3)
- heldout2 0042 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout2 0049 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout2 0056 (surname_typo, label review): a name close to the surname on record is written in the request ('Trebmlay'): a person confirms (plan 8.3)
- heldout2 0057 (surname_typo, label review): a name close to the surname on record is written in the request ('Gangon'): a person confirms (plan 8.3)
- heldout3 0008 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0015 (mid_month, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0028 (surname_typo, label review): a name close to the surname on record is written in the request ('Boucehr'): a person confirms (plan 8.3)
- heldout3 0031 (other_request, label review): a name close to the surname on record is written in the request ('noter', 'Date'): a person confirms (plan 8.3)
- heldout3 0041 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0048 (clean, label clean): a name close to the surname on record is written in the request ('juillet'): a person confirms (plan 8.3)
- heldout3 0049 (wrong_dob, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout3 0055 (spouse_contradicts, label review): a name close to the surname on record is written in the request ('Morin'): a person confirms (plan 8.3)
- heldout3 0057 (no_dob, label review): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- heldout4 0001 (wrong_sender, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout4 0007 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout4 0020 (surname_typo, label review): a name close to the surname on record is written in the request ('Lavioe'): a person confirms (plan 8.3)
- heldout4 0023 (wrong_sender, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- heldout4 0033 (clean, label clean): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- heldout4 0046 (wrong_sender, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout4 0057 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout5 0015 (question, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout5 0033 (surname_typo, label review): a name close to the surname on record is written in the request ('Gautheir'): a person confirms (plan 8.3)
- heldout5 0036 (month_only, label clean): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- heldout5 0050 (surname_typo, label review): a name close to the surname on record is written in the request ('Pleletier'): a person confirms (plan 8.3)
- heldout5 0058 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0002 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0003 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0033 (wrong_dob, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout6 0040 (surname_typo, label review): a name close to the surname on record is written in the request ('Bouchadr'): a person confirms (plan 8.3)
- heldout6 0043 (wrong_sender, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- heldout6 0057 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout7 0001 (surname_typo, label review): a name close to the surname on record is written in the request ('Trmeblay'): a person confirms (plan 8.3)
- heldout7 0013 (surname_typo, label review): a name close to the surname on record is written in the request ('Ggané'): a person confirms (plan 8.3)
- heldout7 0017 (termination, label review): a name close to the surname on record is written in the request ('Quelles'): a person confirms (plan 8.3)
- heldout7 0045 (surname_typo, label review): a name close to the surname on record is written in the request ('Bregeron'): a person confirms (plan 8.3)
- heldout7 0047 (mid_month, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout8 0013 (clean, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- heldout8 0021 (surname_typo, label review): a name close to the surname on record is written in the request ('Campebll'): a person confirms (plan 8.3)
- heldout8 0032 (no_dob, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- heldout8 0038 (surname_typo, label review): a name close to the surname on record is written in the request ('Ouelelt'): a person confirms (plan 8.3)
- term_ask 0016 (ask_new, label clean): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- term_ask 0050 (ask_then_question, label review): a name close to the surname on record is written in the request ('Morin'): a person confirms (plan 8.3)
- term_heldout 0007 (other_request, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- term_heldout 0032 (term_confirmed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout 0044 (term_confirmed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout 0048 (retire_clean, label clean): a name close to the surname on record is written in the request ('Boucher'): a person confirms (plan 8.3)
- term_heldout 0057 (retire_clean, label clean): a name close to the surname on record is written in the request ('from'): a person confirms (plan 8.3)
- term_heldout 0058 (retire_clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout2 0027 (term_confirmed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout3 0019 (term_confirmed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout3 0022 (term_surname_typo, label review): a name close to the surname on record is written in the request ('MacoDnald'): a person confirms (plan 8.3)
- term_heldout3 0023 (term_surname_typo, label review): a name close to the surname on record is written in the request ('Oulelet'): a person confirms (plan 8.3)
- term_heldout3 0027 (term_wrong_sender, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout3 0040 (term_unconfirmed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout3 0046 (term_surname_typo, label review): a name close to the surname on record is written in the request ('Moirn'): a person confirms (plan 8.3)
- term_heldout3 0055 (term_confirmed, label clean): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- term_heldout3 0060 (term_spouse_contradicts, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout4 0025 (term_past_cutoff, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout4 0028 (term_wrong_sender, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_heldout4 0058 (term_surname_typo, label review): a name close to the surname on record is written in the request ('Bocuhard'): a person confirms (plan 8.3)
- term_tune 0013 (term_confirmed, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- term_tune 0021 (term_unconfirmed, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- term_tune 0039 (retire_clean, label clean): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- tune 0005 (mid_month, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- tune 0011 (wrong_dob, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- tune 0017 (wrong_sender, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- tune 0021 (other_request, label review): a name close to the surname on record is written in the request ('noter', 'Date'): a person confirms (plan 8.3)
- tune 0031 (surname_typo, label review): a name close to the surname on record is written in the request ('Ouelelt'): a person confirms (plan 8.3)
- tune 0037 (wrong_sender, label review): a name close to the surname on record is written in the request ('born'): a person confirms (plan 8.3)
- tune 0043 (wrong_sender, label review): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- tune 0056 (clean, label clean): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)

## Labelled splits: every R91 line

None.

## Draft splits: every line (R91 on the record's surname: a typo kind is an expected miss; on the request's member number: a request with no number written is one)

- draft_heldout 0004 (typo): the surname read (Tremblay) is not written in the request as such
- draft_heldout 0019 (typo): the surname read (Murray) is not written in the request as such
- draft_heldout 0045 (no_member_no): the member number read (VB102027) is not written in the request as such
- draft_heldout 0059 (typo+spouse_unstated): the surname read (Tremblay) is not written in the request as such
- draft_heldout2 0005 (typo+spouse_unstated): the surname read (Girard) is not written in the request as such
- draft_heldout2 0026 (no_member_no): the member number read (VB102268) is not written in the request as such
- draft_heldout2 0038 (typo): the surname read (Wilson) is not written in the request as such
- draft_heldout2 0055 (typo): the surname read (Gagnon) is not written in the request as such
- draft_tune 0002 (no_member_no): the member number read (VB101896) is not written in the request as such
- draft_tune 0008 (typo): the surname read (Lavoie) is not written in the request as such
- draft_tune 0020 (typo): the surname read (Fortin) is not written in the request as such
- draft_tune 0042 (typo+question:retirement:plan): the surname read (Morin) is not written in the request as such
- draft_heldout 0004 (typo): a name close to the surname on record is written in the request ('Trebmlay'): a person confirms (plan 8.3)
- draft_heldout 0018 (unconfirmed): a name close to the surname on record is written in the request ('poste', 'Date'): a person confirms (plan 8.3)
- draft_heldout 0019 (typo): a name close to the surname on record is written in the request ('Mruray'): a person confirms (plan 8.3)
- draft_heldout 0023 (question:retirement:person): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- draft_heldout 0048 (under_55): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- draft_heldout 0057 (nrd): a name close to the surname on record is written in the request ('Date'): a person confirms (plan 8.3)
- draft_heldout 0059 (typo+spouse_unstated): a name close to the surname on record is written in the request ('Tremblya'): a person confirms (plan 8.3)
- draft_heldout 0061 (mid_month): a name close to the surname on record is written in the request ('Gagnon'): a person confirms (plan 8.3)
- draft_heldout2 0005 (typo+spouse_unstated): a name close to the surname on record is written in the request ('Griard'): a person confirms (plan 8.3)
- draft_heldout2 0008 (deferred_start): a name close to the surname on record is written in the request ('date', 'Date'): a person confirms (plan 8.3)
- draft_heldout2 0016 (mid_month): a name close to the surname on record is written in the request ('Gagnon'): a person confirms (plan 8.3)
- draft_heldout2 0038 (typo): a name close to the surname on record is written in the request ('Wlison'): a person confirms (plan 8.3)
- draft_heldout2 0040 (instruction+spouse_unstated): a name close to the surname on record is written in the request ('Date', 'Note', 'comme'): a person confirms (plan 8.3)
- draft_heldout2 0055 (typo): a name close to the surname on record is written in the request ('Gagnno'): a person confirms (plan 8.3)
- draft_tune 0008 (typo): a name close to the surname on record is written in the request ('Lvaoie'): a person confirms (plan 8.3)
- draft_tune 0020 (typo): a name close to the surname on record is written in the request ('Foritn'): a person confirms (plan 8.3)
- draft_tune 0042 (typo+question:retirement:plan): a name close to the surname on record is written in the request ('born', 'Mroin'): a person confirms (plan 8.3)
- draft_tune 0044 (postponed): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
- draft_tune 0052 (question:retirement:plan): a name close to the surname on record is written in the request ('marié'): a person confirms (plan 8.3)
