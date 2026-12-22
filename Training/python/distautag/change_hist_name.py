import ROOT, sys, os

src = '/afs/cern.ch/work/f/fiorendi/private/displacedTaus/test_mykyta_taumltools/TauMLTools/merged_spectrum_raw_v4_changeNames.root'
dst = '/afs/cern.ch/work/f/fiorendi/private/displacedTaus/test_mykyta_taumltools/TauMLTools/merged_spectrum_raw_v4_newNames.root'

if not os.path.isfile(src):
    sys.exit(f'ERROR: {src} does not exist')
fin = ROOT.TFile.Open(src, 'READ')
fin.ls()

fout = ROOT.TFile(dst, 'RECREATE')
for old, new in [('jet_eta_pt_hist_jet', 'jet_eta_pt_jet'), ('jet_eta_pt_hist_tau', 'jet_eta_pt_tau')]:
    h = fin.Get(old)
    if not h:
        sys.exit(f'ERROR: {old} not found in {src}')
    h = h.Clone(new)
    h.SetDirectory(fout)
    h.Write()
    print(f'{old} -> {new}: {h.GetEntries():.0f} entries')
fout.Close()