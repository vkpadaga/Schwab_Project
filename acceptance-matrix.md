# Acceptance criteria verification

Tests are in [tests/test_service.py](tests/test_service.py). Use `python -m pytest -v` from an environment with the development dependencies installed.

| Requirement | Evidence |
| --- | --- |
| Eligible learner enrolls with a vacant seat | `test_available_capacity_and_duplicate_enrollment` |
| Eligible learner waits once when full | `test_full_capacity_and_duplicate_waitlist_request` |
| Duplicate enrollments and waitlist requests leave state unchanged | `test_available_capacity_and_duplicate_enrollment`, `test_full_capacity_and_duplicate_waitlist_request` |
| Drop and FIFO promotion | `test_fifo_promotion_and_reenrollment_after_drop` |
| Failed prerequisite cannot enroll or waitlist | `test_prerequisite_failure_at_available_and_full_capacity`, `test_enrolled_learner_cannot_be_made_ineligible` |
| Skip and retain ineligible learners | `test_promotion_skips_but_retains_ineligible_learner`, `test_multiple_ineligible_entries_keep_relative_order`, `test_ineligible_queue_keeps_seat_empty_until_status_changes` |
| Invalid and repeated drops do not corrupt state | `test_invalid_requests_and_repeated_drops_do_not_change_state`, `test_waitlisted_learner_cannot_be_dropped` |
| Capacity, uniqueness, and thread safety | `test_concurrent_requests_preserve_capacity_and_uniqueness`, `test_simultaneous_duplicate_drops_promote_only_once`, `test_concurrent_drop_and_eligibility_update_are_serialized` |
| Promotion failure leaves staged state uncommitted | `test_promotion_exception_does_not_partially_drop`, `test_promotion_exception_does_not_partially_update_eligibility` |
| Invalid capacity is rejected | `test_capacity_validation` |

Automated tests demonstrate the listed scenarios, not every possible schedule or failure. The original task's referenced scorecard is unavailable; this matrix is not a substitute for its scoring rubric.