#!/bin/bash

# Check if the correct number of arguments is passed
if [ $# -lt 3 ]; then
  echo "Usage: $0 <filelist.txt> <output_file> <output_entries>"
  exit 1
fi

# Assign arguments to variables
filelist=$1
output_file=$2
output_entries=$3

# Ensure the input filelist exists
if [ ! -f "$filelist" ]; then
  echo "Error: $filelist not found!"
  exit 1
fi

counter=0

# Read through each line of the filelist.txt and submit a condor job
while IFS= read -r input_dir || [ -n "$input_dir" ]; do

  # skip empty lines and comments
  [[ -z "$input_dir" || "$input_dir" =~ ^# ]] && continue

  ((counter++))

  # Extract the number from the input file name, e.g. eventTuple_13.root -> 13
  fname=$(basename "$input_dir")
  if [[ "$fname" =~ _([0-9]+)\.root$ ]]; then
    file_number=${BASH_REMATCH[1]}
  else
    echo "Warning: could not extract file number from '$fname', using counter $counter"
    file_number=$counter
  fi

  condor_submit condorjob_spectral_multi.jdl \
  -append "input_dir='${input_dir}'" \
  -append "output_file='${output_file}'" \
  -append "output_entries='${output_entries}'" \
  -append "file_number='${file_number}'"

  echo "Submitted job for input_dir: $input_dir with output: $output_file and output_entries: $output_entries, and file_number: $file_number"

done < "$filelist"

