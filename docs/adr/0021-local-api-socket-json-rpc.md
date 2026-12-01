---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0021: Local API transport: socket/named pipe, JSON-RPC 2.0

## Context and Problem Statement

The CLI, the hooks, the MCP stdio bridge (PRD-023) and the control panel (PRD-080) talk to humonad
(PRD-022) through a local API. The 3.x semantic worker, `engine/embed.py`, listens on a TCP port on
127.0.0.1 with no peer check and no protocol version, so any local process can send it text. The local
API must reject other local users and other processes, reach the hook budget (connect 3 ms, reply
10 ms), and reuse a framing that MCP already speaks. The transport and the wire protocol are decided
together because the peer check depends on the transport.

## Decision Drivers

* Only the current user may connect (PRD-022 R-022-4, R-022-5, T-022-4, T-022-5).
* No TCP listener for the API, so no port is visible to the network or to other local users (PRD-022 section 12).
* Connect and reply within the hook budget of PRD-022 section 9.7 (3 ms connect, 10 ms reply).
* One framing shared with the MCP stdio bridge, so the bridge needs no second protocol.
* A versioned protocol that a client can check before use (`hello` with the `api` major version).

## Considered Options

* Option 1: Unix domain socket (macOS, Linux) and named pipe with a per-user DACL (Windows), newline-delimited JSON-RPC 2.0.
* Option 2: TCP port on 127.0.0.1, as in the 3.x embed worker.
* Option 3: gRPC or HTTP over the same local endpoint.

## Decision Outcome

Chosen option: "Option 1: Unix domain socket and named pipe with JSON-RPC 2.0 framing", because the
socket and pipe carry the operating system's peer identity and per-user permissions, which a TCP port
does not. JSON-RPC 2.0 over newline-delimited frames is what MCP already uses, so the stdio bridge
reuses it. Option 2 is what 3.x does, and any local process can connect to it. Option 3 is heavier for
the hook budget and adds a second listener to secure.

The socket path and the macOS path-length rule are still open (PRD-022 Q3, measured at P2 start). The draft refuses to start
when the path is longer than 100 bytes and does not truncate it. The exit code for a busy vault (PRD-022 Q4) is also open and is decided with ADR 0022.

### Consequences

* Good: no TCP listener for the API; the MCP HTTP listener is the only network socket and it is loopback-only (PRD-023 section 12).
* Good: peer checks use the OS mechanism (mode 0600 in a 0700 directory on Unix, one ACE for the current user on Windows) (T-022-4).
* Good: the MCP stdio bridge and the hooks share one framing, and the API error table is one table in code (PRD-022 section 9.3, T-022-25).
* Good: a frame cap of 1 MiB and a per-message reassembly test limit memory use from malformed input (T-022-6).
* Bad: Windows named pipes need a DACL written and tested separately from Unix permissions.
* Bad: a path longer than 100 bytes on macOS makes the daemon refuse to start until PRD-022 Q3 is decided.
* Bad: the OpenRPC document and the code table must be kept equal by a test (T-022-25, T-022-39), which adds maintenance.

### Confirmation

* Checked by: T-022-4 (socket mode and no TCP listener), T-022-5 (second account or SID refused), T-022-6
  (invalid JSON gives -32700, frame over 1 MiB gives -32600), T-022-7 (`hello` version negotiation gives
  -32010 for an unsupported major), T-022-25 and T-022-39 (OpenRPC document matches the method and error
  table), T-022-38 (socket path over 100 bytes refused).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-022 Q3: still open (waits for a measurement, a spike or a phase start).
* PRD-022 Q4: decided: (a) add exit 3 to the global table, the same code as conflicts (PRD-021 Q3).

## Pros and Cons of the Options

### Option 1: Unix socket and named pipe with JSON-RPC 2.0

* Good, because the OS enforces per-user access and gives peer identity.
* Good, because the framing is the one MCP uses, so no second protocol is needed.
* Bad, because the Windows and Unix permission models differ and need two test paths.

### Option 2: TCP port on 127.0.0.1

* Good, because it works the same on all three OSes with no platform code.
* Bad, because any local process or user can connect, and the port is visible to other local users.
  This is the 3.x embed worker's weakness, which PRD-022 section 2 records.

### Option 3: gRPC or HTTP

* Good, because tooling for both is mature.
* Bad, because it is heavier for the 10 ms reply budget, and it adds a listener to secure.

## More Information

* Related: PRD-022 (sections 9.3, 9.8, 12; R-022-4 to R-022-7; Q3, Q4), PRD-023 (MCP stdio bridge), ADR 0020, ADR 0022.
* Revisit: when PRD-022 Q3 (socket path) is decided; revisit the framing if MCP changes its stdio framing.
