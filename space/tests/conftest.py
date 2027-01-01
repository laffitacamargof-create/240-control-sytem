import os, sys
def _ann(msg):
    line = "::error::" + msg.replace("\n", " ")[:900]
    try:
        sys.__stdout__.write(line + "\n"); sys.__stdout__.flush()
    except Exception:
        pass
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(line + "\n\n")
def pytest_runtest_logreport(report):
    if report.failed:
        _ann(f"{report.nodeid} :: {report.longreprtext[-500:]}")
def pytest_collectreport(report):
    if report.failed:
        _ann(f"COLLECT {report.nodeid} :: {report.longreprtext[-500:]}")
def pytest_sessionfinish(session, exitstatus):
    _ann(f"SESSION exit={exitstatus} collected={session.testscollected} failed={session.testsfailed}")
