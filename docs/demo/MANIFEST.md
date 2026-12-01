# Demo capture

Captured 2026-12-01 19:58:00-19:58:39 UTC with `tools/demo_capture.py` (unchanged since the first capture), from
commit 44e5422 on a fresh stack started empty, torn down after with its volumes removed. Invented plan and members
only. Browser: Chromium of the bot image (Playwright 1.64.1) on the stack's internal network, video by Playwright's
own recording. Mail went only to the local catcher. Model calls: 0 (neither form had a comment, and only a form's
comment box reaches the model). The old system is the simulated ENCLUME.

**The two videos were repaired after the capture.** The script's full-page screenshots of the two statements, which
are now taller than the 800-pixel view, resize the page while the recorder runs and leave squashed frames in the
video: frame 317 of video a (12.68 s) and frames 420-421 of video b (16.80-16.84 s). Each was replaced by the frame
before it (ffmpeg `freezeframes`) and the video re-encoded VP9 (CRF 32); length and frame count are unchanged. A
check of every frame for the grey band a squashed frame leaves finds none in either video. Video a needed no trim this
time: the retirement form was served on the first load.

**Against the first capture** (2026-11-27, commit f863fc6): the same two cases, routes, amounts and old-system
numbers (R-000001, T-000002; 2 781,41 $ a month; the termination's values and dates). What changed:
- the statements carry the rows added since: plan 4.1 shown as months/12 with its parts to four places; the
  retirement's "Estimation (2.4)" (2026's earnings are the base salary on record, the year not yet fully paid);
  r. 6 s. 58(10) and 58(11); the member's rights (Act ss. 113, 114); on the termination, "Starting the pension (8.1)"
  and the balance paid under plan 9.8;
- the termination statement names its reference (ST-7DF21C6138E1F8BB) where it printed "Request #2", with a line on
  quoting it;
- the desk's list shows the run of 2026-12-01;
- stills 1 and 4 are byte-identical to the first capture's; still 5 looks the same.

| file | shows | bytes | sha256 |
|---|---|---|---|
| video-a-retirement.webm | (a) video, 15.7 s, 1280x800 (frame 317 repaired, above): the retirement form filled for invented member VB100034 and submitted; the desk's case list showing case 1 sent, clean, old-system number R-000001; the statement the member was sent (French). | 285810 | c09cc78845eab162b3b55091b8650cbfee5501c3a7e21ad954ce151741919765 |
| video-b-termination.webm | (b) video, 19.8 s, 1280x800 (frames 420-421 repaired, above): the termination form for invented member VB100003; the reviewer's queue with case 2 and its two reasons; the case page, a note typed and Approve clicked; the case list showing it sent as T-000002; the statement modelled on s. 113. | 422934 | 4ce60bf4fc34b273579e7864965851cde0962dc48c60a0b2f56db7735d3d3f60 |
| 1-retirement-form.png | still: the n8n retirement form, filled, before submit. | 77565 | 0cd19d840aba9221fc299d74960e8a0607b2fe9073f4c42cefe75e4991bffb61 |
| 2-desk-retirement-sent.png | still: the desk's case list, case 1 sent straight through (route clean, R-000001). | 29571 | 5f194f63b7b8eb1f70c262e8b397ff4c88990421a7ac80dbcc1cd22bb9b7f95f |
| 3-retirement-statement.png | still: the retirement statement as mailed (French, FICTIONAL plan), with its estimate row. | 150216 | 63a574f721400450844647fb5a230ce160c2305595677f9229f16c263819021b |
| 4-reviewer-queue.png | still: the reviewer's queue with the termination (case 2) and why it needs a person. | 33490 | 6b03ce5e8ee0efdbe517fb462fad341578a239d790220600656011aa57feccee |
| 5-reviewer-approve.png | still: the bottom of the case page: the calculation and the Approve / Reject buttons, a note typed. | 54127 | b4ac13ad50eebbedc21d68a33e1da5dc659cfb66872118d4379ee5e581df9377 |
| 6-termination-statement.png | still: the termination statement, modelled on Act s. 113, after approval, T-000002, with its reference. | 265140 | a097b51b78f8edb9f8d7ec645b403098c0d8d620640749906839b55c273dda23 |
| statement-retirement.pdf | the PDF attached to the retirement statement mail, taken from the local mail catcher (IMAP inside the stack). | 16604 | 7eda6c7a69b0ead7aa70d0299515f5d571aa39ca04d0eacca8f5ba0d71af3119 |
| statement-termination.pdf | the PDF attached to the termination statement mail, taken the same way after approval. | 18386 | 4c967f9d7ca2ea08ecd318e00bb14cdbbb625d9009454ed47deb86d8cafbca52 |
| capture-log.txt | the capture script's timestamped log (UTC). | 572 | 0c34dc2b1670b623dbd8c43247a369975cb16fa6a04040513bf543d476e7506f |
