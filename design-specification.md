# Design specification

## Service boundary and data

One `CourseOffering` instance represents one offering. It stores a positive fixed capacity, a set of enrolled learner IDs, a list of waitlisted IDs in arrival order, and a set of currently eligible IDs. State is private to the object and lives only in memory. IDs are case-sensitive nonempty strings with no leading or trailing whitespace; they are not validated against an identity provider.

The caller supplies a trusted boolean prerequisite status with `set_eligibility`. An unknown learner is ineligible by default. This is one simplified prerequisite, not a configurable rules engine. An enrolled learner cannot have eligibility revoked: `set_eligibility(id, False)` returns `learner_enrolled` with no change. To revoke, first drop the learner; that drop can promote another learner. This choice enforces the requested invariant that enrolled learners remain eligible, rather than silently removing a learner or retaining an ineligible enrollment.

## Service methods

All mutation methods return a frozen `Result(code, message, promoted)`. The code is intended for programs, the message for people, and `promoted` is a tuple of learner IDs. Unexpected exceptions propagate to the caller rather than being misreported as successful outcomes. `snapshot()` returns a frozen `Snapshot` with capacity, sorted enrolled IDs, and the waitlist in FIFO order.

| Method | Results and behavior |
| --- | --- |
| `CourseOffering(capacity)` | Creates an offering; raises `ValueError` for a nonpositive integer, boolean, or noninteger. |
| `set_eligibility(id, eligible)` | `eligibility_updated`, `learner_enrolled`, or `invalid_request`. A successful update also checks for promotions if seats are vacant. |
| `enroll(id)` | `enrolled`, `waitlisted`, `already_enrolled`, `already_waitlisted`, `prerequisite_not_met`, or `invalid_request`. Duplicate status is returned before checking eligibility. |
| `drop(id)` | `dropped`, `not_enrolled`, or `invalid_request`. Only enrollment can be dropped, not a waitlist entry. |
| `snapshot()` | Returns an immutable point-in-time state view; eligibility itself is not exposed. |

## Workflows and invariants

For enrollment, validate the ID, acquire the lock, reject an existing enrollment or waitlist entry, check eligibility, then enroll if a seat exists or append to the waitlist if full. A retry returns a duplicate result and leaves state and queue position unchanged.

For a drop, validate the ID and check enrollment under the lock. Remove exactly one enrollment from a staged copy, then scan the staged waitlist from the front. Promote the first currently eligible learner into the vacant seat. Ineligible entries are skipped but retained in their original order; eligible entries remain FIFO relative to each other. When no eligible entry exists, the seat remains vacant. An eligibility update uses the same scan, so newly eligible waiting learners can fill already vacant seats.

The service maintains: enrollment count at most capacity; at most one enrollment and one queue entry per learner; no learner in both collections; no ineligible enrolled learner; and FIFO promotion among those eligible at the time of each scan. Invalid and duplicate requests do not change state. A successful drop removes one enrollment, and each promotion adds one enrollment; therefore the net enrollment count can stay unchanged after an immediate promotion.

## Concurrency and failure handling

One `threading.Lock` serializes each operation and snapshot for threads sharing an instance. Concurrent requests enter the queue in lock-acquisition order, not necessarily wall-clock request-arrival order. There is no cross-process coordination.

Drop and eligibility updates stage changes in copies and publish them under the lock only after `_promote` succeeds. If `_promote` raises, the exception propagates and the original collections are unchanged; tests inject failures after the staged promotion. This is not a durable database transaction: it does not survive a process crash, handle all possible failures during publication, coordinate multiple instances, or roll back external side effects. There are no external calls or side effects in the promotion helper today.

See [limitations.md](limitations.md) for trade-offs and [acceptance-matrix.md](acceptance-matrix.md) for verification.