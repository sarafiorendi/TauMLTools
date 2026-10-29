#!/usr/bin/env python3

import os
import subprocess
from pathlib import Path
import pdb

# Base directory containing the sample folders
BASE_DIR = Path("/eos/cms/store/user/fiorendi/displacedTaus/tauMLtools/spectrum_ntuples/v4/")
OUTPUT_DIR = BASE_DIR / "overall_ntuples"
# Folder where this script is located (where the filelists live)
SCRIPT_DIR = Path(__file__).resolve().parent

OUTPUT_DIR.mkdir(exist_ok=True)

entries_files = []
merged_files = []

base_path = Path(BASE_DIR)

for d in BASE_DIR.iterdir():
    if not d.is_dir():
        continue

    if d.name == "overall_ntuples":
        continue

    # Skip empty directories
    if not any(d.iterdir()):
        print (f'dir {d} is empty -> skipping')
        continue

    sample = d.name
    print(f"\nProcessing {sample}")

    # Build paths
    entries_pattern = d / f"{sample}_entries.txt.*"
    entries_final = d / f"{sample}_entries_final.txt"
    merged_output = f"{sample}_merged_entries_final.txt"

    # Derive filelist name from sample
    # Example: qcd_170_300 -> filelist_QCD_PT-170to300.txt
    parts = sample.split("_")
#     pdb.set_trace()
    if len(parts) >= 3 and parts[0].lower() == "qcd":
        pt_range = f"{parts[1]}to{parts[2]}"
        filelist = SCRIPT_DIR / f"filelist_QCD_PT-{pt_range}.txt"
        output_root_name = f"QCD_PT-{pt_range}_TuneCP5_13p6TeV_pythia8.root"
    elif len(parts) >= 3 and parts[0].lower() == "stau":
        m_ctau_range = f"{parts[1]}_{parts[2]}"
        filelist = SCRIPT_DIR / f"filelist_Stau_{m_ctau_range}.txt"
        output_root_name = f"SMS-TStauStau_MStau-{parts[1]}_ctau-{parts[2]}_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8.root"
    elif len(parts) >= 2 and parts[0].lower() == "qcd":
        pt_range = f"{parts[1]}"
        filelist = SCRIPT_DIR / f"filelist_QCD_{pt_range}.txt"
        output_root_name = f"QCD_{pt_range}_TuneCP5_13p6TeV_pythia8.root"
    else:
        print(f"Skipping {sample}: naming not recognized")
        continue

    if not filelist.exists():
        print(f"Missing filelist for {sample}: {filelist}")
        continue


    ## Command 1: concatenate entries
    cmd1 = f"cat {entries_pattern} > {entries_final}"
    subprocess.run(cmd1, shell=True, check=True)
    entries_files.append(str(entries_final))


    ## Command 2: merge files
    cmd2 = [
        "python3",
        "mergefiles_afterstep2condor.py",
        str(filelist),
        str(entries_final),
        merged_output,
    ]
    subprocess.run(cmd2, check=True)
    print ('will merge:', str(merged_output) )
    merged_files.append(str(merged_output))

    ## Command 3: add root files
    output_root = OUTPUT_DIR / f"{output_root_name}"
    root_pattern = d / "*.root.*"
    cmd3 = f"hadd -f {output_root} {root_pattern}"
    subprocess.run(cmd3, shell=True, check=True)


## Command 4: final txt files with samples
if merged_files:
    entries_str = " ".join(merged_files)
    cmd4 = f"cat {entries_str} | shuf - > filelist_mix.txt"
    subprocess.run(cmd4, shell=True, check=True)





print("Done.")
