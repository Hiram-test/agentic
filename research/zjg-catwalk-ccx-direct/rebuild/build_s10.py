#!/usr/bin/env python3
"""Generate v3 model and initial stress include files for the S10 gravity equilibrium."""
import argparse
from contextlib import ExitStack
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tempfile
from zipfile import ZipFile

import numpy as np


MODEL_SHA = "1833131d04f547b65671eed247442f18025114fca78136292e7eddb491f98385"
INPUTS = {
    "s10_generated_geometry_candidate.npz": "15d860b1390cb48c8606527399d94d93847ddf1a2f2074a08b0fcd1b13537319",
    "s10_cable_transfer_candidate.npz": "cf001ecb822d5b160ad4ccf2c71b226f943ff2e3ec6f884da2e0d018f92d4eb8",
    "s10_ccx_beam_enf_section_candidate.npz": "af289053d34299029645a8eb0484d0d1122287c57f7f28210fce76fba0b1d892",
    "s10_ccx_arm_section_candidate.npz": "ff9b4c657f3cb0395267b50c8e1d7092d25abe3a4fe4c417f9f4da2d6924c16a",
    "mini_ccx/kronrod50.json": "fee9849cbbbf2915eff027dbc8fcd0644f754a10d71fac5edfacc6781cee960f",
}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            digest.update(block)
    return digest.hexdigest()


def input_bytes(checkpoint, name):
    data = checkpoint.read(name)
    if hashlib.sha256(data).hexdigest() != INPUTS[name]:
        raise ValueError(f"Unexpected S10 member: {name}")
    return data


def arrays(checkpoint, name):
    with np.load(BytesIO(input_bytes(checkpoint, name)), allow_pickle=False) as a:
        return {k: a[k] for k in a.files}


def write_shifted_group(out, rows, members, seed, written):
    law = np.asarray(rows)
    if not len(members) or not np.all(np.diff(law[:, 1]) > 0):
        raise ValueError("Missing cable or invalid force/elongation table")
    force = law[:, 0]
    extension = law[:, 1]
    for eid in members:
        offset, target = seed[eid]
        residual = np.interp(offset, extension, force) - target
        if not np.isfinite(residual) or abs(residual) > 1e-3 or eid in written:
            raise ValueError(f"S10 cable {eid}: {residual} N or duplicate")
        # Keep the original element in its ROPE and global sets. Only its spring law changes.
        name = f"S10R{eid:08d}"
        out.write(f"*ELSET,ELSET={name}\n{eid}\n*SPRING,ELSET={name},NONLINEAR\n\n")
        # CCX distinguishes SPRINGA from a DOF declaration by the decimal point
        # in the first force token, even when the axial force equals zero.
        out.write(f"{force[0]:.13e},{extension[0]-offset:.14g}\n")
        np.savetxt(out, np.column_stack((force[1:], extension[1:]-offset)), fmt="%.14g,%.14g")
        written.add(eid)
    return len(members) * len(law)


def write_model(model, checkpoint, destination):
    geometry = arrays(checkpoint, "s10_generated_geometry_candidate.npz")
    node_ids = geometry["ccx_nodes"]
    nominal = geometry["unchanged_nominal_coordinates_mm"]
    current = nominal + geometry["s10_candidate_translation_mm"]
    if not np.array_equal(node_ids, np.arange(1, 302903)) or not np.isfinite(current).all():
        raise ValueError("Invalid S10 node mapping")
    cable = arrays(checkpoint, "s10_cable_transfer_candidate.npz")
    seed = dict(zip(cable["ccx_element"], zip(cable["original_curve_extension_for_s10_force_mm"],
                                               cable["s10_axial_force_N"])))
    written = set()
    mode = None
    active_group = None
    group_elements = {}
    rows = []
    springs = nodes = law_points = 0
    with model.open(encoding="ascii") as source, destination.open("w", encoding="ascii") as out:
        for line in source:
            s = line.strip()
            if not s or s.startswith("**"):
                if mode != "law":
                    out.write(line)
                continue
            if s.startswith("*"):
                if mode == "law":
                    law_points += write_shifted_group(out, rows, group_elements.pop(active_group), seed, written)
                    springs += 1
                    rows = []
                mode = None
                match = re.fullmatch(r"\*ELEMENT,TYPE=SPRINGA,ELSET=(ROPE\d+)", s)
                law = re.fullmatch(r"\*SPRING,ELSET=(ROPE\d+),NONLINEAR", s)
                if match:
                    active_group = match.group(1)
                    group_elements[active_group] = []
                    mode = "elements"
                elif law:
                    active_group = law.group(1)
                    mode = "law"
                    continue
                elif s.split(",")[0] == "*NODE":
                    mode = "nodes"
            elif mode == "nodes":
                raw_id, *xyz = s.split(",")
                idx = int(raw_id)-1
                if idx != nodes or not np.array_equal(np.asarray(xyz, float), nominal[idx]):
                    raise ValueError(f"Unexpected v3 coordinates or order at {raw_id}")
                nodes += 1
                line = f"{raw_id}," + ",".join(f"{v:.16g}" for v in current[idx]) + "\n"
            elif mode == "elements":
                group_elements[active_group].append(int(s.split(",", 1)[0]))
            elif mode == "law":
                rows.append(tuple(map(float, s.split(","))))
                continue
            out.write(line)
    if (springs, nodes, len(written), law_points) != (2505, 302902, 73692, 14591016) or set(seed) != written or group_elements:
        raise ValueError("Incomplete S10 geometry or spring model")
    return {"nodes":nodes, "original_cable_groups":springs, "shifted_cables":len(written),
            "retained_cable_law_points":law_points}


