#!/bin/bash

# python apply_training.py \
# path_to_mlflow=../Training/python/distautag/mlruns \
# experiment_id=448960661785372737 \
# run_id=e66f0ff0a544420d8d4c25b98018df75 \
# path_to_input_dir=/eos/cms/store/user/fiorendi/displacedTaus/tauMLtools/input_ntuples_from_fnal/SMS-TStauStau_MStau-300_ctau-100mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/puppi_v3_Stau_300_100mm \
# input_filename=eventTuple_3 \
# sample_alias=Stau_300_100mm

# Usage: run_job_applytraining.sh <experiment_id> <run_id> <input_dir> <input_filename> <sample_alias> <prefix>
#   input_dir      : directory of the input file, without redirector (e.g. /store/group/... or /eos/cms/...)
#   input_filename : file name without .root (e.g. eventTuple_3)
#   prefix         : xrootd prefix (e.g. root://cmseos.fnal.gov/) -> file is copied to the worker first
#                    "none"                                      -> file is read directly from input_dir

# Check for the required arguments
if [ $# -lt 6 ]; then
  echo "Usage: $0 <experiment_id> <run_id> <input_dir> <input_filename> <sample_alias> <prefix>"
  exit 1
fi

experiment_id=$1
run_id=$2
input_dir=$3
input_filename=$4
sample_alias=$5
prefix=$6


echo "Received arguments: $@"
echo "experiment_id: $experiment_id"
echo "run_id: $run_id"
echo "input_dir: $input_dir"
echo "input_filename: $input_filename"
echo "sample_alias  : $sample_alias"
echo "prefix        : $prefix"


# Source the environment setup script
source /cvmfs/sft.cern.ch/lcg/views/LCG_105c/x86_64-el9-gcc12-opt/setup.sh
source /eos/cms/store/user/fiorendi/displacedTaus/venv_taumltools/bin/activate.sh

echo "initially in this directory : " $PWD
WORKDIR=$PWD

voms-proxy-info --all || { echo "Proxy is invalid"; exit 1; }

# sample_name=$(echo "$input_dir" | awk -F'/' '{print $6}')
# xrdcp root://cms-xrd-global.cern.ch/$input_dir $PWD/tmp/inputntuple_${sample_name}_${file_number}.root

JOBDIR=/afs/cern.ch/work/f/fiorendi/private/displacedTaus/test_mykyta_taumltools/TauMLTools/Evaluation/
pred_file="${JOBDIR}/../Training/python/distautag/mlruns/${experiment_id}/${run_id}/artifacts/predictions/${sample_alias}/${input_filename}_pred.h5"

# ---------- get the input file ----------
if [ "$prefix" != "none" ] && [ -n "$prefix" ]; then
  [[ "$prefix" != */ ]] && prefix="${prefix}/"
  remote_file="${prefix}${input_dir}/${input_filename}.root"
  local_dir="${WORKDIR}/inputs"
  mkdir -p "$local_dir"

  echo "Copying ${remote_file} -> ${local_dir}/"
  copied=0
  for attempt in 1 2 3; do
    if xrdcp --force --nopbar "$remote_file" "${local_dir}/${input_filename}.root"; then
      copied=1
      break
    fi
    echo "xrdcp attempt $attempt failed, retrying in 30 s..."
    sleep 30
  done
  if [ $copied -eq 0 ] || [ ! -s "${local_dir}/${input_filename}.root" ]; then
    echo "failed: could not copy ${remote_file}"
    rm -rf "$local_dir"
    exit 1
  fi
  ls -lh "${local_dir}/${input_filename}.root"
  path_to_input_dir="$local_dir"
  input_origin="$remote_file"
else
  path_to_input_dir="$input_dir"
  input_origin="${input_dir}/${input_filename}.root"
fi

# ----------------------------

cd $JOBDIR
echo "Currently in this directory : " $PWD


touch "${WORKDIR}/.start_marker"

# hydra.run.dir: keep each job's hydra output (and the intermediate .h5) in the job's own
# scratch dir, so that jobs starting in the same second don't share outputs/<date>/<time>/
python apply_training.py \
  path_to_mlflow=../Training/python/distautag/mlruns \
  experiment_id="$experiment_id" \
  run_id="$run_id" \
  path_to_input_dir="$path_to_input_dir" \
  input_filename="$input_filename" \
  sample_alias="$sample_alias" \
  ++filemap_suffix="$input_filename" \
  ++input_origin="$input_origin" \
  hydra.run.dir="${WORKDIR}/hydra_${input_filename}"
status=$?

# remove the local input copy: otherwise condor would transfer it back with the job output
rm -rf "${WORKDIR}/inputs"


# Run the command with the passed arguments
# input_file_var="eventTuple_${file_number}"
# 
# python apply_training.py \
#   path_to_mlflow=../Training/python/distautag/mlruns \
#   experiment_id="$experiment_id" \
#   run_id="$run_id" \
#   path_to_input_dir="$input_dir" \
#   input_filename="$input_file_var" \
#   sample_alias="$sample_alias"
# 
if [ $status -ne 0 ]; then
  echo "failed: apply_training.py exit code $status"
  exit 1
fi
if [ ! -f "$pred_file" ] || [ ! "$pred_file" -nt "${WORKDIR}/.start_marker" ]; then
  echo "failed: prediction file not (re)written: $pred_file"
  exit 1
fi

echo "completed successfully"
ls -lh "$pred_file"
echo "Done!"


# Copy the output to EOS
#echo "Copying the output to EOS..."
#xrdcp -f "$output_with_process" root://eosuser.cern.ch//eos/user/p/ppalit2/Exotic/displacetauml/spectrum_ntuples/
#xrdcp -f "$output_entries_with_process" root://eosuser.cern.ch//eos/user/p/ppalit2/Exotic/displacetauml/spectrum_ntuples/

# Clean up (optional)
# echo "Cleaning up local input files..."
#rm -f "$output_with_process" "$output_entries_with_process"
# rm -f ${WORKDIR}/inputntuple_${sample_name}_${file_number}.root

