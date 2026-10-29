#!/bin/bash
#
# Submit one condor job per input file for apply_training.py
#
# Usage:
#   ./submit_condor_jobs_apply.sh [--prefix <xrootd_prefix>] [--dry-run] <filelist.txt> <experiment_id> <run_id> <sample_alias>
#
# filelist.txt: one full path per line, WITHOUT redirector, e.g.
#   /store/group/lpcdisptau/displacedTaus/tauML/.../0000/eventTuple_1.root
#   /store/group/lpcdisptau/displacedTaus/tauML/.../0000/eventTuple_6.root
# Empty lines and lines starting with '#' are skipped. Gaps in the numbering are fine:
# one job is submitted per line, using the file name as it appears in the list.
#
# --prefix root://cmseos.fnal.gov/
#     each job copies <prefix><path> to the worker node with xrdcp and runs on the local copy
# no --prefix
#     the path is read directly, so it must be visible from the worker (e.g. /eos/cms/store/...)
# --dry-run
#     build and print the job list, but do not submit
#
# Example:
#   ./submit_condor_jobs_apply.sh --prefix root://cmseos.fnal.gov/ files_Stau_300_100mm_v4.txt \
#       448960661785372737 e66f0ff0a544420d8d4c25b98018df75 Stau_300_100mm_v4

usage() {
  sed -n '3,25p' "$0" | sed 's/^# \{0,1\}//'
}

# ---------- parse arguments ----------
prefix="none"
dry_run=0
positional=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --prefix)    prefix="$2"; shift 2 ;;
    --prefix=*)  prefix="${1#*=}"; shift ;;
    --dry-run)   dry_run=1; shift ;;
    -h|--help)   usage; exit 0 ;;
    -*)          echo "Unknown option: $1"; usage; exit 1 ;;
    *)           positional+=("$1"); shift ;;
  esac
done

if [ ${#positional[@]} -ne 4 ]; then
  usage
  exit 1
fi

filelist=${positional[0]}
experiment_id=${positional[1]}
run_id=${positional[2]}
sample_alias=${positional[3]}

if [ ! -f "$filelist" ]; then
  echo "Error: $filelist not found!"
  exit 1
fi

# make sure the prefix ends with '/', so that <prefix>/store/... -> root://host//store/...
if [ -z "$prefix" ]; then prefix="none"; fi
if [ "$prefix" != "none" ] && [[ "$prefix" != */ ]]; then
  prefix="${prefix}/"
fi

# the jdl passes $X509_USER_PROXY to the job: check it is set and valid
if [ -z "$X509_USER_PROXY" ] || [ ! -f "$X509_USER_PROXY" ]; then
  echo "Error: X509_USER_PROXY is not set or the file does not exist."
  echo "       Run e.g.: voms-proxy-init -voms cms --valid 168:00 --out \$HOME/x509up_u\$(id -u)"
  echo "                 export X509_USER_PROXY=\$HOME/x509up_u\$(id -u)"
  exit 1
fi
if ! voms-proxy-info -file "$X509_USER_PROXY" -exists -valid 24:00 >/dev/null 2>&1; then
  echo "Warning: proxy $X509_USER_PROXY is expired or valid for less than 24h"
fi

# ---------- build the job list: <input_dir> <input_filename (no .root)> ----------
joblist="jobs_${sample_alias}.txt"
: > "$joblist"

while IFS= read -r line || [ -n "$line" ]; do
  # trim leading/trailing whitespace
  line="${line#"${line%%[![:space:]]*}"}"
  line="${line%"${line##*[![:space:]]}"}"

  # skip empty lines and comments
  [[ -z "$line" || "$line" == \#* ]] && continue

  # if a redirector is still in the list, strip it (root://host//store/... -> /store/...)
  if [[ "$line" == *://* ]]; then
    rest="${line#*://}"
    line="/${rest#*/}"
    while [[ "$line" == //* ]]; do line="${line#/}"; done   # collapse leading '//' to '/'
  fi

  if [[ "$line" != *.root ]]; then
    echo "Warning: skipping '$line' (not a .root file)"
    continue
  fi

  echo "$(dirname "$line") $(basename "$line" .root)" >> "$joblist"
done < "$filelist"

n_jobs=$(wc -l < "$joblist")
if [ "$n_jobs" -eq 0 ]; then
  echo "Error: no input files found in $filelist"
  exit 1
fi

# outputs are named <input_filename>_pred.h5 inside predictions/<sample_alias>/:
# the same file name twice would overwrite each other
dups=$(awk '{print $2}' "$joblist" | sort | uniq -d)
if [ -n "$dups" ]; then
  echo "Error: duplicate file names in $filelist (their outputs would overwrite each other):"
  echo "$dups"
  exit 1
fi

echo "Prefix       : $prefix"
echo "Sample alias : $sample_alias"
echo "Jobs ($n_jobs), list written to $joblist:"
awk '{print "  " $2}' "$joblist"

if [ $dry_run -eq 1 ]; then
  echo "Dry run: nothing submitted."
  exit 0
fi

# ---------- submit ----------
mkdir -p log
counter=0
while read -r input_dir input_filename; do
  condor_submit condorjob_apply.jdl \
    -append "experiment_id='${experiment_id}'" \
    -append "run_id='${run_id}'" \
    -append "input_dir='${input_dir}'" \
    -append "input_filename='${input_filename}'" \
    -append "sample_alias='${sample_alias}'" \
    -append "prefix='${prefix}'" \
    > /dev/null \
  && { ((counter++)); echo "Submitted: ${input_filename}"; } \
  || echo "FAILED to submit: ${input_filename}"
done < "$joblist"

echo "Submitted $counter / $n_jobs jobs."