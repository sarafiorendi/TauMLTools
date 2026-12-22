#!/bin/bash
source /cvmfs/sft.cern.ch/lcg/views/LCG_105_cuda/x86_64-el9-gcc11-opt/setup.sh

# thread caps: set here, before python starts, so every process inherits them
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export TF_NUM_INTRAOP_THREADS=2 TF_NUM_INTEROP_THREADS=1

nvidia-smi
python3 -c "import tensorflow as tf; print(tf.__version__, 'cuda build:', tf.test.is_built_with_cuda(), tf.config.list_physical_devices('GPU'))"

cd /afs/cern.ch/work/f/fiorendi/private/displacedTaus/test_mykyta_taumltools/TauMLTools/Training/python/distautag

export CUDA_CACHE_PATH=/afs/cern.ch/work/f/fiorendi/private/cuda_cache
export CUDA_CACHE_MAXSIZE=4294967296   # 4 GB
mkdir -p $CUDA_CACHE_PATH

python3 Training_DisTauTag_ParticleNetv2.py experiment_name=disptau_multiclass_all


# 
# #!/bin/tcsh
# # echo "initially in this directory : " $PWD
# 
# setenv WORKDIR $PWD
# 
# #export X509_USER_PROXY=/afs/cern.ch/user/p/ppalit/.globus/x509up_u104629
# 
# #ls -ltrh $WORKDIR/tmp/
# 
# setenv JOBDIR /afs/cern.ch/work/f/fiorendi/private/displacedTaus/test_mykyta_taumltools/TauMLTools/Training/python/distautag
# cd $JOBDIR
# # export PATH=/afs/cern.ch/work/p/ppalit/public/anaconda3/bin:$PATH
# # source /afs/cern.ch/work/p/ppalit/public/anaconda3/etc/profile.d/conda.sh
# source /cvmfs/sft.cern.ch/lcg/views/LCG_105c/x86_64-el9-gcc12-opt/setup.csh
# source /eos/cms/store/user/fiorendi/displacedTaus/venv_taumltools/bin/activate.csh
# # conda activate /afs/cern.ch/work/p/ppalit/public/anaconda3/envs/root6_mamba_env
# 
# echo "Python version:"
# python3 --version
# echo "Python path:"
# which python3
# echo "Checking if ROOT is installed:"
# python3 -c "import ROOT; print(ROOT.__version__)"
# 
# # pip install --no-cache-dir tensorflow mlflow hydra-core
# # mamba install pytorch torchvision torchaudio -c pytorch -c conda-forge
# 
# echo "Currently in this directory : " $PWD
# 
# # Run the `run_cxx` command with the passed arguments
# python3 Training_DisTauTag_ParticleNetv2.py experiment_name=disptau_multiclass_all_condor
# 
# 
# # Check the exit status of the run
# if [ $? -eq 0 ]; then
#     echo "training completed successfully"
# else
#     echo "training failed"
#     exit 1
# fi
# 
# ls -ltrh $JOBDIR
# 
# # Copy the output to EOS
# #echo "Copying the output to EOS..."
# #xrdcp -f "$output_with_process" root://eosuser.cern.ch//eos/user/p/ppalit2/Exotic/displacetauml/spectrum_ntuples/
# #xrdcp -f "$output_entries_with_process" root://eosuser.cern.ch//eos/user/p/ppalit2/Exotic/displacetauml/spectrum_ntuples/
# 
# # Clean up (optional)
# echo "Cleaning up local input files..."
# #rm -f "$output_with_process" "$output_entries_with_process"
# 
# echo "Done!"

