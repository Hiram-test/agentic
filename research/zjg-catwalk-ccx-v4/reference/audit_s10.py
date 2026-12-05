"""Check the rebased S10 gravity state, mean-wind repeats and the 0.2 s hold.

Uses the shipped v3 output readers and physical support-wrench reconstruction.
The S10 reference and all subsequent displacements use global mm, s, N and t.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def order_by(raw_ids, expected_ids):
    order = np.argsort(raw_ids)
    ranks = np.searchsorted(raw_ids[order], expected_ids)
    require(len(raw_ids) == len(expected_ids) and len(np.unique(raw_ids)) == len(raw_ids)
            and (ranks < len(raw_ids)).all() and np.array_equal(raw_ids[order[ranks]], expected_ids),
            'S10 and v3 identifiers do not match one-to-one')
    return order[ranks]


def scalar_stats(values):
    return {'minimum': float(np.min(values)), 'maximum': float(np.max(values)),
            'rms': float(np.sqrt(np.mean(values ** 2)))}


def vector_stats(values, data):
    magnitudes = np.linalg.norm(values, axis=1)
    k = int(np.argmax(magnitudes))
    return {'max_norm': float(magnitudes[k]), 'rms_norm': float(np.sqrt(np.mean(magnitudes ** 2))),
            'ccx_node_at_max': int(data['physical_ids'][k]), 's10_node_at_max': int(data['source_ids'][k]),
            'vector_at_max': values[k].tolist()}


class CableLaws:
    def __init__(self, data, record):
        order = order_by(record['ccx_element'], data['rope_ccx_eid'])
        require(np.array_equal(record['ansys_element'][order], data['rope_source_eid']), 'Cable source mismatch')
        self.target = record['s10_axial_force_N'][order]
        self.offset = record['original_curve_extension_for_s10_force_mm'][order]
        self.ends = data['rope_ends_index']
        self.direction = np.diff(data['xyz_mm'][self.ends], axis=1)[:, 0, :]
        self.length = np.linalg.norm(self.direction, axis=1)
        require(np.isfinite(self.target).all() and (self.length > 0).all(), 'Invalid cable geometry or force')
        self.source_length_disagreement = float(np.max(abs(self.length - record['s10_length_mm'][order])))
        groups = data['rope_curve_index']
        sorted_rows = np.argsort(groups)
        counts = np.bincount(groups)
        group_rows = np.split(sorted_rows, np.cumsum(counts)[:-1])
        offsets = data['curve_offsets']
        require(len(offsets) == len(group_rows) + 1, 'Missing cable curve groups')
        self.tables = [(idx, data['curves'][offsets[k]:offsets[k+1]]) for k, idx in enumerate(group_rows)]

    def evaluate(self, u):
        du = np.diff(u[self.ends], axis=1)[:, 0, :]
        length = np.linalg.norm(self.direction + du, axis=1)
        # Difference of squared lengths avoids cancellation for tiny S10 corrections.
        extension = np.einsum('ij,ij->i', 2 * self.direction + du, du) / (length + self.length)
        args = self.offset + extension
        predicted = np.empty_like(args)
        outside = np.zeros(len(args), dtype=bool)
        for rows, law in self.tables:
            grid = law[:, 1]
            outside[rows] = (args[rows] < grid[0]) | (args[rows] > grid[-1])
            predicted[rows] = np.interp(args[rows], grid, law[:, 0])
        return predicted, outside

    def describe(self, u, data):
        force, outside = self.evaluate(u)
        delta = force - self.target
        k = np.argmax(abs(delta))
        return {'reconstructed_axial_force_N': scalar_stats(force), 'difference_from_S10_N': scalar_stats(delta),
                'max_abs_difference_N': float(abs(delta[k])), 'source_element_at_max': int(data['rope_source_eid'][k]),
                's10_force_at_max_N': float(self.target[k]), 'max_relative_difference': float(np.max(abs(delta) / self.target)),
                'out_of_table_count': int(outside.sum()), 'nonpositive_count': int((force <= 0.).sum())}


def difference(current, ref, current_rounding, ref_rounding, data):
    delta = current - ref
    return {**vector_stats(delta, data), 'max_component_excess_over_print_rounding_mm':
            float(np.max(np.maximum(0., abs(delta) - (current_rounding + ref_rounding))))}


def initial_data(reference, transfer):
    dataset = reference / 'full_audit_data.npz'
    integrity = json.loads((reference / 'source_integrity.json').read_text())
    require(sha(dataset) == integrity['data']['sha256'], 'v3 audit dataset mismatch')
    data = dict(np.load(dataset, allow_pickle=False))
    paths = [transfer / f's10_{f}.npz' for f in ('ccx_candidate_map', 'generated_geometry_candidate',
                                                  'cable_transfer_candidate', 'static_reactions')]
    nodes, geometry, cable, reactions = [np.load(p, allow_pickle=False) for p in paths]
    ids = data['physical_ids']
    order = order_by(nodes['ccx_node'], ids)
    require(len(ids) == 91407 and len(cable['ccx_element']) == 73692, 'Incomplete S10 model')
    require(np.array_equal(nodes['ansys_node'][order], data['source_ids']) and
            np.array_equal(nodes['nominal_xyz_mm'][order], data['xyz_mm']), 'Incorrect nodal source map')
    xyz = geometry['unchanged_nominal_coordinates_mm'] + geometry['s10_candidate_translation_mm']
    require(np.array_equal(geometry['ccx_nodes'], np.arange(1,302903)) and xyz.shape == (302902, 3)
            and np.isfinite(xyz).all(), 'Incomplete mapped geometry')
    require(np.array_equal(xyz[ids-1], data['xyz_mm'] + nodes['solution'][order,:3]), 'S10 physical coordinates mismatch')
    data['xyz_mm'] = xyz[ids - 1]
    # The S10 deck removes the artificial v3 nodal balancing system.
    data['initial_balance_N'] = np.zeros_like(data['initial_balance_N'])
    cables = CableLaws(data, cable)
    zero_correction = np.zeros_like(data['xyz_mm'])
    # The translational components have the same physical definition in both solvers.
    # ANSYS rotational components are intentionally excluded from this pointwise comparison.
    translations = data['boundary'][data['boundary'][:, 1] <= 3, :2].astype(int)
    ccx_nodes, dofs = translations.T
    source_nodes = data['source_ids'][ccx_nodes-1]
    load_pair = {(int(n), int(d)): float(r) for n,d,r in zip(reactions['node_id'], reactions['dof'], reactions['reaction']) if d <= 3}
    keys = [(int(n), int(d)) for n,d in zip(source_nodes, dofs)]
    require(len(keys) == len(load_pair) == 1108 and set(keys) == set(load_pair), 'S10 translational support DOF mismatch')
    data['s10_support_translations'] = translations
    data['s10_support_forces'] = np.asarray([load_pair[k] for k in keys])
    source_rz = float(np.sum(data['s10_support_forces'][dofs == 3]))
    report = {'reference_files_sha256': {p.name: sha(p) for p in [dataset, *paths]},
              'physical_nodes': len(ids), 'all_mapped_nodes': len(xyz), 'cables': len(cables.target),
              's10_source_translation_mm': vector_stats(nodes['solution'][order,:3], data),
              's10_translational_support_components': len(keys), 's10_vertical_support_reaction_N': source_rz, 'ccx_vertical_gravity_N': float(data['gravity_N'][:,2].sum()),
              's10_reactions_plus_ccx_vertical_gravity_N': float(source_rz + data['gravity_N'][:,2].sum()),
              'max_mapped_cable_length_difference_mm': cables.source_length_disagreement,
              'seed_cable_constitutive_comparison': cables.describe(zero_correction, data)}
    return data, cables, report


def output_audit(args, data, cables, seed):
    sys.path.insert(0, str(args.reference.resolve()))
    from audit_full_equilibrium import stream_blocks, read_sta
    from audit_reactions import selected_hook_frames, support_state, load_numerical_budget
    accepted, _ = read_sta(args.sta)
    frames = {}; static = {}; missing = []; duplicates = []; hold_frames = {'displacements': [], 'velocities': []}
    velocity_peak = final_velocity = None
    drift_peak = final_drift = None
    max_drift_excess = 0.
    ids = data['physical_ids']; spc = data['translational_spc_mask']; dn, dd, pn, pd = data['cp'].T
    for path in args.dat:
        for meta, value, error in stream_blocks(path, ids):
            t, field = meta['time_s'], meta['field']
            if t > 3.2 + 1.e-9:
                continue
            if not meta['complete']:
                missing.append({'file': str(path), 'time_s': t, 'field': field, 'missing': meta['missing_nodes_count']}); continue
            if t in (1.,2.,3.) and field == 'displacements':
                if t in frames and not np.array_equal(value, frames[t][0]):
                    duplicates.append(t)
                frames[t] = value, error
                cp_diff = abs(value[dn,dd] - value[pn,pd]); cp_bound = error[dn,dd] + error[pn,pd]
                static[t] = {'correction_relative_to_s10_mm': vector_stats(value, data),
                             'spc_max_abs_component_mm': float(np.max(abs(value[spc]))),
                             'spc_max_component_excess_over_print_rounding_mm': float(np.max(np.maximum(0., abs(value[spc]) - error[spc]))),
                             'cp_max_component_excess_over_print_rounding_mm': float(np.max(np.maximum(0., cp_diff - cp_bound))),
                             'cables': cables.describe(value, data)}
            elif 3. < t <= 3.2 + 1.e-9:
                hold_frames[field].append(meta)
                if field == 'velocities':
                    stats = {**vector_stats(value, data), 'time_s': t}
                    final_velocity = stats
                    if velocity_peak is None or stats['max_norm'] > velocity_peak['max_norm']:
                        velocity_peak = stats
                elif 3. in frames:
                    d = difference(value, frames[3.][0], error, frames[3.][1], data)
                    final_drift = {**d, 'time_s': t}
                    if drift_peak is None or d['max_norm'] > drift_peak['max_norm']:
                        drift_peak = {**d, 'time_s': t}
                    max_drift_excess = max(max_drift_excess, d['max_component_excess_over_print_rounding_mm'])
    repeat = difference(frames[3.][0], frames[2.][0], frames[3.][1], frames[2.][1], data) if 2. in frames and 3. in frames else None
    sta_terminal = {i: any(r['step'] == i and abs(r['time_s'] - target) <= r['time_print_rounding_s'] + 1.e-12
                           and abs(r['step_time_s'] - duration) <= 1.e-8 for r in accepted)
                    for i, target, duration in ((1,1.,1.), (2,2.,1.), (3,3.,1.), (4,3.2,.2))}
    hold = [r for r in accepted if r['step'] == 4 and r['step_time_s'] > 0.]
    def covered(blocks):
        return bool(hold and blocks and abs(blocks[-1]['time_s'] - 3.2) < 1.e-9 and len(blocks) == len(hold) and
                    all(abs(b['time_s'] - s['time_s']) <= b['time_rounding_s'] + s['time_print_rounding_s'] + 1.e-12
                        for b, s in zip(blocks, hold)))
    hold_covered = all(covered(blocks) for blocks in hold_frames.values())
    duplicate_hooks = []; bad_hooks = []; wrench = {}
    if args.reactions:
        hooks = selected_hook_frames(args.reactions, data)
        bad_hooks = hooks['incomplete_blocks']; duplicate_hooks = hooks['duplicate_terminal_outputs']
        budget = load_numerical_budget(args.numerical_budget, sha)
        for t in sorted(set(frames) & set(hooks['terminal'])):
            hm, hr = hooks['terminal'][t]; u, eu = frames[t]
            res = support_state(data, hm, hr, hooks['expected_refs'], u, eu, accepted, budget)
            if t == 1.:
                res['vertical_reaction_minus_source_s10_N'] = res['support_reaction_force_N'][2] - seed['s10_vertical_support_reaction_N']
                cn, dof = data['s10_support_translations'].T
                rows = np.searchsorted(hooks['expected_refs'], cn)
                # REF internal force net of applied load at the same constrained DOF.
                ccx_force = hr[rows, 3+dof] - data['gravity_N'][cn-1, dof-1]
                delta_force = ccx_force - data['s10_support_forces']
                k = int(np.argmax(abs(delta_force)))
                res['translational_support_change_from_s10'] = {
                    'components': len(cn), 'component_changes_N': scalar_stats(delta_force),
                    'max_abs_change_N': float(abs(delta_force[k])), 'ccx_node': int(cn[k]),
                    's10_node': int(data['source_ids'][cn[k]-1]), 'dof': int(dof[k]),
                    'ccx_N': float(ccx_force[k]), 's10_N': float(data['s10_support_forces'][k])}
            wrench[t] = res
    checks = {'all_static_spcs_compatible_with_print_rounding': len(static) == 3 and all(s['spc_max_component_excess_over_print_rounding_mm'] == 0. for s in static.values()),
              'three_complete_static_frames_and_STA_endpoints': len(frames) == 3 and all(sta_terminal.values()),
              'complete_unambiguous_output_blocks': not missing and not duplicates and not bad_hooks and all(r['same_values'] for r in duplicate_hooks),
              'all_static_cp_compatible_with_print_rounding': len(static) == 3 and all(s['cp_max_component_excess_over_print_rounding_mm'] == 0. for s in static.values()),
              'static_cables_inside_law_domain': len(static) == 3 and all(s['cables']['out_of_table_count'] == 0 for s in static.values()),
              'mean_repeat_within_print_rounding': repeat is not None and repeat['max_component_excess_over_print_rounding_mm'] == 0.,
              'all_hold_frames_and_constant_displacements_within_print_rounding': hold_covered and drift_peak is not None and max_drift_excess == 0.,
              'three_full_six_component_wrenches_within_explicit_bounds': len(wrench) == 3 and all(s['all_six_balance_components_within_available_bounds'] for s in wrench.values())}
    return {'checks': checks, 'available_equilibrium_checks_pass': all(checks.values()),
            'static_states': static, 'full_physical_reaction_wrenches': wrench, 'mean_wind_static_repeat_mm': repeat,
            'mean_wind_increment_from_gravity_mm': vector_stats(frames[2.][0]-frames[1.][0], data) if 1. in frames and 2. in frames else None,
            'dynamic_hold': {'accepted_increments': len(hold), 'U_frames': len(hold_frames['displacements']), 'V_frames': len(hold_frames['velocities']),
                             'max_drift_mm': drift_peak, 'max_component_drift_excess_over_print_rounding_mm': max_drift_excess if drift_peak else None,
                             'peak_velocity_mm_s': velocity_peak, 'final_hold_velocity_mm_s': final_velocity, 'final_hold_drift_mm': final_drift}, 'sta_terminal_reached': sta_terminal, 'incomplete_dat': missing, 'conflicting_dat_terminals': duplicates,
            'incomplete_hook_blocks': bad_hooks, 'duplicate_hook_blocks': duplicate_hooks}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', type=Path, required=True, help='v3 ccx_opt/full_equilibrium_v3 directory')
    p.add_argument('--transfer', type=Path, required=True, help='directory with original S10 NPZ exports')
    for name in ('dat','sta','reactions'):
        p.add_argument('--' + name, type=Path, nargs='+', default=[])
    p.add_argument('--numerical-budget', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if bool(args.dat) != bool(args.sta) or ((args.reactions or args.numerical_budget) and not args.dat) or (args.numerical_budget and not args.reactions):
        p.error('DAT and STA must be supplied together. A numerical budget requires reaction-hook output.')
    data, cables, seed = initial_data(args.reference, args.transfer)
    report = {'S10_reference': seed, 'scope': 'Mapped nodal and cable reference and, when supplied, four-stage output diagnostics. The run launcher binds the migrated input and material history. Source-to-CCX changes are reported in physical units without an invented acceptance threshold. A DAT RF sum cannot replace the condensed reaction hook.'}
    if args.dat:
        paths = [*args.dat, *args.sta, *args.reactions]
        before = {x: (x.stat().st_size, x.stat().st_mtime_ns) for x in paths}
        report['equilibrium'] = output_audit(args, data, cables, seed)
        report['outputs_sha256'] = {str(x): sha(x) for x in paths}
        require(all(before[x] == (x.stat().st_size, x.stat().st_mtime_ns) for x in paths), 'Solver outputs changed during audit')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(args.out)


if __name__ == '__main__':
    main()
