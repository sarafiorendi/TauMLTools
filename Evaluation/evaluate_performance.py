import os
import json
import numpy as np
import pandas as pd
from collections import defaultdict
from dataclasses import fields

import mlflow
import hydra
from hydra.utils import to_absolute_path
from omegaconf import OmegaConf, DictConfig
from statsmodels.stats.proportion import proportion_confint

import utils.evaluation as eval_tools

_trapz = getattr(np, 'trapezoid', None) or getattr(np, 'trapz') # numpy 2 renamed trapz -> trapezoid

def filelists_from_filemap(sample_alias, path_to_artifacts, input_prefix=None, path_to_pred=None):
    """
    Build matched (input, pred, target) file lists from predictions/<sample_alias>/pred_input_filemap.json,
    written by apply_training.py (merge per-job files first with merge_filemaps.py).
    Each prediction file is paired with the input file it was produced from, so missing/failed
    files cannot shift the pairing. Inputs can be local paths or root:// URLs; input_prefix
    (e.g. root://cmseos.fnal.gov/) is prepended to entries that are bare /store/... paths.
    Predictions and targets are read from the same .h5 file (keys 'predictions' and 'targets').
    """
    if path_to_pred is not None: # predictions dir = directory part of path_to_pred, e.g. .../predictions/{sample_alias}_v4/
        pred_dir = to_absolute_path(os.path.dirname(path_to_pred.format(sample_alias=sample_alias)))
    else:
        pred_dir = os.path.join(path_to_artifacts, 'predictions', sample_alias)
    filemap_path = os.path.join(pred_dir, 'pred_input_filemap.json')
    if not os.path.exists(filemap_path):
        raise FileNotFoundError(f'{filemap_path} not found (run merge_filemaps.py on {pred_dir} first?)')
    with open(filemap_path) as f:
        filemap = json.load(f)

    input_files, pred_files = [], []
    for pred_key, input_file in sorted(filemap.items()):
        # look the prediction up in the current predictions dir (robust to moved/renamed mlruns paths)
        pred_file = os.path.join(pred_dir, os.path.basename(pred_key))
        if not os.path.exists(pred_file):
            print(f'[WARNING] prediction file listed in filemap but not found, skipping: {pred_file}')
            continue
        if input_prefix and input_file.startswith('/store/'):
            input_file = input_prefix.rstrip('/') + '/' + input_file
        input_files.append(input_file)
        pred_files.append(pred_file)
    print(f'[INFO] {sample_alias}: {len(pred_files)} prediction/input file pairs from {filemap_path}')
    return input_files, pred_files, list(pred_files)

def bin_mask(df, pt_min, pt_max, eta_min, eta_max, dm_bin):
    """Same selection as the original per-bin query, as a boolean mask."""
    abs_eta = np.abs(df['tau_eta'].values)
    return ((df['tau_pt'].values >= pt_min) & (df['tau_pt'].values < pt_max)
            & (abs_eta >= eta_min) & (abs_eta < eta_max)
            & np.isin(df['tau_decayMode'].values, list(dm_bin)))

