# Remote gateway with PriceTag

[Choose a deployment](deployment-options.md): one node, external services, or a separate test environment.

Run Praxis, MaaS and PriceTag on one RHEL host, with either the default local
PostgreSQL deployment or two pre-provisioned external databases. Connect local
OpenCode with a user key and a monthly USD budget.

[Architecture and OpenShift comparison](architecture.md) explains the services,
authentication, routing and current boundaries.
[External PostgreSQL databases](external-database.md) explains the required
`maas` and `metering` databases, TLS settings, and installer flags.
[External sign-in and supplied TLS](external-auth.md) explains the current
OIDC blockers and the supported supplied-certificate requirements.

**Needs:** a fresh RHEL 9.6 or 10.3 x86_64 host with sudo, outbound HTTPS, and
inbound SSH/8443 from your IP; Git, Python 3, OpenSSL and OpenCode on your workstation.
The tested VM has 8 vCPUs, 32 GiB RAM and 150 GiB disk. No GPU is needed.

> The default published images include the administration, user-key, quota and
> pricing controls described below. To rebuild the reviewed metering source,
> choose **Build the reviewed PriceTag source** or add `--image-mode source`;
> see [image options](images.md). Branch selection is limited to a verified
> head; pin a verified revision for anything else.

## 1. Set the connection

First [get the reviewed EnMaaS Mini checkout](../common/checkout.md) on your
workstation. Run from its root:

```console
RHEL_HOST=ec2-user@YOUR_SERVER_IP
SSH_KEY="$HOME/.ssh/YOUR_KEY"
GATEWAY_HOST="${RHEL_HOST#*@}"
REPO="$PWD"
SSH_OPTS=(-o IdentitiesOnly=yes -o ForwardAgent=no -i "$SSH_KEY")
```

<details markdown="1">
<summary>Need a test VM? Create one with the AWS helper</summary>

Follow the [AWS test-VM example](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/aws-pricetag.md), then continue
below in the same shell. It sets `RHEL_HOST` and `SSH_KEY` for you; the final
block derives `GATEWAY_HOST` and `REPO`. Skip the connection block above.

</details>

## 2. Copy the checkout

Copy the checked-out **commit** from your workstation. This does not install services:

```console
SSH_OPTS=(-o IdentitiesOnly=yes -o ForwardAgent=no -i "$SSH_KEY")
(
  set -o pipefail
  git -C "$REPO" archive HEAD | ssh "${SSH_OPTS[@]}" "$RHEL_HOST" \
    'mkdir -p ~/secure-single-server && tar -xf - -C ~/secure-single-server'
)
```

For [manual installation](manual.md) or [mock benchmarks](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/pricetag-perf.md),
stop here and follow that guide.
Otherwise continue below.

## 3. Install

In the same workstation shell:

```console
ssh -t "${SSH_OPTS[@]}" "$RHEL_HOST" \
  'cd ~/secure-single-server && sudo scripts/remote-gateway/credentials lab-tls \
     --directory /root/maas-tls --hostname pricetag-maas \
     --alt-hostname localhost --alt-hostname 127.0.0.1 && \
   sudo mv /root/maas-tls/server-key.pem /root/maas-tls/server.key'
ssh -t "${SSH_OPTS[@]}" "$RHEL_HOST" \
  "cd ~/secure-single-server && sudo scripts/pricetag/install --hostname '$GATEWAY_HOST' --maas-tls-bundle /root/maas-tls"
```

For a disposable test VM, this creates a private MaaS bundle with the repository
helper. For a shared or production PKI, supply a pre-issued bundle with
`--maas-tls-bundle /path` instead. The generated bundle stays under `/root` and
is copied into the protected deployment directory during installation.

Choose providers, enter their keys at hidden prompts, then confirm with `install`.
The published images include the upstream account/UI candidate: **My usage →
API keys** (`/account?tab=keys`). **Build the reviewed PriceTag source** rebuilds
the same `20fa704` revision for validation; see [image options](images.md).

