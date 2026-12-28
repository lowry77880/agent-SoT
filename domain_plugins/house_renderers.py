"""Residential house domain view renderers (wall_assembly_spec, structural_schedule, mep_schedule).

Loaded declaratively via manifest.json ("plugins": ["domain_plugins/house_renderers.py"]).
Keeps core sot_pkg/ 100% domain-agnostic.
"""
from sot_pkg.calcs_dag import _match_calc_bindings, binding_state
from sot_pkg.core import canonical, short
from sot_pkg.views import _assembly_lines, _binding_brief, _fmt_val, _p, _req_lines


def render_wall_assembly_spec(st, snap, vs):
    L = [f"# Wall assembly spec — {snap['input_set']}", ""]
    sel = (vs or {}).get("select") or [k for k, v in snap["entities"].items() if v["kind"] == "assembly"]
    for sid in sel:
        e = snap["entities"].get(sid)
        if not e:
            L.append(f"- {sid}: not in input set")
        elif e["kind"] == "assembly":
            L += _assembly_lines(e) + [""]
    reqs = [s for s in sel if s in snap["requirements"]] or list(snap["requirements"])
    if reqs:
        L += ["## Governing requirements (layered, resolved)", ""]
        for s in reqs:
            L += _req_lines(snap["requirements"][s])
    return L


