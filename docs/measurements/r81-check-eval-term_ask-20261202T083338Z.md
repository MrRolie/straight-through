# R81 before and after version 2.5: eval-term_ask-20261202T083338Z

FICTIONAL requests. From the run's recorded readings, no model call (`harness/statement_ask.py`). "Before" is the desk without the rule (any reading in `member_questions` a question), computed from the same records.

| Count | Value |
|---|---|
| cases | 60 |
| unmatched | 0 |
| label clean | 32 |
| label asks | 28 |
| label asks without mark | 22 |
| clean sent before | 17 |
| clean sent after | 22 |
| clean with a false question before | 14 |
| clean with a false question after | 6 |
| clean held after: false question alone | 3 |
| clean held after: false question and another stop | 3 |
| clean held after: note alone (R86) | 1 |
| clean held after: another stop | 3 |
| readings cleared | 8 |
| readings cleared on a real question | 0 |
| real question r81 confirmed | 0 |
| real question sent | 0 |
| needing a person sent | 0 |

| Id | Kind | Ch. | Label | Asks | ? | Read as a question | Cleared | R81 | Before | After | Held after, why | Notes read |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0001 | ask_known | email | clean | no | no | Veuillez m'envoyer mon relevé de fin de participation. | yes | ok | review | review | another stop |  |
| 0002 | question_no_mark_form | form | review | yes | no | I wonder whether I can take my value in cash. |  | stop | review | review |  |  |
| 0003 | question_no_mark | email | review | yes | no | Indiquez-moi quand le relevé arrivera. |  | stop | review | review |  |  |
| 0004 | question_no_mark | email | review | yes | no | Dites-moi si je peux transférer ma valeur au régime de mon nouvel employeur. |  | stop | review | review |  |  |
| 0005 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0006 | ask_then_question | email | review | yes | no | whether my pension will be indexed |  | stop | review | review |  | My last day of employment with Ferronnerie Val-Brume was June 10, 2026. Please email me my |
| 0007 | ask_new | email | clean | no | no | Pourriez-vous m'envoyer mon relevé. |  | stop | review | review | false question alone |  |
| 0008 | question_no_mark | email | review | yes | no | Indiquez-moi quand le relevé arrivera. |  | stop | review | review |  |  |
| 0009 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0010 | question_no_mark | email | review | yes | no | Indiquez-moi quand le relevé arrivera. |  | stop | review | review |  |  |
| 0011 | question_no_mark | email | review | yes | no | I would also like to know whether my pension will be indexed. |  | stop | review | review |  |  |
| 0012 | question_no_mark_form | form | review | yes | no | Dites-moi si je peux transférer ma valeur au régime de mon nouvel employeur. |  | stop | review | review |  |  |
| 0013 | ask_then_question | email | review | yes | no | I wonder whether I can take my value in cash. |  | stop | review | review |  |  |
| 0014 | no_ask | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0015 | ask_joined_question | email | review | yes | no | Veuillez m'envoyer mon relevé ainsi que les formulaires de transfert. |  | stop | review | review |  |  |
| 0016 | ask_new | email | clean | no | no | Please email me my termination statement. | yes | ok | review | review | another stop | Spouse name and DOB provided; date format of DOB provided as 08/05/1972 interpreted as 197 |
| 0017 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0018 | ask_new | email | clean | no | no |  |  | ok | review | review | another stop |  |
| 0019 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0020 | ask_known | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0021 | ask_known | email | clean | no | no | Please send me my termination statement. | yes | ok | review | clean |  |  |
| 0022 | ask_new_form | form | clean | no | no | Je vous demande de m'envoyer mon relevé de cessation. |  | stop | review | review | false question alone |  |
| 0023 | ask_known | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0024 | question_mark | email | review | yes | yes | Puis-je transférer ma valeur au régime de mon nouvel employeur ? |  | stop | review | review |  | Last day of employment: 6 août 2026. Relevé de fin de participation requested. |
| 0025 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0026 | ask_known | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0027 | ask_joined_question | email | review | yes | no | Veuillez m'envoyer mon relevé ainsi que les formulaires de transfert. |  | stop | review | review |  |  |
| 0028 | no_ask | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0029 | ask_known | email | clean | no | no | Veuillez m'envoyer mon relevé de fin de participation. | yes | ok | review | clean |  |  |
| 0030 | question_mark | email | review | yes | yes | Will my pension be indexed? |  | stop | review | review |  | employment ended on July 11, 2026; last day at work; request for statement of entitlement |
| 0031 | ask_new | email | clean | no | no | Send me my statement | yes | ok | review | review | note alone | No contradictions detected. |
| 0032 | ask_known | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0033 | ask_then_question | email | review | yes | no | Indiquez-moi quand le relevé arrivera. |  | stop | review | review |  | Ma participation active a pris fin le 2026-06-06, mon dernier jour d'emploi. |
| 0034 | ask_joined_question | email | review | yes | no | Please send the statement I am entitled to and let me know if I can transfer my value. |  | stop | review | review |  | Left the company; last day of work was August 5, 2026. |
| 0035 | ask_then_question | email | review | yes | no | Please tell me if I can transfer my value to my new employer's plan. |  | stop | review | review |  | End of employment; last day 28/07/2026. Left the company. |
| 0036 | ask_known | email | clean | no | no | Please send the statement I am entitled to. | yes | ok | review | clean |  |  |
| 0037 | ask_then_question | email | review | yes | no | Faites-moi parvenir le relevé auquel j'ai droit. J'aimerais savoir si ma rente sera indexé |  | stop | review | review |  |  |
| 0038 | ask_known | email | clean | no | no | Please send the statement I am entitled to. | yes | ok | review | clean |  |  |
| 0039 | question_no_mark | email | review | yes | no | I would also like to know whether my pension will be indexed. |  | stop | review | review |  |  |
| 0040 | no_ask | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0041 | ask_new_form | form | clean | no | no | Send me the statement for my pension, please. |  | stop | review | review | false question alone |  |
| 0042 | ask_joined_question | email | review | yes | no | Veuillez m'envoyer mon relevé de fin de participation et m'indiquer si je peux transférer  |  | stop | review | review |  | Fin d'emploi et question sur transfert de valeur. |
| 0043 | no_ask | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0044 | question_no_mark | email | review | yes | no | J'aimerais savoir si ma rente sera indexée. |  | stop | review | review |  |  |
| 0045 | ask_new | email | clean | no | no | Send me the statement for my pension, please. |  | stop | review | review | false question and another stop |  |
| 0046 | ask_new | email | clean | no | no | Faites-moi parvenir le relevé auquel j'ai droit. |  | stop | review | review | false question and another stop | No de participant communiqué; la date de fin d'emploi est 21 juin 2026, comme mentionné. |
| 0047 | ask_known | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0048 | question_mark | email | review | yes | yes | Puis-je transférer ma valeur au régime de mon nouvel employeur ? |  | stop | review | review |  |  |
| 0049 | question_mark | email | review | yes | yes | Est-ce que ma rente sera indexée ? |  | stop | review | review |  |  |
| 0050 | ask_then_question | email | review | yes | no | Indiquez-moi quand le relevé arrivera. |  | stop | review | review |  |  |
| 0051 | ask_then_question | email | review | yes | no | whether my pension will be indexed |  | stop | review | review |  | End of employment; last day 2026-06-14 |
| 0052 | ask_new | email | clean | no | no | relevé de fin de participation |  | stop | review | review | false question and another stop | "No de participant : VB101298" |
| 0053 | ask_joined_question | email | review | yes | no | Please send the statement I am entitled to and let me know if I can transfer my value. |  | stop | review | review |  |  |
| 0054 | ask_known | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0055 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0056 | question_mark | email | review | yes | yes | Can I transfer my value to my new employer's plan? |  | stop | review | review |  |  |
| 0057 | question_mark | email | review | yes | yes | Can I take my value in cash? |  | stop | review | review |  | Leaving the company; last day of work was 24/09/2026 |
| 0058 | ask_new | email | clean | no | no |  |  | ok | clean | clean |  |  |
| 0059 | ask_then_question | email | review | yes | no | Je me demande si je peux recevoir ma valeur en espèces. |  | stop | review | review |  | Ma participation active a pris fin le 13 septembre 2026, mon dernier jour d'emploi. |
| 0060 | ask_known | email | clean | no | no | Veuillez m'envoyer mon relevé de fin de participation. | yes | ok | review | clean |  |  |
