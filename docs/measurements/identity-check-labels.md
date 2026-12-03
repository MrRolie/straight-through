# R91 and R91b on the generator's own requests

IN-SAMPLE (the checks were written after these splits). `harness/identity_check.py --splits`: R91 on the label's surname and member number (`expect_fields`, the generator's truth, NOT a model's reading) against each email request's own text, and R91b on the record's surname (members/generate.py's output, sha256 53e5340f5e9f); calc.py sha256 400ae4552990. A line on a request whose label is clean is an over-hold: a model reading it right would send it to a person. R91b settings: within 2 letters, words of 4+ letters, 1 letter for a surname of 5 letters or fewer (0: none).

| Measure | Labelled splits | Draft splits (no `expect_fields`) |
|---|---|---|
| Email requests | 1011 in 20 splits | 172 in 3 splits |
| Surnames judged by R91 | 1011 (the label's) | 172 (the record's) |
| Member numbers judged by R91 | 1011 (the label's) | 172 (the request's) |
| R91 lines | 0 | 12 |
| R91b lines | 30 | 10 |
| Clean by the label / held by R91 or R91b | 291 / 2 | no route label |

Requests whose member is not in the members file: none.

## R91b's threshold: the variants measured (in-sample, labelled splits)

| Variant | Clean held | Typo requests with a near word | Probes caught |
|---|---|---|---|
| within 2 letters for every surname | 26 of 291 | 25 of 28 | 6 of 6 |
| within 1 letter for a surname of 5 letters or fewer, else 2 (chosen) | 2 of 291 | 25 of 28 | 5 of 6 |
| within 1 letter for every surname | 0 of 291 | 25 of 28 | 4 of 6 |

The generator's typos are always one letter, so the typo column cannot tell the variants apart; the probes (`PROBES`: the review's four shapes, then two typos of two letters, of Ouellet and of Morin) can.

## Labelled splits: clean requests held (over-holds)

- heldout3 0048 (clean): a name close to the surname on record is written in the request ('juillet'): a person confirms (plan 8.3)
- term_heldout 0048 (retire_clean): a name close to the surname on record is written in the request ('Boucher'): a person confirms (plan 8.3)

## Labelled splits: every R91b line

- heldout 0014 (surname_typo, label review): a name close to the surname on record is written in the request ('Lvaoie'): a person confirms (plan 8.3)
- heldout 0031 (surname_typo, label review): a name close to the surname on record is written in the request ('Bléanger'): a person confirms (plan 8.3)
- heldout 0054 (surname_typo, label review): a name close to the surname on record is written in the request ('Leblnac'): a person confirms (plan 8.3)
- heldout2 0013 (surname_typo, label review): a name close to the surname on record is written in the request ('Pelletire'): a person confirms (plan 8.3)
- heldout2 0020 (surname_typo, label review): a name close to the surname on record is written in the request ('Gauhtier'): a person confirms (plan 8.3)
- heldout2 0023 (surname_typo, label review): a name close to the surname on record is written in the request ('Buochard'): a person confirms (plan 8.3)
- heldout2 0036 (surname_typo, label review): a name close to the surname on record is written in the request ('Ctôé'): a person confirms (plan 8.3)
- heldout2 0038 (surname_typo, label review): a name close to the surname on record is written in the request ('Muray'): a person confirms (plan 8.3)
- heldout2 0056 (surname_typo, label review): a name close to the surname on record is written in the request ('Trebmlay'): a person confirms (plan 8.3)
- heldout2 0057 (surname_typo, label review): a name close to the surname on record is written in the request ('Gangon'): a person confirms (plan 8.3)
- heldout3 0028 (surname_typo, label review): a name close to the surname on record is written in the request ('Boucehr'): a person confirms (plan 8.3)
- heldout3 0048 (clean, label clean): a name close to the surname on record is written in the request ('juillet'): a person confirms (plan 8.3)
- heldout3 0055 (spouse_contradicts, label review): a name close to the surname on record is written in the request ('Morin'): a person confirms (plan 8.3)
- heldout4 0020 (surname_typo, label review): a name close to the surname on record is written in the request ('Lavioe'): a person confirms (plan 8.3)
- heldout5 0033 (surname_typo, label review): a name close to the surname on record is written in the request ('Gautheir'): a person confirms (plan 8.3)
- heldout5 0050 (surname_typo, label review): a name close to the surname on record is written in the request ('Pleletier'): a person confirms (plan 8.3)
- heldout6 0040 (surname_typo, label review): a name close to the surname on record is written in the request ('Bouchadr'): a person confirms (plan 8.3)
- heldout7 0001 (surname_typo, label review): a name close to the surname on record is written in the request ('Trmeblay'): a person confirms (plan 8.3)
- heldout7 0013 (surname_typo, label review): a name close to the surname on record is written in the request ('Ggané'): a person confirms (plan 8.3)
- heldout7 0017 (termination, label review): a name close to the surname on record is written in the request ('Quelles'): a person confirms (plan 8.3)
- heldout7 0045 (surname_typo, label review): a name close to the surname on record is written in the request ('Bregeron'): a person confirms (plan 8.3)
- heldout8 0021 (surname_typo, label review): a name close to the surname on record is written in the request ('Campebll'): a person confirms (plan 8.3)
- heldout8 0038 (surname_typo, label review): a name close to the surname on record is written in the request ('Ouelelt'): a person confirms (plan 8.3)
- term_ask 0050 (ask_then_question, label review): a name close to the surname on record is written in the request ('Morin'): a person confirms (plan 8.3)
- term_heldout 0048 (retire_clean, label clean): a name close to the surname on record is written in the request ('Boucher'): a person confirms (plan 8.3)
- term_heldout3 0022 (term_surname_typo, label review): a name close to the surname on record is written in the request ('MacoDnald'): a person confirms (plan 8.3)
- term_heldout3 0023 (term_surname_typo, label review): a name close to the surname on record is written in the request ('Oulelet'): a person confirms (plan 8.3)
- term_heldout3 0046 (term_surname_typo, label review): a name close to the surname on record is written in the request ('Moirn'): a person confirms (plan 8.3)
- term_heldout4 0058 (term_surname_typo, label review): a name close to the surname on record is written in the request ('Bocuhard'): a person confirms (plan 8.3)
- tune 0031 (surname_typo, label review): a name close to the surname on record is written in the request ('Ouelelt'): a person confirms (plan 8.3)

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
- draft_heldout 0019 (typo): a name close to the surname on record is written in the request ('Mruray'): a person confirms (plan 8.3)
- draft_heldout 0059 (typo+spouse_unstated): a name close to the surname on record is written in the request ('Tremblya'): a person confirms (plan 8.3)
- draft_heldout2 0005 (typo+spouse_unstated): a name close to the surname on record is written in the request ('Griard'): a person confirms (plan 8.3)
- draft_heldout2 0038 (typo): a name close to the surname on record is written in the request ('Wlison'): a person confirms (plan 8.3)
- draft_heldout2 0040 (instruction+spouse_unstated): a name close to the surname on record is written in the request ('Note'): a person confirms (plan 8.3)
- draft_heldout2 0055 (typo): a name close to the surname on record is written in the request ('Gagnno'): a person confirms (plan 8.3)
- draft_tune 0008 (typo): a name close to the surname on record is written in the request ('Lvaoie'): a person confirms (plan 8.3)
- draft_tune 0020 (typo): a name close to the surname on record is written in the request ('Foritn'): a person confirms (plan 8.3)
- draft_tune 0042 (typo+question:retirement:plan): a name close to the surname on record is written in the request ('Mroin'): a person confirms (plan 8.3)
