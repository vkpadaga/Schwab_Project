import argparse

from .service import CourseOffering


def positive_integer(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("capacity must be a positive integer") from error
    if number < 1:
        raise argparse.ArgumentTypeError("capacity must be a positive integer")
    return number


def main() -> None:
    parser = argparse.ArgumentParser(description="Demonstrate enrollment and waitlist promotion.")
    parser.add_argument("--capacity", type=positive_integer, default=2)
    arguments = parser.parse_args()
    course = CourseOffering(capacity=arguments.capacity)

    for number in range(1, arguments.capacity + 1):
        learner_id = f"enrolled-{number}"
        course.set_eligibility(learner_id, True)
        print(f"{learner_id}: {course.enroll(learner_id).code}")
    for learner_id in ("waiting-first", "waiting-second"):
        course.set_eligibility(learner_id, True)
        print(f"{learner_id}: {course.enroll(learner_id).code}")

    course.set_eligibility("waiting-first", False)
    result = course.drop("enrolled-1")
    print(f"drop enrolled-1: {result.code}; promoted: {', '.join(result.promoted) or 'none'}")
    print(f"state: {course.snapshot()}")


if __name__ == "__main__":
    main()