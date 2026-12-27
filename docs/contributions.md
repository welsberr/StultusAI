# Contribution manifests

A contribution manifest captures a scoped proposal locally. It names the human and assistant, claim, evidence references, access depth, current state, release classification, revision and limitations. These are declarations supplied by the author, not authenticated identity or a release decision. Keep confidential content in the private workspace.

```sh
python3 federation_records.py prepare examples/synthetic-contribution.json /tmp/contribution.json
python3 federation_records.py preview /tmp/contribution.json
```

Prepare validates the versioned format and refuses to overwrite an existing file. Preview prints the exact canonical JSON and its SHA-256 digest. Review every field, including whether the identifiers or source references reveal sensitive information. The preview neither sends the manifest nor creates a bundle. The separate exporter described below prepares a bundle locally. Use the broker adapter and GroundRecall client separately for authorized exchanges. A recipient must verify and quarantine incoming material and review it before any promotion. Signing and verifying a bundle establishes its origin and integrity under the selected keys, not the truth of its contents.

State and release labels are limited vocabularies for interchange experiments. They do not replace ClaimWright's full confidence model, source review or publication process. There is no automatic synchronization, conflict merge, withdrawal propagation or participant identity verification in this manifest utility.

## Prepare a GroundRecall change bundle

Use a Python environment with GroundRecall installed. After reviewing the manifest and the recipient's approved subscription, use the separate offline exporter:

```sh
python3 contribution_bundle.py /path/to/contribution.json /path/to/subscription.json /path/to/private-signing-key.pem KEY_ID /path/to/new-bundle.json
```

The program maps the manifest to a GroundRecall `ContributionRecord`, uses GroundRecall's change-feed builder and creates one signed bundle in a new mode-0600 file. It uses an isolated temporary store containing only this contribution and never contacts a broker. The private signing key must be an owned regular file with no group or world access. The output contains the entire manifest. Review the outgoing content and release level before any explicit submission.

This single-record exporter requires an active subscription, an empty cursor, and permission for `contribution` and `upsert` records. If the subscription does not specify exactly one scope, pass `--scope SCOPE_ID`. If it restricts scopes, the chosen scope must be among them. The subscription's release ceiling must permit the manifest's release. It cannot represent a continuing cursor from another producer store or export a sequence of edits. GroundRecall rejects events outside the supplied realm and subscription settings. An optional `--policy-plugins` path and `--requester-id` forward applicable GroundRecall policy checks. A subscription file does not itself establish broker enrollment or grant permission to share. GroundRecall, ClaimWright, institutional policies and the operator's authorization still apply.

A synthetic contribution was tested from local mapping through the private test broker into receiver verification and quarantine. That experiment did not promote any content. Source references and contributor names are declarations, not independently verified identity or rights.