def render_structural_schedule(st, snap, vs):
    set_id = snap["input_set"]
    sh_matches = _match_calc_bindings(st, set_id, "structural-header")
    sp_matches = _match_calc_bindings(st, set_id, "slab-pier")
    sh = sh_matches[0] if sh_matches else None
    sp = sp_matches[0] if sp_matches else None
    L = [f"# Structural framing & foundation schedule — {set_id}", ""]
    if sh:
        sh_s = binding_state(st, sh)
        L.append(f"- **Framing header calc**: `{sh['id']}` ({sh['engine'].get('name')}@{sh['engine'].get('version')}) — "
                 f"status={sh['status']}, freshness={sh_s['freshness']}, input_hash={short(sh['input_hash'])}")
    else:
        L.append("- **Framing header calc**: _none bound on this input set_")
    if sp:
        sp_s = binding_state(st, sp)
        deps = f", deps={','.join(sp_s['depends_on'])}" if sp_s.get("depends_on") else ""
        L.append(f"- **Foundation pier/grade-beam calc**: `{sp['id']}` ({sp['engine'].get('name')}@{sp['engine'].get('version')}) — "
                 f"status={sp['status']}, freshness={sp_s['freshness']}, input_hash={short(sp['input_hash'])}{deps}")
    else:
        L.append("- **Foundation pier/grade-beam calc**: _none bound on this input set_")
    L.append("")

    L += ["## 1. Framing header & carry-beam schedule", ""]
    if sh and (sh.get("result") or {}).get("members"):
        res = sh["result"]
        basis = res.get("basis", {})
        L.append(f"_Basis: {basis.get('code', '')}; roof D={basis.get('roof_dead_psf')} psf, Lr={basis.get('roof_live_psf')} psf, Cd={basis.get('cd')}._")
        L += ["", "| member | location | span (ft) | total load (plf) | recommended section | max DCR | end reaction (lb) | min bearing (in) / jacks | status |",
              "|---|---|---:|---:|---|---:|---:|---|---|"]
        for m in res["members"]:
            ok = "PASS" if m.get("passes") else "FAIL"
            L.append(f"| `{m['id']}` | {m.get('location', '')} | {m.get('clear_span_ft')} | {m.get('w_total_plf')} | "
                     f"{m.get('recommended_section', '')} | {m.get('max_dcr')} | {m.get('end_reaction_lb')} | "
                     f"{m.get('min_bearing_in')} in / {m.get('min_jack_studs_per_end')} jack(s) | {ok} |")
        sm = res.get("summary", {})
        L += ["", f"**Summary**: {sm.get('member_count', len(res['members']))} members, "
              f"max end reaction = **{sm.get('max_end_reaction_lb')} lb**, all pass = {sm.get('all_members_pass', all(m.get('passes') for m in res['members']))}."]
    else:
        L.append("_No framing header results available._")
    L.append("")

    L += ["## 2. Foundation pier pad & PT grade-beam schedule", ""]
    if sp and (sp.get("result") or {}).get("supports"):
        res = sp["result"]
        basis = res.get("basis", {})
        L.append(f"_Basis: {basis.get('code', '')}; f'c={basis.get('fc_psi')} psi, q_allow={basis.get('q_allow_psf')} psf._")
        L += ["", "| member | support type | R_svc / P_u (lb) | pad / beam (in) | soil bearing | concrete bearing DCR | punching shear DCR (φVc) | gov DCR | status |",
              "|---|---|---:|---|---|---:|---|---:|---|"]
        for sup in res["supports"]:
            ok = "PASS" if sup.get("passes") else "FAIL"
            cb = sup.get("concrete_bearing_aci_22_8") or {}
            sb = sup.get("soil_bearing") or {}
            gb = sup.get("grade_beam_bearing") or {}
            ps = sup.get("punching_shear_aci_22_6") or {}
            if sup.get("pad_geometry_in"):
                geom_s = "×".join(str(x) for x in sup["pad_geometry_in"]) + " pad"
            elif gb.get("beam_section_in"):
                geom_s = "×".join(str(x) for x in gb["beam_section_in"]) + " PT beam"
            else:
                geom_s = "–"
            if sb:
                soil_s = f"{sb.get('q_actual_psf')} psf (DCR {sb.get('dcr')})"
            elif gb:
                soil_s = f"req dist {gb.get('required_distribution_length_ft')} ft @ {gb.get('net_soil_capacity_plf')} plf"
            else:
                soil_s = "–"
            punch_s = f"{ps.get('dcr_gross')} ({int(ps.get('phi_vc_lb', 0)):,} lb)" if ps else "n/a (grade beam)"
            L.append(f"| `{sup['member_id']}` | {sup.get('support_type', '')} | {sup.get('r_service_lb')} / {sup.get('pu_factored_lb')} | "
                     f"{geom_s} | {soil_s} | {cb.get('dcr', '–')} | {punch_s} | {sup.get('governing_dcr')} | {ok} |")
        sm = res.get("summary", {})
        L += ["", f"**Summary**: {sm.get('supports_checked', len(res['supports']))} supports checked, "
              f"max governing DCR = **{sm.get('max_governing_dcr')}**, all pass = {sm.get('all_supports_pass')}."]
        if sm.get("unthickened_4in_slab_punching_dcr") is not None:
            L.append(f"- _Control check_: unthickened 4.0 in slab punching shear DCR = **{sm['unthickened_4in_slab_punching_dcr']}** — confirms {sm.get('interior_pier_pad_in')} in thickened interior pier pad is required.")
    else:
        L.append("_No foundation pier/grade-beam results available._")

    wl_matches = _match_calc_bindings(st, set_id, "wind-lateral")
    wl = wl_matches[0] if wl_matches else None
    L += ["", "## 3. Wind lateral bracing & roof uplift (2021 IRC R602.10 / R802.11)", ""]
    if wl and (wl.get("result") or {}).get("wall_bracing"):
        wres = wl["result"]
        wb = wres.get("basis", {})
        wl_s = binding_state(st, wl)
        L.append(f"- **Lateral/uplift calc**: `{wl['id']}` ({wl['engine'].get('name')}@{wl['engine'].get('version')}) — "
                 f"status={wl['status']}, freshness={wl_s['freshness']}, input_hash={short(wl['input_hash'])}")
        L.append(f"_Basis: {wb.get('code', '')}; Vult={wb.get('wind_vult_mph')} mph, Exposure {wb.get('exposure_category')}, "
                 f"wall height={wb.get('wall_height_ft')} ft (h_factor={wb.get('height_factor')}), method={wb.get('bracing_method')}._")
        L += ["", "| braced wall line | orient | length (ft) | perp spacing (ft) | req (ft) | provided (ft) | panels | DCR | status |",
              "|---|---|---:|---:|---:|---:|---:|---:|---|"]
        for ln in (wres.get("wall_bracing") or {}).get("lines", []):
            ok = "PASS" if ln.get("passes") else "FAIL"
            L.append(f"| `{ln['id']}` | {ln.get('orientation', '')} | {ln.get('length_ft')} | {ln.get('perp_spacing_ft')} | "
                     f"{ln.get('required_braced_ft')} | {ln.get('provided_braced_ft')} | {ln.get('panel_count')} | {ln.get('dcr')} | {ok} |")
        ru = wres.get("roof_uplift") or {}
        sa = wres.get("sill_anchorage") or {}
        sm = wres.get("summary") or {}
        L += ["", f"- **Roof uplift**: net ASD = **{ru.get('net_uplift_plf')} plf** (**{ru.get('uplift_per_truss_lb')} lb/truss** @ {ru.get('truss_spacing_in')} in o.c.), "
                  f"specified connector **{ru.get('specified_connector')}** ({ru.get('specified_connector_asd_lb')} lb ASD, DCR={ru.get('uplift_dcr')}, "
                  f"{'PASS' if ru.get('uplift_pass') else 'FAIL'})."]
        L.append(f"- **Sill anchorage**: 1/2 in anchor bolts @ **{sa.get('specified_spacing_ft')} ft o.c.** "
                 f"(max allowed {sa.get('max_allowed_spacing_ft')} ft o.c., {'PASS' if sa.get('anchor_bolts_pass') else 'FAIL'}). "
                 f"Overall lateral_pass = **{sm.get('lateral_pass')}**.")
    else:
        L.append("_No wind lateral / roof uplift results bound on this input set._")

    slab = snap["entities"].get("assembly.slab.cz2a")
    if slab:
        L += ["", "## 4. Foundation assembly notes & provenance",
              f"- `assembly.slab.cz2a` v{slab['version']} ({slab['status']}) — {_p(slab['provenance'])}"]
        for x in (slab.get("data", {}).get("assumptions") or [])[:4]:
            L.append(f"  - {_fmt_val(x)}")
    return L


