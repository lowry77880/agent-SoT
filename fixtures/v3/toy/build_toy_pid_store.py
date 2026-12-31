#!/usr/bin/env python3
"""Build the generic v3 Slice 2 toy P&ID store and sample stamped SVG under fixtures/v3/toy/."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SOT = str(REPO_ROOT / "sot.py")
TOY_DIR = Path(__file__).resolve().parent


def run_sot(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", token]
    cmd += list(args)
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"sot.py {' '.join(args)} failed ({p.returncode}):\n{p.stdout}\n{p.stderr}")
    return p.stdout


def build_toy_pid_store(store_dir, svg_out=None):
    store_dir = Path(store_dir)
    if store_dir.exists():
        shutil.rmtree(store_dir)
    store_dir.mkdir(parents=True, exist_ok=True)

    run_sot(store_dir, "init", str(store_dir), "--name", "toy-pid-v3", "--title", "Toy P&ID Store (v3 Slice 2)", "--actor", "builder", "--role", "admin")
    mpath = store_dir / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    m["schema_version"] = "3.0"
    m["v3_enabled"] = True
    mpath.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8")

    # Line spec (fact-once)
    run_sot(store_dir, "pid", "add", "line_spec.cs150", "--kind", "line_spec", "--tag", "CS-150",
            "--data", json.dumps({
                "class_code": "CS-150",
                "material": "ASTM A106 Gr.B",
                "corrosion_allowance": "3.0 mm",
                "pressure_rating": "ASME Class 150",
                "temp_limits": "-29 to 400 C",
                "nde_class": "10% RT",
            }), "--role", "contributor", "--actor", "pid-agent")

    # Equipment with nozzles
    run_sot(store_dir, "pid", "add", "equipment.v101", "--kind", "equipment", "--tag", "V-101", "--sheet", "PID-001",
            "--title", "Feed Surge Vessel",
            "--data", json.dumps({
                "equipment_type": "vessel",
                "design_pressure": {"v": 150, "unit": "psig"},
                "nozzles": [
                    {"port_id": "N1", "size": "4 in", "rating": "150#", "side": "left", "service": "inlet"},
                    {"port_id": "N2", "size": "4 in", "rating": "150#", "side": "right", "service": "outlet"},
                ],
            }), "--role", "contributor", "--actor", "pid-agent")

    run_sot(store_dir, "pid", "add", "equipment.p101", "--kind", "equipment", "--tag", "P-101", "--sheet", "PID-001",
            "--title", "Feed Transfer Pump",
            "--data", json.dumps({
                "equipment_type": "pump",
                "design_flow": {"v": 120, "unit": "gpm"},
                "nozzles": [
                    {"port_id": "N1", "size": "4 in", "rating": "150#", "side": "left", "service": "suction"},
                    {"port_id": "N2", "size": "3 in", "rating": "150#", "side": "right", "service": "discharge"},
                ],
            }), "--role", "contributor", "--actor", "pid-agent")

    run_sot(store_dir, "pid", "add", "equipment.e101", "--kind", "equipment", "--tag", "E-101", "--sheet", "PID-001",
            "--title", "Feed Preheater",
            "--data", json.dumps({
                "equipment_type": "exchanger",
                "duty": {"v": 1.2, "unit": "MW"},
                "nozzles": [
                    {"port_id": "N1", "size": "3 in", "rating": "150#", "side": "left", "service": "tube_in"},
                    {"port_id": "N2", "size": "3 in", "rating": "150#", "side": "right", "service": "tube_out"},
                ],
            }), "--role", "contributor", "--actor", "pid-agent")

    # Process lines referencing line_spec.cs150 (fact-once)
    run_sot(store_dir, "pid", "add", "process_line.l101", "--kind", "process_line", "--tag", "4-P-101-CS150", "--sheet", "PID-001",
            "--data", json.dumps({
                "from_object": "equipment.v101", "from_port": "N2",
                "to_object": "equipment.p101", "to_port": "N1",
                "line_spec_ref": "line_spec.cs150",
                "nominal_size": "4 in",
                "fluid_service": "process_feed",
                "insulation": "none",
            }), "--role", "contributor", "--actor", "pid-agent")

    run_sot(store_dir, "pid", "add", "process_line.l102", "--kind", "process_line", "--tag", "3-P-102-CS150", "--sheet", "PID-001",
            "--data", json.dumps({
                "from_object": "equipment.p101", "from_port": "N2",
                "to_object": "equipment.e101", "to_port": "N1",
                "line_spec_ref": "line_spec.cs150",
                "nominal_size": "3 in",
                "fluid_service": "process_feed",
                "insulation": "personal_protection",
            }), "--role", "contributor", "--actor", "pid-agent")

    # Valves
    run_sot(store_dir, "pid", "add", "valve.xv101", "--kind", "valve", "--tag", "XV-101", "--sheet", "PID-001",
            "--data", json.dumps({"valve_type": "gate", "fail_position": "none", "line_ref": "process_line.l101"}),
            "--role", "contributor", "--actor", "pid-agent")

    run_sot(store_dir, "pid", "add", "valve.fcv101", "--kind", "valve", "--tag", "FCV-101", "--sheet", "PID-001",
            "--data", json.dumps({"valve_type": "control", "fail_position": "FC", "line_ref": "process_line.l102"}),
            "--role", "contributor", "--actor", "pid-agent")

    # Instruments and control loop
    run_sot(store_dir, "pid", "add", "instrument.ft101", "--kind", "instrument", "--tag", "FT-101", "--sheet", "PID-001",
            "--data", json.dumps({
                "function": "transmitter",
                "measured_variable": "flow",
                "connected_to": {"object_id": "process_line.l102", "port_id": "TAP"},
            }), "--role", "contributor", "--actor", "pid-agent")

    run_sot(store_dir, "pid", "add", "instrument.fic101", "--kind", "instrument", "--tag", "FIC-101", "--sheet", "PID-001",
            "--data", json.dumps({
                "function": "controller",
                "measured_variable": "flow",
            }), "--role", "contributor", "--actor", "pid-agent")

    run_sot(store_dir, "pid", "add", "control_loop.loop101", "--kind", "control_loop", "--tag", "LOOP-101", "--sheet", "PID-001",
            "--data", json.dumps({
                "sensors": ["instrument.ft101"],
                "controller": "instrument.fic101",
                "final_elements": ["valve.fcv101"],
                "interlocks": [{"trigger": "low_low_flow", "action": "trip_pump_p101", "sil_tier": "SIL-1"}],
            }), "--role", "contributor", "--actor", "pid-agent")

    # Link instruments to control_loop
    run_sot(store_dir, "pid", "edit", "instrument.ft101", "--data", json.dumps({"loop_ref": "control_loop.loop101"}),
            "--role", "contributor", "--actor", "pid-agent")
    run_sot(store_dir, "pid", "edit", "instrument.fic101", "--data", json.dumps({"loop_ref": "control_loop.loop101"}),
            "--role", "contributor", "--actor", "pid-agent")

    # Typed connections
    run_sot(store_dir, "pid", "connect", "conn.proc.l101", "--type", "process",
            "--from-object", "equipment.v101", "--from-port", "N2",
            "--to-object", "equipment.p101", "--to-port", "N1", "--line-id", "process_line.l101",
            "--role", "contributor", "--actor", "pid-agent")
    run_sot(store_dir, "pid", "connect", "conn.proc.l102", "--type", "process",
            "--from-object", "equipment.p101", "--from-port", "N2",
            "--to-object", "equipment.e101", "--to-port", "N1", "--line-id", "process_line.l102",
            "--role", "contributor", "--actor", "pid-agent")
    run_sot(store_dir, "pid", "connect", "conn.imp.ft101", "--type", "impulse",
            "--from-object", "process_line.l102", "--from-port", "TAP",
            "--to-object", "instrument.ft101", "--to-port", "PROCESS",
            "--role", "contributor", "--actor", "pid-agent")
    run_sot(store_dir, "pid", "connect", "conn.sig.ft_fic", "--type", "signal",
            "--from-object", "instrument.ft101", "--from-port", "SIGNAL_OUT",
            "--to-object", "instrument.fic101", "--to-port", "SIGNAL_IN",
            "--role", "contributor", "--actor", "pid-agent")
    run_sot(store_dir, "pid", "connect", "conn.sig.fic_fcv", "--type", "signal",
            "--from-object", "instrument.fic101", "--from-port", "SIGNAL_OUT",
            "--to-object", "valve.fcv101", "--to-port", "ACTUATOR",
            "--role", "contributor", "--actor", "pid-agent")

    # Initialize persisted layout once
    run_sot(store_dir, "pid", "layout", "init", "PID-001", "--role", "contributor", "--actor", "pid-agent")

    # Render stamped SVG if requested
    if svg_out:
        run_sot(store_dir, "view", "render-pid", "PID-001", "--strict-fit", "--output", str(svg_out))


if __name__ == "__main__":
    default_store = TOY_DIR / "pid-store"
    default_svg = TOY_DIR / "pid-sample" / "PID-001.svg"
    build_toy_pid_store(default_store, svg_out=default_svg)
    print(f"Built toy P&ID store at {default_store} and rendered {default_svg}")
