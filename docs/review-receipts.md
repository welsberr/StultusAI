# Local review receipts and disagreements

A local receipt records a reviewer's decision on one exact version of a StultusAI contribution. It records the declared human reviewer and assistant, decision, rationale, UTC time and the SHA-256 digest of the contribution's canonical JSON. The identifiers are self-declared. These files are not authenticated GroundRecall institutional review receipts, broker acknowledgements or evidence that a person approved a release.

From the repository root, with a private directory, try the synthetic example:

```sh
mkdir -m 700 /tmp/stultusai-review-demo
python3 review_receipts.py record /tmp/stultusai-review-demo examples/synthetic-contribution.json \
  --reviewer synthetic-alice --assistant assistant-a --decision accept \
  --rationale "The synthetic example is clear."
python3 review_receipts.py record /tmp/stultusai-review-demo examples/synthetic-contribution.json \
  --reviewer synthetic-bob --assistant assistant-b --decision reject \
  --rationale "The synthetic evidence remains incomplete."
python3 review_receipts.py summarize /tmp/stultusai-review-demo examples/synthetic-contribution.json
```

The summary reports both decisions and `conflict: true`. It does not choose the latest opinion or make an acceptance decision. If a reviewer revises their view, create another receipt with `--supersedes RECEIPT_ID`. The earlier file remains in the ledger. Only that reviewer's receipt for the same project, contribution ID and canonical content hash can be superseded. A new contribution version has a different digest and requires a separate review.

If two concurrent revisions supersede the same prior review, both remain active. The summary flags this branch as unresolved even if the two decisions agree. Opposing active decisions are also marked as a conflict. The `all_receipts` count includes superseded decisions. Inspect the ledger files to see the full history.

The ledger requires an owner-private directory. New receipts are written to temporary files and atomically linked under unique IDs so readers do not see incomplete writes. Multiple writers may produce parallel reviews, which remain visible as branches. Keep the entire ledger with the relevant contribution and back it up. Invalid receipt files, missing supersession parents and cycles cause the summary to fail rather than silently drop evidence.

A review is matched to canonical JSON generated from the contribution's validated fields, not to an arbitrary file's raw byte encoding. The digest ties the receipt to those fields. It does not authenticate the reviewer, validate the source, establish scientific truth or grant permission to share. Receipts are not automatically transmitted or mapped into GroundRecall's lifecycle. Review a release scope and its privacy implications before deliberately exchanging any record. Import, quarantine, acknowledgement, adjudication and promotion remain separate decisions.

## Exchange through GroundRecall

Install GroundRecall in the Python environment used for these commands. The bridge prepares a native `contribution_review_receipt` change event from a local receipt. Use an existing, bounded GroundRecall subscription with an empty cursor, a realm, a scope, a producer, and permission for `contribution_review_receipt` upserts. The one-record exporter uses a fresh temporary store. It cannot continue an incremental cursor.

Choose the **receipt's** release level explicitly. The review rationale may be more sensitive than the contribution itself. Inspect the local receipt, rationale and prepared bundle before any separate, authorized submission. The signing key must be an owned regular file with mode 0600 or stricter.

```sh
python3 review_receipt_bundle.py prepare \
  /path/to/private/receipt.json /path/to/contribution.json \
  /path/to/subscription.json /path/to/private/signing-key.pem KEY_ID \
  /path/to/new-receipt-bundle.json --release internal
```

This prepares a signed bundle locally. It does not submit it. If the subscription has more than one scope, specify `--scope SCOPE_ID`. The release must fit the subscription's ceiling. Optional `--policy-plugins` and `--requester-id` are passed to GroundRecall. Apply the applicable release policy before sending.

After an authorized transfer, the receiver supplies the independently obtained trusted producer key, bounded local subscription, expected contribution version, and existing private quarantine and ledger directories:

```sh
python3 review_receipt_bundle.py receive \
  /path/to/received-bundle.json /path/to/contribution.json \
  /path/to/local-subscription.json /path/to/producer-public-key.pem KEY_ID \
  /path/to/private-quarantine /path/to/private-ledger
```

The receiver verifies the signature through GroundRecall, checks the subscription, producer, realm and scope, and retains the verified bundle in a fresh quarantine subdirectory. It checks that the native receipt and embedded local receipt agree and match the exact canonical contribution hash. The receipt enters the local review ledger only after those checks. Reimporting identical receipt content is idempotent. A matching ID with different content is rejected. The ledger reports conflicting active reviews without selecting a winner. A superseding receipt whose predecessor is missing stays quarantined and cannot be inserted until the predecessor is available.

Bundle signing associates the event with the producer key. It does not independently authenticate the reviewer or assistant named in the receipt. Receiving the review does not acknowledge the broker delivery, adjudicate a disagreement, accept the contribution or promote it. It does not send any content back.