def render_mep_schedule(st, snap, vs):
    set_id = snap["input_set"]
    mj_m = _match_calc_bindings(st, set_id, "manual-j-lite")
    dv_m = _match_calc_bindings(st, set_id, "duct-vent")
    nc_m = _match_calc_bindings(st, set_id, "nec-220-load")
    pl_m = _match_calc_bindings(st, set_id, "plumbing-dhw")
    mj = mj_m[0] if mj_m else None
    dv = dv_m[0] if dv_m else None
    nc = nc_m[0] if nc_m else None
    pl = pl_m[0] if pl_m else None
    L = [f"# MEP & ventilation schedule — {set_id}", ""]
    for label, b in (("HVAC load (Manual J-lite)", mj), ("Duct & ERV (Manual D / 62.2)", dv),
                     ("Electrical service (NEC 220)", nc), ("Plumbing & DHW (IPC WSFU / HPWH)", pl)):
        if b:
            bs = binding_state(st, b)
            deps = f", deps={','.join(bs['depends_on'])}" if bs.get("depends_on") else ""
            L.append(f"- **{label}**: `{b['id']}` ({b['engine'].get('name')}@{b['engine'].get('version')}) — "
                     f"status={b['status']}, freshness={bs['freshness']}, input_hash={short(b['input_hash'])}{deps}")
        else:
            L.append(f"- **{label}**: _none bound on this input set_")
    L.append("")

    hvac = snap["entities"].get("system.hvac", {}).get("data", {})
    elec = snap["entities"].get("system.electrical", {}).get("data", {})

    L += ["## 1. HVAC load & equipment sizing (Manual J-lite)", ""]
    if mj and (mj.get("result") or {}).get("summary"):
        sm = mj["result"]["summary"]
        L += ["| metric | value |", "|---|---:|",
              f"| Cooling sensible / latent / total | {sm.get('cooling_sensible_btuh')} / {sm.get('cooling_latent_btuh')} / **{sm.get('cooling_total_btuh')} BTU/h** (SHR {sm.get('sensible_heat_ratio')}) |",
              f"| Heating design load | **{sm.get('heating_total_btuh')} BTU/h** |",
              f"| Exact / nominal tonnage | {sm.get('cooling_exact_tons')} / **{sm.get('recommended_nominal_tons')} tons** ({sm.get('cooling_sqft_per_ton')} sq ft/ton) |",
              f"| Design supply airflow | **{sm.get('design_supply_cfm')} CFM** |"]
        if hvac:
            dehum = hvac.get("dehumidifier", {})
            L += ["", f"- Equipment: {hvac.get('primary_system', '—')}; backup heat={hvac.get('backup_heat_kw', '—')} kW; filtration={hvac.get('filtration', '—')}",
                  f"- Dehumidifier: {dehum.get('type', '—')} ({dehum.get('nominal_capacity_pints_day', '—')} pints/day)"]
    else:
        L.append("_No Manual J-lite results available._")
    L.append("")

    L += ["## 2. Duct sizing, static pressure & ASHRAE 62.2 ERV balance", ""]
    if dv and (dv.get("result") or {}).get("summary"):
        sm = dv["result"]["summary"]
        erv_ok = "PASS" if sm.get("erv_meets_62_2") else "FAIL"
        duct_ok = "PASS" if sm.get("duct_sizing_passes") else "FAIL"
        L += ["| check | design | limit / req | status |", "|---|---:|---:|---|",
              f"| Total external static pressure (TESP) | {sm.get('actual_tesp_in_wg')} in. w.g. (DCR {sm.get('tesp_dcr')}) | {sm.get('rated_tesp_in_wg')} in. w.g. | {duct_ok} |",
              f"| Supply trunks (west / east) | {sm.get('west_supply_trunk')} / {sm.get('east_supply_trunk')} in | < 700 fpm | {duct_ok} |",
              f"| Central return trunk | {sm.get('central_return_trunk')} in | < 600 fpm | {duct_ok} |",
              f"| ASHRAE 62.2 ERV continuous airflow | **{sm.get('specified_erv_cfm')} CFM** (margin {sm.get('erv_margin_cfm'):+.1f} CFM) | {sm.get('ashrae_62_2_q_fan_required_cfm')} CFM (Qtot={sm.get('ashrae_62_2_q_tot_cfm')}, Qinf={sm.get('ashrae_62_2_q_inf_credit_cfm')}) | **{erv_ok}** |"]
    else:
        L.append("_No duct/ventilation results available._")
    L.append("")

    L += ["## 3. Electrical service sizing (NEC 220.82 optional)", ""]
    if nc and (nc.get("result") or {}).get("summary"):
        sm = nc["result"]["summary"]
        L += ["| metric | value |", "|---|---:|",
              f"| Total calculated load | **{sm.get('total_calculated_va')} VA** |",
              f"| Required service amps @ 240V | **{sm.get('required_amps_at_240v')} A** (governing HVAC: {sm.get('hvac_governing_mode')}) |",
              f"| Fits 200A without load mgmt | {sm.get('fits_200a_without_load_mgmt')} |",
              f"| Recommended service panel | **{sm.get('recommended_service_panel')}** |"]
        if elec:
            cands = "/".join(f"{a}A" for a in (elec.get("candidate_service_amps") or [])) or "—"
            L += ["", f"- Basis: {elec.get('voltage_v', '—')}V {elec.get('phase', '—')}-phase, candidate panels={cands}; EVSE={elec.get('ev_charger_va', '—')} VA ({elec.get('ev_charger_note', '—')})"]
    else:
        L.append("_No NEC 220 electrical results available._")
    L.append("")

    plumb = snap["entities"].get("system.plumbing", {}).get("data", {})
    L += ["## 4. Plumbing, IPC WSFU & HPWH hot-water sizing (2021 IPC / IECC R403.5)", ""]
    if pl and (pl.get("result") or {}).get("summary"):
        sm = pl["result"]["summary"]
        hyd_ok = "PASS" if sm.get("hydraulics_pass") else "FAIL"
        fhr_ok = "PASS" if sm.get("hpwh_fhr_passes") else "FAIL"
        elec_ok = "PASS" if sm.get("electrical_va_consistent") else "MISMATCH"
        L += ["| check | design | limit / req | status |", "|---|---:|---:|---|",
              f"| Total WSFU / peak demand | **{sm.get('total_wsfu')} WSFU** -> **{sm.get('peak_demand_gpm')} GPM** | 2021 IPC Table E103.3 | — |",
              f"| Main supply velocity ({sm.get('main_pipe_spec')}) | {sm.get('main_velocity_fps')} fps | <= {sm.get('max_cold_velocity_fps')} fps | {hyd_ok} |",
              f"| Residual pressure @ critical fixture | **{sm.get('residual_pressure_psi')} psi** (static {sm.get('static_pressure_psi')} psi) | >= {sm.get('min_residual_pressure_psi')} psi | {hyd_ok} |",
              f"| HPWH First-Hour Rating (FHR) | **{sm.get('hpwh_fhr_gph')} GPH** (margin {sm.get('fhr_margin_gph'):+.1f} GPH) | {sm.get('peak_hour_dhw_gph')} GPH peak | **{fhr_ok}** |",
              f"| Demand recirc wait / standby loss | {sm.get('recirc_wait_sec')} s ({sm.get('recirc_loop_loss_kwh_yr')} kWh/yr) | IECC R403.5 (R-{sm.get('pipe_insulation_r')}) | PASS |",
              f"| Annual DHW energy / CZ 2A cooling credit | **{sm.get('annual_dhw_kwh')} kWh/yr** (-{sm.get('annual_cooling_credit_kwh')} kWh/yr HVAC) | UEF {sm.get('hpwh_uef')} | — |",
              f"| Electrical VA sync (system.electrical) | {sm.get('hpwh_nameplate_va')} VA | {sm.get('electrical_panel_hpwh_va')} VA | {elec_ok} |"]
        if plumb:
            hp = plumb.get("water_heater", {})
            L += ["", f"- Water heater: {hp.get('type', '—')} ({hp.get('tank_gal', '—')} gal, UEF {hp.get('uef', '—')}, {hp.get('location', '—')}); piping={plumb.get('piping_material', '—')}"]
    else:
        L.append("_No plumbing/DHW results available._")
    return L


