# Reading prompt: changes and the evidence for each

The prompt lives in `services/gateway/gateway.py` (`SYSTEM`). It is changed only on evidence from the `tune`
split; the `heldout` split is never used to change it.

- 2026-11-25, first version, written before any labelled request was generated.
- 2026-11-25, after `eval-tune-20261125T204150Z` (6 tune requests): the model labelled 3 plainly English
  messages as French, and once wrote the string "null" for an empty field. Added two lines: judge the language
  from the sentences, never from names or places; an empty field is JSON null. The desk also now treats a
  null-like string as no value, whatever the prompt says.
