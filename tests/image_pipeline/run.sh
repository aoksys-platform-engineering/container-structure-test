#!/usr/bin/env bash
set -euo pipefail

binary="$(realpath "${1:?pass the path to the container-structure-test binary}")"
test_dir="$(cd "$(dirname "$0")" && pwd)"
image="cst-image-pipeline-test:$$"
success_report="$(mktemp)"
failure_report="$(mktemp)"
cleanup() {
  rm -f "$success_report" "$failure_report"
  if docker image inspect "$image" >/dev/null 2>&1; then
    docker image rm "$image" >/dev/null
  fi
}
trap cleanup EXIT

docker build --platform linux/amd64 -t "$image" "$test_dir"

"$binary" test --image "$image" --config "$test_dir/config.yaml" \
  --platform linux/amd64 -o text
"$binary" test --image "$image" --config "$test_dir/config.yaml" \
  --platform linux/amd64 -o junit --test-report "$success_report"

echo "Checking that a failing test returns status 1 and produces a JUnit report"
status=0
"$binary" test --image "$image" --config "$test_dir/failure.yaml" \
  --platform linux/amd64 -o junit --test-report "$failure_report" || status=$?
if [ "$status" -ne 1 ]; then
  echo "Expected a failing test to exit with status 1, got $status" >&2
  exit 1
fi

# The image pipeline moves the aggregate counts onto the JUnit testsuite.
for report in "$success_report" "$failure_report"; do
  sed -Ei 's/(<testsuites failures=")([[:digit:]]+)(" tests=")([[:digit:]]+)(.*)(<testsuite name="container-structure-test.test">)(.*)/<testsuites><testsuite name="container-structure-test.test" failures="\2" tests="\4" errors="">\7/' "$report"
done

python3 - "$success_report" "$failure_report" <<'PY'
import sys
import xml.etree.ElementTree as ET

for path, expected_failures, expected_names in (
    (sys.argv[1], 0, {
        "File Content Test: unprivileged user exists",
        "File Content Test: root has no login shell",
        "File Existence Test: Java home",
        "File Existence Test: Java executable",
        "File Existence Test: certificate directory",
        "File Existence Test: Java keystore",
        "File Existence Test: missing file",
        "Command Test: Java version on stderr",
        "Command Test: two users",
        "Metadata Test",
    }),
    (sys.argv[2], 1, {"File Existence Test: expected failure"}),
):
    root = ET.parse(path).getroot()
    suite = root.find("testsuite")
    if root.tag != "testsuites" or suite is None:
        raise SystemExit(f"{path}: missing JUnit suite")
    cases = suite.findall("testcase")
    names = {case.get("name") for case in cases}
    failures = sum(case.find("failure") is not None for case in cases)
    if (suite.get("name") != "container-structure-test.test"
            or suite.get("errors") != ""
            or suite.get("tests") != str(len(cases))
            or suite.get("failures") != str(expected_failures)
            or failures != expected_failures
            or names != expected_names
            or len(cases) != len(expected_names)):
        raise SystemExit(f"{path}: unexpected JUnit counts or test cases")
print("Image pipeline compatibility checks passed")
PY
