"""Plan 9.12 as amended 2026-12-02: when a termination goes straight through (Readings R77 to R86 in readings.py,
the project's reading). The gate is positive: each check below names one confirmation, and the case is clean only when every
name in REQUIRED is present and holds. A check that did not run, or one missing from this list, leaves its name
missing, and the case goes to the reviewer with the reason.

Each check reads the facts themselves (the record as the robot read it, the fields read, the case's neighbours), not
the desk's reasons, so a fact missed by one check is still caught by another: R83 (no desk reason) overlaps with
every other one on purpose.
"""
import calc
import printed
import readings
import termination
import termination_statement

REQUIRED = ("last_day", "identity", "receipt_dated", "final_earnings", "no_benefit_record", "no_question", "no_note",
            "no_other_case", "no_reason", "no_unapproved_reading", "no_refund_right", "calculators_agree",
            "statement_as_mailed")


def last_day(f):
    """R78: the employment screen (F9) shows a last day, equal to the stated one, not after the day received."""
    if not readings.CONFIRM_LAST_DAY_ON_RECORD:
        return True, "not required (R78)"
    record, stated = (f["member"] or {}).get("employment_last_day"), f["stated"]
    if not record:
        return False, "the old system shows no end of employment (R78)"
    if not stated or record != stated.isoformat():
        return False, f"the stated last day {stated} is not the old system's {record} (R78)"
    if stated > f["received"]:
        return False, f"the last day {stated} is after the day received {f['received']} (R78)"
    return True, f"the old system's employment screen shows {record}, as stated"


def identity(f):
    """R79: plan 8.3 on the record, and a spouse stated as the record shows it."""
    if not readings.CONFIRM_IDENTITY:
        return True, "not required (R79)"
    m, x = f["member"], f["fields"]
    if not m:
        return False, "no record found (R79)"
    miss = []
    if not x.get("member_no") or x["member_no"].strip().upper() != (m.get("member_no") or "").upper():
        miss.append("member number")
    if not x.get("surname") or calc.norm(x["surname"]) != calc.norm(m.get("surname")):
        miss.append("surname")
    if not x.get("date_of_birth") or x["date_of_birth"] != m.get("dob"):
        miss.append("date of birth")
    if f["source"] == "email" and (f["sender"] or "").strip().lower() != (m.get("email") or "").strip().lower():
        miss.append("sender's address")
    if f["source"] not in ("email", "form"):
        miss.append("channel")
    said, on_file = x.get("has_spouse"), bool(m.get("spouse"))
    if said in ("yes", "no") and (said == "yes") != on_file:
        miss.append("spouse")
    if said == "yes" and x.get("spouse_date_of_birth") and (m.get("spouse") or {}).get("dob") \
            and x["spouse_date_of_birth"] != m["spouse"]["dob"]:
        miss.append("spouse's date of birth")
    if miss:
        return False, "not as the record shows: " + ", ".join(miss) + " (R79)"
    return True, "member number, surname, date of birth" + (", sender" if f["source"] == "email" else "") + \
        " as the record shows"


def receipt_dated(f):
    """R85: the day received dated by the mailbox (an email's INTERNALDATE) or the form (n8n's submission time), never
    by the desk's registration fallback; a test run's set clock only where the desk allows one. The day received sets
    the start options printed, and both calculators take it from the desk, so their agreement cannot confirm it."""
    if not readings.CONFIRM_RECEIPT_DATED:
        return True, "not required (R85)"
    r = f["receipt"] or {}
    basis = r.get("basis")
    if basis in ("mailbox", "form"):
        return True, f"the day received {f['received']} is dated by the {basis}"
    if basis == "test clock" and r.get("clock_settable"):
        return True, f"the day received {f['received']} is the test run's set day"
    return False, (f"the day received {f['received']} is dated by {basis or 'nothing recorded'}, not by the mailbox or "
                   "the form (R85)")


def final_earnings(f):
    """R80: every FAE year with a month of membership is final on F10 at the earnings screen's figure."""
    if not readings.CONFIRM_FINAL_EARNINGS:
        return True, "not required (R80)"
    m, k = f["member"] or {}, f["calc"] or {}
    years = [y for y, n in zip(k.get("fae_years") or [], k.get("fae_months") or []) if n]
    if not years:
        return False, "no final-average-earnings year to confirm (R80)"
    if m.get("year_end") is None:
        return False, "the old system's year-end screen was not read (R80)"
    missing = [y for y in years if str(y) not in (m.get("earnings") or {})]
    open_ = calc.estimated_years(m, years)
    off = [y for y in years if calc.mark_disagrees(m, y)]
    if missing or open_ or off:
        return False, f"earnings not final for {sorted(set(missing + open_ + off))} (R80)"
    return True, f"earnings final for {years}"