def render_wall_assembly_spec_json(st, snap, vs, base):
    set_id = snap["input_set"]
    wall = snap["entities"].get("assembly.wall.ext.cz2a")
    ua = (_match_calc_bindings(st, set_id, "envelope-ua") or [None])[0]
    req_id = "requirement.ext_wall.thermal_vapor_air"
    req_res = snap["requirements"].get(req_id)
    base.update({
        "wall_assembly": {
            "id": wall["id"], "version": wall["version"], "status": wall["status"],
            "title": wall.get("title"), "data": wall.get("data"),
        } if wall else None,
        "effective_requirements": {
            p: v.get("effective") for p, v in (req_res.get("parameters") or {}).items()
        } if req_res else {},
        "requirement_conflicts": req_res.get("conflicts", []) if req_res else [],
        "envelope_ua": _binding_brief(st, ua),
    })
    return base


def render_structural_schedule_json(st, snap, vs, base):
    set_id = snap["input_set"]
    sh = (_match_calc_bindings(st, set_id, "structural-header") or [None])[0]
    sp = (_match_calc_bindings(st, set_id, "slab-pier") or [None])[0]
    wl = (_match_calc_bindings(st, set_id, "wind-lateral") or [None])[0]
    slab = snap["entities"].get("assembly.slab.cz2a")
    base.update({
        "bindings": {
            "structural_header": _binding_brief(st, sh),
            "slab_pier": _binding_brief(st, sp),
            "wind_lateral": _binding_brief(st, wl),
        },
        "headers": ((sh or {}).get("result") or {}).get("members", []),
        "foundation_supports": ((sp or {}).get("result") or {}).get("supports", []),
        "lateral_bracing": {
            "wall_bracing": ((wl or {}).get("result") or {}).get("wall_bracing"),
            "roof_uplift": ((wl or {}).get("result") or {}).get("roof_uplift"),
            "sill_anchorage": ((wl or {}).get("result") or {}).get("sill_anchorage"),
        } if wl and wl.get("result") else None,
        "slab_assembly": {"id": slab["id"], "version": slab["version"], "status": slab["status"]} if slab else None,
    })
    return base


