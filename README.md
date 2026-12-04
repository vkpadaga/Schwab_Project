# Course Waitlist

A single-offering, in-memory Python service for enrollment, dropping, and FIFO waitlist promotion. The service uses the Python standard library; pytest is the only development dependency.

## Setup and run

Requires Python 3.10 or later. From the project root in PowerShell, create a virtual environment if one does not already exist, install test dependencies, and run the demo and tests:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m course_waitlist --capacity 2
.\.venv\Scripts\python.exe -m pytest -v
```

If the virtual environment already exists, omit the first command. If `python` is not on PATH, use the full path to a Python 3.10+ interpreter to create it. The demo creates synthetic learner IDs, fills the course, queues two learners, marks the first ineligible, and drops an enrolled learner. The second waiting learner is promoted and the first stays on the queue. The service is also directly usable as a Python API:

```python
from course_waitlist import CourseOffering

course = CourseOffering(capacity=1)
course.set_eligibility("learner-1", True)
result = course.enroll("learner-1")
print(result.code, course.snapshot())
```

See [design-specification.md](design-specification.md), [limitations.md](limitations.md), [acceptance-matrix.md](acceptance-matrix.md) and [ai-usage-record.md](ai-usage-record.md).