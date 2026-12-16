#!/usr/bin/env bash
# Reads the request of a paid run from the label that started it, and writes it as the outputs of
# the step: the config file, the name of the run, the identifier of the baseline or nothing, and
# the name of the artifact. It runs from the root of the checkout, before anything is installed,
# and receives no secret (specs/004-exp-more-passages/contracts/workflow.md). For a depth check
# it writes the kind "depth", the name and the name of the artifact instead
# (specs/006-exp-hybrid-search/contracts/workflow.md); for the build of a calibration set and for
# a judging, the outputs of their kinds (specs/009-judge-and-calibration/contracts/workflow.md).
#
#   LABEL=run:<name> BRANCH=<branch> bash .github/scripts/read-run-request.sh
#
# - "run:baseline": the fixed request of spec 3, the run of evals/configs/baseline-001.json named
#   "baseline", naming no baseline; no file is read. Its artifact is "baseline-run".
# - "run:<name>", any other name of a run: the entry <name> of specs/<branch>/runs.json, with its
#   config evals/configs/<config>.json and, when the entry says "baseline": true, the current
#   baseline of evals/baseline.json. Its artifact is "run-<name>". An entry has
#   the kind "run" when it says "kind": "run" or names no kind.
# - "run:<name>" whose entry has "kind": "depth": a depth check named <name>. The entry has no
#   config and no baseline; the question set and the index are fixed in the workflow. The outputs
#   are the kind "depth", the name and the artifact "depth-<name>"; no config and no baseline.
# - "run:<name>" whose entry has "kind": "calibration": the build of the calibration set <name>,
#   free. The entry has exactly the fields kind, name, question_set, size and seed: question_set
#   a name, size an even whole number from 2, seed a whole number from 0. The outputs are the kind
#   "calibration", the name, question_set, size, seed and the artifact "calibration-<name>". No
#   line of PROJECT.md is read: the line "- Calibration set:" is added only after the build.
# - "run:<name>" whose entry has "kind": "judging": a judging named <name> of the run that the
#   entry names, on the calibration set that the line "- Calibration set:" of PROJECT.md names.
#   The entry has the fields kind, name, judge_config and run, and may have other_than_baseline
#   (issue #38): judge_config a name, and evals/judges/<judge_config>.json exists; run a run
#   identifier with a record evals/runs/<run>/run.json; other_than_baseline only true. The run
#   is the current baseline of evals/baseline.json, unless other_than_baseline is true, the
#   owner's explicit choice to judge another run. evals/baseline.json names exactly one current
#   baseline, and PROJECT.md has exactly one line "- Calibration set:" of the form of AC-016 of
#   spec 009. The outputs are the kind "judging", the name, the judge config
#   evals/judges/<judge_config>.json and the artifact "judging-<name>"; the judging step reads
#   run and other_than_baseline from the entry.
#
# Anything else fails with an error that names the label, and no output is written. The outputs
# are written only when every check passed. Without GITHUB_OUTPUT they are printed instead.
#
# The titles of the annotations (specs/009-judge-and-calibration/contracts/workflow.md, "The free
# build needs no key"): a refusal is titled "run label: not made", since the kind of the request
# is not known yet; the notice of the kind "calibration" is titled "calibration set", of the kind
# "judging" "judging", and of the kinds "run" and "depth" "paid run". This script never reads
# whether the provider key is set: the workflow confirms that in a step of its own, for every
# kind but "calibration".

set -euo pipefail

output="${GITHUB_OUTPUT:-/dev/stdout}"

refuse() {
  echo "::error title=run label: not made::The label ${LABEL} starts no run: $1 Nothing was installed or spent."
  exit 1
}

# A name of a run: lower-case letters, digits and single hyphens, starting and ending with a
# letter or a digit, at most 40 characters (specs/002-evaluation-harness/data-model.md).
name_form='^[a-z0-9]+(-[a-z0-9]+)*$'
is_a_name() {
  [[ "$1" =~ ${name_form} ]] && [ "${#1}" -le 40 ]
}