def render_mep_schedule_json(st, snap, vs, base):
    set_id = snap["input_set"]
    mj = (_match_calc_bindings(st, set_id, "manual-j-lite") or [None])[0]
    dv = (_match_calc_bindings(st, set_id, "duct-vent") or [None])[0]
    nc = (_match_calc_bindings(st, set_id, "nec-220-load") or [None])[0]
    pl = (_match_calc_bindings(st, set_id, "plumbing-dhw") or [None])[0]
    base.update({
        "bindings": {
            "manual_j_lite": _binding_brief(st, mj),
            "duct_vent": _binding_brief(st, dv),
            "nec_220_load": _binding_brief(st, nc),
            "plumbing_dhw": _binding_brief(st, pl),
        },
        "systems": {
            k: {"version": snap["entities"][k]["version"], "status": snap["entities"][k]["status"]}
            for k in ("system.hvac", "system.electrical", "system.plumbing") if k in snap["entities"]
        },
    })
    return base


RENDERERS = {
    "wall_assembly_spec": {
        "markdown": render_wall_assembly_spec,
        "json": render_wall_assembly_spec_json,
    },
    "structural_schedule": {
        "markdown": render_structural_schedule,
        "json": render_structural_schedule_json,
    },
    "mep_schedule": {
        "markdown": render_mep_schedule,
        "json": render_mep_schedule_json,
    },
}

