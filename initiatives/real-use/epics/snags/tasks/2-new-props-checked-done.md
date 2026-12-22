# 2 — New props checked

**Found:** 2026-12-22, Rafael on Yara: he wrote words in capitals so they
would become props; they were underlined, as expected, but never reached
the bible's props. They only do through the bible panel's From script… →
Find props, which lists the new props unchecked (`OnFindProps`,
`trelby/biblepanel.py:635`, the checked list is only the links to known
props).

**In:** `biblelinks.propPlan` (unchanged), the Find props dialog.

**Out:**
- Find props opens with every line checked: the links to known props and
  the new props. What is left unchecked is still offered as "not a prop"
  afterwards, as today.
- The dialog's text says so ("Uncheck what is not a prop").
- Only Find props changes; Link scenes to sets, Find characters and Review
  all… keep their current choices unless Rafael asks.
- Docs: the as-built of `biblepanel.py` (`trelby/CLAUDE.md`) and the
  architecture overview where it describes Find props.

**Needs:** nothing new. **Decided with Rafael (2026-12-22).**

**Done when:** a test that the dialog is given every line as checked (the
`choose` call, with `wx.MultiChoiceDialog` stubbed); checked by Rafael in the
installed writer.

## Done (2026-12-22)

- `OnFindProps` checks every line; the dialog says "Uncheck what is not a prop". What is left unchecked is still offered as "not a prop". Find characters, Link scenes to sets and Review all… unchanged.
- Docs: `trelby/CLAUDE.md`, both architecture pages (the Find props trace), `tests/CLAUDE.md`.
- Tests: Docker 523 passed; Windows 522 passed, 1 skipped. The dialog itself is for Rafael in the installed writer.
- Checked by Rafael in the installed writer 2026.12.22.3 (2026-12-22): he found From script… → Find props in the bible panel and "funcionou".
