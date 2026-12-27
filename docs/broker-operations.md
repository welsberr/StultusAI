# Synthetic broker operations

A broker that can be reached by several machines needs its own service account or user context, a private state directory, credential handling, and a recovery procedure. The sample operations below apply to a synthetic pilot. They do not authorize real collaboration data, open a network endpoint, or configure an operating-system service.

## Service lifecycle

Run the broker bound to loopback behind an authenticated private transport. Follow GroundRecall's broker deployment documentation for enrollment, scope and release controls. Keep its database and authentication map separate from participant GroundRecall stores.

For a user systemd service, an enabled unit can start when the user manager starts. With user lingering disabled, this may require a user login after reboot. A transient `systemd-run` unit does not survive a reboot. Confirm the local unit's state and hosting policy rather than assuming either kind of persistence. Run the broker as a minimally privileged account. Check that the expected service and port are free before starting.

## Back up and verify

`ops/broker_backup.py` uses SQLite's online backup API and verifies the snapshot with `PRAGMA integrity_check`. It copies the broker authentication map and, when present, the three synthetic pilot bearer-token files. The backup includes **usable credentials**. Keep its parent directory private and store the backup securely. It does not include participant signing keys or other external files. If those are required for a deployment, protect and back them up separately.

Create a fresh destination path under an existing private parent. The source broker directory must be private. The destination must not already exist.

```sh
python3 ops/broker_backup.py backup /path/to/private/synthetic-broker /path/to/private-backups/first-snapshot
python3 ops/broker_backup.py restore /path/to/private-backups/first-snapshot /path/to/private-backups/restore-test
```

Restore validates the manifest hashes and database before copying into a **new** private directory. It refuses to overwrite an existing directory and never changes a running broker. The hashes detect accidental changes and do not authenticate an untrusted backup. Inspect the restored files and start a separate test service to verify recovery before planning any replacement of a live service.

The tool may leave an incomplete new destination if a filesystem or database error occurs during creation. Inspect the destination before retrying with a new name. This utility is not an unattended retention policy, encrypted backup system, or general-purpose disaster recovery solution.