INVARIANTS = [
    {
        "id": "wall.ci_layer_matches_thermal_params",
        "description": "Exterior wall continuous insulation layer must stay in sync with thermal_params",
        "severity": "error",
        "entity_id": "assembly.wall.ext.cz2a",
        "input_sets": "active",
        "when": {"path": "thermal_params.ci_r", "op": "exists"},
        "assert": {
            "all": [
                {
                    "path": "layers_outside_to_inside[2].thickness",
                    "op": "matches_number",
                    "ref_path": "thermal_params.ci_thickness_in",
                    "tolerance": 0.01,
                    "zero_words": ["none", "omitted", "n/a"],
                },
                {
                    "path": "layers_outside_to_inside[2].property",
                    "op": "matches_number",
                    "ref_path": "thermal_params.ci_r",
                    "pattern": r"R-(\d+(?:\.\d+)?)",
                    "tolerance": 0.01,
                    "zero_words": ["none", "omitted", "n/a"],
                },
            ]
        },
    }
]


# ---- Residential MCP prompts (moved out of core mcp_server in Cycle 35; core stays domain-neutral)
# Each render(ctx, args) returns {description, messages}. ctx carries live store state.

def _prompt_architect_review(ctx, args):
    st, title, def_set = ctx["st"], ctx["title"], ctx["default_input_set"]
    head_evt, head_hash, ev_count = ctx["head_event"], ctx["log_head"], ctx["event_count"]
    oi, prelim = ctx["open_issues"], ctx["preliminary"]
    target_set = args.get("input_set") or def_set or "default"
    focus = args.get("focus")
    focus_line = f"- Prioritize focus area: `{focus}`.\n" if focus else ""
    text = (
        f"You are acting as `architect` reviewing **{title}** (head: `{head_evt}`, {ev_count} events, input_set: `{target_set}`).\n\n"
        f"Live store snapshot:\n"
        f"- Open issues: {len(oi)}\n"
        f"- Preliminary entities ({len(prelim)}): {', '.join(prelim[:10]) or 'none'}\n\n"
        f"Workflow:\n"
        f"1. Read `sot://views/view.agent_brief?input_set={target_set}` and `sot://input-sets/{target_set}`.\n"
        f"{focus_line}"
        f"2. Run `query` with `kind=binding`, `input_set={target_set}`, `active_only=true` to verify all calculations are fresh.\n"
        f"3. Inspect any Preliminary entities via `sot://entities/<id>?input_set={target_set}` and propose revisions with `--expected-head {head_hash[:12] if head_hash else ''}` or run `simulate` first for design tradeoffs."
    )
    return {
        "description": "Architect design review workflow grounded in current store state.",
        "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
    }


def _prompt_energy_tradeoff(ctx, args):
    st, title, def_set = ctx["st"], ctx["title"], ctx["default_input_set"]
    head_evt, head_hash, ev_count = ctx["head_event"], ctx["log_head"], ctx["event_count"]
    oi, prelim = ctx["open_issues"], ctx["preliminary"]
    base_set = args.get("baseline_set") or def_set or "default"
    cand_set = args.get("candidate_set")
    goal = args.get("parameter_goal") or "evaluate envelope/system performance vs cost tradeoffs"
    other_sets = sorted(k for k in st["input_sets"] if k != base_set)
    cand_hint = cand_set or (other_sets[-1] if other_sets else "<candidate-input-set>")
    text = (
        f"You are acting as `energy_modeler` evaluating tradeoffs on **{title}** (baseline: `{base_set}`, head: `{head_evt}`).\n"
        f"Goal: {goal}\n\n"
        f"Workflow:\n"
        f"1. Call `compare` between `{base_set}` and `{cand_hint}` (optionally scoping with `calcs` / `fields`).\n"
        f"2. To test a new parameter hypothesis without mutating the store, call `simulate` with RFC 7396 `revisions` and inspect `calc_diffs`.\n"
        f"3. Verify downstream binding freshness before proposing a new scenario input set or committing with `simulate` (`commit=true`, `expected_head={head_hash[:12] if head_hash else ''}`)."
    )
    return {
        "description": "Energy/performance tradeoff analysis workflow.",
        "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
    }


