# AI usage record

## Actual prompts and responses

1. The original user prompt requested the "Focused AI-Assisted Engineering Assessment: Course Waitlist" and said: "create the required scripts for the above with systamatic folderstructure and variablize the things required use jinja templates if required use the python". It specified enrollment, FIFO promotion, tests, assumptions, documentation, and AI evidence. Copilot found an empty workspace and proposed a Python in-memory service; the initial implementation and 11 `unittest` cases passed. The full assessment prompt is in the conversation; this is an excerpt, not a fabricated complete transcript.
2. The follow-up user prompt began "Act as a Senior Backend Engineer, Platform Engineer and SRE mentor" and requested inspection before editing, pytest, strict eligibility invariants, an independent review, required documentation, and interview preparation. Copilot reviewed the existing project and identified inconsistent enrolled eligibility and partial state changes on promotion exceptions.
3. Initial separate AI-review prompt: "Perform a quick independent read-only review of the Python course waitlist implementation, tests, and design in the current workspace. Look specifically for capacity, duplicate, FIFO, eligibility transition, concurrency, invalid-input bugs, and mismatches with documentation. Do not edit files. Report concrete findings with file locations, or explicitly state no findings and residual risks." Response summary: no concrete defects reported; in-memory persistence, per-instance locking, and trusted eligibility were identified as limitations. This review preceded the stricter follow-up requirement.
4. Follow-up separate AI-review prompt: "Perform a read-only independent AI code review of the current course waitlist implementation and tests. Focus on the new staged promotion, eligibility rejection, thread safety, exceptions/partial state changes, FIFO, data consistency, and possible requirement mismatches. Do not modify files. Return concrete actionable findings with paths, and identify untested risks. Do not claim human review or exhaustive proof." Response summary: no concrete service bug found; it suggested testing mixed concurrency and multiple ineligible learners. Its wording that ineligible learners block seats was imprecise: they are skipped when a later eligible learner exists.

## Decisions and verification

| AI suggestion or finding | Decision | Reason | Files affected | Verification |
| --- | --- | --- | --- | --- |
| Use the in-memory fallback and standard-library service | Accepted | No starter or database was supplied; minimizes infrastructure. | `course_waitlist/service.py`, `README.md` | Initial 11-test `unittest` suite passed; demo executed. |
| Use caller-provided eligibility; retain and skip ineligible waitlist entries | Accepted | Explicit simple prerequisite policy and consistent FIFO scan. | `course_waitlist/service.py`, `tests/test_service.py`, `design-specification.md` | Skip/retain and vacant-seat tests passed. |
| Retain enrolled learners when eligibility is revoked | Modified | The follow-up explicitly requires that ineligible learners cannot be enrolled; revocation is now rejected until after dropping. | `course_waitlist/service.py`, `tests/test_service.py`, design documents | New eligibility regression initially failed, then passed after the change. |
| Protect checks and state with one thread lock | Accepted with limits | Sufficient for one shared in-process instance, not distributed coordination. | `course_waitlist/service.py`, `tests/test_service.py` | Concurrent enrollment, duplicate drop, and mixed-operation tests passed. |
| A promotion exception can leave partial state | Accepted; changed | Stage copies and publish after promotion succeeds. | `course_waitlist/service.py`, `tests/test_service.py`, `design-specification.md` | Two regressions initially failed; tests now inject errors after staged promotion and pass. |
| Add mixed-concurrency and multiple-ineligible tests from the follow-up AI review | Accepted | They exercise relevant ordering and state transitions with little extra scope. | `tests/test_service.py` | Focused pytest run: 2 passed, 14 deselected. |
| Ineligible entries block seats | Rejected as stated | They remain in the queue, but a later eligible learner is promoted. | No code change from this assertion. | Skip/retain tests pass. |
| Add Jinja templates | Not used | No rendered template is needed for this service. | No files changed for this suggestion. | Demo and tests run without Jinja. |
| Apply the original scorecard | Not possible | The named scorecard file is absent. | `limitations.md`, `acceptance-matrix.md` | Workspace search returned no scorecard; no score was invented. |

## Execution evidence and review boundaries

Before the follow-up changes, `python -m unittest discover -s tests -p test_service.py -v` passed 11 tests. After adding three new regressions, `python -m pytest -q tests/test_service.py -k 'enrolled_learner_cannot or promotion_exception'` produced 3 failures, demonstrating the identified issues. After the fix, the same command produced `3 passed, 10 deselected`. An intermediate full `python -m pytest -v` produced `14 passed, 12 subtests passed`; the two subsequent review-driven tests produced `2 passed, 14 deselected` when run together.

Final verification on Windows with Python 3.14.3 and pytest 9.2.0, using the existing `.venv`:

```text
> .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Requirement already satisfied: pytest<10,>=8 ... (9.2.0)

> .\.venv\Scripts\python.exe -m course_waitlist --capacity 2
enrolled-1: enrolled
enrolled-2: enrolled
waiting-first: waitlisted
waiting-second: waitlisted
drop enrolled-1: dropped; promoted: waiting-second
state: Snapshot(capacity=2, enrolled=('enrolled-2', 'waiting-second'), waitlist=('waiting-first',))

> .\.venv\Scripts\python.exe -m pytest -v
collected 16 items
=================== 16 passed, 12 subtests passed in 0.09s ====================
```

The implementing assistant authored and ran the tests; a separate AI agent reviewed the code. Neither constitutes an independent human review. No human review, production test, external integration, or scorecard evaluation is claimed. A candidate should personally inspect the code, review the assumptions, rerun verification, and record their own decisions before claiming independent ownership.