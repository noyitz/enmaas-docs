# Upgrades, backups and recovery

Record a known-good deployment before changing it: source revision, immutable image digests, OCI source/revision labels, configuration, database versions, certificate trust and the checks it passed. Preserve secrets through the approved secret store, not through an exported unredacted Helm manifest or a committed environment file.

## Plan a change

1. Review the source/image contract and database migration notes. Confirm every image supports the target architecture and runtime mode.
2. Back up both key and metering databases plus configuration and credentials using the platform/database team's tested procedure.
3. Restore those backups into an isolated evaluation target. A backup that has never been restored is not recovery evidence.
4. Apply the change there and repeat [deployment validation](../deploy/validation.md), including ordinary-user budgets and key revocation.
5. Schedule the approved rollout with a recovery owner and retained qualification record.

Helm and Mini pins do not currently form one interchangeable image set. A new Quay digest, a merged source PR or a matching image name is not sufficient proof of compatibility. See [compatibility](compatibility.md).

## OpenShift

Review the change against the same release name, namespace and protected values. Inspect current release state without copying credentials into public logs:

```bash
helm -n enmaas list
helm -n enmaas history enmaas
oc -n enmaas get pods,pvc,route
```

Use a reviewed `helm upgrade` with the correct existing Secrets. The chart preserves generated secrets using live lookup; if required credentials are missing during an upgrade, restore them rather than accepting newly generated mismatched passwords against an existing database volume. For GitOps, configure stable `existingSecret` references.

Helm rollback can restore application manifests, but it does not automatically undo database schema/data changes. Decide on application rollback versus database restore from migration compatibility evidence. Do not promise that `helm rollback` makes an arbitrary image downgrade safe.

## RHEL

The fresh-host installer refuses an existing installation. Do not rerun it as an upgrade, delete `/etc/praxis-pricetag`, remove volumes, or change image IDs ad hoc to bypass that check.

Use a separately qualified procedure for the chosen image set. Preserve the rootless service account's configuration, Podman storage, volumes, protected secrets and CA material. A switch from local PostgreSQL to external databases is a migration project, not an image-only change. Root's Podman storage is not the `praxis-svc` account's storage.

If a service fails after a change, inspect its user-unit logs and database migration output privately. Stop repeated mutation/issuance attempts, preserve the qualification record and restore through the tested recovery procedure. Never expose the database or trusted loopback key interface as a troubleshooting shortcut.

## Credential rotation

Rotate upstream provider credentials, internal service secrets, database passwords, TLS certificates and ordinary-user API keys as distinct operations. Each has different consumers and reload behavior. Update clients' protected credentials and restart background processes before revoking the old user key. Validate both successful replacement and denial of the previous credential.
