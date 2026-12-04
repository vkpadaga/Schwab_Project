from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class Result:
    code: str
    message: str
    promoted: tuple[str, ...] = ()


@dataclass(frozen=True)
class Snapshot:
    capacity: int
    enrolled: tuple[str, ...]
    waitlist: tuple[str, ...]


class CourseOffering:
    def __init__(self, capacity: int):
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise ValueError("capacity must be a positive integer")
        self._capacity = capacity
        self._enrolled: set[str] = set()
        self._waitlist: list[str] = []
        self._eligible: set[str] = set()
        self._lock = Lock()

    @staticmethod
    def _valid_learner(learner_id: object) -> bool:
        return isinstance(learner_id, str) and bool(learner_id) and learner_id == learner_id.strip()

    def set_eligibility(self, learner_id: str, eligible: bool) -> Result:
        if not self._valid_learner(learner_id) or not isinstance(eligible, bool):
            return Result("invalid_request", "Provide a nonblank learner ID and a boolean eligibility value.")
        with self._lock:
            if not eligible and learner_id in self._enrolled:
                return Result("learner_enrolled", "Drop the learner before revoking prerequisite status.")
            updated_eligible = self._eligible.copy()
            updated_enrolled = self._enrolled.copy()
            updated_waitlist = self._waitlist.copy()
            if eligible:
                updated_eligible.add(learner_id)
            else:
                updated_eligible.discard(learner_id)
            promoted = self._promote(updated_enrolled, updated_waitlist, updated_eligible)
            self._eligible = updated_eligible
            self._enrolled = updated_enrolled
            self._waitlist = updated_waitlist
            return Result("eligibility_updated", "Prerequisite status updated.", promoted)

    def enroll(self, learner_id: str) -> Result:
        if not self._valid_learner(learner_id):
            return Result("invalid_request", "Provide a nonblank learner ID without surrounding whitespace.")
        with self._lock:
            if learner_id in self._enrolled:
                return Result("already_enrolled", "Learner is already enrolled.")
            if learner_id in self._waitlist:
                return Result("already_waitlisted", "Learner is already on the waitlist.")
            if learner_id not in self._eligible:
                return Result("prerequisite_not_met", "Learner does not meet the prerequisite.")
            if len(self._enrolled) < self._capacity:
                self._enrolled.add(learner_id)
                return Result("enrolled", "Learner enrolled.")
            self._waitlist.append(learner_id)
            return Result("waitlisted", "Course is full; learner added to the waitlist.")

    def drop(self, learner_id: str) -> Result:
        if not self._valid_learner(learner_id):
            return Result("invalid_request", "Provide a nonblank learner ID without surrounding whitespace.")
        with self._lock:
            if learner_id not in self._enrolled:
                return Result("not_enrolled", "Learner is not enrolled.")
            updated_enrolled = self._enrolled.copy()
            updated_waitlist = self._waitlist.copy()
            updated_enrolled.remove(learner_id)
            promoted = self._promote(updated_enrolled, updated_waitlist, self._eligible)
            self._enrolled = updated_enrolled
            self._waitlist = updated_waitlist
            return Result("dropped", "Learner dropped.", promoted)

    def snapshot(self) -> Snapshot:
        with self._lock:
            return Snapshot(self._capacity, tuple(sorted(self._enrolled)), tuple(self._waitlist))

    def _promote(
        self, enrolled: set[str], waitlist: list[str], eligible: set[str]
    ) -> tuple[str, ...]:
        promoted = []
        index = 0
        while index < len(waitlist) and len(enrolled) < self._capacity:
            learner_id = waitlist[index]
            if learner_id in eligible:
                waitlist.pop(index)
                enrolled.add(learner_id)
                promoted.append(learner_id)
            else:
                index += 1
        return tuple(promoted)