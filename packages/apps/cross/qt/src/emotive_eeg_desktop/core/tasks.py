"""Additional validated cognitive tasks for neurofeedback experiments."""

from __future__ import annotations

import numpy as np

from emotive_eeg_desktop.core.task import SustainedAttentionTask


class NBackTask:
    """Letter n-back working-memory task; respond when the letter matches n-back."""

    def __init__(self, n: int = 2, interval: float = 2.0, count: int = 90, seed: int = 23) -> None:
        self.n = n
        self.interval = interval
        rng = np.random.default_rng(seed)
        letters = np.array(list("BKMPTV"))
        self.sequence: list[str] = []
        while len(self.sequence) < count:
            if len(self.sequence) >= n and rng.random() < 0.3:
                self.sequence.append(self.sequence[-n])  # lure/target repetition
            else:
                letter = str(letters[rng.integers(len(letters))])
                if self.sequence and self.sequence[-1] == letter:
                    continue
                self.sequence.append(letter)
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

    def _is_target(self, index: int) -> bool:
        return index >= self.n and self.sequence[index] == self.sequence[index - self.n]

    @property
    def symbol(self) -> str:
        return "" if self.index < 0 else self.sequence[self.index]

    @property
    def instruction(self) -> str:
        return f"Press SPACE when the letter matches {self.n} back"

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
        target = self._is_target(self.index)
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
            "symbol": self.symbol,
            "reaction_ms": reaction_ms,
        }

    def summary(self) -> dict[str, object]:
        hit_rate = self.hits / self.targets_presented if self.targets_presented else 0.0
        return {
            "task": f"{self.n}-back",
            "stimuli_presented": self.index + 1 if self.index >= 0 else 0,
            "targets_presented": self.targets_presented,
            "hits": self.hits,
            "misses": self.misses,
            "false_alarms": self.false_alarms,
            "hit_rate": round(hit_rate, 3),
        }

    def _start_next(self) -> dict[str, object]:
        self.index += 1
        if self.index >= len(self.sequence):
            self.index = len(self.sequence) - 1
        self.onset = self.time
        self.responded = False
        target = self._is_target(self.index)
        if target:
            self.targets_presented += 1
        return {
            "type": "stimulus_started",
            "index": self.index,
            "symbol": self.symbol,
            "target": target,
            "task_time": round(self.time, 3),
        }

    def _close_current(self) -> list[dict[str, object]]:
        if not self._is_target(self.index) or self.responded:
            return []
        self.misses += 1
        return [
            {
                "type": "stimulus_missed",
                "index": self.index,
                "symbol": self.symbol,
                "task_time": round(self.time, 3),
            }
        ]


class OddballTask:
    """Visual oddball: count rare deviant stimuli (respond on deviant)."""

    def __init__(self, interval: float = 1.2, count: int = 100, deviant_rate=0.18, seed=31) -> None:
        self.interval = interval
        rng = np.random.default_rng(seed)
        self.sequence: list[bool] = []  # True = deviant
        while len(self.sequence) < count:
            deviant = bool(rng.random() < deviant_rate)
            if deviant and self.sequence and self.sequence[-1]:
                continue  # never two deviants in a row
            self.sequence.append(deviant)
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
        if self.index < 0:
            return ""
        return "O" if self.sequence[self.index] else "o"

    @property
    def instruction(self) -> str:
        return "Press SPACE for the rare large circle"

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
        target = self.sequence[self.index]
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
            "deviant": target,
            "reaction_ms": reaction_ms,
        }

    def summary(self) -> dict[str, object]:
        hit_rate = self.hits / self.targets_presented if self.targets_presented else 0.0
        deviants = sum(self.sequence)
        return {
            "task": "oddball",
            "stimuli_presented": self.index + 1 if self.index >= 0 else 0,
            "targets_presented": self.targets_presented,
            "hits": self.hits,
            "misses": self.misses,
            "false_alarms": self.false_alarms,
            "hit_rate": round(hit_rate, 3),
            "deviant_rate": round(deviants / len(self.sequence), 3),
        }

    def _start_next(self) -> dict[str, object]:
        self.index += 1
        if self.index >= len(self.sequence):
            self.index = len(self.sequence) - 1
        self.onset = self.time
        self.responded = False
        target = self.sequence[self.index]
        if target:
            self.targets_presented += 1
        return {
            "type": "stimulus_started",
            "index": self.index,
            "deviant": target,
            "task_time": round(self.time, 3),
        }

    def _close_current(self) -> list[dict[str, object]]:
        if not self.sequence[self.index] or self.responded:
            return []
        self.misses += 1
        return [
            {
                "type": "stimulus_missed",
                "index": self.index,
                "deviant": True,
                "task_time": round(self.time, 3),
            }
        ]


def create_task(kind: str):
    """Factory for phase-configured tasks."""
    if kind == "cpt":
        return SustainedAttentionTask()
    if kind == "nback":
        return NBackTask()
    if kind == "oddball":
        return OddballTask()
    return None
