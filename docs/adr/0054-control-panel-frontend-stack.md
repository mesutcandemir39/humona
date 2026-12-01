---
status: proposed
date: 2026-11-27
deciders: [Mesut]
---

# 0054: Control panel frontend stack and bundling

## Context and Problem Statement

PRD-080 defines an optional control panel (tray or menu bar, health, approvals, Soul and agent editor,
history, search, sync and backup) that runs as a webview inside the Tauri 2 shell chosen in ADR 0002. The
webview has a strict content security policy with no remote script, the panel must hold its layout at
320 CSS px and reach WCAG 2.2 AA, and the performance budgets of PRD-080 section 11 apply to the built
frontend. The frontend stack and the bundler must be chosen before the panel code is merged, but the
PRD itself says the choice should be made with a prototype measured on those budgets at P6 start. The
decision is therefore open (PRD-080 Q1) and this ADR records the constraints that hold whichever option
is chosen.

## Decision Drivers

* The webview CSP forbids inline and remote script, so the bundle must be built, local and self-contained (PRD-080 section 12; test T-080-1).
* No CDN and no runtime fetch of code (PRD-080 section 9.8).
* The panel holds no business logic; the frontend is a view over humonad methods (PRD-080 section 9.1), so the stack must stay small.
* Accessibility checks and the reduced-motion and contrast tests must run against the built frontend in both themes (T-080-14, T-080-16).
* Dependencies must be auditable: a lockfile and a dependency audit on the web side (PRD-080 section 12).
* The frontend build must be measured against the section 11 budgets on all four platforms at P7.

## Considered Options

* Option 1: A small UI framework, bundled at build time with a lockfile.
* Option 2: Plain TypeScript with a minimal component layer, bundled at build time with a lockfile.
* Option 3: Any stack that loads its code from a CDN or fetches script at runtime.

## Decision Outcome

Chosen option: none yet; PRD-080 Q1 is decided at P6 start on a prototype. Option 3 is excluded now, because it breaks the CSP and
the no-CDN rule. Options 1 and 2 both satisfy the fixed constraints; the choice between them depends on
the prototype's measured size, startup and accessibility results, which are not yet available.

The fixed constraints that apply to whichever option is chosen:

* The frontend is built ahead of time into static assets that ship inside the app bundle.
* The strict CSP forbids inline and remote script.
* The lockfile is committed, and the web dependency audit runs in CI on the public repository.

### Consequences

* Good: the CSP and the no-remote-code rule hold by construction, because the bundle is static (T-080-1, T-080-25).
* Good: the decision is made on measured data, not on preference, as PRD-080 section 9.8 requires.
* Good: whichever option is chosen, the shipped size is measured against the section 11 budgets before it is accepted (T-080-21).
* Bad: until Q1 is decided, the panel cannot be built, and P6 work on screens waits on the prototype.
* Bad: a framework adds a dependency surface that must be audited on every release (PRD-080 section 12).
* Bad: a plain stack means the component layer, the focus management and the accessibility roles are written by hand, which raises the risk on T-080-14 and T-080-17.

### Confirmation

* Checked by: T-080-1 (static check of the bundle: no remote script, no fs, shell or HTTP plugin), T-080-9
  (no graph library import), T-080-14 (axe-core on every screen in both themes), T-080-16 (contrast and
  reflow at 320 CSS px), and T-080-21 (section 11 budgets on four platforms, measured at P7).
* The decision is recorded in this file's status before the panel code is merged (PRD-080 section 14).

### Decision status (2026-11-30)

This block supersedes any "open", "pending" or "not yet decided" wording elsewhere in this ADR,
which reflects the 2026-11-27 draft. Questions still open keep this ADR proposed.

* PRD-080 Q1: still open (waits for a measurement, a spike or a phase start).

## Pros and Cons of the Options

### Option 1: A small UI framework, bundled at build time

* Good, because component state, focus handling and rendering come from a tested library.
* Good, because the framework's own accessibility patterns reduce hand-written ARIA.
* Bad, because the framework is a runtime dependency that must be audited and kept current.
* Bad, because the framework's bundle size is an added cost against the section 11 budgets.

### Option 2: Plain TypeScript with a minimal component layer

* Good, because the shipped code and the dependency list stay small.
* Good, because there is no framework upgrade cycle to follow.
* Bad, because focus order, live regions and tray-linked state are written and tested by hand.
* Bad, because the team must maintain a component layer that a framework would otherwise provide.

### Option 3: Load the frontend or its libraries from a CDN at runtime

* Good, because it avoids a build step and a local bundle.
* Bad, because it requires a remote script allowance in the CSP, which PRD-080 section 12 forbids.
* Bad, because it sends the user's IP address and a request on every launch, which conflicts with the no-telemetry rule (PRD-080 section 12).

## More Information

* Related: PRD-080 (sections 9.1, 9.8, 11, 12, 16 Q1); ADR 0002 (Tauri 2); ADR 0004 (files as truth, which excludes an
  editor in the panel); design section 16 (no signing budget, unrelated to the frontend choice).
* Revisit: at P6 start, when the prototype is measured (PRD-080 Q1); revisit again if a section 11 budget is missed on
  any platform.
