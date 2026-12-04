import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from course_waitlist import CourseOffering


class CourseOfferingTests(unittest.TestCase):
    def test_available_capacity_and_duplicate_enrollment(self):
        course = CourseOffering(capacity=2)
        course.set_eligibility("alice", True)

        self.assertEqual(course.enroll("alice").code, "enrolled")
        before = course.snapshot()
        self.assertEqual(course.enroll("alice").code, "already_enrolled")
        self.assertEqual(course.snapshot(), before)
        self.assertEqual(before.enrolled, ("alice",))

    def test_full_capacity_and_duplicate_waitlist_request(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob"):
            course.set_eligibility(learner_id, True)
        self.assertEqual(course.enroll("alice").code, "enrolled")
        self.assertEqual(course.enroll("bob").code, "waitlisted")
        before = course.snapshot()
        self.assertEqual(course.enroll("bob").code, "already_waitlisted")
        self.assertEqual(course.snapshot(), before)
        self.assertEqual(before.waitlist, ("bob",))

    def test_fifo_promotion_and_reenrollment_after_drop(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob", "carol"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)

        self.assertEqual(course.drop("alice").promoted, ("bob",))
        self.assertEqual(course.enroll("alice").code, "waitlisted")
        self.assertEqual(course.snapshot().waitlist, ("carol", "alice"))
        self.assertEqual(course.drop("bob").promoted, ("carol",))
        self.assertEqual(course.drop("carol").promoted, ("alice",))

    def test_prerequisite_failure_at_available_and_full_capacity(self):
        course = CourseOffering(capacity=1)
        before = course.snapshot()
        self.assertEqual(course.enroll("alice").code, "prerequisite_not_met")
        self.assertEqual(course.snapshot(), before)
        course.set_eligibility("bob", True)
        course.enroll("bob")
        before = course.snapshot()
        self.assertEqual(course.enroll("alice").code, "prerequisite_not_met")
        self.assertEqual(course.snapshot(), before)

    def test_promotion_skips_but_retains_ineligible_learner(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("enrolled", "first", "second"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)

        course.set_eligibility("first", False)
        result = course.drop("enrolled")

        self.assertEqual(result.promoted, ("second",))
        self.assertEqual(course.snapshot().enrolled, ("second",))
        self.assertEqual(course.snapshot().waitlist, ("first",))

        course.set_eligibility("first", True)
        self.assertEqual(course.drop("second").promoted, ("first",))
        self.assertEqual(course.snapshot().waitlist, ())

    def test_ineligible_queue_keeps_seat_empty_until_status_changes(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        course.set_eligibility("bob", False)

        self.assertEqual(course.drop("alice").promoted, ())
        self.assertEqual(course.snapshot().waitlist, ("bob",))
        self.assertEqual(course.snapshot().enrolled, ())
        self.assertEqual(course.set_eligibility("bob", True).promoted, ("bob",))
        self.assertEqual(course.snapshot().enrolled, ("bob",))

    def test_multiple_ineligible_entries_keep_relative_order(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "first", "second", "third"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        course.set_eligibility("first", False)
        course.set_eligibility("second", False)

        self.assertEqual(course.drop("alice").promoted, ("third",))
        self.assertEqual(course.snapshot().waitlist, ("first", "second"))
        self.assertEqual(course.drop("third").promoted, ())
        self.assertEqual(course.set_eligibility("second", True).promoted, ("second",))
        self.assertEqual(course.snapshot().waitlist, ("first",))
        course.set_eligibility("first", True)
        self.assertEqual(course.drop("second").promoted, ("first",))

    def test_enrolled_learner_cannot_be_made_ineligible(self):
        course = CourseOffering(capacity=1)
        course.set_eligibility("alice", True)
        course.enroll("alice")
        before = course.snapshot()
        self.assertEqual(course.set_eligibility("alice", False).code, "learner_enrolled")
        self.assertEqual(course.enroll("alice").code, "already_enrolled")
        self.assertEqual(course.snapshot(), before)
        course.drop("alice")
        self.assertEqual(course.set_eligibility("alice", False).code, "eligibility_updated")
        self.assertEqual(course.enroll("alice").code, "prerequisite_not_met")

    def test_promotion_exception_does_not_partially_drop(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        before = course.snapshot()
        promote = course._promote

        def fail_after_promotion(*args):
            promote(*args)
            raise RuntimeError("promotion failed")

        with patch.object(course, "_promote", side_effect=fail_after_promotion):
            with self.assertRaisesRegex(RuntimeError, "promotion failed"):
                course.drop("alice")
        self.assertEqual(course.snapshot(), before)
        self.assertEqual(course.drop("alice").promoted, ("bob",))

    def test_promotion_exception_does_not_partially_update_eligibility(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        course.set_eligibility("bob", False)
        course.drop("alice")
        before = course.snapshot()
        promote = course._promote

        def fail_after_promotion(*args):
            promote(*args)
            raise RuntimeError("promotion failed")

        with patch.object(course, "_promote", side_effect=fail_after_promotion):
            with self.assertRaisesRegex(RuntimeError, "promotion failed"):
                course.set_eligibility("bob", True)
        self.assertEqual(course.snapshot(), before)
        self.assertEqual(course.set_eligibility("bob", True).promoted, ("bob",))

    def test_simultaneous_duplicate_drops_promote_only_once(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob", "carol"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        barrier = Barrier(2)

        def drop_at_once():
            barrier.wait(timeout=10)
            return course.drop("alice")

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: drop_at_once(), range(2)))
        self.assertEqual(sorted(result.code for result in results), ["dropped", "not_enrolled"])
        self.assertEqual([result.promoted for result in results if result.code == "dropped"], [("bob",)])
        self.assertEqual(course.snapshot().enrolled, ("bob",))
        self.assertEqual(course.snapshot().waitlist, ("carol",))

    def test_concurrent_drop_and_eligibility_update_are_serialized(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob", "carol"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        course.set_eligibility("bob", False)
        barrier = Barrier(2)

        def drop_at_once():
            barrier.wait(timeout=10)
            return course.drop("alice")

        def update_at_once():
            barrier.wait(timeout=10)
            return course.set_eligibility("bob", True)

        with ThreadPoolExecutor(max_workers=2) as executor:
            drop_future = executor.submit(drop_at_once)
            update_future = executor.submit(update_at_once)
            drop_result = drop_future.result()
            update_result = update_future.result()
        self.assertEqual(drop_result.code, "dropped")
        self.assertEqual(update_result.code, "eligibility_updated")
        snapshot = course.snapshot()
        self.assertIn((snapshot.enrolled, snapshot.waitlist), [(("bob",), ("carol",)), (("carol",), ("bob",))])
        self.assertEqual(drop_result.promoted, snapshot.enrolled)
        self.assertEqual(update_result.promoted, ())

    def test_invalid_requests_and_repeated_drops_do_not_change_state(self):
        course = CourseOffering(capacity=1)
        course.set_eligibility("alice", True)
        course.enroll("alice")
        before = course.snapshot()
        for learner_id in (None, "", "  ", " alice", "alice ", 42):
            with self.subTest(learner_id=learner_id):
                self.assertEqual(course.enroll(learner_id).code, "invalid_request")
                self.assertEqual(course.drop(learner_id).code, "invalid_request")
                self.assertEqual(course.set_eligibility(learner_id, True).code, "invalid_request")
        self.assertEqual(course.set_eligibility("bob", 1).code, "invalid_request")
        self.assertEqual(course.drop("bob").code, "not_enrolled")
        self.assertEqual(course.snapshot(), before)
        self.assertEqual(course.drop("alice").code, "dropped")
        after = course.snapshot()
        self.assertEqual(course.drop("alice").code, "not_enrolled")
        self.assertEqual(course.snapshot(), after)

    def test_waitlisted_learner_cannot_be_dropped(self):
        course = CourseOffering(capacity=1)
        for learner_id in ("alice", "bob"):
            course.set_eligibility(learner_id, True)
            course.enroll(learner_id)
        before = course.snapshot()
        self.assertEqual(course.drop("bob").code, "not_enrolled")
        self.assertEqual(course.snapshot(), before)

    def test_capacity_validation(self):
        for capacity in (0, -1, True, 1.5, "1", None):
            with self.subTest(capacity=capacity):
                with self.assertRaises(ValueError):
                    CourseOffering(capacity)

    def test_concurrent_requests_preserve_capacity_and_uniqueness(self):
        capacity = 3
        learner_ids = [f"learner-{number}" for number in range(12)]
        course = CourseOffering(capacity=capacity)
        for learner_id in learner_ids:
            course.set_eligibility(learner_id, True)
        requests = learner_ids + learner_ids
        barrier = Barrier(len(requests))

        def enroll_at_once(learner_id):
            barrier.wait(timeout=10)
            return course.enroll(learner_id).code

        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            results = list(executor.map(enroll_at_once, requests))

        snapshot = course.snapshot()
        self.assertEqual(len(snapshot.enrolled), capacity)
        self.assertEqual(len(snapshot.waitlist), len(learner_ids) - capacity)
        self.assertEqual(set(snapshot.enrolled) | set(snapshot.waitlist), set(learner_ids))
        self.assertFalse(set(snapshot.enrolled) & set(snapshot.waitlist))
        self.assertEqual(len(set(snapshot.waitlist)), len(snapshot.waitlist))
        self.assertEqual(results.count("enrolled"), capacity)
        self.assertEqual(results.count("waitlisted"), len(learner_ids) - capacity)
        self.assertEqual(results.count("already_enrolled") + results.count("already_waitlisted"), len(learner_ids))


if __name__ == "__main__":
    unittest.main()