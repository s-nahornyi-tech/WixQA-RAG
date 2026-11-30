#!/usr/bin/env bash
# Reads the request of a paid run from the label that started it, and writes it as the outputs of
# the step: the config file, the name of the run, the identifier of the baseline or nothing, and
# the name of the artifact. It runs from the root of the checkout, before anything is installed,
# and receives no secret (specs/004-exp-more-passages/contracts/workflow.md). For a depth check
# it writes the kind "depth", the name and the name of the artifact instead
# (specs/006-exp-hybrid-search/contracts/workflow.md).
#
#   LABEL=run:<name> BRANCH=<branch> bash .github/scripts/read-run-request.sh
#
# - "run:baseline": the fixed request of spec 3, the run of evals/configs/baseline-001.json named
#   "baseline", naming no baseline; no file is read. Its artifact is "baseline-run".
# - "run:<name>", any other name of a run: the entry <name> of specs/<branch>/runs.json, with its
#   config evals/configs/<config>.json and, when the entry says "baseline": true, the run that
#   the line "- Baseline run:" of PROJECT.md names. Its artifact is "run-<name>". An entry has
#   the kind "run" when it says "kind": "run" or names no kind.
# - "run:<name>" whose entry has "kind": "depth": a depth check named <name>. The entry has no
#   config and no baseline; the question set and the index are fixed in the workflow. The outputs
#   are the kind "depth", the name and the artifact "depth-<name>"; no config and no baseline.
#
# Anything else fails with an error that names the label, and no output is written. The outputs
# are written only when every check passed. Without GITHUB_OUTPUT they are printed instead.

set -euo pipefail

output="${GITHUB_OUTPUT:-/dev/stdout}"

refuse() {
  echo "::error title=paid run: not made::The label ${LABEL} starts no run: $1 Nothing was installed or spent."
  exit 1
}

# A name of a run: lower-case letters, digits and single hyphens, starting and ending with a
# letter or a digit, at most 40 characters (specs/002-evaluation-harness/data-model.md).
name_form='^[a-z0-9]+(-[a-z0-9]+)*$'
is_a_name() {
  [[ "$1" =~ ${name_form} ]] && [ "${#1}" -le 40 ]
}

[[ "${LABEL}" == run:* ]] || refuse "it does not start with run:."
name="${LABEL#run:}"
is_a_name "${name}" || refuse "\"${name}\" is not a name of a run."

if [ "${name}" = "baseline" ]; then
  config="evals/configs/baseline-001.json"
  baseline=""
  artifact="baseline-run"
else
  # The branch is named like the directory of its spec (constitution, "Development Workflow").
  [[ "${BRANCH}" =~ ^[0-9]{3}-[a-z0-9]+(-[a-z0-9]+)*$ ]] \
    || refuse "the branch ${BRANCH} is not named like the directory of a spec."
  requests="specs/${BRANCH}/runs.json"
  [ -f "${requests}" ] || refuse "${requests} does not exist."

  # The form of data-model.md, "The request file runs.json": an object with the list "runs"
  # only; each entry has exactly the fields name, config and baseline, of their types; no name
  # twice, and no entry named "baseline". Spec 006's data-model.md, "The request file runs.json,
  # kind depth", adds the optional field kind: an entry of kind "run" may also say "kind": "run";
  # an entry of kind "depth" has exactly the fields kind and name. Any other kind, and an entry of
  # kind "depth" with a config or a baseline, is not of the form.
  jq --exit-status '
    type == "object" and (keys == ["runs"]) and (.runs | type == "array")
    and all(.runs[]; type == "object" and (.name | type == "string")
      and (
        (((keys == ["baseline", "config", "name"])
            or (keys == ["baseline", "config", "kind", "name"] and .kind == "run"))
          and (.config | type == "string") and (.baseline | type == "boolean"))
        or (keys == ["kind", "name"] and .kind == "depth")
      ))
    and ([.runs[].name] | length == (unique | length))
    and all(.runs[]; .name != "baseline")
  ' "${requests}" > /dev/null 2>&1 \
    || refuse "${requests} does not have the form of a request file (specs/004-exp-more-passages/data-model.md and specs/006-exp-hybrid-search/data-model.md)."

  entries="$(jq --arg name "${name}" '[.runs[] | select(.name == $name)] | length' "${requests}")"
  [ "${entries}" = "1" ] || refuse "${requests} has no entry named ${name}."

  kind="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .kind // "run"' "${requests}")"
  if [ "${kind}" = "depth" ]; then
    artifact="depth-${name}"
    {
      echo "kind=depth"
      echo "name=${name}"
      echo "artifact=${artifact}"
    } >> "${output}"
    echo "::notice title=paid run::label ${LABEL}: depth check, name ${name}, artifact ${artifact}"
    exit 0
  fi

  config_name="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .config' "${requests}")"
  is_a_name "${config_name}" || refuse "the config \"${config_name}\" of the entry ${name} is not a name of a config."
  config="evals/configs/${config_name}.json"
  [ -f "${config}" ] || refuse "${config}, the config of the entry ${name}, does not exist."

  baseline=""
  if [ "$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .baseline' "${requests}")" = "true" ]; then
    # The expression of AC-034 of specs/003-end-to-end-skeleton/spec.md, on exactly one line.
    lines="$(grep --count '^- Baseline run: ' PROJECT.md || true)"
    [ "${lines}" = "1" ] || refuse "PROJECT.md holds ${lines} lines that start with \"- Baseline run: \", not one."
    baseline="$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md)"
    [[ "${baseline}" =~ ^[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(-[a-z0-9]+)*$ ]] \
      || refuse "the line \"- Baseline run:\" of PROJECT.md does not have the form of spec 3, FR-026."
  fi
  artifact="run-${name}"
fi

{
  echo "config=${config}"
  echo "name=${name}"
  echo "baseline=${baseline}"
  echo "artifact=${artifact}"
} >> "${output}"
echo "::notice title=paid run::label ${LABEL}: config ${config}, name ${name}, baseline ${baseline:-none}, artifact ${artifact}"
