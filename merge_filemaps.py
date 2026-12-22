#!/usr/bin/env python3
"""
Merge the per-job pred_input_filemap_<suffix>.json files written by apply_training.py
(when run with filemap_suffix) into a single pred_input_filemap.json.

Usage:
  python merge_filemaps.py <predictions_dir> [--jobs jobs_<sample_alias>.txt] [--remove-parts]

  <predictions_dir> : .../mlruns/<experiment_id>/<run_id>/artifacts/predictions/<sample_alias>
  --jobs            : job list written by submit_condor_jobs_apply.sh; reports files with no filemap entry
  --remove-parts    : delete the per-job json files after a successful merge

An existing pred_input_filemap.json in the directory is kept and updated (entries from the
per-job files take precedence).
"""
import os
import sys
import json
import glob
import argparse

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument('predictions_dir')
parser.add_argument('--jobs', default=None)
parser.add_argument('--remove-parts', action='store_true')
args = parser.parse_args()

pred_dir = os.path.abspath(args.predictions_dir)
merged_name = os.path.join(pred_dir, 'pred_input_filemap.json')
parts = sorted(glob.glob(os.path.join(pred_dir, 'pred_input_filemap_*.json')))
if not parts:
    sys.exit(f'No pred_input_filemap_*.json files found in {pred_dir}')

merged = {}
if os.path.exists(merged_name):
    with open(merged_name) as f:
        merged = json.load(f)
    print(f'Existing {merged_name}: {len(merged)} entries')

bad = []
for p in parts:
    try:
        with open(p) as f:
            merged.update(json.load(f))
    except (json.JSONDecodeError, OSError) as e:
        bad.append(p)
        print(f'WARNING: could not read {p}: {e}')

# warn about entries whose prediction file does not exist
missing_h5 = [k for k in merged if not os.path.exists(k)]
for k in missing_h5:
    print(f'WARNING: prediction file listed but not found: {k}')

# compare with the submitted job list
if args.jobs:
    with open(args.jobs) as f:
        expected = {line.split()[1] for line in f if line.strip()}
    done = {os.path.basename(k)[:-len('_pred.h5')] for k in merged}
    missing_jobs = sorted(expected - done)
    print(f'Jobs: {len(expected)} submitted, {len(expected & done)} in filemap, {len(missing_jobs)} missing')
    for m in missing_jobs:
        print(f'  missing: {m}')

with open(merged_name, 'w') as f:
    json.dump(merged, f, indent=4)
print(f'Merged {len(parts) - len(bad)} part file(s) -> {merged_name} ({len(merged)} entries)')

if args.remove_parts:
    if bad:
        print('Not removing part files: some could not be read.')
    else:
        for p in parts:
            os.remove(p)
        print(f'Removed {len(parts)} part file(s).')
