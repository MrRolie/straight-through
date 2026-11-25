# Reading prompt: changes and the evidence for each

The prompt lives in `services/gateway/gateway.py` (`SYSTEM`). It is changed only on evidence from the `tune`
split; the `heldout` split is never used to change it.

- 2026-11-25, first version, written before any labelled request was generated.
- 2026-11-25, after `eval-tune-20261125T204150Z` (6 tune requests): the model labelled 3 plainly English
  messages as French, and once wrote the string "null" for an empty field. Added two lines: judge the language
  from the sentences, never from names or places; an empty field is JSON null. The desk also now treats a
  null-like string as no value, whatever the prompt says.
- 2026-11-25, after `eval-heldout-20261125T204545Z` (held-out, 60 requests). Two errors no prompt change had
  removed: the model labelled 11 English messages as French, and it rewrote a stated 15 July as 1 July, so a
  request that needed review went out clean. The prompt was not changed. The desk was: statements now use the
  language on the member's record, and every date the model reads must be found written in the request, or the
  case goes to review. Because held-out results led to these changes, the `heldout` split is spent; the changed
  desk is measured on `heldout2` (seed 303), generated after the change.
- 2026-11-25, `eval-heldout2-20261125T204754Z`: its one "missed review" was a labelling error. The generator's
  surname typo had swapped two identical letters (Murray stayed Murray), so the request was in fact clean. The
  generator now drops a letter in that case, without an extra random draw: regenerating `heldout2` changes that
  one request only. The desk and the prompt were not changed; `heldout2` was measured again.
