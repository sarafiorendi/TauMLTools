from CRABClient.UserUtilities import config
from CRABClient.UserUtilities import config, getLumiListInValidFiles
from FWCore.PythonUtilities.LumiList import LumiList
import pdb

config = config()

config.JobType.pluginName      = 'Analysis'
config.JobType.maxMemoryMB     = 3000 

config.Data.unitsPerJob        = 8 
# config.Data.unitsPerJob        = 1 
config.Data.splitting          = 'FileBased'
config.Data.publication        = False
config.Data.outLFNDirBase      = '/store/group/lpcdisptau/displacedTaus/tauML/Run3_2022EE/v4'
# config.Data.outLFNDirBase      = '/store/user/fiorendi/displacedTaus/tauML/Run3_2022EE/v1'

config.General.workArea        = 'submit_puppi_v4'
config.Site.storageSite        = 'T3_US_FNALLPC'

######################
if __name__ == '__main__':

    from CRABAPI.RawCommand import crabCommand
    from CRABClient.ClientExceptions import ClientException
#     from httplib import HTTPException

    def submit(config):
        try:
            crabCommand('submit', config = config)
#         except HTTPException as hte:
#             print ("Failed submitting task: {hte.headers}")
        except ClientException as cle:
            print (f"Failed submitting task: {cle}")

    datasets = {}

    tag = 'puppi_v4'

#     datasets['QCD_PT-50to80']= ('/QCD_PT-50to80_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-80to120']= ('/QCD_PT-80to120_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-120to170']= ('/QCD_PT-120to170_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                  'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-170to300']= ('/QCD_PT-170to300_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                  'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-300to470']= ('/QCD_PT-300to470_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-470to600']= ('/QCD_PT-470to600_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-600to800']= ('/QCD_PT-600to800_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
#     datasets['QCD_PT-800to1000']= ('/QCD_PT-800to1000_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
                                             
#     datasets['QCD_PT-1000to1400']= ('/QCD_PT-1000to1400_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )

    datasets['TTtoLNu2Q']= ('/TTtoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
                                'Production/python/Production.py'
                                         )


# QCD_PT-1400to1800_TuneCP5_13p6TeV_pythia8_ext: /QCD_PT-1400to1800_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM
# QCD_PT-1800to2400_TuneCP5_13p6TeV_pythia8_ext: /QCD_PT-1800to2400_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM
# QCD_PT-2400to3200_TuneCP5_13p6TeV_pythia8_ext: /QCD_PT-2400to3200_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM
# QCD_PT-3200_TuneCP5_13p6TeV_pythia8_ext: /QCD_PT-3200_TuneCP5_13p6TeV_pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/MINIAODSIM



#    datasets['Stau_300_100mm']= ('/SMS-TStauStau_MStau-300_ctau-100mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                'Production/python/Production.py'
#                                         )
#     datasets['Stau_300_10mm']= ('/SMS-TStauStau_MStau-300_ctau-10mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
# 
#     datasets['Stau_300_1000mm']= ('/SMS-TStauStau_MStau-300_ctau-1000mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
# 
#     datasets['Stau_100_10mm']= ('/SMS-TStauStau_MStau-100_ctau-10mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
# 
#     datasets['Stau_100_100mm']= ('/SMS-TStauStau_MStau-100_ctau-100mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )
#     datasets['Stau_100_1000mm']= ('/SMS-TStauStau_MStau-100_ctau-1000mm_mLSP-1_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EEMiniAODv4-130X_mcRun3_2022_realistic_postEE_v6-v2/MINIAODSIM',
#                                 'Production/python/Production.py'
#                                          )


    for k, v in datasets.items():
        config.JobType.psetName    = v[1]
        config.General.requestName = k + '_' + tag
        config.Data.inputDataset   = v[0]
        config.Data.outputDatasetTag   = tag + '_' + k 

        config.JobType.pyCfgParams = ['sampleType=MC',
                                      'era=Run3_2022',
                                      'enabledBranches=run,lumi,evt,npv,genEventWeight,npu,sampleType,tauType,rho.*,pv_.*,jet_(index|pt|eta|phi|mass),tau_(index|pt|eta|phi|mass|decayMode),genLepton_(kind|index|lastMotherIndex),genJet_(index|pt|eta),genParticle_.*,pfCand_.*'
#                                       'disabledBranches="boostedTau_.*,fatJet_.*,met_.*,puppimet_.*,deepmet_.*,genmet_.*,metcov_.*"' ## didn work
#                                       'disabledBranches=boostedTau_.*,fatJet_.*,met_.*,puppimet_.*,deepmet_.*,genmet_.*,metcov_.*'  ## to be tried
                                      ]


# cmsEnv cmsRun Production/python/Production.py sampleType=MC era=Run3_2022  inputFiles=/store/mc/Run3Summer22EEMiniAODv4/QCD_PT-170to300_TuneCP5_13p6TeV_pythia8/MINIAODSIM/130X_mcRun3_2022_realistic_postEE_v6_ext1-v2/50000/7c5e9984-906b-4767-b3b0-0bf8c2c72dba.root  maxEvents=-1

        if v[0].split('/')[3]=='USER':
            config.Data.inputDBS    = 'phys03'
            config.Data.unitsPerJob = 10

        print ('submitting config:')
        print (config)
        submit(config)
