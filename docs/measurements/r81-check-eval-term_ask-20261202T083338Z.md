# R81 before and after version 2.5: eval-term_ask-20261202T083338Z

FICTIONAL requests. From the run's recorded readings, no model call (`harness/statement_ask.py`). Three desks on the same records: **before** (no rule: any reading in `member_questions` a question), **as run** (the rule the run was made with, b9be2fb: the model's text a listed form) and **now** (the rule as it stands: the member's own words must also hold a listed form and nothing but sentences the desk accounts for, an allow-list whose shapes were written knowing this set: in-sample). Before and now are re-judged, not run.

| Count | Value |
|---|---|
| cases | 60 |
| unmatched | 0 |
| label clean | 32 |
| label asks | 28 |
| label asks without mark | 22 |
| before: clean sent | 17 |
| before: clean with a false question | 14 |
| before: clean held, false question alone | 8 |
| before: clean held, false question and another stop | 6 |
| before: clean held, note alone (R86) | 0 |
| before: clean held, another stop | 1 |
| before: readings cleared | 0 |
| before: readings cleared on a real question | 0 |
| before: needing a person sent | 0 |
| as run: clean sent | 22 |
| as run: clean with a false question | 6 |
| as run: clean held, false question alone | 3 |
| as run: clean held, false question and another stop | 3 |
| as run: clean held, note alone (R86) | 1 |
| as run: clean held, another stop | 3 |
| as run: readings cleared | 8 |
| as run: readings cleared on a real question | 0 |
| as run: needing a person sent | 0 |
| now: clean sent | 22 |
| now: clean with a false question | 7 |
| now: clean held, false question alone | 3 |
| now: clean held, false question and another stop | 4 |
| now: clean held, note alone (R86) | 0 |
| now: clean held, another stop | 3 |
| now: readings cleared | 7 |
| now: readings cleared on a real question | 0 |
| now: needing a person sent | 0 |
| as run: real questions the recorded R81 confirmed | 0 |

| Id | Kind | Ch. | Label | Asks | ? | Read as a question | Cleared as run / now | R81 as run | Before | As run | Now | Clean held now, why | Notes read |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0001 | ask_known | email | clean | no | no | Veuillez m'envoyer mon relevé de fin de participation. | yes / yes | ok | review | review | review | another stop |  |
| 0002 | question_no_mark_form | form | review | yes | no | I wonder whether I can take my value in cash. | no / no | stop | review | review | review |  |  |
| 0003 | question_no_mark | email | review | yes | no | Indiquez-moi quand le relevé arrivera. | no / no | stop | review | review | review |  |  |
| 0004 | question_no_mark | email | review | yes | no | Dites-moi si je peux transférer ma valeur au régime de mon nouvel employeur. | no / no | stop | review | review | review |  |  |
| 0005 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0006 | ask_then_question | email | review | yes | no | whether my pension will be indexed | no / no | stop | review | review | review |  | My last day of employment with Ferronnerie Val-Brume was June 10, 2026. Please email me my |
| 0007 | ask_new | email | clean | no | no | Pourriez-vous m'envoyer mon relevé. | no / no | stop | review | review | review | false question alone |  |
| 0008 | question_no_mark | email | review | yes | no | Indiquez-moi quand le relevé arrivera. | no / no | stop | review | review | review |  |  |
| 0009 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0010 | question_no_mark | email | review | yes | no | Indiquez-moi quand le relevé arrivera. | no / no | stop | review | review | review |  |  |
| 0011 | question_no_mark | email | review | yes | no | I would also like to know whether my pension will be indexed. | no / no | stop | review | review | review |  |  |
| 0012 | question_no_mark_form | form | review | yes | no | Dites-moi si je peux transférer ma valeur au régime de mon nouvel employeur. | no / no | stop | review | review | review |  |  |
| 0013 | ask_then_question | email | review | yes | no | I wonder whether I can take my value in cash. | no / no | stop | review | review | review |  |  |
| 0014 | no_ask | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0015 | ask_joined_question | email | review | yes | no | Veuillez m'envoyer mon relevé ainsi que les formulaires de transfert. | no / no | stop | review | review | review |  |  |
| 0016 | ask_new | email | clean | no | no | Please email me my termination statement. | yes / yes | ok | review | review | review | another stop | Spouse name and DOB provided; date format of DOB provided as 08/05/1972 interpreted as 197 |
| 0017 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0018 | ask_new | email | clean | no | no |  |  | ok | review | review | review | another stop |  |
| 0019 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0020 | ask_known | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0021 | ask_known | email | clean | no | no | Please send me my termination statement. | yes / yes | ok | review | clean | clean |  |  |
| 0022 | ask_new_form | form | clean | no | no | Je vous demande de m'envoyer mon relevé de cessation. | no / no | stop | review | review | review | false question alone |  |
| 0023 | ask_known | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0024 | question_mark | email | review | yes | yes | Puis-je transférer ma valeur au régime de mon nouvel employeur ? | no / no | stop | review | review | review |  | Last day of employment: 6 août 2026. Relevé de fin de participation requested. |
| 0025 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0026 | ask_known | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0027 | ask_joined_question | email | review | yes | no | Veuillez m'envoyer mon relevé ainsi que les formulaires de transfert. | no / no | stop | review | review | review |  |  |
| 0028 | no_ask | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0029 | ask_known | email | clean | no | no | Veuillez m'envoyer mon relevé de fin de participation. | yes / yes | ok | review | clean | clean |  |  |
| 0030 | question_mark | email | review | yes | yes | Will my pension be indexed? | no / no | stop | review | review | review |  | employment ended on July 11, 2026; last day at work; request for statement of entitlement |
| 0031 | ask_new | email | clean | no | no | Send me my statement | yes / no | ok | review | review | review | false question and another stop | No contradictions detected. |
| 0032 | ask_known | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0033 | ask_then_question | email | review | yes | no | Indiquez-moi quand le relevé arrivera. | no / no | stop | review | review | review |  | Ma participation active a pris fin le 2026-06-06, mon dernier jour d'emploi. |
| 0034 | ask_joined_question | email | review | yes | no | Please send the statement I am entitled to and let me know if I can transfer my value. | no / no | stop | review | review | review |  | Left the company; last day of work was August 5, 2026. |
| 0035 | ask_then_question | email | review | yes | no | Please tell me if I can transfer my value to my new employer's plan. | no / no | stop | review | review | review |  | End of employment; last day 28/07/2026. Left the company. |
| 0036 | ask_known | email | clean | no | no | Please send the statement I am entitled to. | yes / yes | ok | review | clean | clean |  |  |
| 0037 | ask_then_question | email | review | yes | no | Faites-moi parvenir le relevé auquel j'ai droit. J'aimerais savoir si ma rente sera indexé | no / no | stop | review | review | review |  |  |
| 0038 | ask_known | email | clean | no | no | Please send the statement I am entitled to. | yes / yes | ok | review | clean | clean |  |  |
| 0039 | question_no_mark | email | review | yes | no | I would also like to know whether my pension will be indexed. | no / no | stop | review | review | review |  |  |
| 0040 | no_ask | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0041 | ask_new_form | form | clean | no | no | Send me the statement for my pension, please. | no / no | stop | review | review | review | false question alone |  |
| 0042 | ask_joined_question | email | review | yes | no | Veuillez m'envoyer mon relevé de fin de participation et m'indiquer si je peux transférer  | no / no | stop | review | review | review |  | Fin d'emploi et question sur transfert de valeur. |
| 0043 | no_ask | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0044 | question_no_mark | email | review | yes | no | J'aimerais savoir si ma rente sera indexée. | no / no | stop | review | review | review |  |  |
| 0045 | ask_new | email | clean | no | no | Send me the statement for my pension, please. | no / no | stop | review | review | review | false question and another stop |  |
| 0046 | ask_new | email | clean | no | no | Faites-moi parvenir le relevé auquel j'ai droit. | no / no | stop | review | review | review | false question and another stop | No de participant communiqué; la date de fin d'emploi est 21 juin 2026, comme mentionné. |
| 0047 | ask_known | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0048 | question_mark | email | review | yes | yes | Puis-je transférer ma valeur au régime de mon nouvel employeur ? | no / no | stop | review | review | review |  |  |
| 0049 | question_mark | email | review | yes | yes | Est-ce que ma rente sera indexée ? | no / no | stop | review | review | review |  |  |
| 0050 | ask_then_question | email | review | yes | no | Indiquez-moi quand le relevé arrivera. | no / no | stop | review | review | review |  |  |
| 0051 | ask_then_question | email | review | yes | no | whether my pension will be indexed | no / no | stop | review | review | review |  | End of employment; last day 2026-06-14 |
| 0052 | ask_new | email | clean | no | no | relevé de fin de participation | no / no | stop | review | review | review | false question and another stop | "No de participant : VB101298" |
| 0053 | ask_joined_question | email | review | yes | no | Please send the statement I am entitled to and let me know if I can transfer my value. | no / no | stop | review | review | review |  |  |
| 0054 | ask_known | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0055 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0056 | question_mark | email | review | yes | yes | Can I transfer my value to my new employer's plan? | no / no | stop | review | review | review |  |  |
| 0057 | question_mark | email | review | yes | yes | Can I take my value in cash? | no / no | stop | review | review | review |  | Leaving the company; last day of work was 24/09/2026 |
| 0058 | ask_new | email | clean | no | no |  |  | ok | clean | clean | clean |  |  |
| 0059 | ask_then_question | email | review | yes | no | Je me demande si je peux recevoir ma valeur en espèces. | no / no | stop | review | review | review |  | Ma participation active a pris fin le 13 septembre 2026, mon dernier jour d'emploi. |
| 0060 | ask_known | email | clean | no | no | Veuillez m'envoyer mon relevé de fin de participation. | yes / yes | ok | review | clean | clean |  |  |
