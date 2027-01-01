import os
def pytest_runtest_logreport(report):
    if report.failed:
        msg = f"::error::{report.nodeid} :: {report.longreprtext[-350:]}".replace("\n", " ")
        os.write(1, (msg + "\n").encode())