def write_stress(checkpoint, destination):
    quadrature = json.loads(input_bytes(checkpoint, "mini_ccx/kronrod50.json"))
    points = np.array(quadrature["points"]).reshape(50, 3)
    weights = np.array(quadrature["weights"])
    station = (points[:, 0] > 0).astype(int)
    gp = np.arange(1, 51)
    stats = {}
    seen_ids = set()
    with destination.open("w", encoding="ascii") as out:
        out.write("*INITIAL CONDITIONS,TYPE=STRESS\n")
        for kind, count in (("beam_enf",199024), ("arm",10156)):
            values = arrays(checkpoint, f"s10_ccx_{kind}_section_candidate.npz")
            ids = values["ccx_element"]
            id_set = set(ids)
            if len(id_set) != count or seen_ids.intersection(id_set):
                raise ValueError(f"Unexpected S10 {kind} element IDs")
            seen_ids.update(id_set)
            errors = np.zeros(6)
            for start in range(0, len(ids), 1000):
                batch = slice(start, start+1000)
                q = values["section_frame"][batch]
                dims = values["section_dims_mm"][batch]
                force = values["section_resultants_N_Nmm"][batch]
                if not np.isfinite(force).all() or not (dims > 0).all() or np.max(abs(q.transpose(0,2,1)@q - np.eye(3))) > 1e-10:
                    raise ValueError(f"Invalid {kind} section at row {start}")
                hy, hz = dims.T[:,:,None] / 2
                area = 4*hy*hz
                y = hy * points[None,:,2]
                z = -hz * points[None,:,1]
                n, vy, vz, torque, my, mz = np.moveaxis(force[:,station,:], -1, 0)
                coeff = 9*torque/(4*area*(hy**2 + hz**2))
                xx = n/area + 3*my*z/(area*hz**2) - 3*mz*y/(area*hy**2)
                xy = (1.5*vy/area-2*coeff*z) * (1-(y/hy)**2)
                xz = (1.5*vz/area+2*coeff*y) * (1-(z/hz)**2)
                resultants = np.stack((xx,xy,xz,y*xz-z*xy,z*xx,-y*xx),axis=-1)
                recovered = np.stack([np.einsum("s,nsk->nk",weights[station==i],resultants[:,station==i])*area/4
                                      for i in (0,1)],axis=1)
                errors = np.maximum(errors, np.max(abs(recovered-force)/np.maximum(abs(force),1),axis=(0,1)))
                ex,ey,ez = [q[:,None,:,i] for i in (0,1,2)]
                v = xx[:,:,None]*ex + xy[:,:,None]*ey + xz[:,:,None]*ez
                stress = np.column_stack([((ex[:,:,i]*v[:,:,j] + ex[:,:,j]*v[:,:,i])
                                          - xx*ex[:,:,i]*ex[:,:,j]).ravel()
                                         for i,j in ((0,0),(1,1),(2,2),(0,1),(0,2),(1,2))])
                fields = np.column_stack((np.repeat(ids[batch],50), np.tile(gp,len(force)), stress))
                np.savetxt(out,fields,fmt="%d,%d,%.13g,%.13g,%.13g,%.13g,%.13g,%.13g")
            if errors.max() >= 2e-7:
                raise ValueError(f"S10 {kind} stress resultant residual {errors}")
            stats[kind] = {"elements":count,"points_per_element":50,"resultant_relative_error":errors.tolist()}
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="v3 ZJG_CCX_NL_model.inp")
    parser.add_argument("--checkpoint", type=Path, required=True, help="S10静力初态_迁移检查点.zip")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if file_hash(args.model) != MODEL_SHA:
        parser.error("Input model SHA-256 differs from the S10 source mapping")
    args.output.mkdir(parents=True, exist_ok=True)
    # Commit both includes and the validation receipt only after validation has succeeded.
    with ExitStack() as context:
        tmp = Path(context.enter_context(tempfile.TemporaryDirectory(dir=args.output)))
        archive = context.enter_context(ZipFile(args.checkpoint))
        model = tmp/"S10_model.inp"
        stress = tmp/"S10_prestress.inp"
        print("Writing S10 geometry and cable constitutive tables", flush=True)
        stats = write_model(args.model, archive, model)
        print("Writing S10 initial stress at the 50 beam integration points", flush=True)
        stats["stress"] = write_stress(archive, stress)
        stats["model_source_sha256"] = MODEL_SHA
        stats["S10_transfer_member_sha256"] = INPUTS
        stats["output"] = {p.name: {"size":p.stat().st_size, "sha256":file_hash(p)} for p in (model, stress)}
        receipt = tmp/"s10_state.json"
        receipt.write_text(json.dumps(stats, indent=2)+"\n")
        for p in (model, stress, receipt):
            os.replace(p, args.output/p.name)
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