class HistRocAccumulator:
    """
    Memory-light ROC: instead of keeping all candidates in memory, accumulate per phase-space bin
    weighted histograms of the discriminator score for signal (gen_tau==1) and background (gen_tau==0),
    file by file. Memory is O(n_hist_bins), independent of the number of files.
    The ROC is then built from cumulative sums (selection: score >= lower bin edge, as in sklearn).
    Working points are counted exactly (per file, with Discriminator.count_passed).
    """
    def __init__(self, discriminator, vs_type, n_hist_bins):
        self.disc = discriminator
        self.vs_type = vs_type
        self.n = int(n_hist_bins)
        self.sig, self.bkg, self.counts, self.wp = {}, {}, {}, {}
        self.n_nonfinite = 0
        self.do_wp = discriminator.wp_from in ['wp_column', 'pred_column'] and len(getattr(discriminator, 'wp_names', [])) > 0

    def fill(self, key, df):
        if df.shape[0] == 0: return
        if key not in self.sig:
            self.sig[key] = np.zeros(self.n); self.bkg[key] = np.zeros(self.n)
            self.counts[key] = defaultdict(int)
            self.wp[key] = {wp: {k: [0., 0.] for k in (0, 1)} for wp in getattr(self.disc, 'wp_names', [])}
        # unweighted counts of (gen_tau, gen_vs_type), as printed by the original script
        for combo, c in df[['gen_tau', f'gen_{self.vs_type}']].value_counts().items():
            self.counts[key][combo] += int(c)
        # score histograms
        if self.disc.raw:
            score = df[self.disc.pred_column].values.astype(np.float64)
            w = df['weight'].values.astype(np.float64)
            is_sig = df['gen_tau'].values == 1
            ok = np.isfinite(score)
            self.n_nonfinite += int((~ok).sum())
            idx = np.clip((score * self.n).astype(np.int64), 0, self.n - 1)
            self.sig[key] += np.bincount(idx[ok & is_sig], weights=w[ok & is_sig], minlength=self.n)
            self.bkg[key] += np.bincount(idx[ok & ~is_sig], weights=w[ok & ~is_sig], minlength=self.n)
        # working points (exact)
        if self.do_wp:
            for wp_name in self.disc.wp_names:
                for kind in (0, 1):
                    df_x = df[df['gen_tau'] == kind]
                    if df_x.shape[0] == 0: continue
                    self.wp[key][wp_name][kind][0] += float(self.disc.count_passed(df_x, wp_name))
                    self.wp[key][wp_name][kind][1] += float(np.sum(df_x.weight.values))

    def has(self, key):
        return key in self.sig

    def print_counts(self, key):
        s = pd.Series(self.counts[key])
        s.index.names = ['gen_tau', f'gen_{self.vs_type}']
        print('[INFO] counts:\n', s.sort_values(ascending=False))

    def roc(self, key):
        roc, wp_roc = None, None
        if self.disc.raw:
            sig_r, bkg_r = self.sig[key][::-1], self.bkg[key][::-1]
            S, B = sig_r.sum(), bkg_r.sum()
            if S <= 0 or B <= 0:
                print('[INFO] ROC curve is empty!')
                return None, None
            nonempty = (sig_r + bkg_r) > 0
            tpr = np.concatenate([[0.], np.cumsum(sig_r)[nonempty] / S])
            fpr = np.concatenate([[0.], np.cumsum(bkg_r)[nonempty] / B])
            thr = np.concatenate([[2.], (np.arange(self.n)[::-1] / self.n)[nonempty]])
            roc = eval_tools.RocCurve()
            roc.fill({'false_positive_rate': fpr, 'true_positive_rate': tpr, 'thresholds': thr,
                      'auc_score': float(_trapz(tpr, fpr))}, create_ratio=False, ref_roc=None)
        else:
            print('[INFO] raw=False, will skip creating ROC curve')
        if self.do_wp:
            n_wp = len(self.disc.wp_names)
            cfg_wp = {k: np.empty(n_wp) for k in ['false_positive_rate', 'true_positive_rate',
                      'false_positive_rate_up', 'true_positive_rate_up', 'false_positive_rate_down', 'true_positive_rate_down']}
            for wp_i, wp_name in enumerate(self.disc.wp_names):
                for kind, pr_name in zip([0, 1], ['false_positive_rate', 'true_positive_rate']):
                    n_passed, n_total = self.wp[key][wp_name][kind]
                    eff = n_passed / n_total if n_total > 0 else 0.0
                    ci_low, ci_upp = proportion_confint(n_passed, n_total, alpha=1-0.68, method='beta')
                    cfg_wp[pr_name][n_wp - wp_i - 1] = eff
                    cfg_wp[f'{pr_name}_down'][n_wp - wp_i - 1] = ci_upp - eff
                    cfg_wp[f'{pr_name}_up'][n_wp - wp_i - 1] = eff - ci_low
            wp_roc = eval_tools.RocCurve()
            wp_roc.fill(cfg_wp, create_ratio=False, ref_roc=None)
        return roc, wp_roc

