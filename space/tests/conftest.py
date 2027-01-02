_failures = []
def _record(report):
    if report.failed:
        _failures.append(f"{report.nodeid} :: {report.longreprtext[-700:]}")
def pytest_runtest_logreport(report):
    _record(report)
def pytest_collectreport(report):
    _record(report)
def pytest_terminal_summary(terminalreporter, exitstatus, config):
    for failure in _failures[:10]:
        terminalreporter.write_line("::error::" + failure.replace("\n", " ")[:900])
    terminalreporter.write_line(f"::error::SESSION exit={exitstatus} failures={len(_failures)}")
