# Limitations and follow-up risks

- State is lost on restart. A real deployment needs an existing durable store, transactions, and a recovery strategy; no database was added to this exercise.
- The lock protects threads using the same object only. Separate objects, processes, and machines are not coordinated; lock acquisition order defines ordering for simultaneous requests.
- Prerequisite status is trusted caller input, with no identity, authorization, authoritative prerequisite source, or audit trail. Revocation for an enrolled learner is rejected, so a real integration needs an explicit policy for a status that changes outside this service.
- Unexpected promotion exceptions propagate. Staging protects the original state from errors in promotion, not process crashes or arbitrary exceptions during publication. There are no retries or operational alerts.
- Ineligible waitlisted learners can remain indefinitely; there is no waitlist cancellation, notification, expiry, changing capacity, or retroactive revocation. These are outside this slice.
- A queue scan and list removal can take linear time, and staging copies collections. This is suitable for a small prototype, not a measured high-volume workload. No performance or soak test was run.
- Concurrency tests exercise selected thread interleavings, not all possible schedules. The referenced `Course-Registration-Rubric-Score.md` was not present, so its scorecard could not be applied.