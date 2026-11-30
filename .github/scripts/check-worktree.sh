#!/usr/bin/env bash
# Fails when a file of the checkout was added or changed, outside the folders that Git ignores.
#
# The workflows run this after the tests: a test must never leave a file in the repository,
# and least of all under evals/ (specs/001-corpus-and-audit/research.md, section 4).
#
#   bash .github/scripts/check-worktree.sh
#   bash .github/scripts/check-worktree.sh --allow-new-build-record
#   bash .github/scripts/check-worktree.sh --allow-new-question-sets
#   bash .github/scripts/check-worktree.sh --allow-new-build-record --allow-new-question-sets
#   bash .github/scripts/check-worktree.sh --allow-new-run-record
#   bash .github/scripts/check-worktree.sh --allow-new-depth-record
#
# With --allow-new-build-record one kind of file may appear: a new evals/indexes/<index>/build.json,
# the build record of an index that this run built from the pinned dataset. A build record that
# existed before and was changed is still reported.
#
# With --allow-new-question-sets new files evals/golden/<version>.json may appear: the records of
# question sets that this run produced from the pinned dataset. The version has the form of an
# index identifier and at most 40 characters. A file under evals/golden/ that existed before and
# was changed is still reported, and so is a new file there with any other name.
#
# With --allow-new-run-record the files run.json, results.jsonl and summary.json of one new
# directory evals/runs/<run id>/ may appear: the record of the run that this workflow run made.
# The name of the directory is a run identifier: the start time as <YYYYMMDD>T<HHMMSS>Z, a
# hyphen, and a name of lower-case letters, digits and single hyphens with at most 40 characters.
# Still reported: a changed file of a record that existed, a new file in the directory of a
# record that existed, any other new file under evals/runs/, and, when new files of more than
# one such directory appear, all of them.
#
# With --allow-new-depth-record the files depth.json, places.jsonl and summary.json of one new
# directory evals/diagnostics/<id>/ may appear: the result of the depth check that this workflow
# run made (specs/006-exp-hybrid-search/contracts/workflow.md). The identifier has the form of a
# run identifier, and the same things are still reported as for a run record, under
# evals/diagnostics/.
#
# The switches can be given together, in any order.
#
# Exit codes: 0 nothing unexpected, 1 a file was added or changed, 2 wrong arguments.

set -euo pipefail

allow_new_build_record=false
allow_new_question_sets=false
allow_new_run_record=false
allow_new_depth_record=false
for argument in "$@"; do
  case "${argument}" in
    --allow-new-build-record) allow_new_build_record=true ;;
    --allow-new-question-sets) allow_new_question_sets=true ;;
    --allow-new-run-record) allow_new_run_record=true ;;
    --allow-new-depth-record) allow_new_depth_record=true ;;
    *)
      echo "usage: check-worktree.sh [--allow-new-build-record] [--allow-new-question-sets]" \
        "[--allow-new-run-record] [--allow-new-depth-record]" >&2
      exit 2
      ;;
  esac
done

# The identifier of an index: lower-case letters, digits and single hyphens.
new_build_record='^\?\? (evals/indexes/[a-z0-9]+(-[a-z0-9]+)*/build\.json)$'
# The version of a question set has the same form, and at most 40 characters.
new_question_set='^\?\? (evals/golden/([a-z0-9]+(-[a-z0-9]+)*)\.json)$'
# A file of a run record, in a directory named by a run identifier; the name has at most 40
# characters.
new_run_record_file='^\?\? (evals/runs/([0-9]{8}T[0-9]{6}Z-([a-z0-9]+(-[a-z0-9]+)*))/(run\.json|results\.jsonl|summary\.json))$'
# A file of the result of a depth check, in a directory named by an identifier of the same form.
new_depth_record_file='^\?\? (evals/diagnostics/([0-9]{8}T[0-9]{6}Z-([a-z0-9]+(-[a-z0-9]+)*))/(depth\.json|places\.jsonl|summary\.json))$'

changes="$(git status --porcelain --untracked-files=all)"

