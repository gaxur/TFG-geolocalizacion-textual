"""Experimental DQ56 decision layer for offline replay of archived samples."""

from dataclasses import dataclass

VERSION = "atlas-dq56-recovered-micro-psi-v1"
SECOND_NS = 1_000_000_000

SUSTAINED_STOPS = {
    "host_psi_stall_repeated", "global_direct_reclaim_repeated",
    "global_memory_pulse_repeated",
}


@dataclass(frozen=True)
class RecoveryPolicy:
    recovery_seconds: int = 10

    def __post_init__(self):
        if type(self.recovery_seconds) is not int or self.recovery_seconds < 10:
            raise ValueError("La recuperación exige al menos 10 s observados")


class RecoveredMicroPSIGuard:
    """Reuse the pinned DQ56 v4 decision and give a recovered micro pulse one new warning."""

    def __init__(self, guard, policy, *, confirmation_ns, micro_budget_us, ns_per_us):
        self.guard = guard
        self.policy = policy
        self.confirmation_ns = confirmation_ns
        self.micro_budget_us = micro_budget_us
        self.ns_per_us = ns_per_us
        self.warning_was_micro = False
        self.clean_since_ns = None

    def observe(self, sample, *, exited=False):
        previous = self.guard.previous
        now = sample["monotonic_ns"]
        elapsed = now - previous["monotonic_ns"] if previous is not None else 0
        timely = 0 < elapsed <= self.confirmation_ns
        live = (not exited and sample["cgroup_memory"] is not None
                and sample["cuda"] == [] and sample["ollama"] == [])
        micro = timely and live and self._micro_psi(previous, sample, elapsed)
        recovered = (
            micro and self.warning_was_micro and not self.guard.pending
            and self.clean_since_ns is not None
            and previous["monotonic_ns"] - self.clean_since_ns >= self.policy.recovery_seconds * SECOND_NS
        )
        if recovered:
            self.guard.warning_at = None
            self.guard.warning_signal = None

        verdict = self.guard.observe(sample, exited=exited)
        reason = verdict["memory_guard_reason"]
        level = verdict["memory_guard"]
        if level == "WARNING":
            self.warning_was_micro = micro and reason == "isolated_host_psi_stall_pending"
        if timely and live and reason in {"stable", "isolated_host_psi_stall_confirmed"}:
            if self.clean_since_ns is None:
                self.clean_since_ns = now
        else:
            self.clean_since_ns = None
        if level == "STOP":
            state = "PRESIÓN SOSTENIDA" if reason in SUSTAINED_STOPS else "CRÍTICO"
        else:
            state = "ADVERTENCIA" if level == "WARNING" else "NORMAL"
        return {**verdict, "candidate_state": state, "candidate_version": VERSION,
                "candidate_rearmed": recovered and level == "WARNING"}

    def _micro_psi(self, previous, sample, elapsed):
        upper = min(self.micro_budget_us, elapsed // self.ns_per_us)
        deltas = [
            sample["host_memory_pressure"][kind]["total_us"] - previous["host_memory_pressure"][kind]["total_us"]
            for kind in ("some", "full")
        ]
        return min(deltas) >= 0 and 0 < max(deltas) <= upper
