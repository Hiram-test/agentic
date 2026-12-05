"""Verify both CCX jobs in the direct S10 nonlinear wind run."""
from pathlib import Path

from verify_wind import MONITOR_NODES, _number, _verify_dat


def _check_steps(path, steps, begin, end_times):
    seen = {}
    accepted = 0
    last_time = begin
    with Path(path).open(encoding="ascii") as stream:
        for line in stream:
            row = line.split()
            if len(row) != 7 or not all(column.isdigit() for column in row[:4]):
                continue
            step, increment = int(row[0]), int(row[1])
            total, local, size = map(_number, row[4:])
            if step not in seen:
                if len(seen) >= len(steps) or step != steps[len(seen)]:
                    raise ValueError(f"Unexpected step in {path}: {line.rstrip()}")
                seen[step] = (0, 0., 0.)
            previous_increment = seen[step][0]
            if step != steps[len(seen)-1] or increment != previous_increment + 1:
                raise ValueError(f"Unexpected accepted increment in {path}: {line.rstrip()}")
            # STA prints rounded times. Tiny cutback increments can share a printed total.
            if total < last_time or min(local, size) <= 0 or size > .0250001:
                raise ValueError(f"Invalid direct-integration clock in {path}: {line.rstrip()}")
            accepted += 1
            seen[step] = increment, total, local
            last_time = total
    for step in steps:
        if step not in seen:
            raise ValueError(f"Missing CCX step {step} in {path}")
        _, total, local = seen[step]
        end = end_times[step]
        if abs(total-end) > 5e-4 or abs(local-(end-begin)) > 5e-4:
            raise ValueError(f"Incomplete CCX step {step} at total {total} in {path}")
        begin = end
    return accepted


def verify_direct(first_sta, first_dat, tail_sta, tail_dat):
    """Check accepted steps 1..13 and all U/V fields at global wind times .025..760."""
    ends = {step: min(step * 60.0, 760.0) for step in range(1, 14)}
    accepted = _check_steps(first_sta, (1,), 0.0, ends)
    accepted += _check_steps(tail_sta, tuple(range(2, 14)), 60.0, ends)
    first = _verify_dat(first_dat, "CW_MONITOR", MONITOR_NODES, 0.0, .025, 2400)
    last = _verify_dat(tail_dat, "CW_MONITOR", MONITOR_NODES, 60.0, .025, 28000)
    return {
        "monitor_node_count": len(MONITOR_NODES),
        "total_frames_per_field": first["frames_per_field"] + last["frames_per_field"],
        "finite_U_V_components": first["finite_U_V_components"] + last["finite_U_V_components"],
        "wind_duration_s": 760.,
        "completed_wind_steps": len(ends),
        "accepted_wind_increments": accepted,
        "first_job": first,
        "second_job": last,
    }