unexpected=""
allowed_build_record=""
allowed_question_sets=""
# The lines of new run-record files, and the directories they are in, one per line.
run_record_lines=""
run_record_directories=""
depth_record_lines=""
depth_record_directories=""
while IFS= read -r line; do
  [ -n "${line}" ] || continue
  if [ "${allow_new_build_record}" = true ] && [[ "${line}" =~ ${new_build_record} ]]; then
    echo "::notice title=new build record::${BASH_REMATCH[1]} is new: this run built that index."
    allowed_build_record="yes"
    continue
  fi
  if [ "${allow_new_question_sets}" = true ] && [[ "${line}" =~ ${new_question_set} ]] \
    && [ "${#BASH_REMATCH[2]}" -le 40 ]; then
    echo "::notice title=new question set::${BASH_REMATCH[1]} is new: this run produced that question set."
    allowed_question_sets="yes"
    continue
  fi
  # Whether these files are allowed is decided after the loop, when every line was read.
  if [ "${allow_new_run_record}" = true ] && [[ "${line}" =~ ${new_run_record_file} ]] \
    && [ "${#BASH_REMATCH[3]}" -le 40 ]; then
    run_record_lines+="${line}"$'\n'
    run_record_directories+="evals/runs/${BASH_REMATCH[2]}"$'\n'
    continue
  fi
  if [ "${allow_new_depth_record}" = true ] && [[ "${line}" =~ ${new_depth_record_file} ]] \
    && [ "${#BASH_REMATCH[3]}" -le 40 ]; then
    depth_record_lines+="${line}"$'\n'
    depth_record_directories+="evals/diagnostics/${BASH_REMATCH[2]}"$'\n'
    continue
  fi
  unexpected+="${line}"$'\n'
done <<< "${changes}"

# The new files of a run record are allowed only when all of them are in one directory and Git
# tracks no file of that directory: the record is new as a whole.
allowed_run_record=""
if [ -n "${run_record_lines}" ]; then
  directories="$(sort --unique <<< "${run_record_directories%$'\n'}")"
  if [ "$(wc -l <<< "${directories}")" -eq 1 ] \
    && [ -z "$(git ls-files -- "${directories}/")" ]; then
    echo "::notice title=new run record::${directories}/ is new: this run made that run."
    allowed_run_record="yes"
  else
    unexpected+="${run_record_lines}"
  fi
fi

# The same for the files of the result of a depth check.
allowed_depth_record=""
if [ -n "${depth_record_lines}" ]; then
  directories="$(sort --unique <<< "${depth_record_directories%$'\n'}")"
  if [ "$(wc -l <<< "${directories}")" -eq 1 ] \
    && [ -z "$(git ls-files -- "${directories}/")" ]; then
    echo "::notice title=new depth check::${directories}/ is new: this run made that depth check."
    allowed_depth_record="yes"
  else
    unexpected+="${depth_record_lines}"
  fi
fi

if [ -z "${unexpected}" ]; then
  allowed=()
  [ -z "${allowed_build_record}" ] || allowed+=("the new build record")
  [ -z "${allowed_question_sets}" ] || allowed+=("the new question sets")
  [ -z "${allowed_run_record}" ] || allowed+=("the new run record")
  [ -z "${allowed_depth_record}" ] || allowed+=("the new result of a depth check")
  case "${#allowed[@]}" in
    0) echo "No file was added or changed outside the ignored folders." ;;
    1) echo "Apart from ${allowed[0]}, no file was added or changed outside the ignored folders." ;;
    2) echo "Apart from ${allowed[0]} and ${allowed[1]}, no file was added or changed outside the ignored folders." ;;
    3) echo "Apart from ${allowed[0]}, ${allowed[1]} and ${allowed[2]}, no file was added or changed outside the ignored folders." ;;
    *) echo "Apart from ${allowed[0]}, ${allowed[1]}, ${allowed[2]} and ${allowed[3]}, no file was added or changed outside the ignored folders." ;;
  esac
  exit 0
fi

echo "Added or changed, as git status reports it:"
printf '%s' "${unexpected}"

# One annotation with the whole list; a line break inside a workflow command is written as %0A.
message="${unexpected%$'\n'}"
message="${message//'%'/%25}"
message="${message//$'\r'/%0D}"
message="${message//$'\n'/%0A}"
echo "::error title=files added or changed by the tests::${message}"
exit 1
