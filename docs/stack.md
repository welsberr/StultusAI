# Preparing the stack

Install Python 3.10+, Git and Poppler's `pdftotext` for PDF reading. Create a new workspace using the README. The browser service uses only Python's standard library.

## GroundRecall and ClaimWright

Install [GroundRecall](https://github.com/welsberr/GroundRecall) using its own README. Set up a project store and index. Clone [ClaimWright](https://github.com/welsberr/ClaimWright), install Rust and Cargo, and review its MOU and policies. Copy the workspace's `stultusai.example.json` to `stultusai.local.json`. Set the GroundRecall workspace and ClaimWright checkout paths. Override command names if either executable is outside PATH. The local config is ignored by Git.

```sh
python3 stultusai.py recall /path/to/research "topic"
python3 stultusai.py claimwright /path/to/research check
python3 stultusai.py claimwright /path/to/research publication --help
```

Recall queries GroundRecall's unified index. ClaimWright check runs its substrate check in its checkout. The publication command forwards remaining arguments to its publication CLI. Consult ClaimWright for exact options and supply explicit artifact and review paths. Commands preserve the tool's exit status. StultusAI does not automatically import notes into GroundRecall or automatically approve an artifact. A passing substrate check verifies required files, not scientific correctness or permission to publish. Respect GroundRecall's release settings and review candidate sources before promotion.

## Optional tools

[CiteGeist](https://github.com/welsberr/CiteGeist) can help locate citation candidates. Follow its README and record databases, dates, searches and full-text access. A bibliographic record alone does not establish support for a claim.

A document library, bibliography manager, statistical environment and independent model harness may help. Didactopus, Epistemap and DocLift were used in the originating project for pedagogy, conceptual mapping and document handling. Their availability and installation vary. They are optional and no automatic integration is provided here.
