#!/bin/bash

# Check for the required arguments
if [ $# -lt 4 ]; then
  echo "Usage: $0 <input_dir> <output_file> <output_entries> <file_number>"
  exit 1
fi

input_dir=$1
output_file=$2
output_entries=$3
file_number=$4


echo "Received arguments: $@"
echo "input_dir: $input_dir"
echo "output: $output_file"
echo "output_entries: $output_entries"
echo "file_number is : $file_number"

output_with_process="${output_file}.${file_number}"
output_entries_with_process="${output_entries}.${file_number}"

# Source the environment setup script
echo "initially in this directory : " $PWD
WORKDIR=$PWD

voms-proxy-info --all || { echo "Proxy is invalid"; exit 1; }

sample_name=$(echo "$input_dir" | awk -F'/' '{print $9}')
echo "sample name : " $sample_name

xrdcp root://cms-xrd-global.cern.ch/$input_dir $PWD/tmp/inputntuple_${sample_name}_${file_number}.root
echo "xrdcp is done "

JOBDIR=/afs/cern.ch/work/f/fiorendi/private/displacedTaus/test_mykyta_taumltools/TauMLTools/
cd $JOBDIR
source ./env.sh cmssw

echo "Currently in this directory : " $PWD
chmod +x $PWD/Core/python/run_cxx.py

# Run the `run_cxx` command with the passed arguments
python $PWD/Core/python/run_cxx.py $PWD/Preprocessing/CreateSpectralHists.cxx \
  --output "$output_with_process" \
  --output_entries "$output_entries_with_process" \
  --input-dir "${WORKDIR}/tmp/inputntuple_${sample_name}_${file_number}.root" \
  --mode jet \
  --n-threads 11

# Check the exit status of the run
if [ $? -eq 0 ]; then
    echo "run_cxx completed successfully"
else
    echo "run_cxx failed"
    exit 1
fi

ls -ltrh $JOBDIR

# Clean up (optional)
echo "Cleaning up local input files..."
rm -f ${WORKDIR}/tmp/inputntuple_${sample_name}_${file_number}.root

echo "Done!"