def _prompt_inspector_audit(ctx, args):
    st, title, def_set = ctx["st"], ctx["title"], ctx["default_input_set"]
    head_evt, head_hash, ev_count = ctx["head_event"], ctx["log_head"], ctx["event_count"]
    oi, prelim = ctx["open_issues"], ctx["preliminary"]
    target_set = args.get("input_set") or def_set or "default"
    since_evt = args.get("since_event")
    reqs = sorted(eid for eid, e in st["entities"].items() if e.get("kind") == "requirement")
    delta_step = (
        f"1. Call `delta` with `since={since_evt}` to inspect every entity, binding, and issue changed since the last audit.\n"
        if since_evt else
        f"1. Read `sot://index` and call `validate` (`strict=true`) to confirm hash-chain and schema integrity.\n"
    )
    text = (
        f"You are acting as `inspector` auditing **{title}** (input_set: `{target_set}`, head: `{head_evt}`).\n"
        f"Requirements on record ({len(reqs)}): {', '.join(reqs[:10]) or 'none'}\n\n"
        f"Workflow:\n"
        f"{delta_step}"
        f"2. Inspect effective layered requirements via `sot://requirements/<id>?input_set={target_set}` to verify code-layer minimums are not relaxed by owner/builder layers.\n"
        f"3. Run `check_stale` (`active_only=true`) and review provenance evidence on all Calculated/Verified records before issuing status changes or raising compliance issues."
    )
    return {
        "description": "Inspector / code-official compliance audit workflow.",
        "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
    }


PROMPTS = [
    {"name": 'architect-review', "description": 'Role-scoped architect design review workflow grounded in live store state, active input set, and open issues.',
     "arguments": [{'name': 'input_set', 'description': 'Target input set id (default: store default_input_set)', 'required': False}, {'name': 'focus', 'description': 'Optional subsystem or entity prefix to prioritize', 'required': False}],
     "render": _prompt_architect_review},
    {"name": 'energy-tradeoff', "description": 'Role-scoped energy/performance tradeoff workflow using compare, dry-run simulate, and calc binding freshness checks.',
     "arguments": [{'name': 'baseline_set', 'description': 'Baseline input set id (default: store default_input_set)', 'required': False}, {'name': 'candidate_set', 'description': 'Optional candidate scenario input set id to compare', 'required': False}, {'name': 'parameter_goal', 'description': 'Optional target metric or design change to evaluate', 'required': False}],
     "render": _prompt_energy_tradeoff},
    {"name": 'inspector-audit', "description": 'Role-scoped inspector / code-official audit workflow for code-layer requirements, provenance, staleness, and verification.',
     "arguments": [{'name': 'input_set', 'description': 'Target input set id (default: store default_input_set)', 'required': False}, {'name': 'since_event', 'description': 'Optional event_id for incremental delta audit', 'required': False}],
     "render": _prompt_inspector_audit},
]

# Residential entity kinds and regulatory evidence kinds (core keeps only domain-neutral ones).
ENTITY_KINDS = ["wall", "opening", "space"]
EVIDENCE_KINDS = ["code_citation", "statute", "ordinance"]

ROLE_PERMISSIONS = {
    "architect":           {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "structural_engineer": {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "energy_modeler":      {"discover", "read", "propose", "bind-calc", "view"},
    "homeowner":           {"discover", "read", "propose", "view", "promote"},
    "general_contractor":  {"discover", "read", "propose", "bind-calc", "view"},
    "inspector":           {"discover", "read", "propose", "view", "verify"},
    "code_official":       {"discover", "read", "propose", "view", "verify", "promote"},
}
