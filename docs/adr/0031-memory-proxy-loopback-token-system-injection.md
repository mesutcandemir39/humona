---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0031: Memory proxy is loopback-only with token auth and system-level injection

## Context and Problem Statement

Models and apps that cannot run a harness hook (DeepSeek, Grok, Gemini, OpenRouter, Ollama, and applications
the user writes) receive no memory in 3.x. PRD-031 adds a local proxy that speaks the OpenAI-compatible and
Anthropic-compatible protocols, injects memory into each request, and forwards it upstream. The proxy listens
on the same machine as other local processes and as the user's browser, so it must decide where it listens,
who may call it, and where in the request the memory goes so that the user's own turns stay unchanged. Source:
PRD-031 sections 9.1, 9.2 and 9.7, requirements R-031-1 to R-031-5.

## Decision Drivers

* The proxy is reachable only from the machine it runs on, and not from a web page in the user's browser (DNS rebinding included).
* The user's own turns are forwarded byte-identical (R-031-5), so the injected text must not change what the user said.
* A memory failure never fails a request that the upstream would have answered (R-031-11); the added latency p95 is under 50 ms excluding upstream time (PRD-031 section 11, proposal).
* Streaming responses are relayed chunk by chunk, so the injection must not require buffering the response.
* Client tokens are the client's credential toward humona and are never readable again after creation (R-031-3, R-031-17).

## Considered Options

* Option 1: Loopback bind only, Host and Origin checks, a client token on every route, injection into the system-level field of each protocol.
* Option 2: Bind on all interfaces, protected by the client token alone.
* Option 3: Inject the memory block into the user turns.
* Option 4: Buffer the full upstream response before returning it, so the proxy can inspect and edit the answer.

## Decision Outcome

Chosen option: "Option 1: Loopback bind with token auth and system-level injection", because it removes the
network path to the proxy (driver 1), keeps the user's turns unchanged (driver 2), and needs no buffering
(driver 4). Option 2 turns one leaked token into a public endpoint. Option 3 changes what the user said.
Option 4 breaks streaming and makes the latency budget meaningless for streamed use (PRD-031 section 9.7).

### Consequences

* Good: a request from another host or from a web page is refused before any memory work (T-031-2), and a configuration with a public bind address exits 2 (T-031-1).
* Good: user and assistant turns are forwarded byte-identical; only the system-level field changes (T-031-5).
* Good: a failing or slow memory step forwards the body unchanged with `x-humona-memory: bypassed` (T-031-11).
* Good: the injected block sits last among system content, so the upstream prefix cache is unchanged while the selection is unchanged (PRD-031 section 9.3).
* Bad: clients that run on another machine cannot use the proxy; remote use needs a separate decision.
* Bad: the 100 ms selection timeout and the 800-token default budget are proposals and may cut recall on slow machines (T-031-6, T-031-11).
* Bad: a client that has no system-level field (a bare user-only request) gets no memory injected; this is accepted, not worked around.

### Confirmation

* Checked by: T-031-1 (loopback only, public address refused), T-031-2 (Host and Origin checks), T-031-3 (token on every route, stored as keyed hash), T-031-5 (golden forwarded request, block in system-level field only), T-031-6 (budget and k), T-031-11 (memory failure bypass), T-031-19 (p95 added latency under 50 ms), T-031-25 (injected note text stays in the data block).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-031 Q9: still open (waits for a measurement, a spike or a phase start).
* PRD-031 Q3: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: Loopback bind, token, system-level injection

* Good, because the attack surface is the local machine only, and every request is checked before parsing.
* Good, because the user's own turns are never edited.
* Bad, because remote clients need a later decision and cannot use the proxy now.

### Option 2: All interfaces with a token

* Good, because it works across machines without further design.
* Bad, because a leaked token is a public endpoint; the PRD rejects it (R-031-1, PRD-031 section 9.7).

### Option 3: Inject into user turns

* Good, because every protocol accepts user text.
* Bad, because it changes what the user said and breaks R-031-5.

### Option 4: Buffer the full response

* Good, because the proxy could check or edit the answer before it reaches the client.
* Bad, because streaming stops working and the latency budget no longer describes streamed use (T-031-7).

## More Information

* Source PRD: PRD-031 (memory proxy). Related: PRD-055 (selection and k), PRD-023 (MCP surface), PRD-022 (daemon), PRD-071 (permission modes), PRD-041 (encryption, for the Linux keychain question); ADR 0032 (upstream keys).
* Revisit: if remote clients are needed, or if the measured added latency p95 exceeds 50 ms on the reference machine.
