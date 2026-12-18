# CINDERmVM validation summary

This is a sanitized narrative summary prepared for the new source-only tree.
It is not an original receipt, signed evidence bundle, or independently reproduced
validation of this new tree. The underlying historical records are retained
privately and excluded from this release; none were edited to manufacture evidence.

## Recorded execution

Historical Cindermote records report real jailed Firecracker microVM execution
on a Void Linux host. The initial agent-probe run (`job-605f1a346b11ec76`)
verified guest, egress, cleanup and teardown witnesses using a deliberately
invalid provider key, ending `PROVIDER_FAILURE` / `EVALUATION_INCOMPLETE`. An
additional October 17 attempt (`job-7e6efcfa037136e5`) reused a live OpenAI
credential that passed a separate direct check, passed all 24 preflight checks,
and verified receipts, sealed evidence, and cleanup, yet its one guest request
still ended `PROVIDER_FAILURE` / `EVALUATION_INCOMPLETE` with no reported
tokens or tool proposals (see `docs/agent-probe/STAGE3_AUDIT_LEDGER.md`). A
live-provider agent ALLOW has not been demonstrated.

The browser profile recorded five controlled HTTPS cases: clean ALLOW, and DENY
for POST, WebSocket, popup and unauthorized image-origin cases, with cleanup
verified. That evidence is bounded to the recorded source/host, not a claim of
production security or proof that arbitrary hostile workloads are contained.

The deprecated namespace profile also recorded six hostile probes with DENY,
signed receipts and cleanup. Detection efficacy and false-positive/negative
rates have not been established. HMAC receipts provide integrity for holders
of the host key, not public third-party authentication.

## This source snapshot

CINDERmVM is the public-facing name. Runtime modules and protocols retain
Cindermote identifiers for compatibility. Source identifiers and pinned guest
files have not been globally renamed. Consult RELEASE_SCOPE.md for exclusions.

Fresh local checks are reported separately; historical runs are not a fresh
validation pass and do not establish production readiness.
