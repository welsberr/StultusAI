# StultusAI

**Human–AI research collaboration, from replication to new questions.**

The name recalls Charles Darwin’s signature “Stultus” in a [letter to George Romanes](https://www.darwinproject.ac.uk/view/letters/DCP-LETT-10813), after a story about testing an apparently foolish idea.

A local-first research collaboration toolkit for checking existing findings, pursuing their consequences, and keeping human judgment in the loop.

Replication is a foundation. StultusAI helps a team identify what has been reproduced, what remains uncertain, and what new question follows. It combines a small working utility with reusable agent skills and guides for [GroundRecall](https://github.com/welsberr/GroundRecall), [ClaimWright](https://github.com/welsberr/ClaimWright), and optional research tools.

## Field notes

A useful question can arise in the middle of a paragraph. Field notes gives readers a place to capture it while the passage is still in view. A researcher can record an idea or objection, and an AI collaborator can consult the same local inbox, follow the thread and record what it found. The result is a working record that can carry a question across research sessions and revisions.

![The field-notes reader displays a synthetic research brief beside a new note and a saved question.](docs/images/field-notes-reading.png)

Open a PDF, Markdown, plain text or HTML document from the workspace. Select a passage and save a note with its document path, page, quotation and fingerprint. **Open passage** returns to the recorded page. The reader warns when the document has changed since the note was saved.

Notes can be developed through replies, marked resolved and reopened. For example, a collaborator can respond to a question with the observation needed to settle it. The command-line inbox exposes the same records to an assistant working in the workspace.

![A saved field note with a collaborator's response about following families into the next generation.](docs/images/field-notes-discussion.png)

The screenshots use a synthetic example. Notes are stored locally as JSON and are not automatically synchronized or encrypted. The browser is intended for a trusted local machine. Avoid simultaneous CLI and browser writes. Notes provide context for collaboration and do not themselves authorize actions or publication. See the [field-notes guide](docs/field-notes.md) for setup, supported formats and limitations.

### High-priority human action items

An assistant can flag a decision or passage where human input would move the work forward. Each item can explain why it matters, compare options and consequences, identify a recommendation and provide a script to copy for review. Decisions, deferrals and follow-up are kept as a history. The app does not run suggested scripts. See the [field-notes guide](docs/field-notes.md#human-action-items) for the JSON format and commands.

## Try it

Python 3.10 or newer is required for the included command line utility. From this repository:

```sh
python3 stultusai.py init /tmp/example-research
python3 stultusai.py note /tmp/example-research "Check the assumptions behind this result" --source "paper.pdf" --locator "p. 4"
python3 stultusai.py inbox /tmp/example-research
python3 stultusai.py respond /tmp/example-research NOTE_ID "Compared the proof; the boundary case needs work."
python3 stultusai.py respond /tmp/example-research NOTE_ID "Resolved in review 2." --close
```

Replace NOTE_ID with the printed ID. Use a new or empty directory. The notes are local JSON records, not encrypted or automatically synchronized. Keep backups. A subsequent response without --close reopens a note.

Start with [stack setup](docs/stack.md), then follow the [research cycle](docs/workflow.md). Start the browser reader with `python3 stultusai.py serve /tmp/example-research`. The included skills in `skills/` can be copied into a compatible assistant's skill directory after review. [Field notes](docs/field-notes.md) explains the browser reader and CLI.

## Collaborating across workspaces

Each human–assistant pair can maintain a local workspace and prepare a [contribution manifest](docs/contributions.md) with its source references, access depth, revision and limitations. A separate offline exporter can map one reviewed manifest into a GroundRecall change bundle for an approved subscription. Review its entire contents before explicitly submitting it.

The [GroundRecall broker adapter](docs/broker-adapter.md) supports capability queries, scoped catalog discovery and receiving bundles into a verified private quarantine. A receiver reviews the material separately. The [review ledger](docs/review-receipts.md) records decisions against a specific contribution version and flags disagreements. These commands do not publish, acknowledge, merge or promote contributions. The [broker operations guide](docs/broker-operations.md) covers the synthetic service and recovery utility.

## What works and what remains manual

The CLI initializes workspaces, manages notes, starts the browser reader and invokes configured GroundRecall and ClaimWright commands. Install those projects separately and configure their paths as described in [stack setup](docs/stack.md). StultusAI does not verify proofs or approve publication. See [roadmap](docs/roadmap.md) for the next capabilities.

## Working principles

Keep source access separate from metadata, and reproduction separate from independent verification. Preserve prior editions. State assumptions, negative results and uncertainty alongside each claim. Invite serious challenges to both sufficiency and insufficiency. Treat multiple reviewers from one model family as related evidence. Give the reader a reason to care and a way to see the decision at stake. Respect private notes and original source rights.

## License

Apache-2.0. See [LICENSE](LICENSE). No research data or third-party source text is included.
