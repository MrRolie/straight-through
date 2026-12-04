"""Write the n8n workflow files in n8n/workflows/ (imported by scripts/up.sh).

Four workflows:
- Desk: intake         mail (IMAP) and the three web forms in (retirement, termination, the answer to a
                       termination statement); registers each arrival with the desk and
                       hands new or stalled cases to "process case".
- Desk: process case   drives one case from its recorded state to the end: read, look up the
                       record through the old system's screens, check and calculate, enter the
                       case through the screens, set the member's status there and read it back
                       (R92), print and mail the statement; a flagged case
                       waits for the reviewer. It can start at any step, so a failed or stopped
                       case resumes where it stood. After the check and after the reviewer, the
                       desk's next step decides where it goes (a confirmation is mailed with no entry).
- Desk: recompute      every morning, and on demand (a webhook, for tests): asks the desk which
                       year-end recomputes of estimated pensions are due (plan 2.4, R30) and hands
                       each to "process case".
- Desk: error path     marks the failed case on the desk.

The model is reached only through the gateway (HTTP Request); no n8n credential holds a model key.
"""
import json
import os

DESK, GATEWAY, BOT, N8N = "http://desk:8080", "http://gateway:8080", "http://bot:8080", "http://n8n:5678"
OUT = os.environ.get("WORKFLOWS_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "workflows")
ERRORS, INTAKE, PROCESS, RECOMPUTE = "StDeskErrors0001", "StDeskIntake0001", "StProcessCase001", "StDeskRecompute1"
IMAP = {"imap": {"id": "StLocalImap00001", "name": "local mail catcher (IMAP)"}}
SMTP = {"smtp": {"id": "StLocalSmtp00001", "name": "local mail catcher (SMTP)"}}
# A token generated on this machine by scripts/up.sh; only its credential id is in these files.
HOOK = {"httpHeaderAuth": {"id": "StLocalHook00001", "name": "local desk webhook token"}}


def http(name, pos, method, url, body=None, retry=True, never_error=False, file=False, timeout=60000):
    p = {"method": method, "url": url, "options": {"timeout": timeout}}
    if body is not None:
        p.update({"sendBody": True, "contentType": "json", "specifyBody": "json", "jsonBody": body})
    resp = {}
    if never_error:
        resp.update({"neverError": True, "fullResponse": True})
    if file:
        resp.update({"responseFormat": "file", "outputPropertyName": "data"})
    if resp:
        p["options"]["response"] = {"response": resp}
    n = {"parameters": p, "name": name, "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": pos}
    if retry:
        n.update({"retryOnFail": True, "maxTries": 3, "waitBetweenTries": 3000})
    return n


def cond(cid, left, right):
    return {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
            "conditions": [{"id": cid, "leftValue": left, "rightValue": right,
                            "operator": {"type": "string", "operation": "equals"}}], "combinator": "and"}


def if_node(name, pos, left, right):
    return {"parameters": {"conditions": cond(name, left, right), "options": {}},
            "name": name, "type": "n8n-nodes-base.if", "typeVersion": 2.2, "position": pos}


def switch(name, pos, left, keys):
    return {"parameters": {"rules": {"values": [
        {"conditions": cond(f"{name}-{k}", left, k), "renameOutput": True, "outputKey": k} for k in keys]},
        "options": {}}, "name": name, "type": "n8n-nodes-base.switch", "typeVersion": 3.2, "position": pos}


def connect(edges):
    out = {}
    for a, b, o in edges:
        outs = out.setdefault(a, {"main": []})["main"]
        while len(outs) <= o:
            outs.append([])
        outs[o].append({"node": b, "type": "main", "index": 0})
    return out


def workflow(wid, name, nodes, edges, error=True):
    settings = {"executionOrder": "v1", "saveDataSuccessExecution": "all", "saveDataErrorExecution": "all"}
    if error:
        settings["errorWorkflow"] = ERRORS
    return {"id": wid, "name": name, "nodes": nodes, "connections": connect(edges), "active": False,
            "settings": settings, "pinData": {}}


# ---------- intake ----------
FORM = [
    ("member_no", "Member number / No de participant", "text", True),
    ("given_name", "Given name / Prénom", "text", True),
    ("surname", "Surname / Nom", "text", True),
    ("date_of_birth", "Date of birth / Date de naissance", "date", True),
    ("retirement_date", "Requested retirement date / Date de retraite demandée", "date", True),
    ("spouse", "Spouse at retirement? / Conjoint à la retraite ?", "dropdown", True),
    ("spouse_name", "Spouse's name / Nom du conjoint", "text", False),
    ("spouse_date_of_birth", "Spouse's date of birth / Date de naissance du conjoint", "date", False),
    ("email", "Email / Courriel", "email", True),
    ("language", "Language / Langue", "dropdown", True),
    ("comments", "Questions or comments / Questions ou commentaires", "textarea", False),
]
# The termination form: a member who has left employment asks for the statement on termination (plan 9).
TFORM = [
    ("member_no", "Member number / No de participant", "text", True),
    ("given_name", "Given name / Prénom", "text", True),
    ("surname", "Surname / Nom", "text", True),
    ("date_of_birth", "Date of birth / Date de naissance", "date", True),
    ("termination_date", "Last day of employment / Dernier jour d'emploi", "date", True),
    ("spouse", "Spouse? / Conjoint ?", "dropdown", True),
    ("spouse_name", "Spouse's name / Nom du conjoint", "text", False),
    ("spouse_date_of_birth", "Spouse's date of birth / Date de naissance du conjoint", "date", False),
    ("email", "Email / Courriel", "email", True),
    ("language", "Language / Langue", "dropdown", True),
    ("comments", "Questions or comments / Questions ou commentaires", "textarea", False),
]
# The answer to a termination statement (docs/termination.md section 12): tied to its statement by the reference the
# statement prints. Each field and its source: section 12.1 (choice, destination), Act s. 98 (the destination named),
# plan 8.3 (who answers), R21 and plan 9.13 (the acceptance).
EFORM = [
    ("case_ref", "Reference on your statement (ST-…) / Référence sur votre relevé (ST-…)", "text", True),
    ("member_no", "Member number / No de participant", "text", True),
    ("given_name", "Given name / Prénom", "text", True),
    ("surname", "Surname / Nom", "text", True),
    ("date_of_birth", "Date of birth / Date de naissance", "date", True),
    ("choice", "Your choice / Votre choix", "dropdown", True),
    ("destination_type", "For a transfer, where to / Pour un transfert, vers", "dropdown", True),
    ("institution", "Receiving institution / Institution qui reçoit", "text", False),
    ("account_no", "Account, contract or plan number / No de compte, de contrat ou de régime", "text", False),
    ("acceptance", "The institution's acceptance / L'acceptation de l'institution", "dropdown", True),
    ("email", "Email / Courriel", "email", True),
    ("language", "Language / Langue", "dropdown", True),
    ("comments", "Questions or comments / Questions ou commentaires", "textarea", False),
]
OPTIONS = {"spouse": ["yes / oui", "no / non"], "language": ["English", "Français"],
           "choice": ["transfer the value / transférer la valeur",
                      "keep the deferred pension / conserver la rente différée",
                      "refund (only if your statement says so) / remboursement (seulement si votre relevé le prévoit)"],
           "destination_type": ["LIRA / CRI (r. 6 s. 29)", "LIF / FRV (r. 6 s. 18)",
                                "annuity contract / contrat de rente (r. 6 s. 30)",
                                "another pension plan / autre régime de retraite",
                                "VRSP locked-in account / compte immobilisé d'un RVER",
                                "not a transfer / pas un transfert"],
           "acceptance": ["attached / jointe", "to follow / à suivre", "not a transfer / pas un transfert"]}


def form_field(key, label, kind, required):
    f = {"fieldLabel": label, "requiredField": required}
    if kind != "text":
        f["fieldType"] = kind
    if key in OPTIONS:
        f["fieldOptions"] = {"values": [{"option": o} for o in OPTIONS[key]]}
    return f


def form_code(fields, extra=""):
    return ("const labels = " + json.dumps({k: lbl for k, lbl, _, _ in fields}, ensure_ascii=False) + ";\n"
             "return $input.all().map(item => {\n"
             "  const f = {};\n" + extra +
             "  for (const [k, lbl] of Object.entries(labels)) f[k] = item.json[lbl] ?? null;\n"
             "  const comments = (f.comments || '').trim();\n"
             "  delete f.comments;\n"
             "  return { json: { source: 'form', sender: f.email, subject: null, text: comments, form_fields: f,\n"
             "                   submitted_at: item.json.submittedAt ?? null } };\n"
             "});\n")


FORM_CODE = form_code(FORM)
TFORM_CODE = form_code(TFORM, "  f.form = 'termination';\n")
EFORM_CODE = form_code(EFORM, "  f.form = 'election';\n")

intake_nodes = [
    {"parameters": {"mailbox": "INBOX", "postProcessAction": "read", "format": "simple", "options": {}},
     "name": "Mail in", "type": "n8n-nodes-base.emailReadImap", "typeVersion": 2.1, "position": [0, 0],
     "credentials": IMAP},
    {"parameters": {"formTitle": "Retirement request / Demande de rente de retraite",
                    "formDescription": "Ferronnerie Val-Brume inc. pension plan. FICTIONAL plan, software demonstration.",
                    "formFields": {"values": [form_field(*f) for f in FORM]},
                    "responseMode": "lastNode",
                    "options": {"path": "retirement-request", "appendAttribution": False,
                                "respondWithOptions": {"values": {"respondWith": "text",
                                    "formSubmittedText": "Request received / Demande reçue"}}}},
     "name": "Form in", "type": "n8n-nodes-base.formTrigger", "typeVersion": 2.2, "position": [0, 240],
     "webhookId": "7c1e0b6a-2f4d-4e8b-9a35-1d0c6e2b7f41"},
    {"parameters": {"formTitle": "Termination of employment / Fin d'emploi",
                    "formDescription": "Ferronnerie Val-Brume inc. pension plan. FICTIONAL plan, software demonstration.",
                    "formFields": {"values": [form_field(*f) for f in TFORM]},
                    "responseMode": "lastNode",
                    "options": {"path": "termination-request", "appendAttribution": False,
                                "respondWithOptions": {"values": {"respondWith": "text",
                                    "formSubmittedText": "Request received / Demande reçue"}}}},
     "name": "Termination form in", "type": "n8n-nodes-base.formTrigger", "typeVersion": 2.2, "position": [0, 480],
     "webhookId": "b2e7d4c9-81a3-4f60-9d2e-5c4a7b13e8f0"},
    {"parameters": {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": TFORM_CODE},
     "name": "Termination form to request", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [240, 480]},
    {"parameters": {"formTitle": "Your answer to your statement / Votre réponse à votre relevé",
                    "formDescription": "Ferronnerie Val-Brume inc. pension plan. FICTIONAL plan, software demonstration. "
                                       "Answer the statement on the end of active membership you received, quoting its "
                                       "reference.",
                    "formFields": {"values": [form_field(*f) for f in EFORM]},
                    "responseMode": "lastNode",
                    "options": {"path": "election-reply", "appendAttribution": False,
                                "respondWithOptions": {"values": {"respondWith": "text",
                                    "formSubmittedText": "Answer received / Réponse reçue"}}}},
     "name": "Answer form in", "type": "n8n-nodes-base.formTrigger", "typeVersion": 2.2, "position": [0, 720],
     "webhookId": "e41c7a90-2d5b-4f13-8c6e-0b9a3d7e5f26"},
    {"parameters": {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": EFORM_CODE},
     "name": "Answer form to request", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [240, 720]},
    {"parameters": {"assignments": {"assignments": [
        {"id": "source", "name": "source", "value": "email", "type": "string"},
        {"id": "message_id", "name": "message_id", "value": "={{ $json.metadata?.['message-id'] || '' }}", "type": "string"},
        {"id": "mailbox_uid", "name": "mailbox_uid", "value": "={{ $json.attributes?.uid }}", "type": "number"},
        {"id": "sender", "name": "sender", "value": "={{ $json.from }}", "type": "string"},
        {"id": "subject", "name": "subject", "value": "={{ $json.subject || '' }}", "type": "string"},
        {"id": "text", "name": "text", "value": "={{ $json.textPlain || '' }}", "type": "string"}]}, "options": {}},
     "name": "Mail to request", "type": "n8n-nodes-base.set", "typeVersion": 3.4, "position": [240, 0]},
    {"parameters": {"mode": "runOnceForAllItems", "language": "javaScript", "jsCode": FORM_CODE},
     "name": "Form to request", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [240, 240]},
    http("Register with desk", [480, 120], "POST", f"{DESK}/intake", "={{ JSON.stringify($json) }}"),
    if_node("Process it?", [720, 120], "={{ $json.action }}", "process"),
    http("Start processing", [960, 60], "POST", f"{N8N}/webhook/process-case",
         "={{ JSON.stringify({case_id: $json.case_id}) }}"),
]
intake_nodes[-1]["parameters"].update({"authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth"})
intake_nodes[-1]["credentials"] = HOOK
intake = workflow(INTAKE, "Desk: intake", intake_nodes, [
    ("Mail in", "Mail to request", 0), ("Form in", "Form to request", 0),
    ("Termination form in", "Termination form to request", 0),
    ("Mail to request", "Register with desk", 0), ("Form to request", "Register with desk", 0),
    ("Termination form to request", "Register with desk", 0),
    ("Answer form in", "Answer form to request", 0), ("Answer form to request", "Register with desk", 0),
    ("Register with desk", "Process it?", 0), ("Process it?", "Start processing", 0)])

# ---------- process case ----------
ID = "$('Start').item.json.id"
STEPS = ["read", "lookup", "assess", "queue", "enter", "send", "cancel"]
proc_nodes = [
    {"parameters": {"httpMethod": "POST", "path": "process-case", "responseMode": "onReceived",
                    "authentication": "headerAuth", "options": {}},
     "name": "Case to process", "type": "n8n-nodes-base.webhook", "typeVersion": 2, "position": [0, 300],
     "webhookId": "3f9a2c71-5b0e-4d6a-8c13-6e7f0a9b2d54", "credentials": HOOK},
    http("Start", [220, 300], "POST", f"={DESK}/cases/{{{{ $json.body.case_id }}}}/start",
         "={{ JSON.stringify({execution_id: $execution.id}) }}"),
    switch("Next step", [440, 300], "={{ $json.next_step }}", STEPS),
    # read
    if_node("Free text to read?", [700, 0], "={{ String($json.needs_model) }}", "true"),
    http("Read with the model", [920, -60], "POST", f"{GATEWAY}/extract",
         f"={{{{ JSON.stringify({{run_id: {ID.replace('.id', '.run_id')}, case_id: {ID}, text: {ID.replace('.id', '.model_text')}, "
         f"kind: {ID.replace('.id', '.model_kind')}}}) }}}}",
         timeout=180000),
    http("Save reading", [1140, -60], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/read",
         "={{ JSON.stringify({fields: $json.fields}) }}"),
    http("Save form fields", [1140, 60], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/read", "={{ JSON.stringify({}) }}"),
    # lookup
    http("Read the record (screens)", [1360, 160], "GET",
         f"={BOT}/member/{{{{ $json.extracted?.member_no || 'NONE' }}}}", never_error=True, timeout=180000),
    http("Save the record", [1580, 160], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/member",
         "={{ JSON.stringify({status: $json.statusCode, body: $json.body}) }}"),
    # assess
    http("Check and calculate", [1800, 300], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/assess", "={{ JSON.stringify({}) }}"),
    # the desk's next step: enter (clean), queue (flagged), send (a confirmation, nothing to enter); none (a recompute
    # waiting for its final figure, or confirmed with nothing to send) ends the run
    switch("Route", [2020, 300], "={{ $json.next_step }}", ["enter", "queue", "send"]),
    # queue
    http("Queue for the reviewer", [2240, 520], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/queue",
         "={{ JSON.stringify({resume_url: $execution.resumeUrl}) }}"),
    {"parameters": {"resume": "webhook", "httpMethod": "POST", "options": {}},
     "name": "Wait for the reviewer", "type": "n8n-nodes-base.wait", "typeVersion": 1.1, "position": [2460, 520],
     "webhookId": "a4d81f3e-6c29-4b70-9e5d-2b8c1f7a0e63"},
    http("Reload case", [2680, 520], "GET", f"={DESK}/cases/{{{{ {ID} }}}}"),
    # approved: enter, or send a confirmation that has nothing to enter; rejected (closed) or confirmed: none, the end;
    # cancel: any other decision on a case whose status an earlier pass wrote (R92) cancels it first
    switch("After review", [2900, 520], "={{ $json.next_step }}", ["enter", "send", "cancel"]),
    # cancel (R92): the change on the case's file is cancelled through screen 06 and read back; the desk then lets the
    # decision take effect (a letter goes on to the statement's leg; a referral or a closing ends the run)
    http("Cancel the status (screens)", [3120, 760], "POST", f"{BOT}/status/cancel",
         "={{ JSON.stringify({member_no: $json.member.member_no, file: $json.legacy_no}) }}", timeout=180000),
    http("Save cancellation", [3340, 760], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/cancelled",
         "={{ JSON.stringify($json) }}"),
    switch("After cancellation", [3560, 760], "={{ $json.next_step }}", ["send"]),
    # enter: the desk's check runs first and hands the robot the case; a case the desk would refuse (a final sign-off
    # kept, SIGN_OFF_EVERY_CASE; a read unsettled, R93; the no-reviewer gate) goes back to the reviewer and the robot
    # is not called (version 3.1)
    http("Check before the entry", [2980, 300], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/enter-check",
         "={{ JSON.stringify({}) }}"),
    http("Enter in the old system (screens)", [3120, 300], "POST", f"{BOT}/case",
         "={{ JSON.stringify({member_no: $json.member.member_no, type: $json.calc.entry_type || 'R', "
         "retirement_date: $json.calc.entry_date || $json.calc.retirement_date, "
         "form: $json.calc.form, monthly: $json.calc.monthly, ref: $json.ref}) }}", timeout=180000),
    http("Save entry", [3340, 300], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/entered",
         "={{ JSON.stringify({legacy_no: $json.legacy_no, created: $json.created}) }}"),
    # send: the old system's register (F11; the author's choice of 2026-12-02 from the project's proposed options),
    # read again just before mailing (the project's fix of 2026-12-02); the
    # desk compares it with the read the case was decided on, and a case (any kind since R90, 2026-12-03) whose register changed, or could not
    # be read again in full, is not mailed but goes back to the reviewer
    http("Read the register again (screens)", [3450, 120], "GET",
         f"={BOT}/member/{{{{ $json.member?.member_no || 'NONE' }}}}/register", never_error=True, timeout=180000),
    # R92 (version 3.0): the mailing's own checks run first without mailing (a case they send back goes to the
    # reviewer before its status is touched); then the member's status is set through the old system's screens and
    # read back, and the desk refuses the mailing unless the status read back is the one due. A case with no benefit
    # file (a confirmation, a reviewer's letter) has no status to set.
    http("Check before the status", [3560, 120], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/release",
         "={{ JSON.stringify({register: {status: $json.statusCode, body: $json.body} }) }}"),   # no "}}" inside
    if_node("Status to set?", [3680, 120], "={{ String(!!$json.status_due) }}", "true"),
    http("Set the status (screens)", [3800, 0], "POST", f"{BOT}/status", "={{ JSON.stringify($json.status_due) }}",
         timeout=180000),
    http("Save status", [3920, 0], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/status",
         "={{ JSON.stringify({row: $json.row, read_back: $json.read_back, created: $json.created}) }}"),
    http("Prepare mail", [4040, 300], "POST", f"={DESK}/cases/{{{{ {ID} }}}}/mailing",
         "={{ JSON.stringify({register: {status: $('Read the register again (screens)').item.json.statusCode, "
         "body: $('Read the register again (screens)').item.json.body} }) }}"),
    http("Print statement", [4260, 300], "POST", f"{BOT}/pdf",
         "={{ JSON.stringify({url: $json.statement_url, filename: $json.filename}) }}", file=True, timeout=120000),
    {"parameters": {"fromEmail": "desk@valbrume.example.test", "toEmail": "={{ $('Prepare mail').item.json.to }}",
                    "subject": "={{ $('Prepare mail').item.json.subject }}", "emailFormat": "text",
                    "text": "={{ $('Prepare mail').item.json.text }}",
                    "options": {"attachments": "data", "appendAttribution": False}},
     "name": "Mail statement", "type": "n8n-nodes-base.emailSend", "typeVersion": 2.1, "position": [4480, 300],
     "credentials": SMTP, "retryOnFail": True, "maxTries": 3, "waitBetweenTries": 3000},
    http("Save sent", [4700, 300], "POST", f"={DESK}/cases/{{{{ $('Prepare mail').item.json.case_id }}}}/sent",
         "={{ JSON.stringify({to: $('Prepare mail').item.json.to}) }}"),
]
proc_edges = [("Case to process", "Start", 0), ("Start", "Next step", 0)]
proc_edges += [("Next step", t, i) for i, t in enumerate(
    ["Free text to read?", "Read the record (screens)", "Check and calculate", "Queue for the reviewer",
     "Check before the entry", "Read the register again (screens)", "Cancel the status (screens)"])]
proc_edges += [("Free text to read?", "Read with the model", 0), ("Free text to read?", "Save form fields", 1),
               ("Read with the model", "Save reading", 0), ("Save reading", "Read the record (screens)", 0),
               ("Save form fields", "Read the record (screens)", 0), ("Read the record (screens)", "Save the record", 0),
               ("Save the record", "Check and calculate", 0), ("Check and calculate", "Route", 0),
               ("Route", "Check before the entry", 0), ("Route", "Queue for the reviewer", 1),
               ("Route", "Read the register again (screens)", 2),
               ("Queue for the reviewer", "Wait for the reviewer", 0), ("Wait for the reviewer", "Reload case", 0),
               ("Reload case", "After review", 0), ("After review", "Check before the entry", 0),
               ("After review", "Read the register again (screens)", 1),
               ("After review", "Cancel the status (screens)", 2),
               ("Cancel the status (screens)", "Save cancellation", 0), ("Save cancellation", "After cancellation", 0),
               ("After cancellation", "Read the register again (screens)", 0),
               ("Check before the entry", "Enter in the old system (screens)", 0),
               ("Enter in the old system (screens)", "Save entry", 0),
               ("Save entry", "Read the register again (screens)", 0),
               ("Read the register again (screens)", "Check before the status", 0),
               ("Check before the status", "Status to set?", 0),
               ("Status to set?", "Set the status (screens)", 0), ("Status to set?", "Prepare mail", 1),
               ("Set the status (screens)", "Save status", 0), ("Save status", "Prepare mail", 0),
               ("Prepare mail", "Print statement", 0), ("Print statement", "Mail statement", 0),
               ("Mail statement", "Save sent", 0)]
process = workflow(PROCESS, "Desk: process case", proc_nodes, proc_edges)

errors = workflow(ERRORS, "Desk: error path", [
    {"parameters": {}, "name": "On failure", "type": "n8n-nodes-base.errorTrigger", "typeVersion": 1, "position": [0, 0]},
    http("Mark the case failed", [240, 0], "POST", f"{DESK}/errors",
         "={{ JSON.stringify({execution_id: $json.execution.id, workflow: $json.workflow.name, "
         "node: $json.execution.lastNodeExecuted, message: [$json.execution.error?.message, "
         "$json.execution.error?.description].filter(Boolean).join(' | ')}) }}"),
], [("On failure", "Mark the case failed", 0)], error=False)

# ---------- the year-end recompute (plan 2.4, R30) ----------
# The desk decides what is due and returns the ids; each goes to "process case" as an intake hands it a new case.
start_each = http("Start processing", [960, 120], "POST", f"{N8N}/webhook/process-case",
                  "={{ JSON.stringify({case_id: $json.case_id}) }}")
start_each["parameters"].update({"authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth"})
start_each["credentials"] = HOOK
recompute = workflow(RECOMPUTE, "Desk: recompute", [
    {"parameters": {"rule": {"interval": [{"field": "days", "triggerAtHour": 6}]}},
     "name": "Every morning", "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2, "position": [0, 0]},
    {"parameters": {"httpMethod": "POST", "path": "recompute-scan", "responseMode": "onReceived",
                    "authentication": "headerAuth", "options": {}},
     "name": "Scan now (tests)", "type": "n8n-nodes-base.webhook", "typeVersion": 2, "position": [0, 240],
     "webhookId": "5d2b8e47-9c1a-4f36-b0e8-7a64c2f19d35", "credentials": HOOK},
    http("Ask the desk what is due", [240, 120], "POST", f"{DESK}/recompute/scan", "={{ JSON.stringify({}) }}"),
    {"parameters": {"mode": "runOnceForAllItems", "language": "javaScript",
                    "jsCode": "return ($input.first().json.process || []).map(id => ({ json: { case_id: id } }));\n"},
     "name": "One item per case", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [480, 120]},
    start_each,
], [("Every morning", "Ask the desk what is due", 0), ("Scan now (tests)", "Ask the desk what is due", 0),
    ("Ask the desk what is due", "One item per case", 0), ("One item per case", "Start processing", 0)])

os.makedirs(OUT, exist_ok=True)
for wf, fn in ((errors, "error-path.json"), (intake, "intake.json"), (process, "process-case.json"),
               (recompute, "recompute.json")):
    with open(os.path.join(OUT, fn), "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=1)
        f.write("\n")
print("wrote 4 workflows")
