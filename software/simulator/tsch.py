"""Constructive TSCH schedule: global EDF over one hyperperiod (illustrative).

This is NOT the schedulability test of the thesis (that one is analytic, in
tschroute.schedulability). It builds one concrete slotframe so that the user can
see which link transmits in which (slot, channel offset) cell.

Model
* Jobs: flow i releases a job at k * T_i (k = 0, 1, ...) with absolute deadline
  (k + 1) * T_i (implicit deadlines). With harmonic periods every job released
  in [0, H) also has its deadline within H.
* Each job traverses its route hop by hop; every hop occupies w cells (w = 2:
  one transmission and one reserved retransmission, as in the thesis model).
  A job uses at most one cell per slot, and hop j + 1 starts only after hop j.
* Slot by slot, active jobs are served in EDF order (earliest absolute deadline;
  ties by flow index, then release time) on the m channel offsets.
* Half-duplex: a node takes part in at most one transmission per slot. The
  gateway is exempt by default (multi-radio access point), consistent with the
  thesis model, where the gateway is excluded from the overlaps.
* A job that is not delivered by its deadline is a deadline miss and is dropped.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Cell:
    slot: int
    channel: int
    flow: int  # 0-based flow index
    job: int  # 0-based job index of the flow
    sender: int
    receiver: int
    hop: int  # 1-based hop number along the route
    attempt: int  # 1..w (2 = reserved retransmission)
    deadline: int


@dataclass
class FlowStats:
    flow: int
    period: int
    hops: int
    cells_per_job: int
    jobs: int
    delivered: int
    misses: int
    worst_response: int | None  # slots from release to delivery (None if nothing delivered)


@dataclass
class TSCHSchedule:
    H: int
    m: int
    w: int
    cells: list[Cell]
    flows: list[FlowStats]
    gateway_half_duplex: bool
    blocked_by_half_duplex: int = 0  # (job, slot) pairs that waited only because a node was busy
    blocked_by_channels: int = 0  # (job, slot) pairs that waited because all channels were taken
    misses: list[tuple[int, int]] = field(default_factory=list)  # (flow, job)

    @property
    def occupancy(self) -> float:
        return len(self.cells) / (self.H * self.m)

    @property
    def total_misses(self) -> int:
        return len(self.misses)


def build_schedule(routes, periods, gateways, w: int, m: int, H: int = 128,
                   gateway_half_duplex: bool = False) -> TSCHSchedule:
    gw = set(int(g) for g in gateways)
    n = len(routes)
    # job state: [flow, job_idx, release, deadline, hop_idx (0-based), cells_left_in_hop, done]
    jobs = []
    for i, T in enumerate(periods):
        for k in range(H // T):
            jobs.append([i, k, k * T, (k + 1) * T, 0, w, False])
    cells: list[Cell] = []
    misses: list[tuple[int, int]] = []
    finish: dict[tuple[int, int], int] = {}
    blocked_hd = blocked_ch = 0
    for t in range(H):
        busy: set[int] = set()
        used = 0
        active = [j for j in jobs if not j[6] and j[2] <= t]
        active.sort(key=lambda j: (j[3], j[0], j[2]))
        for j in active:
            if t >= j[3]:  # deadline reached without delivery
                j[6] = True
                misses.append((j[0], j[1]))
                continue
            route = routes[j[0]]
            u, v = route[j[4]], route[j[4] + 1]
            if used >= m:
                blocked_ch += 1
                continue
            needs = [x for x in (u, v) if gateway_half_duplex or x not in gw]
            if any(x in busy for x in needs):
                blocked_hd += 1
                continue
            busy.update(needs)
            cells.append(Cell(t, used, j[0], j[1], u, v, j[4] + 1, w - j[5] + 1, j[3]))
            used += 1
            j[5] -= 1
            if j[5] == 0:
                j[4] += 1
                j[5] = w
                if j[4] == len(route) - 1:
                    j[6] = True
                    finish[(j[0], j[1])] = t + 1
    for j in jobs:  # jobs still pending at the end of the hyperperiod
        if not j[6]:
            j[6] = True
            misses.append((j[0], j[1]))
    stats = []
    for i, T in enumerate(periods):
        resp = [finish[(i, k)] - k * T for k in range(H // T) if (i, k) in finish]
        stats.append(FlowStats(i, T, len(routes[i]) - 1, (len(routes[i]) - 1) * w, H // T, len(resp),
                               sum(1 for f, _ in misses if f == i), max(resp) if resp else None))
    return TSCHSchedule(H, m, w, cells, stats, gateway_half_duplex, blocked_hd, blocked_ch, misses)
