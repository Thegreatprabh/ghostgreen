"""Executed in a fresh interpreter with a disposable working directory."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest


class Record(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.started = []
        self.passed = []
        self.assertions = []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.passed.append(test.id())
        super().addSuccess(test)

    def addFailure(self, test, err):
        if issubclass(err[0], AssertionError):
            self.assertions.append(test.id())
        super().addFailure(test, err)


def collect(paths):
    sys.path.insert(0, str(Path.cwd()))
    names, failures = [], []
    for filename in paths:
        name = ".".join(Path(filename).with_suffix("").parts)
        spec = importlib.util.spec_from_file_location(name, filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        suite = unittest.TestLoader().loadTestsFromModule(module)
        result = Record()
        suite.run(result)
        if not result.started:
            return {"problem": "empty"}
        if result.skipped or result.expectedFailures or result.unexpectedSuccesses:
            return {"problem": "skipped"}
        if (result.errors or len(result.assertions) != len(result.failures)
                or sorted(result.passed + result.assertions) != sorted(result.started)):
            return {"problem": "runtime"}
        names.extend(filename + "::" + n for n in result.started)
        failures.extend(filename + "::" + n for n in result.assertions)
    return {"names": names, "failures": failures}


if __name__ == "__main__":
    output = Path(sys.argv[1])
    try:
        data = collect(sys.argv[2:])
    except BaseException:
        data = {"problem": "load"}
    output.write_text(json.dumps(data), encoding="utf-8")
