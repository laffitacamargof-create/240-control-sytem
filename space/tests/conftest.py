def pytest_runtest_logreport(report):
    if report.failed:
        print(f"::error::{report.nodeid} {report.longreprtext[-400:]}")
