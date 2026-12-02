# Deploy on RHEL with Podman

This recipe follows EnMaaS Mini's **published-image PriceTag gateway profile**. Run installation commands **on a fresh RHEL 9 x86_64 host with sudo**. It runs rootless Podman under `praxis-svc`, managed by systemd/Quadlets, without Kubernetes. Use a separate model server or upstream service for inference; the gateway host does not require a GPU.

The existing test-host profile uses 8 vCPUs, 32 GiB RAM and 150 GiB disk. Treat that as an evaluation starting point, not a capacity or availability guarantee. Have outbound HTTPS, registered package access, persistent disk, working DNS and restricted inbound administrator SSH and client HTTPS/8443 access. RHEL 10 and other architectures need their own qualification for this profile.

## 1. Review the installer

```bash
sudo dnf install -y git python3
git clone https://github.com/redhat-et/enmaas-mini.git
cd enmaas-mini
git checkout --detach ef48c9b83dce8ab82357ed85de532b86788aeab3
GATEWAY_HOST=gateway.example.com

sudo scripts/pricetag/install --hostname "$GATEWAY_HOST" \
  --provider openai --no-sample-users --non-interactive --plan
```

The plan does not read provider credentials, install packages, pull images or start services. Review the exact commit and its immutable image/revision pairs. Existing installations are refused; this is not an in-place upgrade command.

The published profile currently differs from Helm's MaaS and PriceTag images. Do not substitute chart digests or build unmerged service changes during a normal installation. See [compatibility](../operate/compatibility.md).

## 2. Provide credentials privately

Use your secret manager to create `/root/openai.key`, owned by root and mode `0600`. Alternatively, create a private empty file and fill it using an approved editor:

```bash
sudo install -m 0600 /dev/null /root/openai.key
sudoedit /root/openai.key
```

The file must contain only the upstream provider credential. Use an ordinary gateway user key later for inference; do not distribute this file to service users.

## 3. Install the published profile

```bash
sudo scripts/pricetag/install --hostname "$GATEWAY_HOST" \
  --provider openai --openai-key-file /root/openai.key \
  --image-mode published --no-sample-users --non-interactive --yes
```

The installer creates the administrator, configures protected secrets and TLS, starts the database/application services, and checks readiness. `--no-sample-users` avoids creating sample Alice/Bob accounts. Keep the private log path printed by the installer and inspect it before retrying a failure; redact it before sharing.

For an external provider, use the documented [provider inputs](providers.md), not a second installer run. For a mock-only evaluation on a different fresh host, use `--mode mock --image-mode published`; a mock run does not prove real provider connectivity.

## 4. Inspect the rootless services

```bash
sudo bash -c '
  source scripts/common/lib.sh
  as_service systemctl --user status pricetag-gateway.service \
    pricetag-maas.service pricetag-metering.service
  as_service podman ps
'
```

The local-database profile also has `pricetag-db.service`. External-database mode intentionally omits the managed local database. The source-provided `as_service` helper sets the service account's HOME, working directory and runtime bus. The units live in the systemd **user** manager, not root's ordinary `systemctl` manager. Do not run a second stack with root's separate Podman image/storage context.

## 5. Trust TLS and open the dashboard

The default installer generates a private CA and a server certificate. Copy `/etc/praxis-pricetag/ca.pem` to each approved client through a trusted channel. The CA certificate is public trust material; the server private key must stay on the host. Verify its origin before trusting it.

From a **workstation** with approved SSH/sudo access:

```bash
RHEL_HOST=ec2-user@gateway.example.com
CLIENT_DIR="$HOME/.config/enmaas"
umask 077
mkdir -p "$CLIENT_DIR"
ssh "$RHEL_HOST" 'sudo cat /etc/praxis-pricetag/ca.pem' > "$CLIENT_DIR/ca.pem"
curl --fail --silent --show-error --cacert "$CLIENT_DIR/ca.pem" \
  https://gateway.example.com:8443/login -o /dev/null
```

Open `https://gateway.example.com:8443/login` after installing the CA into the browser's trust store. Do not disable certificate verification. The administrator credential is saved privately under `/root/pricetag-admin/admin.key`; retrieve it through your approved secret-delivery procedure. Do not use it as an ordinary inference credential.

For supplied certificates and SAN requirements, read [TLS and networking](tls-networking.md). The installer does not acquire public certificates.

## 6. Create an ordinary user and verify

Back **on the RHEL host**, from the reviewed checkout:

```bash
sudo python3 scripts/pricetag/user --subject carol --name Carol \
  --monthly-usd 5 --key-lifetime 30d --output /root/pricetag-admin/carol.key
```

Transfer the one-time key to Carol through an approved protected channel. Continue with [user operations](../operate/users-budgets.md), [client setup](../clients/index.md) and [deployment validation](validation.md). Use the HTTPS origin including `:8443` and configure the private CA in clients that need it.

For external databases and optional OIDC, use the source repository's [deployment guides](https://github.com/redhat-et/enmaas-mini/tree/ef48c9b83dce8ab82357ed85de532b86788aeab3/docs/quickstarts/remote-gateway-pricetag). Those features have additional database/TLS or image-revision prerequisites. OIDC support in a source candidate does not imply support in the default published image.
