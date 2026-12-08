# Benchmark the gateway

Measure the RHEL PriceTag gateway with synthetic streaming responses. The
benchmark exercises verified HTTPS, Praxis routing, MaaS key validation,
PriceTag accounting and PostgreSQL together. Use it to compare configurations
and check accounting under load before choosing a gateway size.

The commands below follow Mini `ad35641`, the [reviewed source baseline](sources.md).
The scripts and detailed test runbooks live in `redhat-et/enmaas-mini`.
Model quality, GPU throughput and real-provider latency require separate tests.

## Prepare a dedicated mock host

Use a fresh, disposable host meeting the [RHEL requirements](../deploy/rhel.md).
Keep real provider credentials off this host. AWS users can follow
[host provisioning](../deploy/aws.md#1-prepare-the-workstation) through launch
and verification, then return here before installing the real-provider profile.

On your **workstation**, [get the reviewed Mini checkout](../quickstarts/common/checkout.md),
then complete only **Set the connection** in the
[PriceTag quickstart](../quickstarts/remote-gateway-pricetag/README.md#1-set-the-connection).
Use the dedicated benchmark host for `RHEL_HOST`. Before opening SSH to copy
the checkout, verify that gateway's host fingerprint through a trusted channel,
as described in the [AWS deployment guide](../deploy/aws.md#3-install-the-gateway).
Stop if the fingerprint cannot be verified or does not match.

After verification, complete **Copy the checkout** in the PriceTag quickstart.
Stop before its installation step; install the mock fixture below instead.

Connect from that same workstation shell:

```console
ssh -t "${SSH_OPTS[@]}" "$RHEL_HOST" \
  'cd ~/secure-single-server && exec bash'
```

Now **on RHEL**, enter this host's public IP or DNS name and install the fixture:

```console
printf 'Benchmark gateway public IP or DNS name: '
IFS= read -r GATEWAY_HOST
sudo scripts/pricetag/install --hostname "$GATEWAY_HOST" \
  --mode mock --demo-fixture --image-mode published \
  --maas-tls-self-signed --non-interactive --yes
```

This fresh-install command creates synthetic providers, private gateway TLS and
a temporary internal MaaS TLS bundle. It needs no upstream provider key.
Existing deployments are refused. If a dedicated mock deployment already
exists, keep its matching checkout and continue without reinstalling.

## Run a short check, then the default benchmark

Run on the **mock RHEL gateway**, from its copied Mini checkout:

```console
cd ~/secure-single-server
sudo python3 scripts/pricetag/benchmark --concurrency 1 --requests 20
```

This sends 20 streamed requests with one test user. After it passes, run the
default workload:

```console
sudo python3 scripts/pricetag/benchmark
```

The default creates 20 distinct test users and sends 3,600 requests through
sequential concurrency phases of 1, 5, 10 and 20. Each worker sends one request
at a time. With the three-second mock stream, allow roughly 20 minutes plus
setup and verification. Keep the SSH session connected for this runner.

| Option | Default | Meaning |
| --- | --- | --- |
| `--concurrency` | `1 5 10 20` | Sequential phases, each with 1–20 simultaneous users |
| `--requests` | `100` | 1–1000 requests per user in each phase |

For example, this runs 800 requests: `(1 + 5 + 10) × 50`.

```console
sudo python3 scripts/pricetag/benchmark --concurrency 1 5 10 --requests 50
```

The runner refuses non-fixture models and real-provider credential mounts. It
verifies exact per-user request/token accounting, samples host/container/database
resources, and stops on request failures, sampler errors, service restarts or
less than 30% available disk. See the
[Mini benchmark procedure](https://github.com/redhat-et/enmaas-mini/blob/ad356416fc127181139854c35070786818f05a4a/docs/testing/pricetag-perf.md)
for individual load, verification, resource-sampling and quota-probe commands.

## Inspect results

The command prints a new private directory under `/root/pricetag-admin` for
each run. Keep its path, command, source revision, image digests and host size
with your measurements.

| File | What to inspect |
| --- | --- |
| `summary.json` | Overall pass, accounting confirmation, phase results, memory headroom and database/WAL growth; written only after all checks pass |
| `requests.json` | Per-phase successes, status counts, achieved requests/s, latency percentiles and request samples |
| `observe.jsonl` | Resource samples collected during the workload |
| `keys/` | Private test credentials; keep them out of shared reports |

A failed run retains partial evidence. Investigate the first error and host
state before repeating it. Compare successful throughput alongside errors and
latency; fast failed requests can make latency look better. The mock records two
input and three output tokens per successful request. Reported first-byte time
is a client transport measurement, not a qualified time-to-first-generated-token
measurement.

## Sustained load, bursts and recovery

For time-based phases, use Mini's scenario runner on the dedicated mock gateway:

```console
sudo python3 tests/external-services/benchmark.py \
  --duration 600 --offered-rps 100
```

It runs baseline, 20-user, parallel-stream, burst, deliberate rate-limit and
recovery phases. Each phase admits requests for ten minutes, followed by draining
outstanding requests. Offered rate is a target; use achieved throughput and
missed admissions when assessing capacity. Expected 429 responses belong to
the deliberate rate-limit phase, not to the successful-load total.

To let this runner continue independently of SSH, use its detached mode:

```console
sudo python3 tests/external-services/benchmark.py --detach \
  --duration 600 --offered-rps 100
```

Follow the printed systemd/journal commands. Job submission is not completion;
check the final unit exit status, `summary.json`, reconciliation results and
`cleanup.json`. This runner also checks exact USD accounting, restores the
original gateway rate settings and retires its test users and keys.

Use the [scenario runbook](https://github.com/redhat-et/enmaas-mini/blob/ad356416fc127181139854c35070786818f05a4a/docs/testing/external-services/benchmark.md)
for sustained ramps, budget-exhaustion scenarios, cancellation and recovery.
Its local Podman stress profiles and multiworker experiments are separate from
the RHEL commands above; follow their own setup before using them.

## Generate graphs and clean up

For **scenario-runner results**, follow the
[offline report guide](https://github.com/redhat-et/enmaas-mini/blob/ad356416fc127181139854c35070786818f05a4a/docs/testing/external-services/report.md)
to export selected artifacts to your workstation and generate `report.html`
with resource graphs. That report workflow requires `cleanup.json` and the
scenario summary schema. The simpler `scripts/pricetag/benchmark` output does
not include those artifacts; inspect its JSON files directly.

Export only the files the report guide selects. Whole result directories can
contain keys and saved gateway configuration. Check accounting and cleanup
before sharing reviewed measurements.

The simple benchmark retains its test users and keys. Use the saved key
filenames to identify this run's subjects, then follow
[key listing and revocation](../quickstarts/remote-gateway-pricetag/users.md#list-users-and-keys)
when finished. Scenario-runner cleanup is automatic on normal completion, but
failed cleanup, forced termination and host power loss require investigation.
Both runners retain usage history. For an AWS test host, complete
[resource cleanup](../deploy/aws.md#5-clean-up) after collecting the results.

## Interpret capacity carefully

These runners generate traffic on the gateway host and consume its CPU and
memory. Use a separately qualified load generator for a gateway-only AWS
capacity claim. Record generator placement, connection behavior, resource
limits, stream duration and the first failing load when comparing runs.

A short successful run establishes a smoke check. Capacity qualification needs
sustained phases, a longer soak, complete accounting, recovery and measured
headroom. See [workload sizing](../quickstarts/remote-gateway-pricetag/sizing.md)
for translating traffic and stream duration into an experiment, and
[deployment validation](../deploy/validation.md) for the wider acceptance checks.
