"""Deterministic sustained-attention continuous performance task."""

from __future__ import annotations

import numpy as np


class SustainedAttentionTask:
    """One-per-second go/no-go letter task with hits, misses, and false alarms."""

    def __init__(self, interval=1.0, count=180, seed=17) -> None:
        self.interval = interval
        rng = np.random.default_rng(seed)
        distractors = np.array(list("ABDEFHKMNPRTY"))
        self.sequence: list[tuple[str, bool]] = []
        while len(self.sequence) < count:
            target = bool(rng.random() < 0.22)
            symbol = "X" if target else str(distractors[rng.integers(len(distractors))])
            if self.sequence and self.sequence[-1][0] == symbol:
                continue
            self.sequence.append((symbol, target))
        self.reset()

    def reset(self) -> None:
        self.time = 0.0
        self.index = -1
        self.onset = 0.0
        self.responded = False
        self.hits = 0
        self.misses = 0
        self.false_alarms = 0
        self.targets_presented = 0
        self.active = False

    @property
    def symbol(self) -> str:
        return "" if self.index < 0 else self.sequence[self.index][0]

    @property
    def target_count(self) -> int:
        return sum(target for _symbol, target in self.sequence)

    def advance(self, dt: float, active: bool) -> list[dict[str, object]]:
        self.active = active
        if not active:
            return []
        events = []
        if self.index < 0:
            events.append(self._start_next())
        self.time += dt
        while self.time - self.onset >= self.interval:
            events.extend(self._close_current())
            events.append(self._start_next())
        return events

    def respond(self) -> dict[str, object]:
        if not self.active or self.index < 0:
            return {"type": "response", "outcome": "inactive"}
        symbol, target = self.sequence[self.index]
        reaction_ms = round((self.time - self.onset) * 1000, 1)
        if target and not self.responded:
            self.responded = True
            self.hits += 1
            outcome = "hit"
        elif target and self.responded:
            outcome = "duplicate"
        else:
            self.false_alarms += 1
            outcome = "false_alarm"
        return {
            "type": "response",
            "outcome": outcome,
            "index": self.index,
            "symbol": symbol,
            "reaction_ms": reaction_ms,
        }

    def summary(self) -> dict[str, object]:
        completed = self.index + 1 if self.index >= 0 else 0
        hit_rate = self.hits / self.targets_presented if self.targets_presented else 0.0
        return {
            "stimuli_presented": completed,
            "targets_presented": self.targets_presented,
            "hits": self.hits,
            "misses": self.misses,
            "false_alarms": self.false_alarms,
            "hit_rate": round(hit_rate, 3),
            "target_rate": round(self.target_count / len(self.sequence), 3),
        }

    def _start_next(self) -> dict[str, object]:
        self.index += 1
        if self.index >= len(self.sequence):
            self.index = len(self.sequence) - 1
        self.onset = self.time
        self.responded = False
        symbol, target = self.sequence[self.index]
        if target:
            self.targets_presented += 1
        return {
            "type": "stimulus_started",
            "index": self.index,
            "symbol": symbol,
            "target": target,
            "task_time": round(self.time, 3),
        }

    def _close_current(self) -> list[dict[str, object]]:
        symbol, target = self.sequence[self.index]
        if not target or self.responded:
            return []
        self.misses += 1
        return [
            {
                "type": "stimulus_missed",
                "index": self.index,
                "symbol": symbol,
                "task_time": round(self.time, 3),
            }
        ]
