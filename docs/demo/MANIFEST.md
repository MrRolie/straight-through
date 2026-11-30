# Demo capture

Captured 2026-11-27 19:11:06-19:11:50 UTC with `tools/demo_capture.py`, in the reproduction: a fresh clone of commit
f863fc6, reset to empty with the README's commands and started again (the stack was torn down after, its volumes
removed). Invented plan and members only. Browser: Chromium of the bot image (Playwright 1.64.1) on the stack's
internal network, video by Playwright's own recording. Mail went only to the local catcher. Model calls: 0 (neither
form had a comment, and only a form's comment box reaches the model). The old system is the simulated ENCLUME.

| file | shows | bytes | sha256 |
|---|---|---|---|
| video-a-retirement.webm | (a) video, 15.4 s, 1280x800 (trimmed on 2026-11-29: the first 6.4 s, n8n's "Problem loading form" page shown while the form registered, cut with ffmpeg and re-encoded VP9): the retirement form filled for invented member VB100034 and submitted; the desk's case list showing case 1 sent, clean, old-system number R-000001; the statement the member was sent (French). | 243889 | 26cf0125f49f922ad539265e0966b0327339ab883de78bb76a4783b8e3182fe2 |
| video-b-termination.webm | (b) video, 19.2 s, 1280x800: the termination form for invented member VB100003; the reviewer's queue with case 2 and its two reasons; the case page, a note typed and Approve clicked; the case list showing it sent as T-000002; the statement modelled on s. 113. | 1599812 | b2d2055da06eb5b49cee0caef4f46f444edf39c3c19ab084957865559ef13e7e |
| 1-retirement-form.png | still: the n8n retirement form, filled, before submit. | 77565 | 0cd19d840aba9221fc299d74960e8a0607b2fe9073f4c42cefe75e4991bffb61 |
| 2-desk-retirement-sent.png | still: the desk's case list, case 1 sent straight through (route clean, R-000001). | 29135 | f5176f994e902474d663c5ac00b03d9645a6e09a1df41a31a917ddbdf7588ae5 |
| 3-retirement-statement.png | still: the retirement statement as mailed (French, FICTIONAL plan). | 99087 | 24efe90bb216412e32401c9be3a4b777ecdf0bf77c2237909ec91b88b044db1a |
| 4-reviewer-queue.png | still: the reviewer's queue with the termination (case 2) and why it needs a person. | 33490 | 6b03ce5e8ee0efdbe517fb462fad341578a239d790220600656011aa57feccee |
| 5-reviewer-approve.png | still: the bottom of the case page: the calculation and the Approve / Reject buttons, a note typed. | 54124 | 104b374b0b54d6ae4a28719e4a1a8c6f7ebab3c0ea2b1b5fecb61a1460887591 |
| 6-termination-statement.png | still: the termination statement, modelled on Act s. 113, after approval, T-000002. | 228136 | 4c6edc86f621f4a8d5d944a48d6a0921fc3d0dec4e5bef72b75db58f4b98ee32 |
| statement-retirement.pdf | the PDF attached to the retirement statement mail, taken from the local mail catcher (IMAP inside the stack). | 15427 | a5828faf2cd101735aa743b560cace20d82be6b8fa3af7538646153e9bfacde4 |
| statement-termination.pdf | the PDF attached to the termination statement mail, taken the same way after approval. | 17921 | 84cb59c0a805638cfcfab32aac4384e36d6c573c8e36ad7cc7f348940ec2ace4 |
| capture-log.txt | the capture script's timestamped log (UTC). | 572 | 8ac8c9ac27b6444506dfc15da8aa230f07be18561183526d9eb58c11ed180108 |
