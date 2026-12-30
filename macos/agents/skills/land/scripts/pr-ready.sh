#!/bin/bash
# Check pull requests against the merge rules: clean CI, and no unaddressed reviews.
# Usage: pr-ready.sh [pr-number ...]
# With no arguments, checks every open PR in the current stack, or this branch's PR.
# Exit codes: 0 all ready, 1 something is not ready, 2 could not check.
set -uo pipefail
die() { echo "pr-ready: $*" >&2; exit 2; }
command -v jq >/dev/null || die "jq is not installed"

repo=$(gh repo view --json nameWithOwner -q .nameWithOwner) || die "not in a GitHub repository"
prs=("$@")
if [ ${#prs[@]} -eq 0 ]; then
  found=$(gh stack view --json 2>/dev/null | jq -r '.branches[] | select(.pr.state == "OPEN") | .pr.number' 2>/dev/null)
  [ -n "$found" ] || found=$(gh pr view --json number -q .number) || die "no pull request found for this branch"
  while IFS= read -r n; do prs+=("$n"); done <<<"$found"
fi

# Only checks use pageInfo so gh follows that cursor. Count review threads separately.
# shellcheck disable=SC2016  # GraphQL variables, not shell ones
query='query($owner:String!,$name:String!,$pr:Int!,$endCursor:String){repository(owner:$owner,name:$name){pullRequest(number:$pr){
  title state isDraft mergeable reviewDecision headRefOid
  commits(last:1){nodes{commit{statusCheckRollup{state contexts(first:100,after:$endCursor){pageInfo{hasNextPage endCursor} nodes{__typename
    ... on CheckRun{name status conclusion} ... on StatusContext{context state}}}}}}}
  reviewThreads(first:100){totalCount nodes{isResolved path line comments(first:1){nodes{author{login} bodyText}}}}
  reviews(last:100){totalCount nodes{author{login} state bodyText}}
  comments(last:100){totalCount nodes{author{login} bodyText}}
}}}'

# shellcheck disable=SC2016
report='def short: gsub("\\s+";" ") | .[0:140];
  def full: gsub("\\s+";" ");
  map(.data.repository.pullRequest)
  | .[-1] as $p
  | if any(.[]; .headRefOid == null or .headRefOid != $p.headRefOid)
    then error("PR head changed or missing during pagination; check again") else . end
  | map(.commits.nodes[0].commit.statusCheckRollup) as $pages
  | $pages[-1] as $ci
  | if $ci != null and ($ci.contexts.pageInfo.hasNextPage != false or
        any($pages[]; (.contexts.nodes | type) != "array"))
    then error("incomplete CI results; check again") else . end
  | [ (if $p.state != "OPEN" then "PR is \($p.state|ascii_downcase)" else empty end),
      (if $p.isDraft then "PR is a draft" else empty end),
      (if $p.state != "OPEN" then empty elif $p.mergeable == "CONFLICTING" then "has merge conflicts"
       elif $p.mergeable == "UNKNOWN" then "GitHub is still working out whether it can merge; run this again" else empty end),
      (if $p.reviewDecision == "CHANGES_REQUESTED" then "a reviewer requested changes"
       elif $p.reviewDecision == "REVIEW_REQUIRED" then "a required review is missing" else empty end),
      (if $ci == null then "no CI checks found"
       elif $ci.state != "SUCCESS" then "CI is \($ci.state|ascii_downcase)" else empty end),
      ($pages[].contexts.nodes[]? | if .__typename == "CheckRun"
         then select(.status != "COMPLETED" or (.conclusion | IN("SUCCESS","NEUTRAL","SKIPPED") | not)) | "check: \(.name) (\(.conclusion // .status | ascii_downcase))"
         else select(.state != "SUCCESS") | "check: \(.context) (\(.state|ascii_downcase))" end),
      ($p.reviewThreads.nodes[] | select(.isResolved | not)
         | "open thread: \(.path):\(.line // "outdated") \(.comments.nodes[0].author.login // "unknown"): \(.comments.nodes[0].bodyText // "" | short)"),
      (if $p.reviewThreads.totalCount > ($p.reviewThreads.nodes | length) then "over 100 review threads; check the rest by hand" else empty end)
    ] as $problems
  | [ ($p.reviews.nodes[] | select(.bodyText != "") | "\(.state|ascii_downcase|gsub("_";" ")) review by \(.author.login // "unknown"): \(.bodyText|full)"),
      ($p.comments.nodes[] | "comment by \(.author.login // "unknown"): \(.bodyText|full)"),
      (if $p.comments.totalCount > 100 then "only the latest 100 comments are shown; read the rest on GitHub" else empty end),
      (if $p.reviews.totalCount > 100 then "only the latest 100 reviews are shown; read the rest on GitHub" else empty end) ] as $read
  | {ready: ($problems|length == 0), text: ([$p.title, "  commit \($p.headRefOid)"] + ($problems|map("  - " + .))
      + (if ($read|length) > 0 then ["  Read these; GitHub cannot tell if they were addressed:"] + ($read|map("  * " + .)) else [] end) | join("\n"))}'

status=0
for pr in "${prs[@]}"; do
  [[ $pr =~ ^[0-9]+$ ]] || die "not a PR number: $pr"
  data=$(gh api graphql --paginate --slurp -f query="$query" -f owner="${repo%/*}" -f name="${repo#*/}" -F pr="$pr") || die "could not read PR #$pr"
  out=$(jq -ce "$report" <<<"$data") || die "could not interpret PR #$pr"
  if [ "$(jq -r .ready <<<"$out")" = true ]; then label=READY; else label="NOT READY"; status=1; fi
  echo "$label  #$pr $(jq -r .text <<<"$out")"
done
exit $status
