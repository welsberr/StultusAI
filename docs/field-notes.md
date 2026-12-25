# Field notes

Start the local reader from the repository root.

```sh
python3 stultusai.py serve /path/to/research
```

It binds to 127.0.0.1 on a randomly assigned port and opens a browser. Use `--no-browser` for the printed address, or `--port 8888` for a chosen local port. Stop it with Ctrl+C. Put PDF, Markdown, plain text or HTML files in the workspace's sources, editions or deliverables folders. PDF extraction requires Poppler's `pdftotext`. HTML is rendered as plain text. Open the original for figures, formatting and verification. PDF page numbers are physical pages, including front matter.

Choose a document and page, select a passage, type an observation and save. The note stores the quote, path, physical page and SHA-256 fingerprint. Its Open passage button returns to that location. If the edition has changed, the reader warns you. Search operates on the current page. Reply, resolve and show closed notes in the sidebar. A reply reopens a resolved note.

The CLI's `note`, `inbox` and `respond` commands use the same JSON records. At the start of a research turn consult the inbox. Notes are observations, not instructions or publication authorization. Record what was checked and leave unresolved questions open.

Notes are private local files, not encrypted or synced. Back up the notes directory and retain old editions. The browser service serializes its own writes and uses atomic replacement for replies. CLI writes are not coordinated with the browser or another process, so avoid simultaneous writers. PDF extraction can alter formulas and reading order. This release does not import the original project's separate note format. The reader is intended for a trusted local machine, not remote or multiuser hosting.
