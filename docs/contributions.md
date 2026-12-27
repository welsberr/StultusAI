# Contribution manifests

A contribution manifest captures a scoped proposal locally. It names the human and assistant, claim, evidence references, access depth, current state, release classification, revision and limitations. These are declarations supplied by the author, not authenticated identity or a release decision. Keep confidential content in the private workspace.

```sh
python3 federation_records.py prepare examples/synthetic-contribution.json /tmp/contribution.json
python3 federation_records.py preview /tmp/contribution.json
```

Prepare validates the versioned format and refuses to overwrite an existing file. Preview prints the exact canonical JSON and its SHA-256 digest. Review every field, including whether the identifiers or source references reveal sensitive information. This tool neither sends the manifest nor maps it into a GroundRecall bundle. Use the broker adapter separately with authorized, properly prepared GroundRecall objects. A recipient must verify and quarantine incoming material and review it before any promotion. Signing and verifying a bundle establishes its origin and integrity under the selected keys, not the truth of its contents.

State and release labels are limited vocabularies for interchange experiments. They do not replace ClaimWright's full confidence model, source review or publication process. There is no automatic synchronization, conflict merge, withdrawal propagation or participant identity verification in this manifest utility.
