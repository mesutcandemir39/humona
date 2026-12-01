---
status: accepted
date: 2026-11-30
deciders: [Mesut]
---

# 0020: humonad lifecycle and OS supervision

## Context and Problem Statement

humonad (PRD-022) is a long-running process that owns the warm index, the file watcher, the writer lock
and the job scheduler. It must start at login on each OS when autostart is enabled, restart after a
crash, and stop cleanly when asked, without a hook ever forking it on the 30 ms path. The OS mechanism
for a per-user background process differs on macOS, Linux and Windows, and the choice affects privilege,
the per-user paths used for the socket, pipe, keychain and profile, and the unsigned-build rule of
ADR 0009. The default for autostart is off (PRD-022 Q1, decided 2026-11-30).

## Decision Drivers

* No elevation and no administrator rights on any OS (ADR 0009 ships unsigned builds, which must not
  trigger a UAC prompt).
* A crash restarts the daemon; a clean stop (exit 0) does not, so `humona daemon stop` stays stopped.
* The process runs as the current user, so per-user socket, pipe, keychain and profile paths keep working
  (PRD-022 R-022-4, R-022-5).
* No new process is started on the hook path (PRD-022 section 9.2, 30 ms p95 budget).
* Supervision must not depend on the optional control panel (ADR 0008).

## Considered Options

* Option 1: Per-user native mechanisms: LaunchAgent (macOS), systemd user unit (Linux), Task Scheduler
  task at log on (Windows).
* Option 2: Windows service running under a service account.
* Option 3: A menu-bar or tray app as the supervisor.
* Option 4: The hook starts humonad on demand as a child process.

## Decision Outcome

Chosen option: "Option 1: Per-user native mechanisms", because each one runs as the user, needs no
elevation, provides restart-on-crash with a clean-stop exception, and is available on the three target
OSes without extra software. Option 2 needs elevation and a service account, which moves the per-user
paths and keychain access out of reach without extra work. Option 3 ties the brain to the optional app,
against ADR 0008. Option 4 adds a fork to the hook path, which breaks the 30 ms budget.

Default for the 4.0-alpha install, decided 2026-11-30 (PRD-022 Q1): autostart off and on-demand
start only; the installer does not ask. The on-demand start is the only
behaviour that is specified.

### Consequences

* Good: macOS, Linux and Windows each use the mechanism the platform already supervises (PRD-022 section 9.2).
* Good: no elevated process and no service account, so the socket and pipe ACLs of ADR 0021 hold (PRD-022 T-022-2, T-022-4).
* Good: hooks never fork humonad; the hook path stays at the connect and reply timeouts of PRD-022 section 9.7 (T-022-3, T-022-21).
* Bad: three supervision code paths must be written and kept in sync, one per OS.
* Bad: Linux systems without systemd get on-demand start only, so the crash-restart guarantee does not hold there (PRD-022 section 9.2).
* Bad: the Windows task restart setting (3 attempts, 1 minute apart) is a limit; after that the daemon stays down until the next log on or on-demand start.
* Bad: autostart default is open (PRD-022 Q1), so the installed behaviour is not final until Mesut decides.

### Confirmation

* Checked by: T-022-1 (second start exits 0 with "already running"), T-022-2 (autostart on and off write and
  remove exactly the LaunchAgent, unit or task in a temporary home, no elevated process), T-022-3 (a hint
  with no daemon does not start humonad), T-022-17 (clean stop writes `daemon.clean` and exits 0).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. All questions this ADR depends on are decided; Mesut accepted it on 2026-11-30.

* PRD-022 Q1: decided: the option PRD-022 proposes (see its section 16).

## Pros and Cons of the Options

### Option 1: Per-user native mechanisms

* Good, because it runs as the user with no elevation and no extra software.
* Good, because launchd, systemd and Task Scheduler each provide crash restart with a clean-stop exception.
* Bad, because three code paths exist and need separate tests on each platform.

### Option 2: Windows service

* Good, because a service starts before any login.
* Bad, because it needs elevation to install and runs under a service account, not the user, so the
  per-user pipe, keychain and profile paths need extra work.

### Option 3: Menu-bar or tray app as the supervisor

* Good, because it gives the user a visible status item.
* Bad, because the brain would depend on the optional app, which ADR 0008 places after the chat path.

### Option 4: Hook starts humonad on demand

* Good, because no installer step is needed for on-demand start.
* Bad, because a fork on the hook path costs more than the 10 ms reply budget allows, and a hook that
  spawns a daemon is hard to reason about when it fails.

## More Information

* Related: PRD-022 (sections 9.2, 9.6, 9.7, Q1), ADR 0008, ADR 0009, ADR 0021, ADR 0022.
* Revisit: if autostart is to be offered later (PRD-022 Q1 chose off for 4.0-alpha); revisit the Linux no-systemd case
  if users report unsupervised crashes.
