# Pre-release OOM probe readback repair, November 18

The actual Linux dummy parent **survived** its child OOM, retained exit -9 and
`memory.events: oom_kill=1`, and exited zero after collecting. The successful
transient unit was then unloaded before `systemctl show`: `LoadState=not-found`,
empty OOMPolicy. The gate correctly refused missing readback, and the VM stopped
before a held research parent or compiler/science release. This is an operational
probe-lifetime defect, not failed child-OOM containment or a taxonomy result.

Use Type=oneshot with RemainAfterExit=yes, without --wait. The start request
waits for the oneshot command, while the successful unit remains available for
actual loaded/active/policy/exit readback. Retain the original child receipt and
cgroup counters; require all of them, then explicitly stop only the dummy unit.
[systemd-run documentation](https://www.freedesktop.org/software/systemd/man/latest/systemd-run.html)
confirms successful transient units unload immediately and --wait is incompatible
with retaining a successful unit. No weakened OOM or failure-collection check.

A short existing-VM diagnostic wake recovered the original evidence. Resume the
prepared continuation from this boot, retaining the November 18 initial start in
[compiler-clock.json](compiler-clock.json). Scientific deadline remains November
21 at 15:38:23.720 Copenhagen; provider upper 15:53:23.720, with each boot's
remaining duration read back independently. No reset, new budget/resource,
acquisition/conversion/createdb or scientific replay. The original source/repair/
compiler locks are preserved; a new prospective compiler-fix overlay binds only
the probe and exact remaining-clock producer changes. November 26 / December 3
and complete $60 credit-only cost case remain unchanged.
