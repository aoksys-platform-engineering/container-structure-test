#!/usr/bin/env bash
set -euo pipefail

sha="${1:?release commit required}"
deadline=$((SECONDS + 1800))
while (( SECONDS < deadline )); do
  checks="$(gh api --paginate "repos/$GH_REPO/commits/$sha/check-runs?per_page=100" | jq --slurp '.')"
  state="$(jq -r '
    [.[].check_runs[]] as $runs |
    ["Integration", "Security", "Bazel gate"] |
    map(. as $name | [$runs[] | select(.name == $name and .app.id == 15368)] | sort_by(.started_at) | last // null) |
    if any(.[]; . != null and .status == "completed" and .conclusion != "success")
    then "failed"
    elif all(.[]; . != null and .status == "completed" and .conclusion == "success")
    then "success"
    else "pending" end
  ' <<<"$checks")"
  case "$state" in
    success) echo "All required checks passed for $sha"; exit 0 ;;
    failed) echo "A required check failed for $sha" >&2; exit 1 ;;
    pending) echo "Waiting for required checks on $sha"; sleep 20 ;;
    *) echo "Unexpected check state: $state" >&2; exit 1 ;;
  esac
done
echo "Timed out waiting for required checks on $sha" >&2
exit 1