- **Providers:** OpenAI, an external OpenAI-compatible/Messages service, or both.
- **Users:** admin is required; Alice/Bob are optional. Choose **Admin only** to
  [create your own user](users.md#create-a-user) afterward.
- **Defaults:** real providers, published images, $5/month per ordinary user.

<details markdown="1">
<summary>Installer options and logs</summary>

| Option | Purpose |
| --- | --- |
| `--no-sample-users` | Create admin only; onboard users in Administration → Users. |
| `--monthly-usd 10` | Set the default per-user monthly allowance. |
| `--non-interactive --yes` | Disable prompts, including when SSH allocates a terminal; see [headless installation](headless.md). |
| `--image-mode source` | Build the reviewed PriceTag source `20fa704` (MaaS stays published); source mode is pinned to the reviewed tree; see [image options](images.md). |
| `--mode mock` | Use synthetic providers for [benchmarks](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/pricetag-perf.md). Creates a temporary local MaaS TLS bundle under `/run` after confirmation when none is supplied. |
| `--maas-database-url-file PATH` | Use an existing external MaaS database; see [external PostgreSQL](external-database.md). |
| `--metering-database-url-file PATH` | Use an existing external metering database; both database flags are required together. |
| `--oidc-config PATH` | **Unavailable at this baseline**; see [OIDC qualification blockers](external-auth.md#browser-sign-in-with-oidc). |
| `--tls-bundle PATH` | Validated server certificate, private key and CA bundle for the public Praxis listener. |
| `--maas-tls-bundle PATH` | **Required** for the reviewed/pinned PriceTag revision. Enable [private MaaS HTTPS](manual.md#private-maas-https) with a separate server certificate and CA. The revision must be on the installer's verified list. |

Source mode builds the reviewed `20fa704` commit, which supports
`MAAS_API_CA_FILE`, and verifies its trusted tree. The installer refuses
`--maas-tls-bundle` for any revision not verified to support that contract.

External setup accepts one or both APIs; one key must cover the selected APIs.
Credentials and model presets are checked before installation. Prices are loaded
at service startup. Missing prices use [PriceTag fallback rates](pricing.md#missing-price-fallback)
and do not block installation. Review rates before using real providers.
For a DNS name in the generated private certificate, set `GATEWAY_HOST` to
that name first. This does not obtain a publicly trusted certificate.
Existing deployments are refused.

The installer prints progress and a private log path under `/var/log/`, plus a
`sudo tail -f` command. On failure, inspect that log before retrying; do not share
it without reviewing its contents.

[Manual installation](manual.md) · [Unattended provider setup](providers.md)

</details>

## 4. Open the dashboards

First, in the **workstation installation shell**, copy the public CA over
verified SSH. The following retrieval assumes passwordless sudo, as on the
AWS test AMI; for password-required sudo use the
[interactive CA transfer pattern](../../use/cli.md#minis-standalone-endpoints)
with `/etc/praxis-pricetag/ca.pem` as the source.

```console
CLIENT_DIR="$HOME/.config/praxis-pricetag/$GATEWAY_HOST"
umask 077
mkdir -p "$CLIENT_DIR"
chmod 700 "$CLIENT_DIR"
(
  set -e
  CA_TMP=$(mktemp "$CLIENT_DIR/.ca.XXXXXX")
  trap 'rm -f -- "$CA_TMP"' EXIT
  ssh "${SSH_OPTS[@]}" "$RHEL_HOST" 'sudo cat /etc/praxis-pricetag/ca.pem' > "$CA_TMP"
  openssl x509 -in "$CA_TMP" -noout
  mv -- "$CA_TMP" "$CLIENT_DIR/ca.pem"
)
```

Stop on a transfer or certificate error. Install this CA into the browser trust
store before opening the login page, then check the same origin with verified TLS:

```console
curl --fail --silent --show-error --cacert "$CLIENT_DIR/ca.pem" \
  "https://$GATEWAY_HOST:8443/login" -o /dev/null
```

With browser trust established, print the login URL. On macOS, copy the admin key
to the clipboard without displaying it:

```console
printf 'https://%s:8443/login\n' "$GATEWAY_HOST"
ssh "${SSH_OPTS[@]}" "$RHEL_HOST" \
  'sudo cat /root/pricetag-admin/admin.key' | pbcopy
```

Open the URL and paste the admin key only after the browser validates its
certificate. Resolve any certificate warning before entering credentials.
Clear the clipboard after login with `pbcopy < /dev/null`. Clipboard managers may retain copied keys.
Open **Administration** at `/admin`: **Users** handles onboarding and managers;
**Safety Net** sets defaults; **User quota** sets individual overrides.
The published image uses **My usage → API keys** for personal keys.
Follow the [UI demo walkthrough](demo.md) for the
onboarding, personal/team views, read-only impersonation, budgets, pricing and
key replacement/offboarding.

## 5. Prepare the local connection

In the **workstation installation shell**, choose your user on the first line.
For installer/CLI-created users, this copies the CA/key and prints a launch command
for any project shell. Browser-issued keys can be downloaded after issuance: save yours privately to
`$CLIENT_DIR/$INFERENCE_USER.key` instead of the key-copy SSH command below.

```console
INFERENCE_USER=alice  # Change to a user you created; do not use admin.
cd "$REPO"
CLIENT_DIR="$HOME/.config/praxis-pricetag/$GATEWAY_HOST"
umask 077
mkdir -p "$CLIENT_DIR"
chmod 700 "$CLIENT_DIR"
# The CA was retrieved and trusted before login in step 4.
KEY_FILE="$CLIENT_DIR/$INFERENCE_USER.key"
ssh "${SSH_OPTS[@]}" "$RHEL_HOST" "sudo cat /root/pricetag-admin/$INFERENCE_USER.key" > "$KEY_FILE"
chmod 600 "$CLIENT_DIR/ca.pem" "$KEY_FILE"
GATEWAY_URL="https://$GATEWAY_HOST:8443"
curl --fail --silent --show-error --cacert "$CLIENT_DIR/ca.pem" "$GATEWAY_URL/v1/models" \
  -o "$CLIENT_DIR/models.json"
MODEL=$(python3 -c 'import json,sys; rows=json.load(open(sys.argv[1]))["data"]; assert rows, "Gateway has no models"; print(rows[0]["id"])' "$CLIENT_DIR/models.json")
printf 'Initial model: %s\n' "$MODEL"
printf '\nCopy into any workstation shell opened in your project directory:\n\n'
printf 'export REPO=%q\nexport CLIENT_DIR=%q\nexport GATEWAY_URL=%q\nexport MODEL=%q\nexport KEY_FILE=%q\n' \
  "$REPO" "$CLIENT_DIR" "$GATEWAY_URL" "$MODEL" "$KEY_FILE"
printf '%s\n' \
  'python3 "$REPO/scripts/pricetag/harness" opencode \' \
  '  --url "$GATEWAY_URL" --key-file "$KEY_FILE" \' \
  '  --ca-file "$CLIENT_DIR/ca.pem" --model "$MODEL"'
```

The first model is selected automatically; all models remain in the picker.
The printed command contains file paths, never key contents.

## 6. Run OpenCode

In a **project shell**, paste the printed block. Each launch refreshes the catalog;
the helper passes gateway settings for that process without writing a config file.
OpenCode merges these with existing settings. Sessions for one user share their budget.

Send: **“Reply with just: gateway works.”** In the admin dashboard, select Alice
(or your chosen user) and confirm the request, recorded upstream model ID and spend.
Accounting may take a few seconds; free models record zero USD. The default
allowance is per user. View and change overrides
in **Administration → User quota**; the [user helper](users.md) uses the same service API.
For budget-denial testing, use the separate [mock quota probe](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/pricetag-perf.md#usd-quota-probe).

[Manual configuration and saved launcher](clients.md) ·
[OpenCode Desktop setup](clients.md#opencode-desktop).

<details markdown="1">
<summary>What the harness helper does</summary>

For OpenCode, `scripts/pricetag/harness`:

1. Checks that your key is a private regular file and validates gateway HTTPS using
   the supplied CA (or system trust when `--ca-file` is omitted).
2. Fetches the public `/v1/models` catalog without sending your key. Reads each
   model's API dialect, upstream ID and context/output limits from gateway metadata.
3. Builds `praxis-openai` and `praxis-anthropic` providers for all valid advertised
   models. Both connect to your gateway; provider credentials stay on RHEL.
   GPT reasoning models use the Responses SDK; other OpenAI-compatible models use
   Chat Completions; Messages models use the Anthropic SDK. Compatibility options
   are selected from upstream model metadata.
4. Reads your user key and passes the configuration through the child process's
   `OPENCODE_CONFIG_CONTENT`, plus CA environment settings. It starts `opencode`
   in the current project directory; `--model` selects the initial model only.

It writes no OpenCode configuration file and does not change the gateway.
OpenCode still merges existing settings and stores its own normal session data.
The key is present in the process environment; do not share environment dumps.
Catalog visibility does not grant inference access: the gateway validates your
key and applies authorization and budget checks on requests.

`--print-config` previews the generated launch settings with the key redacted.
Codex and Claude Code use their own launch arguments/environment; Codex with
vLLM also writes a local model-catalog cache. The no-config-file description above
is specifically for OpenCode.

</details>

<details markdown="1">
<summary>Switch users</summary>

Copy the other user's key with step 5, then launch with its path:

```console
KEY_FILE="$CLIENT_DIR/carol.key"  # Or the absolute path to another private user key.
python3 "$REPO/scripts/pricetag/harness" opencode --url "$GATEWAY_URL" \
  --key-file "$KEY_FILE" --ca-file "$CLIENT_DIR/ca.pem" --model "$MODEL"
```

</details>

## Operations

Use Administration for users, team
relationships, budgets, onboarding keys and prices; use **My usage → API keys** for personal keys. Provider/model configuration stays in the host CLI
for the reduced demo image. Personal
and manager dashboards show scoped usage. For automation, use
[`scripts/pricetag/api`](management-api.md#remote-https-client) from your workstation
or [`scripts/pricetag/manage`](management-api.md#host-management-over-ssh) on RHEL.
Both call service APIs; neither writes business tables. Use the
[mock demo setup](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/pricetag-management-demo.md) for synthetic
quota-exhaustion and team-fixture tests.

Installation and approval of new provider origins remain host operations.
Quota exceptions permit explicit client model selection; they do not reroute
a denied request automatically.


[Providers](providers.md) · [Users, keys and budgets](users.md) ·
[Management CLI and API](management-api.md) ·
[Manual installation](manual.md) · [Mock benchmarks](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/pricetag-perf.md)

**Pilot limits:** keep this host restricted to trusted administrators. MaaS
management stays private. Keys expire within 90 days; revoking a key does not
end an existing dashboard session. Retention, upgrades and recovery still need
qualification. [Details](users.md#limits)
