# Deploy on an AWS test host

This page launches one disposable RHEL host in AWS with the reviewed
`redhat-et/enmaas-mini` helper, then installs the same published-image gateway
described in [Deploy on RHEL with Podman](rhel.md). Use it for an isolated
evaluation, not as a capacity or availability design.

The helper creates only a key-pair import, a security group, one encrypted
root disk and one on-demand instance. It does not create a VPC, NAT gateway,
load balancer, Elastic IP, snapshot or IAM/SSM role. Default egress is
unrestricted; inbound SSH and `8443` are restricted to the address you allow.

!!! warning "Cost and credential boundary"

    The instance and its RHEL usage are billable while it runs. A stopped
    instance still bills for its root disk. Terminate the instance when the
    evaluation ends, and revoke any provider credential you placed on it.
    The helper never deletes AWS resources or provider credentials for you.

## 1. Prepare the workstation

You need AWS CLI v2, `jq`, Python 3 and SSH on the workstation that will keep
the launch session. Use a named AWS CLI profile, or enter credentials at a
hidden prompt; never pass access keys as command arguments. Root-account
credentials are refused.

```console
cd /path/to/enmaas-mini
git checkout --detach ad356416fc127181139854c35070786818f05a4a
source scripts/aws/session.sh

# Preferred: a named profile that resolves to the intended account.
aws_test_profile default

REGION=us-east-1
SUBNET=''
CLIENT_CIDR=''
RUN_PREFIX="pricetag-$(python3 -c 'import uuid; print(uuid.uuid4().hex[:8])')"
SSH_KEY="$HOME/.secure-single-server-tests/ssh/$RUN_PREFIX"
export AWS_TEST_EXPECTED_ACCOUNT=YOUR_ACCOUNT_ID
```

`SUBNET=''` selects an available default subnet. `CLIENT_CIDR=''` detects the
workstation's public IPv4 address and restricts ingress to it. Discovery
refuses root credentials, a mismatched expected account and a non-`/32`
source.

```console
aws_test_discover
aws_test_key
```

`aws_test_key` writes a new ed25519 key under a dedicated private directory and
imports only the public half into AWS. It refuses to overwrite an existing
path. If you reuse an existing key, set `SSH_KEY` to it before `aws_test_discover`.

## 2. Plan and launch

Review the read-only plan first. It makes no AWS or local changes:

```console
aws_test_plan pricetag-real configs/aws/pricetag-cloud.json --scenario remote-gateway \
  --ssh-access restricted --https-access restricted
```

Confirm that the account, region, subnet, `/32` ingress, AMI, instance type
(`m7i.2xlarge`, 32 GiB) and 150-GiB encrypted disk match your intent. Then
launch. The apply step asks you to type an exact `launch ACCOUNT REGION PREFIX`
confirmation:

```console
aws_test_deploy pricetag-real configs/aws/pricetag-cloud.json --scenario remote-gateway \
  --ssh-access restricted --https-access restricted

aws ec2 wait instance-running --region "$REGION" \
  --instance-ids "$(jq -er '.InstanceId' ".state/$RUN_PREFIX-pricetag-real.json")"
aws_test_verify pricetag-real
```

`aws_test_verify` prints the SSH login, the state journal path and the key path.
If the instance is still booting, wait and rerun `verify`; never rerun
`deploy` for an existing launch. The launch journal lives under `.state/` and
is intentionally git-ignored. Keep it until cleanup.

The helper refuses to accept access keys as arguments and refuses AWS API
calls outside its read/launch allowlist. The state journal records the
instance, security group and key pair for verification.

## 3. Install the gateway

Follow [Deploy on RHEL with Podman](rhel.md) from step 2 on the launched host,
using the public address printed by `verify` as `GATEWAY_HOST`.

The validated flow is:

```console
# On the host, as a sudo-capable user, from the reviewed checkout.
sudo install -m 0600 /dev/null /root/openai.key
sudoedit /root/openai.key        # paste only the upstream provider key
sudo chmod 600 /root/openai.key

sudo scripts/remote-gateway/credentials lab-tls \
  --directory /root/maas-tls --hostname pricetag-maas \
  --alt-hostname localhost --alt-hostname 127.0.0.1
sudo mv /root/maas-tls/server-key.pem /root/maas-tls/server.key

sudo scripts/pricetag/install \
  --hostname "$GATEWAY_HOST" \
  --provider openai --openai-key-file /root/openai.key \
  --maas-tls-bundle /root/maas-tls \
  --image-mode published --no-sample-users --non-interactive --yes
```