def no_benefit_record(f):
    """The author's choice of 2026-12-02 from the project's proposed options ("Add records to old system"): the old system's register (F11) read in full by
    the robot and empty: no early benefit, seizure, transfer or partition of benefits (r. 6 s. 58(5)(b)), no transfer
    in or purchase of past service (58(5)(g)). A register not read, or read in part (absent or null), is not "none".
    R87: on every termination; with it off, only past the cutoff. R90 (2026-12-03): on, the register counts on every
    termination whatever CONFIRM_NO_BENEFIT_RECORD and R87 say, as on every other case."""
    if readings.REGISTER_ON_EVERY_CASE:
        return register_read(f["member"])
    if not readings.CONFIRM_NO_BENEFIT_RECORD:
        return True, "not required (CONFIRM_NO_BENEFIT_RECORD off)"
    k = f["calc"] or {}
    if not readings.RECORDS_ON_EVERY_TERMINATION and k.get("transfer_right"):
        return True, "not required with a transfer right (R87 off)"
    return register_read(f["member"])


def register_read(member):
    """(ok, note): the old system's register (F11) read in full by the robot and empty. The one test of "no record",
    for a termination's gate (no_benefit_record) and for every other case that goes out with no person (R90,
    desk.straight_through_holds). A register not read, or read in part (absent or null), is not "none"."""
    m = member or {}
    if "records" not in m or m["records"] is None:
        return False, f"the old system's register (F11) was not read in full ({m.get('records_note') or 'not read'})"
    if not isinstance(m["records"], list):
        return False, "the old system's register (F11) was read in a shape the desk does not know"
    if m["records"]:
        return False, "the old system's register (F11) holds " + ", ".join(
            f"{r.get('code')} of {r.get('date')}" for r in m["records"])
    return True, "the old system's register (F11), read in full, holds no record"


def no_question(f):
    """R81: none read by the model, and no question mark in the subject, the body or the form's comment box. A reading
    that only asks for the statement the desk drafts anyway is not a question (calc.statement_ask, R81 as amended)."""
    if not readings.NO_MEMBER_QUESTION:
        return True, "not required (R81)"
    x = f["fields"] or {}
    if calc.asks_a_question(dict(x, request_type="termination"), said=calc.said_by_member(f["subject"], f["free_text"]),
                            member=f["member"]):
        return False, "the member asks a question (R81)"
    if calc.has_question_mark(f["free_text"]) or calc.has_question_mark(f["subject"]):
        return False, "the member's message has a question mark (R81)"
    if x.get("member_questions"):
        return True, f"no question: the member only asks for the statement (\"{str(x['member_questions'])[:120]}\", R81)"
    return True, "no question"


def no_note(f):
    """R86: the model noted nothing odd (a contradiction, a correction in the text): with no reviewer, a note would
    reach nobody."""
    if not readings.NO_MODEL_NOTE:
        return True, "not required (R86)"
    note = (f["fields"] or {}).get("notes")
    if note and str(note).strip():
        return False, f"the model notes: {str(note).strip()[:200]} (R86)"
    return True, "no note from the model"


def no_other_case(f):
    """R82: no other case on the member, in any state, closed included (desk.history)."""
    if not readings.NO_OTHER_OPEN_CASE:
        return True, "not required (R82)"
    if f["history"] is None:
        return False, "the member's other cases were not looked up (R82)"
    if f["history"]:
        return False, "the desk has another case on the member: " + ", ".join(f"#{o['id']} ({o['state']})"
                                                                            for o in f["history"]) + " (R82)"
    return True, "no other case on the member"


def no_reason(f):
    """R83."""
    if not readings.NO_DESK_REASON:
        return True, "not required (R83)"
    if f["reasons"]:
        return False, f"the desk gives {len(f['reasons'])} reason(s) (R83)"
    return True, "no desk reason"


def no_unapproved_reading(f):
    """The past-cutoff hold as the gate's own check, apart from the desk's reason (as the register is checked twice):
    a case past the transfer cutoff rests on Readings R88 and R89, the project's reading, adopted 2026-12-03 (the
    setting on). With PAST_CUTOFF_STRAIGHT_THROUGH_R88 off, such a case never goes out with no reviewer, even with
    every desk reason off (R83). The check keeps its name, which run records and measurements carry."""
    k = f["calc"] or {}
    if k.get("transfer_right") is False and not readings.PAST_CUTOFF_STRAIGHT_THROUGH_R88:
        return False, "past the transfer cutoff: rests on Readings R88 and R89, not adopted " \
            "(PAST_CUTOFF_STRAIGHT_THROUGH_R88 off)"
    return True, "no reading the project has not adopted decides it"


