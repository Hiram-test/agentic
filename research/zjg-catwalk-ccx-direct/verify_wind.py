"""Check the completed CCX v3 wind stages and monitor time series."""

import math
from pathlib import Path
import re


# From *NSET,NSET=CW_MONITOR in the frozen v3 loads include.
MONITOR_NODES = frozenset((
    43, 80, 117, 302, 490, 529, 666, 10963, 11000, 11037, 11222, 11410,
    11449, 11586, 14061, 14098, 14135, 14320, 14508, 14547, 14684, 24981,
    25018, 25055, 25240, 25428, 25467, 25604, 28473, 28852, 29239, 29341,
    29424, 49893, 50272, 50659, 50761, 50844, 51321, 51700, 52087, 52189,
    52272, 72741, 73120, 73507, 73609, 73692,
))
END_TIMES = tuple((5 + i, 3.2 + min(60 * (i + 1), 760)) for i in range(13))
HEADER = re.compile(
    r"^\s*(displacements|velocities) \([^)]*\) for set (\S+) and time\s+(\S+)\s*$",
    re.IGNORECASE,
)
LONG_EXPONENT = re.compile(r"^([+-]?\d*\.\d+)([+-]\d{3})$")


def _number(token):
    try:
        value = float(token)
    except ValueError:
        # In E13.6 output Fortran omits E when the exponent needs three digits.
        match = LONG_EXPONENT.fullmatch(token)
        if match:
            value = float(match[1] + "E" + match[2])
        else:
            value = float(token.replace("D", "E").replace("d", "e"))
    if not math.isfinite(value):
        raise ValueError(f"Non-finite CCX output: {token}")
    return value


def _verify_sta(path, ends):
    last = {}
    with Path(path).open(encoding="ascii") as stream:
        for line in stream:
            row = line.split()
            # CCX marks rejected attempts in the ATT column with a U.
            if len(row) != 7 or not all(x.isdigit() for x in row[:4]):
                continue
            step = int(row[0])
            increment = int(row[1])
            if step in last and (increment <= last[step][0] or step != max(last)):
                raise ValueError(f"Out-of-order accepted increment at step {step}: {line.strip()}")
            last[step] = increment, _number(row[4]), _number(row[5])
    previous_time = 3.2
    for step, end in ends:
        if step not in last:
            raise ValueError(f"No accepted increments found in STA for wind step {step}")
        _, total, local = last[step]
        if max(abs(total - end), abs(local - (end - previous_time))) > 5e-4:
            raise ValueError(f"Wind step {step} stopped at total {total}, step time {local}")
        previous_time = end
    if max(last) != ends[-1][0]:
        raise ValueError("Unexpected step after the last wind stage")
    return sum(v[0] for k, v in last.items() if k >= ends[0][0])


def _verify_dat(path, set_name, nodes, start, interval, count):
    frame = {"displacements": 0, "velocities": 0}
    active = None
    seen_nodes = set()
    with Path(path).open(encoding="ascii") as stream:
        for line_no, line in enumerate(stream, 1):
            # Blank lines occur between the header and its first numeric row.
            if not line.strip():
                continue
            if active is not None:
                row = line.split()
                if len(row) != 4 or not row[0].isdigit():
                    raise ValueError(f"Truncated {active} block at DAT line {line_no}")
                node = int(row[0])
                if node not in nodes or node in seen_nodes:
                    raise ValueError(f"Unexpected or repeated node {node} at DAT line {line_no}")
                for token in row[1:]:
                    _number(token)
                seen_nodes.add(node)
                if len(seen_nodes) == len(nodes):
                    active = None
                continue
            if line.lstrip()[0].isdigit():
                raise ValueError(f"Unexpected numeric row at DAT line {line_no}")
            header = HEADER.fullmatch(line)
            if not header:
                continue
            field, printed_set, time_token = header.groups()
            if printed_set.upper() != set_name.upper():
                raise ValueError(f"Unexpected DAT output set {printed_set} at line {line_no}")
            field = field.lower()
            time = _number(time_token)
            frame[field] += 1
            expected = start + frame[field] * interval
            # Seven significant digits in DAT headers up to total time 763.2 s.
            if frame[field] > count or abs(time - expected) > min(1e-4, interval / 4):
                raise ValueError(f"DAT {field} time {time} at line {line_no}, expected {expected}")
            seen_nodes.clear()
            active = field
    if active or any(n != count for n in frame.values()):
        raise ValueError(f"Incomplete DAT monitor output: complete U/V frames required = {count}, "
                         f"headers read = {frame}, partial block = {active}")
    return {
        "monitor_set": set_name, "monitor_node_count": len(nodes), "frames_per_field": count,
        "first_total_time_s": start + interval, "last_total_time_s": start + interval * count,
        "response_interval_s": interval, "finite_U_V_components": count * len(nodes) * 6,
    }


def verify_wind(path_sta, path_dat):
    """Return 13-step/48-node coverage; raise ValueError for incomplete or invalid results.

    Pass the STA and DAT from the standalone wind760 job after the solver exits.
    """
    increments = _verify_sta(path_sta, END_TIMES)
    result = _verify_dat(path_dat, "CW_MONITOR", MONITOR_NODES, 3.2, 0.025, 30_400)
    result.update(accepted_wind_increments=increments, completed_wind_steps=13,
                  final_step=17, wind_duration_s=760.0)
    return result
