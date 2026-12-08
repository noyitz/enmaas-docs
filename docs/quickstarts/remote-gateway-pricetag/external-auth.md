# External sign-in and supplied TLS

Supplied public gateway certificates are supported on a fresh installation.
Browser OIDC sign-in has no qualified installation path at the reviewed Mini
`ad35641` baseline. Use the normal API-key browser login for this profile.

## Browser sign-in with OIDC

!!! warning "OIDC is unavailable at this baseline"

    Do not add `--oidc-config` or substitute the historical OIDC source revision
    into the quickstart. Keep the required private MaaS TLS bundle and the
    published-image profile described in the [installer guide](README.md).

An earlier local integration exercised the Ladas fork's
[2281e1a candidate](https://github.com/Ladas/pricetag-metering/commit/2281e1a84bfc3b998e7db36bc01bae88130bfcdd).
That is historical integration evidence, not an installable recipe for this
baseline: Mini fetches metering source from `redhat-et/pricetag-metering`, which
does not serve that commit, and its verified MaaS TLS revision list excludes
the candidate. Combining it with `--maas-tls-bundle` is rejected. The default
published image is not qualified for OIDC either.

A future OIDC recipe requires a reachable, reviewed source revision supporting
both OIDC and `MAAS_API_CA_FILE`, a matching installer revision, and fresh login,
role, logout and inference checks. Do not remove MaaS TLS to bypass those gates.

## Register an issuer identity

Issuer registration is also deferred until that compatible deployment exists.
For future qualification, the tested identity contract uses an immutable issuer
UUID in `rhatUUID`, with the required profile/email claims. Email and display
names are not identity substitutes. Recreating an issuer requires deliberate
identity reconciliation. Browser SSO does not itself grant a PriceTag role or
issue an inference key.

Qualify exact HTTPS callback/logout URLs, protected client-secret storage,
issuer CA trust, discovery failure behavior, ordinary-user and manager scope,
and logout separately from key revocation. Gateway HTTPS readiness alone does
not establish working SSO.

## Use a supplied gateway certificate

Provide a root-owned directory containing `server.pem` (server certificate and
intermediates), `server.key` (mode 0600) and `ca.pem` (trusted CA certificates).
The directory and certificates must not be writable by other users or symlinks.
Add `--tls-bundle /root/gateway-tls` to the installer command.

The bundle must validate the gateway hostname, `localhost` and `127.0.0.1`,
because existing service checks use loopback. The key must match and the leaf
certificate must have at least seven days remaining. Validation uses real TLS
handshakes before host changes. Only leaf credentials and the public CA are copied.

This path is suitable for a private CA. Public issuers do not issue certificates
for localhost: public HTTPS needs a separate ingress/check design. Certificate
renewal is not automated by this option.

## Verify before enabling access

Confirm that clients validate the public gateway certificate and that ordinary
user inference, key revocation and budget checks work. Supplying a gateway TLS
bundle does not enable browser SSO. Keep MaaS, issuer administration and partner
APIs private.
