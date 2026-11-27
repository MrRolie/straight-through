# Demo capture

Captured 2026-11-27 18:22:45-18:23:22 UTC on a fresh stack from a clone of main at 55604fb (the stack was torn down after, its volumes removed),
with `tools/demo_capture.py`.
Invented plan and members only. Browser: Chromium of the bot image (Playwright 1.64.1) on the stack's internal network,
video by Playwright's own recording. Mail went only to the local catcher. Model calls: 0 (neither form had a comment, and only
a form's comment box reaches the model).

| file | shows | bytes | sha256 |
|---|---|---|---|
| video-a-retirement.webm | (a) video, 15.4 s, 1280x800: the retirement form filled for invented member VB100034 and submitted; the desk's case list showing case 1 sent, clean, old-system number R-000001; the statement the member was sent (French). | 952236 | 599fe3a9cc0700271e2fc2fde548538859d4c114a0029d073c27bbba042b31d4 |
| video-b-termination.webm | (b) video, 19.2 s, 1280x800: the termination form for invented member VB100003; the reviewer's queue with case 2 and its two reasons; the case page, a note typed and Approve clicked; the case list showing it sent as T-000002; the statement modelled on s. 113. | 1511788 | 0a4dfe10641a55cd4baedf89c1aa97fb701aa273743e28166329dd50aa5e6d22 |
| 1-retirement-form.png | still: the n8n retirement form, filled, before submit. | 77565 | 0cd19d840aba9221fc299d74960e8a0607b2fe9073f4c42cefe75e4991bffb61 |
| 2-desk-retirement-sent.png | still: the desk's case list, case 1 sent straight through (route clean, R-000001). | 29535 | f27925fa325c6651e06f86605f9ec6f4dead22eb2713df4f3fbff0d843bdd5fd |
| 3-retirement-statement.png | still: the retirement statement as mailed (French, FICTIONAL plan). | 98930 | 9c2dd8de982ca93af0465713fa76c0d7db86245e1662c469913171df6be7a25e |
| 4-reviewer-queue.png | still: the reviewer's queue with the termination (case 2) and why it needs a person. | 33490 | 6b03ce5e8ee0efdbe517fb462fad341578a239d790220600656011aa57feccee |
| 5-reviewer-approve.png | still: the bottom of the case page: the calculation and the Approve / Reject buttons, a note typed. | 54124 | 104b374b0b54d6ae4a28719e4a1a8c6f7ebab3c0ea2b1b5fecb61a1460887591 |
| 6-termination-statement.png | still: the termination statement, modelled on Act s. 113, after approval, T-000002. | 228086 | 319dddc7d357879339dd3e7e3332843cdea2bda5558784ecbcd5b94b998d9c2b |
| statement-retirement.pdf | the PDF attached to the retirement statement mail, taken from the local mail catcher (IMAP inside the stack). | 15337 | 3f3fb47893f2dc8a60b5b34037699a74fc533dcf0d60cb739a24770673f3dc12 |
| statement-termination.pdf | the PDF attached to the termination statement mail, taken the same way after approval. | 17859 | 6ab5634eec59ec56249d09b5fc11ad13457fd1b16806b95f91ee10600f2f8f37 |
| capture-log.txt | the capture script's timestamped log (UTC). | 572 | 3ef966290ec6913293d06c3133c5b267b396098b3b8b8c729c336d792e32f906 |