# Sets "baseline" to the current baseline of evals/baseline.json: the one entry whose "replaced"
# is null, which is the last entry (src/wixqa_rag/baselines.py gives the whole form of the file;
# "python -m wixqa_rag baseline check" checks it and its agreement with PROJECT.md in "checks").
# Refuses when the file is missing or not JSON, when it has not exactly one such entry, when that
# entry is not the last, or when its run is not a run identifier. It is called directly, never
# inside $( ), so that a refusal is printed and ends the script.
read_baseline_file() {
  local file="evals/baseline.json"
  [ -f "${file}" ] || refuse "${file} does not exist."
  jq --exit-status '
    type == "object" and (.baselines | type == "array" and length >= 1)
    and ([.baselines[] | select(.replaced == null)] | length == 1)
    and (.baselines[-1].replaced == null)
  ' "${file}" > /dev/null 2>&1 \
    || refuse "${file} does not name exactly one current baseline, as its last entry with \"replaced\": null."
  baseline="$(jq --raw-output '.baselines[-1].run' "${file}")"
  [[ "${baseline}" =~ ^[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(-[a-z0-9]+)*$ ]] \
    || refuse "the current baseline of ${file} is not a run identifier."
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
  # kind "depth" with a config or a baseline, is not of the form. Spec 009's contracts/workflow.md
  # adds the kinds "calibration", with exactly the fields kind, name, question_set, size and seed
  # (size an even whole number from 2, seed a whole number from 0), and "judging", with the
  # fields kind, name and judge_config, and since issue #38 run and, optionally,
  # other_than_baseline: each is checked below, so that a missing run has a reason of its own.
  # Spec 021 (specs/021-baseline-held-out/spec.md, FR-001) adds to an entry of kind "run" the
  # optional field question_set, a string, checked below.
  jq --exit-status '
    type == "object" and (keys == ["runs"]) and (.runs | type == "array")
    and all(.runs[]; type == "object" and (.name | type == "string")
      and (
        ((((keys - ["question_set"]) == ["baseline", "config", "name"])
            or ((keys - ["question_set"]) == ["baseline", "config", "kind", "name"] and .kind == "run"))
          and (.config | type == "string") and (.baseline | type == "boolean")
          and ((has("question_set") | not) or (.question_set | type == "string")))
        or (keys == ["kind", "name"] and .kind == "depth")
        or (keys == ["kind", "name", "question_set", "seed", "size"] and .kind == "calibration"
          and (.question_set | type == "string")
          and (.size | type == "number" and . == floor and . >= 2 and . % 2 == 0)
          and (.seed | type == "number" and . == floor and . >= 0))
        or ((keys - ["budget_usd", "other_than_baseline", "run"]) == ["judge_config", "kind", "name"]
          and .kind == "judging" and (.judge_config | type == "string"))
      ))
    and ([.runs[].name] | length == (unique | length))
    and all(.runs[]; .name != "baseline")
  ' "${requests}" > /dev/null 2>&1 \
    || refuse "${requests} does not have the form of a request file (specs/004-exp-more-passages/data-model.md, specs/006-exp-hybrid-search/data-model.md and specs/009-judge-and-calibration/contracts/workflow.md)."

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

  if [ "${kind}" = "calibration" ]; then
    entry() {
      jq --raw-output --arg name "${name}" ".runs[] | select(.name == \$name) | .$1" "${requests}"
    }
    question_set="$(entry question_set)"
    is_a_name "${question_set}" \
      || refuse "the question set \"${question_set}\" of the entry ${name} is not a name of a question set."
    # The numbers as jq prints them: only digits, with no sign, fraction or exponent.
    size="$(entry size)"
    [[ "${size}" =~ ^[1-9][0-9]{0,8}$ ]] && [ "$(( size % 2 ))" -eq 0 ] \
      || refuse "the size ${size} of the entry ${name} is not an even whole number from 2."
    seed="$(entry seed)"
    [[ "${seed}" =~ ^(0|[1-9][0-9]{0,17})$ ]] \
      || refuse "the seed ${seed} of the entry ${name} is not a whole number from 0."
    artifact="calibration-${name}"
    {
      echo "kind=calibration"
      echo "name=${name}"
      echo "question_set=${question_set}"
      echo "size=${size}"
      echo "seed=${seed}"
      echo "artifact=${artifact}"
    } >> "${output}"
    echo "::notice title=calibration set::label ${LABEL}: calibration set ${name}, question set ${question_set}, size ${size}, seed ${seed}, artifact ${artifact}"
    exit 0
  fi

  if [ "${kind}" = "judging" ]; then
    judge_name="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .judge_config' "${requests}")"
    is_a_name "${judge_name}" \
      || refuse "the judge config \"${judge_name}\" of the entry ${name} is not a name of a judge config."
    judge_config="evals/judges/${judge_name}.json"
    [ -f "${judge_config}" ] || refuse "${judge_config}, the judge config of the entry ${name}, does not exist."
    # The run that is judged, named by the entry (issue #38), and the current baseline of
    # evals/baseline.json, which it must be unless the owner chose another run explicitly.
    run="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .run // ""' "${requests}")"
    [ -n "${run}" ] \
      || refuse "the field \"run\" of the entry ${name} is missing: a judging entry names the run it judges (issue #38)."
    [[ "${run}" =~ ^[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(-[a-z0-9]+)*$ ]] \
      || refuse "the run of the entry ${name} is not a run identifier."
    [ -f "evals/runs/${run}/run.json" ] \
      || refuse "the run ${run} of the entry ${name} has no record evals/runs/${run}/run.json."
    other="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | if has("other_than_baseline") then (.other_than_baseline | tojson) else "absent" end' "${requests}")"
    [ "${other}" = "absent" ] || [ "${other}" = "true" ] \
      || refuse "the field \"other_than_baseline\" of the entry ${name} is ${other}; it may only be true."
    read_baseline_file
    [ "${run}" = "${baseline}" ] || [ "${other}" = "true" ] \
      || refuse "the request judges ${run}, but the current baseline of evals/baseline.json is ${baseline}. To judge another run, the owner adds \"other_than_baseline\": true to the entry ${name}."
    # The calibration set, from exactly one line "- Calibration set:" of PROJECT.md, as AC-016 of
    # specs/009-judge-and-calibration/spec.md reads it.
    lines="$(grep --count '^- Calibration set: ' PROJECT.md || true)"
    [ "${lines}" = "1" ] || refuse "PROJECT.md holds ${lines} lines that start with \"- Calibration set: \", not one."
    calibration="$(sed -n 's/^- Calibration set: `\([^`]*\)`.*$/\1/p' PROJECT.md)"
    is_a_name "${calibration}" \
      || refuse "the line \"- Calibration set:\" of PROJECT.md does not have the form of AC-016 of specs/009-judge-and-calibration/spec.md."
    # The budget of the judging (specs/022-judge-correct-j-vs-k20, FR-010): optional, a number
    # above 0 and at most 2.00; passed to "judge make --budget-usd". Without it, the outputs of
    # before and the budget of "judge make" when none is given, 2.00.
    budget="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | if has("budget_usd") then (if (.budget_usd | type) == "number" and .budget_usd > 0 and .budget_usd <= 2 then "ok \(.budget_usd)" else "bad" end) else "absent" end' "${requests}")"
    [ "${budget}" != "bad" ] \
      || refuse "the field \"budget_usd\" of the entry ${name} is not a number above 0 and at most 2.00 (specs/022-judge-correct-j-vs-k20, FR-010)."
    artifact="judging-${name}"
    {
      echo "kind=judging"
      echo "name=${name}"
      echo "judge_config=${judge_config}"
      if [ "${budget}" != "absent" ]; then
        echo "budget_usd=${budget#ok }"
      fi
      echo "artifact=${artifact}"
    } >> "${output}"
    echo "::notice title=judging::label ${LABEL}: judging ${name} of the run ${run}, judge config ${judge_config}, artifact ${artifact}"
    exit 0
  fi

  config_name="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .config' "${requests}")"
  is_a_name "${config_name}" || refuse "the config \"${config_name}\" of the entry ${name} is not a name of a config."
  config="evals/configs/${config_name}.json"
  [ -f "${config}" ] || refuse "${config}, the config of the entry ${name}, does not exist."

  # The question set of the run (spec 021, FR-001): absent, the run is on golden-001 and no
  # output question_set is written, so that every earlier request gives what it gave. Present,
  # it is a name with a record evals/golden/<question_set>.json, and only golden-001 may go with
  # a baseline: an experiment run and its baseline are on the golden set (Principle III).
  wants_baseline="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .baseline' "${requests}")"
  question_set="$(jq --raw-output --arg name "${name}" '.runs[] | select(.name == $name) | .question_set // ""' "${requests}")"
  if [ -n "${question_set}" ]; then
    is_a_name "${question_set}" \
      || refuse "the question set \"${question_set}\" of the entry ${name} is not a name of a question set."
    [ -f "evals/golden/${question_set}.json" ] \
      || refuse "the question set ${question_set} of the entry ${name} has no record evals/golden/${question_set}.json."
    [ "${question_set}" = "golden-001" ] || [ "${wants_baseline}" != "true" ] \
      || refuse "the entry ${name} names a baseline on the question set ${question_set}; an experiment run and its baseline are on golden-001 (Principle III)."
  fi

  baseline=""
  if [ "${wants_baseline}" = "true" ]; then
    read_baseline_file
  fi
  artifact="run-${name}"
fi

{
  echo "config=${config}"
  echo "name=${name}"
  echo "baseline=${baseline}"
  if [ -n "${question_set:-}" ]; then
    echo "question_set=${question_set}"
  fi
  echo "artifact=${artifact}"
} >> "${output}"
echo "::notice title=paid run::label ${LABEL}: config ${config}, name ${name}, baseline ${baseline:-none}, question set ${question_set:-golden-001}, artifact ${artifact}"