@hydra.main(config_path='configs/eval', config_name='distautag')
def main(cfg: DictConfig) -> None:
    mlflow.set_tracking_uri(f"file://{to_absolute_path(cfg.path_to_mlflow)}")

    # setting paths
    # path_to_weights_taus = to_absolute_path(cfg.path_to_weights_taus) if cfg.path_to_weights_taus is not None else None
    # path_to_weights_vs_type = to_absolute_path(cfg.path_to_weights_vs_type) if cfg.path_to_weights_vs_type is not None else None
    path_to_artifacts = to_absolute_path(f'{cfg.path_to_mlflow}/{cfg.experiment_id}/{cfg.run_id}/artifacts/')
    output_json_path = f'{path_to_artifacts}/performance.json'

    # init Discriminator() class from filtered input configuration
    field_names = set(f_.name for f_ in fields(eval_tools.Discriminator))
    init_params = {k:v for k,v in cfg.discriminator.items() if k in field_names}
    wp_thresholds = None
    if 'wp_thresholds' in init_params:
        if not (isinstance(init_params['wp_thresholds'], DictConfig) or isinstance(init_params['wp_thresholds'], dict)):
            if isinstance(init_params['wp_thresholds'], str): # assume that it's the filename to read WPs from
                with open(f"{path_to_artifacts}/{init_params['wp_thresholds']}", 'r') as f:
                    wp_thresholds = json.load(f)
                init_params['wp_thresholds'] = wp_thresholds[cfg['vs_type']] # pass laoded dict with thresholds to Discriminator() class
            else:
                raise RuntimeError(f"Expect `wp_thresholds` argument to be either dict-like or str, but got the type: {type(init_params['wp_thresholds'])}")
    else:
        wp_thresholds = None
    discriminator = eval_tools.Discriminator(**init_params)

    # construct branches to be read from input files
    input_branches = OmegaConf.to_object(cfg.input_branches)
    if ((_b:=discriminator.pred_column) is not None) and (cfg.path_to_pred is None):
        input_branches.append(_b)
    if (discriminator.wp_column) is not None:
        if 'wp_name_to_index_map' in cfg['discriminator']: # append all branches for multiclass WP models
            for tau_type in cfg['discriminator']['wp_name_to_index_map'].keys():
                input_branches.append(cfg['discriminator']['wp_column_prefix'] + tau_type)
        else: # append only wp_column branch for binary WP model
            input_branches.append(discriminator.wp_column)

    # per-candidate selection, applied file by file (row-wise, so identical to applying it after concatenation)
    def apply_selection(df):
        if cfg['cuts'] is not None:
            df = df.query(cfg.cuts)
        if cfg['WPs_to_require'] is not None:
            for wp_vs_type, wp_name in cfg['WPs_to_require'].items():
                if cfg['discriminator']['wp_from']=='wp_column':
                    wp = cfg['discriminator']['wp_name_to_index_map'][wp_vs_type][wp_name]
                    wp_column = f"{cfg['discriminator']['wp_column_prefix']}{wp_vs_type}"
                    flag = 1 << wp
                    df = df[np.bitwise_and(df[wp_column], flag) != 0]
                else:
                    if wp_thresholds is not None: # take thresholds from previously loaded json
                        wp_thr = wp_thresholds[wp_vs_type][wp_name]
                    elif cfg['discriminator']['wp_thresholds_map'] is not None: # take thresholds from discriminator cfg
                        wp_thr = cfg['discriminator']['wp_thresholds_map'][wp_vs_type][wp_name]
                    else:
                        raise RuntimeError('WP thresholds either from wp_column, or wp_thresholds_map, or via input json file are not provided.')
                    df = df.query(f"{cfg['discriminator']['pred_column_prefix']}{wp_vs_type} > {wp_thr}")
        return df

    # columns needed after selection (everything else is dropped to save memory in exact mode)
    keep_columns = {'tau_pt', 'tau_eta', 'tau_decayMode', 'gen_tau', f'gen_{cfg.vs_type}', 'weight'}
    if discriminator.pred_column is not None: keep_columns.add(discriminator.pred_column)
    if discriminator.wp_column is not None: keep_columns.add(discriminator.wp_column)

    # phase-space bins
    phase_bins = [(dm_bin, eta_min, eta_max, pt_min, pt_max)
                  for dm_bin in cfg.dm_bins
                  for (eta_min, eta_max) in cfg.eta_bins
                  for (pt_min, pt_max) in cfg.pt_bins]

    # roc_mode: 'histogram' (default, memory independent of number of files) or 'exact' (original: all candidates in memory)
    roc_mode = cfg.get('roc_mode', 'histogram')
    if roc_mode not in ['histogram', 'exact']:
        raise ValueError(f"roc_mode should be 'histogram' or 'exact', got {roc_mode}")
    accumulator = HistRocAccumulator(discriminator, cfg.vs_type, cfg.get('roc_hist_bins', 1000000)) if roc_mode == 'histogram' else None
    print(f'\n[INFO] roc_mode = {roc_mode}' + (f' ({accumulator.n} score bins)' if accumulator else ''))

    # loop over input samples
    df_list = []
    print()
    use_filemap = cfg.get('use_filemap', False)
    input_prefix = cfg.get('input_prefix', None)
    sample_weights = cfg.get('sample_weights', None) # {sample_alias: weight}, missing samples get weight 1
    skip_unreadable = cfg.get('skip_unreadable_inputs', False) # True: skip files that still fail after retries
    skipped_files = []
    max_files = cfg.get('max_files_per_sample', None) # None, int, or {sample_alias: int}
    if max_files is not None and not isinstance(max_files, int):
        max_files = OmegaConf.to_object(max_files)
    for sample_alias, tau_types in cfg.input_samples.items():
        if use_filemap: # inputs (local or root://) taken from the filemap written by apply_training.py
            input_files, pred_files, target_files = filelists_from_filemap(sample_alias, path_to_artifacts, input_prefix, cfg.path_to_pred)
        else: # original behaviour: glob path_to_input / path_to_pred / path_to_target (local files only)
            input_files, pred_files, target_files = eval_tools.prepare_filelists(sample_alias, cfg.path_to_input, cfg.path_to_pred, cfg.path_to_target, path_to_artifacts)
        if len(input_files) == 0:
            raise RuntimeError(f'No input files found for sample {sample_alias}')

        # optionally limit the number of files per sample (memory): int for all samples, or {sample_alias: int}
        n_max = max_files.get(sample_alias) if isinstance(max_files, dict) else max_files
        if n_max is not None and len(input_files) > n_max:
            print(f'[INFO] {sample_alias}: using {n_max} of {len(input_files)} files (max_files_per_sample)')
            input_files, pred_files, target_files = input_files[:n_max], pred_files[:n_max], target_files[:n_max]

        # loop over all input files per sample with associated predictions/targets (if present) and combine together into df
        # optional per-sample weight (e.g. sigma/N_processed) for mixing samples, used by the ROC via df.weight
        sample_weight = float(sample_weights.get(sample_alias, 1.)) if sample_weights is not None else 1.
        print(f'[INFO] Creating dataframe for sample: {sample_alias} (sample weight: {sample_weight:g})')
        n_rows_sample = 0
        for input_file, pred_file, target_file in zip(input_files, pred_files, target_files):
            try:
                df = eval_tools.create_df(input_file, input_branches, pred_file, target_file, None, # weights functionality is WIP
                                                cfg.discriminator.pred_column_prefix, cfg.discriminator.target_column_prefix)
            except OSError as e:
                if not skip_unreadable: raise
                print(f'[WARNING] skipping unreadable file {input_file}: {e}')
                skipped_files.append(input_file)
                continue
            gen_selection = ' or '.join([f'(gen_{tau_type}==1)' for tau_type in tau_types]) # gen_* are constructed in `add_targets()`
            df = df.query(gen_selection)
            df = apply_selection(df)
            if sample_weight != 1.:
                df = df.assign(weight=df['weight'] * sample_weight)
            n_rows_sample += len(df)

            if accumulator is not None: # histogram mode: fill and discard the file's candidates
                for i_bin, b in enumerate(phase_bins):
                    accumulator.fill(i_bin, df[bin_mask(df, b[3], b[4], b[1], b[2], b[0])])
                del df
            else: # exact mode: keep only needed columns, in compact types
                df = df[[c for c in df.columns if c in keep_columns]]
                df = df.astype({c: ('float32' if df[c].dtype == np.float64 else 'int8')
                                for c in df.columns
                                if df[c].dtype == np.float64 or (c.startswith('gen_') or c == 'tau_decayMode')})
                df_list.append(df)
        if accumulator is not None:
            print(f'[INFO] {sample_alias}: {n_rows_sample} candidates histogrammed')
        else:
            mem_gb = sum(d.memory_usage(deep=True).sum() for d in df_list) / 1e9
            print(f'[INFO] {sample_alias}: {n_rows_sample} candidates kept; all samples so far use {mem_gb:.2f} GB')
    if skipped_files:
        print(f'\n[WARNING] {len(skipped_files)} input file(s) skipped as unreadable:')
        for f_ in skipped_files: print(f'    {f_}')
    if accumulator is not None:
        if accumulator.n_nonfinite > 0:
            print(f'[WARNING] {accumulator.n_nonfinite} candidates with non-finite score were not histogrammed')
        df_all = None
    else:
        df_all = pd.concat(df_list, ignore_index=True)
        del df_list # free the per-file copies

    # # inverse scaling
    # df_all['tau_pt'] = df_all.tau_pt*(1000 - 20) + 20
    
    # dump curves' data into json file
    json_exists = os.path.exists(output_json_path)
    json_open_mode = 'r+' if json_exists else 'w'
    with open(output_json_path, json_open_mode) as json_file:
        if json_exists: # read performance data to append additional info 
            performance_data = json.load(json_file)
        else: # create dictionary to fill with data
            performance_data = {'name': discriminator.name, 'metrics': defaultdict(list)}

        # loop over pt bins
        print(f'\n{discriminator.name}')
        for i_bin, b in enumerate(phase_bins):
            dm_bin, eta_min, eta_max, pt_min, pt_max = b
            if accumulator is not None:
                if not accumulator.has(i_bin):
                    print("Warning: bin with pt ({}, {}) and eta ({}, {}) and DMs {} is empty.".format(pt_min, pt_max, eta_min, eta_max, dm_bin))
                    continue
                print(f'\n-----> pt bin: [{pt_min}, {pt_max}], eta bin: [{eta_min}, {eta_max}], DM bin: {dm_bin}')
                accumulator.print_counts(i_bin)
                roc, wp_roc = accumulator.roc(i_bin)
            else:
                # apply pt/eta/dm bin selection
                df_cut = df_all[bin_mask(df_all, pt_min, pt_max, eta_min, eta_max, dm_bin)]
                if df_cut.shape[0] == 0:
                    print("Warning: bin with pt ({}, {}) and eta ({}, {}) and DMs {} is empty.".format(pt_min, pt_max, eta_min, eta_max, dm_bin))
                    continue
                print(f'\n-----> pt bin: [{pt_min}, {pt_max}], eta bin: [{eta_min}, {eta_max}], DM bin: {dm_bin}')
                print('[INFO] counts:\n', df_cut[['gen_tau', f'gen_{cfg.vs_type}']].value_counts())
                # create roc curve and working points
                roc, wp_roc = discriminator.create_roc_curve(df_cut)
                del df_cut
            if roc is not None:
                # prune the curve
                roc = roc.prune(tpr_decimals=cfg['roc_prune_decimal'][cfg['vs_type']])
                if roc.auc_score is not None:
                    print(f'[INFO] ROC curve done, AUC = {roc.auc_score:.6f}')

            # loop over [ROC curve, ROC curve WP] for a given discriminator and store its info into dict
            for curve_type, curve in zip(['roc_curve', 'roc_wp'], [roc, wp_roc]):
                if curve is None: continue
                if json_exists and curve_type in performance_data['metrics'] \
                                and (existing_curve := eval_tools.select_curve(performance_data['metrics'][curve_type], 
                                                                                pt_min=pt_min, pt_max=pt_max, eta_min=eta_min, eta_max=eta_max, dm_bin=dm_bin, vs_type=cfg.vs_type,
                                                                                dataset_alias=cfg.dataset_alias)) is not None:
                    print(f'[INFO] Found already existing curve (type: {curve_type}) in json file for a specified set of parameters: will overwrite it.')
                    performance_data['metrics'][curve_type].remove(existing_curve)

                curve_data = {
                    'pt_min': pt_min, 'pt_max': pt_max, 
                    'eta_min': eta_min, 'eta_max': eta_max, 
                    'dm_bin': list(dm_bin), 
                    'vs_type': cfg.vs_type,
                    'dataset_alias': cfg.dataset_alias,
                    'auc_score': curve.auc_score,
                    'false_positive_rate': eval_tools.FloatList(curve.pr[0, :].tolist()),
                    'true_positive_rate': eval_tools.FloatList(curve.pr[1, :].tolist()),
                }
                if curve.thresholds is not None:
                    curve_data['thresholds'] = eval_tools.FloatList(curve.thresholds.tolist())
                if curve.pr_err is not None:
                    curve_data['false_positive_rate_up'] = eval_tools.FloatList(curve.pr_err[0, 0, :].tolist())
                    curve_data['false_positive_rate_down'] = eval_tools.FloatList(curve.pr_err[0, 1, :].tolist())
                    curve_data['true_positive_rate_up'] = eval_tools.FloatList(curve.pr_err[1, 0, :].tolist())
                    curve_data['true_positive_rate_down'] = eval_tools.FloatList(curve.pr_err[1, 1, :].tolist())

                # append data for a given curve_type and pt bin
                if curve_type not in performance_data['metrics']:
                    performance_data['metrics'][curve_type] = []
                performance_data['metrics'][curve_type].append(curve_data)

        json_file.seek(0) 
        json_file.write(json.dumps(performance_data, indent=4, cls=eval_tools.CustomJsonEncoder))
        json_file.truncate()
    print()
    
if __name__ == '__main__':
    main()