def no_refund_right(f):
    """The Act s. 66 test's answer read by the gate itself, apart from the desk's reason (as the register is checked
    twice): a termination goes out with no reviewer only when the test ran and says "no". A refund right ("yes"), an
    answer "to be determined", or a test that did not run (no value) leaves it to the reviewer, even with every desk
    reason off (R83). Defence in depth, added 2026-12-03 with the release past the cutoff (the project's reading): a
    statement with a refund right carries a 58(2) line a person completes (README, Limits)."""
    answer = (f["calc"] or {}).get("refund")
    if answer == "no":
        return True, "the Act s. 66 test says no refund right"
    return False, f"the Act s. 66 test does not say \"no refund right\" (it says {answer or 'nothing'})"


def calculators_agree(f):
    """R84: the separate calculator ran, gave no reason of its own, and every printed figure is equal."""
    rec = (f["calc"] or {}).get("second_calculator") or {}
    if not rec.get("ran"):
        return False, "the separate calculator gave no result (R84)"
    if not rec.get("agree"):
        diffs, why = len(rec.get("differences") or []), len(rec.get("reasons") or [])
        said = ([f"the two calculators differ on {diffs} figure(s)"] if diffs else []) + \
            ([f"the separate calculator gives {why} reason(s) for a person"] if why else [])
        return False, "; ".join(said or ["the two calculators do not agree"]) + " (R84)"
    if not rec.get("expected") or rec.get("compared") != rec.get("expected"):
        return False, f"only {rec.get('compared')} of {rec.get('expected')} figures compared (R84)"
    return True, f"both calculators agree on {rec.get('compared')} figures"


def body(title, b):
    return b


def statement_as_mailed(f):
    """R84, on what is mailed: the statement rendered from this calculation by the code that mails it
    (termination_statement.render, with the desk's money format), read back row by row against the separate
    calculator's figures (printed.py)."""
    k, m = f["calc"] or {}, f["member"] or {}
    rec = k.get("second_calculator") or {}
    if not k.get("earliest_start"):
        return False, "no statement is drafted (no start date to offer: a postponed pension, plan 7.1, or the last " \
            "day on or after the normal retirement date), so there is none to read back (R84)"
    if not rec.get("figures"):
        return False, "no figure of the separate calculator to read the statement against (R84)"
    page = termination_statement.render({"member": m, "calc": k, "ref": None, "legacy_no": None}, body,
                                        termination_statement.money)
    problems = printed.check(page, rec["figures"], m, termination.plan_data())
    if problems:
        return False, "the statement as mailed does not print the separate calculator's figures: " + \
            "; ".join(problems[:3]) + (f" (and {len(problems) - 3} more)" if len(problems) > 3 else "") + " (R84)"
    return True, "the statement as mailed prints the separate calculator's figures, row by row"


CHECKS = (last_day, identity, receipt_dated, final_earnings, no_benefit_record, no_question, no_note, no_other_case,
          no_reason, no_unapproved_reading, no_refund_right, calculators_agree, statement_as_mailed)


def decide(facts):
    """facts: member, fields, stated, received, receipt, source, sender, subject, free_text, history, reasons, calc.
    Returns the record
    kept on the case: {"clean": bool, "checks": {name: {"ok", "note"}}, "missing": [names]}."""
    checks = {}
    for fn in CHECKS:
        try:
            ok, note = fn(facts)
        except Exception as e:                     # a check that could not run never confirms
            ok, note = False, f"the check could not run ({e.__class__.__name__}: {e})"
        checks[fn.__name__] = {"ok": bool(ok), "note": note}
    missing = [n for n in REQUIRED if not (checks.get(n) or {}).get("ok")]
    clean = readings.TERMINATION_STRAIGHT_THROUGH and not missing
    return {"clean": bool(clean), "checks": checks, "missing": missing, "in_force": readings.TERMINATION_STRAIGHT_THROUGH}


def reason_lines(rec):
    """The reviewer's lines for a termination not sent straight through: each missing confirmation but R83's (its
    reasons are already listed)."""
    if not rec.get("in_force"):
        return ["termination: every termination case goes to the reviewer (plan 9.12 as read before 2026-12-02; R77 "
                "off)"]
    # the past-cutoff hold and the s. 66 answer are also desk reasons (termination.py): listed once, unless R83's check
    # is off
    quiet = ("no_reason", "calculators_agree") + (("no_unapproved_reading", "no_refund_right")
                                                   if "no_reason" in rec["missing"] else ())
    return [f"plan 9.12 (amended): not confirmed: {rec['checks'].get(n, {}).get('note') or n + ' (no check ran)'}"
            for n in rec["missing"] if n not in quiet]
