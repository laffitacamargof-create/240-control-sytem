import os
def _ann(msg):
    os.write(1, ("::error::" + msg.replace("\n", " ")[:900] + "\n").encode())
def pytest_runtest_logreport(report):
    if report.failed:
        _ann(f"{report.nodeid} :: {report.longreprtext[-500:]}")
def pytest_collectreport(report):
    if report.failed:
        _ann(f"COLLECT {report.nodeid} :: {report.longreprtext[-500:]}")
def pytest_sessionfinish(session, exitstatus):
    _ann(f"SESSION exit={exitstatus} collected={session.testscollected} failed={session.testsfailed}")