The current published PriceTag revision rejects an unverified private HTTP
MaaS connection. A real-mode install stops with
`--maas-tls-bundle is required` until you supply a verified bundle, or run
`--mode mock` with `--maas-tls-self-signed`. Do not disable verification to
work around it.

## 4. Validate the deployment

From a workstation with the CA and an ordinary user's key:

```console
CLIENT_DIR="$HOME/.config/praxis-pricetag/YOUR_GATEWAY_HOST"
umask 077
mkdir -p "$CLIENT_DIR"
ssh "$RHEL_HOST" 'sudo cat /etc/praxis-pricetag/ca.pem' > "$CLIENT_DIR/ca.pem"

enmaas --server "https://YOUR_GATEWAY_HOST:8443" \
  --ca-file "$CLIENT_DIR/ca.pem" models public --json
```

Then send one ordinary-user request and confirm accounting. Current OpenAI
reasoning models reject `max_tokens`; send `max_completion_tokens` instead:

```console
curl --fail --silent --show-error --cacert "$CLIENT_DIR/ca.pem" \
  -H "Authorization: Bearer $(cat "$CLIENT_DIR/user.key")" \
  -H 'Content-Type: application/json' \
  -d '{"model":"openai/MODEL_ID","messages":[{"role":"user","content":"Reply with just: gateway works"}],"max_completion_tokens":20}' \
  "https://YOUR_GATEWAY_HOST:8443/v1/chat/completions"
```

Use the [EnMaaS CLI](../use/cli.md) for quota and key operations. Mini's
internal MaaS and metering services bind to loopback only; reach them through an
SSH tunnel and supply each service's own CA and credential.

## 5. Clean up

`verify` rejects extra disks and retained interfaces before cleanup. Then
terminate the instance, confirm its root volume and primary interface are
deleted, and confirm the public IPv4 address is released:

```console
aws ec2 terminate-instances --region "$REGION" --instance-ids "$INSTANCE_ID"
aws ec2 wait instance-terminated --region "$REGION" --instance-ids "$INSTANCE_ID"
aws ec2 describe-instances --region "$REGION" --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[].Instances[].{State:State.Name,Volumes:BlockDeviceMappings[].Ebs.VolumeId,Eni:NetworkInterfaces[].NetworkInterfaceId}'
```

Optionally delete the tagged security group and imported key pair. Do not
delete shared VPC or default-subnet resources. Revoke the provider key through
the provider console; deleting the disk is not credential revocation.

The full recovery and cleanup reference is in the Mini repository:
[AWS operations](https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/aws-operations.md).

## Terraform alternative

For a dedicated VPC and a reproducible network boundary, use
`infra/terraform/aws` in the Mini repository. `topology = "single"` creates one
gateway host; `topology = "full"` adds Keycloak and observability hosts and
private peer rules. The module requires an exact RHEL AMI, the intended
12-digit account, at least one availability zone in the region, and explicit
SSH/HTTPS source CIDRs. It refuses a caller outside the declared account.

```console
cd infra/terraform/aws
terraform init
terraform plan -var 'account_id=YOUR_ACCOUNT_ID' -var 'group=enmaas' \
  -var 'deployment_id=em-enmaas-0123456789ab' -var 'ami_id=AMI_ID' \
  -var 'ami_owner_id=AMI_OWNER_ID' -var 'availability_zones=["us-east-1a"]' \
  -var 'ssh_cidrs=["YOUR_IP/32"]' -var 'https_cidrs=["YOUR_IP/32"]'
```

The module still requires the RHEL installer to run on the host; Terraform
provisions infrastructure, not the gateway. Review its `terraform test`
fixtures before applying in a shared account.

## Validation status

This procedure was executed on 2026-12-08 against Mini `ad35641` with the
published-image profile, a real OpenAI-compatible provider and RHEL 9.8. The
install printed these pins:

| Component | Digest |
| --- | --- |
| Praxis | `sha256:240bcdaa73f4ca81a670dc0451db3072aa5190eca71f2af13c5ddfb75e49abdc` |
| MaaS (`enmaas-api`) | `sha256:cadfb155250de3db167888f82eb532122aa7b4e0ad55f9c22a849b61eb295878` |
| PriceTag metering | `sha256:2b158902213be0350049643d228fe7ca22ad54a9fe85b4aa306b48f642d0dce0` |
| PostgreSQL | `sha256:52e9435300b2fe89f8534e03e86d54179b86a1a4ca29a9c4bd426b000958a4b9` |

The run confirmed HTTPS dashboard and catalog access, one ordinary-user
completion, usage attribution in `quota me`, key issue/revoke, and the
management API boundaries listed in [the CLI guide](../use/cli.md). The
instance was terminated after validation. This is a point-in-time result, not a
promise that a future image set behaves identically.
