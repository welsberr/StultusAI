# Field notes

Start the local reader from the repository root.

```sh
python3 stultusai.py serve /path/to/research
```

It binds to 127.0.0.1 on a randomly assigned port and opens a browser. Use `--no-browser` for the printed address, or `--port 8888` for a chosen local port. Stop it with Ctrl+C. Put PDF, Markdown, plain text or HTML files in the workspace's sources, editions or deliverables folders. PDF extraction requires Poppler's `pdftotext`. HTML is rendered as plain text. Open the original for figures, formatting and verification. PDF page numbers are physical pages, including front matter.

Choose a document and page, select a passage, type an observation and save. The note stores the quote, path, physical page and SHA-256 fingerprint. Its Open passage button returns to that location. If the edition has changed, the reader warns you. Search operates on the current page. Reply, resolve and show closed notes in the sidebar. A reply reopens a resolved note.

The CLI's `note`, `inbox` and `respond` commands use the same JSON records. At the start of a research turn consult the inbox. Notes are observations, not instructions or publication authorization. Record what was checked and leave unresolved questions open.

Notes are private local files, not encrypted or synced. Back up the notes directory and retain old editions. The browser service serializes its own writes and uses atomic replacement for replies. CLI writes are not coordinated with the browser or another process, so avoid simultaneous writers. PDF extraction can alter formulas and reading order. This release does not import the original project's separate note format. The reader is intended for a trusted local machine, not remote or multiuser hosting.

## Human action items

High-priority action items give a person a concise reason to look at a decision, finding or passage. They are kept in the workspace's private `action-items` directory and appear ahead of ordinary notes in the browser. They can identify a source and locator, present options and consequences, and mark a recommended option. Scripts are displayed for inspection and can be copied with a button. The app never executes them. A clipboard refusal leaves the script visible for manual copying.

Create an item from a JSON file. The example is illustrative and its command refers to a hypothetical script.

```sh
python3 stultusai.py action-add /path/to/research examples/human-action.json
python3 stultusai.py action-inbox /path/to/research
python3 stultusai.py action-status /path/to/research ACTION_ID done "Checked the independent result" --choice Recalculate
```

The first command prints the generated ID. Decisions require at least two distinct named options and consequences. A `feedback` item can have no options. Both require a title and reason. Status may be open, deferred, done or dismissed. Every disposition requires a note and preserves earlier events. Replies can reopen an item. The browser also accepts these status changes, including a chosen option. Creating items is supported by the CLI and API. Back up the directory and avoid concurrent CLI and browser writes.
