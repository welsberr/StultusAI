# GroundRecall broker adapter

StultusAI can query a configured GroundRecall broker and receive signed change bundles into a workspace's private quarantine. It delegates HTTP, token-file permissions, signatures and policy checks to the installed `groundrecall-broker` client. Install and configure GroundRecall first. Read its federation broker client and contract documentation for identity, scope, verification and enrollment.

Copy the workspace's `stultusai.example.json` to `stultusai.local.json`. Set `broker_command`, `broker_url` and `broker_token_file`. The URL must be HTTPS unless it is loopback, as enforced by GroundRecall. Keep token files owned by the user and mode 0600 or stricter. The local configuration is Git-ignored. Never put token contents in the configuration or command line.

```sh
python3 stultusai.py broker /path/to/project info
python3 stultusai.py broker /path/to/project catalog-discover --realm pilot:team --scope pilot:study --query synthetic
python3 stultusai.py broker /path/to/project bundle-pull \
  --subscription RECEIVER_SUBSCRIPTION_ID \
  --local-subscription /path/to/local-subscription.json \
  --verification-key-file /path/to/producer-public-key.pem \
  --key-id PRODUCER_KEY_ID
```

`info` needs no token. Discovery needs an approved participant and a bounded realm and scope. Pull requires an existing receiver subscription, a local verification subscription, the producer's public verification key, and key ID. It writes handoffs under `private/federation/incoming`, including the upstream client's verified quarantine. Pulling neither acknowledges receipt nor promotes records. Preserve and inspect the upstream response, including any cursor needed for a later pull. The adapter forwards the client exit code.

No source data or action item is automatically exported. This first adapter has no publication, submission, enrollment, acknowledgement, review or promotion command. Perform those operations through the GroundRecall client and local review workflow only when authorized. A successful transport or verification check is not scientific endorsement. Scope and release restrictions must be configured at the broker as well as in local policy.
