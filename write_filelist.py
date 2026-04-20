import os
import subprocess
import pdb, json, argparse
from pathlib import Path

parser = argparse.ArgumentParser(description="")
parser.add_argument(
	"--version",
	default='v0',
	required=False,
	help='If listing skimmed files, select which version of the inputs')
args = parser.parse_args()

# directory on EOS with input files
## to replace with v8 once available
BASE_DIRS = [
  f"/store/group/lpcdisptau/displacedTaus/tauML/Run3_2022EE/{args.version}/",
]

XROOTD_PREFIX = "root://cmsxrootd.fnal.gov/"
EOS_LOC = 'root://cmseos.fnal.gov'
# outdir = 'samples/' + custom_nano_v + '/' 
# outfolder = Path(f'{outdir}')
# if not outfolder.exists():
#     outfolder.mkdir(parents=True, exist_ok=True)
#     ## create init file to be able to import modules later
#     init_file = outfolder / "__init__.py"
#     init_file.touch(exist_ok=True)    
#     print(f"Folder '{outdir}' created.")

# patterns for grouping different processes
# GROUPS = {
#     "SMS-TStauStau": f"{outdir}fileset_signal.py",
#     "Stau"         : f"{outdir}fileset_signal.py",
# #     "Wto2Q"        : f"{outdir}fileset_Wto2Q.py",
# #     "WtoLNu"       : f"{outdir}fileset_WtoLNu.py",
#     "QCD_PT"       : f"{outdir}fileset_QCD.py",
# #     "DYJetsToLL"   : f"{outdir}fileset_DY.py",
# #     "TTto"         : f"{outdir}fileset_TT.py",
# #     "T"            : f"{outdir}fileset_singleT.py",  ## more on this later
# #     "JetMET"       : f"{outdir}fileset_JetMET_2022.py",  ## more on this later
# }
# 

def run_cmd(cmd):
    result = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        print(f"Error running command: {cmd}\n{result.stderr}")
        return []
    return result.stdout.strip().split("\n")

def list_dirs(base):
    cmd = f"xrdfs {EOS_LOC} ls {base}"
    return run_cmd(cmd)

def list_root_files(path):
    cmd = f"xrdfs {EOS_LOC} ls {path}"
    files = run_cmd(cmd)
    return [f for f in files if f.endswith(".root")]

def make_key(dirname):
#     if args.skim == '':
    if "QCD_PT-" in dirname:
        part = dirname.split("_")[0]+'_'+dirname.split("_")[1]
        return part
    elif "SMS-TStauStau" in dirname:
        part = 'Stau_'+dirname.split('_')[1].split('-')[1]+'_'+dirname.split('_')[2].split('-')[1]
        return part
    elif "Stau_" in dirname or 'JetMET' in dirname:
        return dirname
    else:    
        return dirname.split("Tune")[0][:-1]
    return dirname      


import importlib
def count_events(outfile, total_events):
    
    module = importlib.import_module(outfile.replace('/', '.').replace('.py',''))
    all_fileset = module.fileset      

    for isample in all_fileset.keys():
        total_events[isample] = 0
        for ifile in all_fileset[isample]['files'].keys():
            n_ev_this_file = int(ifile.split('/nano_')[1].replace('.root','').split('_')[-1]) - int(ifile.split('/nano_')[1].replace('.root','').split('_')[-2])
            total_events[isample] += n_ev_this_file
    return total_events


def write_filesets():

    for base in BASE_DIRS:
        dirs = list_dirs(base)
        for d in dirs:
            dirname = os.path.basename(d)

            sample_key = make_key(dirname)
            tag = list_dirs(d)[0]
            date =  list_dirs(tag)[0]
            fullpath = date + '/0000/'
            rootfiles = list_root_files(fullpath)
            if not rootfiles:
                print (f"WARNING: This folder is empty: {dirname}")
                continue
            else:     
                outfile = f'filelist_{sample_key}.txt'
                with open(outfile, "w") as f:
                    for path in rootfiles:
                        f.write(f"{path}\n")
                print(f"Wrote {outfile}")
    


def main():
    write_filesets()

if __name__ == "__main__":
    main()

