# Blind Evaluation Run 9 — Redcliff Cement Works (v3.4.0, commit de71c54)

## Setup — 2038-05-09T08:00:00Z

#### Setup.1.init.RC-LIB (CLI | RC-LIB | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z init /tmp/rc-eval-run9/stores/RC-LIB --v3 --name RC-LIB --actor ingrid.solberg --role admin`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 0 -> 6 (Δ=6) | **Log SHA-256:** `MISSING` -> `fc879351ce67`
- **Output:** ```json
initialized store 'RC-LIB' at /tmp/rc-eval-run9/stores/RC-LIB (project=project.rc_lib, default_input_set=baseline-v1, events=6, calcs_dir=calcs)
```

#### Setup.1.init.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z init /tmp/rc-eval-run9/stores/RC-PLANT --v3 --name RC-PLANT --actor ingrid.solberg --role admin`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 0 -> 6 (Δ=6) | **Log SHA-256:** `MISSING` -> `8fa51c6063d5`
- **Output:** ```json
initialized store 'RC-PLANT' at /tmp/rc-eval-run9/stores/RC-PLANT (project=project.rc_plant, default_input_set=baseline-v1, events=6, calcs_dir=calcs)
```

#### Setup.1.init.RC-GATE (CLI | RC-GATE | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z init /tmp/rc-eval-run9/stores/RC-GATE --v3 --name RC-GATE --actor ingrid.solberg --role admin`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 0 -> 6 (Δ=6) | **Log SHA-256:** `MISSING` -> `1235d413d62d`
- **Output:** ```json
initialized store 'RC-GATE' at /tmp/rc-eval-run9/stores/RC-GATE (project=project.rc_gate, default_input_set=baseline-v1, events=6, calcs_dir=calcs)
```

#### Setup.1.init.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z init /tmp/rc-eval-run9/stores/RC-TRAIN --v3 --name RC-TRAIN --actor ingrid.solberg --role admin`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 0 -> 6 (Δ=6) | **Log SHA-256:** `MISSING` -> `b13e29a5e6f6`
- **Output:** ```json
initialized store 'RC-TRAIN' at /tmp/rc-eval-run9/stores/RC-TRAIN (project=project.rc_train, default_input_set=baseline-v1, events=6, calcs_dir=calcs)
```

#### Setup.1.init.RC-TRAIN-INIT (CLI | RC-TRAIN-INIT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z init /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --v3 --test-mode --name RC-TRAIN-INIT --actor ingrid.solberg --role admin`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 0 -> 7 (Δ=7) | **Log SHA-256:** `MISSING` -> `17425786bd94`
- **Output:** ```json
initialized store 'RC-TRAIN-INIT' at /tmp/rc-eval-run9/stores/RC-TRAIN-INIT (project=project.rc_train_init, default_input_set=baseline-v1, events=7, calcs_dir=calcs)
```

#### Setup.2.reg.clinker_cooler (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:clinker_cooler --title clinker_cooler --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:clinker_cooler"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0007
- **Mutation delta:** 6 -> 7 (Δ=1) | **Log SHA-256:** `fc879351ce67` -> `698f85b718b6`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:clinker_cooler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:clinker_cooler",
      "payload": {
        "title": "clinker_cooler",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 7,
      "event_id": "evt-0007",
      "prev_hash": "4e32988c900ae0bab5c7d7897af46410198926ac7103f0e6cd0f917d65aca077",
      "hash": "0f561b30032d6f85145d3b6a4374e1ab0d83ee5f34255f3ffb2221b178964621"
    }
  ]
}
```

#### Setup.2.pub.clinker_cooler (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:clinker_cooler --version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"clinker_rate\": {\"min\": 15, \"max\": 60, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"min\": 900, \"max\": 1500, \"unit\": \"K\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}}, \"expected\": {\"grate_margin_k\": {\"v\": 270, \"unit\": \"K\"}, \"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}, \"mass_flow\": {\"v\": 30, \"unit\": \"kg/s\"}, \"blower_power\": {\"v\": 480, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:clinker_cooler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0008
- **Mutation delta:** 7 -> 8 (Δ=1) | **Log SHA-256:** `698f85b718b6` -> `bf0d832ba4f1`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:clinker_cooler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:clinker_cooler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "clinker_rate": {
                "v": 30,
                "unit": "kg/s"
              },
              "clinker_temp": {
                "v": 1200,
                "unit": "K"
              }
            },
            "expected": {
              "grate_margin_k": {
                "v": 270,
                "unit": "K"
              },
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              },
              "mass_flow": {
                "v": 30,
                "unit": "kg/s"
              },
              "blower_power": {
                "v": 480,
                "unit": ...<truncated>
```

#### Setup.2.sub.clinker_cooler (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:clinker_cooler --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:clinker_cooler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0009
- **Mutation delta:** 8 -> 9 (Δ=1) | **Log SHA-256:** `bf0d832ba4f1` -> `449d0b3be25d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:clinker_cooler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:clinker_cooler 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 9,
      "event_id": "evt-0009",
      "prev_hash": "411e70cc1d9c5a229d7df67d30438afcde18890c02521cd95f41818f3530f1ff",
      "hash": "beeeffef8e65413092fcc22e8aff27c4007088659ef4eef46971429894175983"
    }
  ]
}
```

#### Setup.2.qual.clinker_cooler (CLI | RC-LIB | farah.mansour | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-09T08:00:00Z calc-qual qualify calculator:clinker_cooler --version 1.0.0 --role qualifier --actor farah.mansour --rationale "Qualify calculator:clinker_cooler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0010
- **Mutation delta:** 9 -> 10 (Δ=1) | **Log SHA-256:** `449d0b3be25d` -> `6c611fd84bae`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:clinker_cooler",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify calculator:clinker_cooler 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 10,
      "event_id": "evt-0010",
      "prev_hash": "beeeffef8e65413092fcc22e8aff27c4007088659ef4eef46971429894175983",
      "hash": "539c51aaae1c9fe71a7659b35f29a4c5d8d0eadc90d68a7e716fc1430b70e5a1"
    }
  ]
}
```

#### Setup.2.reg.blower_rule (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:blower_rule --title blower_rule --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:blower_rule"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0011
- **Mutation delta:** 10 -> 11 (Δ=1) | **Log SHA-256:** `6c611fd84bae` -> `eb763ac3f55c`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:blower_rule",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:blower_rule",
      "payload": {
        "title": "blower_rule",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 11,
      "event_id": "evt-0011",
      "prev_hash": "539c51aaae1c9fe71a7659b35f29a4c5d8d0eadc90d68a7e716fc1430b70e5a1",
      "hash": "45884d2537eecf2b08b159cade6a9d8a1871e52771b5487007097b0c5260505e"
    }
  ]
}
```

#### Setup.2.pub.blower_rule (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:blower_rule --version 1.0.0 --code-sha256 dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"blower_power\": {\"min\": 0, \"max\": 2000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"values\": [{\"v\": 300, \"unit\": \"kW\"}, {\"v\": 600, \"unit\": \"kW\"}]}, \"expected\": {\"drive_kw\": {\"v\": 720, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:blower_rule 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0012
- **Mutation delta:** 11 -> 12 (Δ=1) | **Log SHA-256:** `eb763ac3f55c` -> `564e8281a9c7`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:blower_rule",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:blower_rule 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "values": [
                {
                  "v": 300,
                  "unit": "kW"
                },
                {
                  "v": 600,
                  "unit": "kW"
                }
              ]
            },
            "expected": {
              "drive_kw": {
                "v": 720,
                "unit": "kW"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": ...<truncated>
```

#### Setup.2.sub.blower_rule (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:blower_rule --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:blower_rule 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0013
- **Mutation delta:** 12 -> 13 (Δ=1) | **Log SHA-256:** `564e8281a9c7` -> `89c5397da6a1`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:blower_rule",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:blower_rule 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 13,
      "event_id": "evt-0013",
      "prev_hash": "80451f54b2f3c06e6c90ae50b10b3f714e34531346a41e7d9dd22eecf745b50c",
      "hash": "360bb9d8e5846aad800d1b684021a7af50b16e7654be84a4f891330d5cf563cc"
    }
  ]
}
```

#### Setup.2.qual.blower_rule (CLI | RC-LIB | farah.mansour | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-09T08:00:00Z calc-qual qualify calculator:blower_rule --version 1.0.0 --role qualifier --actor farah.mansour --rationale "Qualify calculator:blower_rule 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0014
- **Mutation delta:** 13 -> 14 (Δ=1) | **Log SHA-256:** `89c5397da6a1` -> `ad32322d0510`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:blower_rule",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify calculator:blower_rule 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 14,
      "event_id": "evt-0014",
      "prev_hash": "360bb9d8e5846aad800d1b684021a7af50b16e7654be84a4f891330d5cf563cc",
      "hash": "22628bc395049174ace6a3a6fdbd399183bb7a959cd93301a0ca7953b2dca8db"
    }
  ]
}
```

#### Setup.2.reg.whr_boiler (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:whr_boiler --title whr_boiler --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:whr_boiler"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0015
- **Mutation delta:** 14 -> 15 (Δ=1) | **Log SHA-256:** `ad32322d0510` -> `0a2346585231`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:whr_boiler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:whr_boiler",
      "payload": {
        "title": "whr_boiler",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 15,
      "event_id": "evt-0015",
      "prev_hash": "22628bc395049174ace6a3a6fdbd399183bb7a959cd93301a0ca7953b2dca8db",
      "hash": "0ad6991e95e4aa62c55b52c52a34ad2567ca7532f301be55f6b109608fca207f"
    }
  ]
}
```

#### Setup.2.pub.whr_boiler (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:whr_boiler --version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"whr_duty\": {\"min\": 0, \"max\": 150000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}}, \"expected\": {\"steam_tph\": {\"v\": 36, \"unit\": \"t/h\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:whr_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0016
- **Mutation delta:** 15 -> 16 (Δ=1) | **Log SHA-256:** `0a2346585231` -> `caa638d44dca`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:whr_boiler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:whr_boiler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "whr_duty": {
            "min": 0,
            "max": 150000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              }
            },
            "expected": {
              "steam_tph": {
                "v": 36,
                "unit": "t/h"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 16,
      "event_id": "evt-0016",
      "prev_hash": "0ad6991e95e4aa62c55b52c52a34ad2567ca7532f301...<truncated>
```

#### Setup.2.sub.whr_boiler (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:whr_boiler --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:whr_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0017
- **Mutation delta:** 16 -> 17 (Δ=1) | **Log SHA-256:** `caa638d44dca` -> `97a500e5ab53`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:whr_boiler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:whr_boiler 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 17,
      "event_id": "evt-0017",
      "prev_hash": "ba5caf887f57767a94ab40d39f4d3c231cd6dd968ec9370fa831cccdba14b640",
      "hash": "faf5ec377233ae77b0605bc50a116ac38f1696910204866252ec8f209cca1566"
    }
  ]
}
```

#### Setup.2.qual.whr_boiler (CLI | RC-LIB | farah.mansour | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-09T08:00:00Z calc-qual qualify calculator:whr_boiler --version 1.0.0 --role qualifier --actor farah.mansour --rationale "Qualify calculator:whr_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0018
- **Mutation delta:** 17 -> 18 (Δ=1) | **Log SHA-256:** `97a500e5ab53` -> `9bb275ffe765`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:whr_boiler",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify calculator:whr_boiler 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 18,
      "event_id": "evt-0018",
      "prev_hash": "faf5ec377233ae77b0605bc50a116ac38f1696910204866252ec8f209cca1566",
      "hash": "923ec91ed4735919788a171b7092826b495fbe46fab939e8bd7466a0e9654b02"
    }
  ]
}
```

#### Setup.2.reg.grate_safety (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:grate_safety --title grate_safety --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:grate_safety"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0019
- **Mutation delta:** 18 -> 19 (Δ=1) | **Log SHA-256:** `9bb275ffe765` -> `256f460de612`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:grate_safety",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:grate_safety",
      "payload": {
        "title": "grate_safety",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 19,
      "event_id": "evt-0019",
      "prev_hash": "923ec91ed4735919788a171b7092826b495fbe46fab939e8bd7466a0e9654b02",
      "hash": "d8bedf04e94cfdcf989a120cfe9b22841414141833233082ebad1cbfd3ef03e2"
    }
  ]
}
```

#### Setup.2.pub.grate_safety (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:grate_safety --version 1.0.0 --code-sha256 e5786f7e5893cd99040394bb610e833b468b2303292f5e5f2904af4917c31da2 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"curr_margin\": {\"min\": 0, \"max\": 500, \"unit\": \"K\"}, \"worst_margin\": {\"min\": 0, \"max\": 500, \"unit\": \"K\"}, \"base_margin\": {\"min\": 0, \"max\": 500, \"unit\": \"K\"}, \"dust_bias_k\": {\"min\": 0, \"max\": 500, \"unit\": \"K\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"curr_margin\": {\"v\": 270, \"unit\": \"K\"}, \"worst_margin\": {\"v\": 150, \"unit\": \"K\"}, \"base_margin\": {\"v\": 270, \"unit\": \"K\"}, \"dust_bias_k\": {\"v\": 100, \"unit\": \"K\"}}, \"expected\": {\"net_margin_k\": {\"v\": 234.5, \"unit\": \"K\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:grate_safety 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0020
- **Mutation delta:** 19 -> 20 (Δ=1) | **Log SHA-256:** `256f460de612` -> `7bc06ca7511e`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:grate_safety",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:grate_safety 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "e5786f7e5893cd99040394bb610e833b468b2303292f5e5f2904af4917c31da2",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "curr_margin": {
            "min": 0,
            "max": 500,
            "unit": "K"
          },
          "worst_margin": {
            "min": 0,
            "max": 500,
            "unit": "K"
          },
          "base_margin": {
            "min": 0,
            "max": 500,
            "unit": "K"
          },
          "dust_bias_k": {
            "min": 0,
            "max": 500,
            "unit": "K"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "curr_margin": {
                "v": 270,
                "unit": "K"
              },
              "worst_margin": {
                "v": 150,
                "unit": "K"
              },
              "base_margin": {
                "v": 270,
                "unit": "K"
              },
              "dust_bias_k": {
                "v": 100,
                "unit": "K"
              }
            },
        ...<truncated>
```

#### Setup.2.sub.grate_safety (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:grate_safety --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:grate_safety 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0021
- **Mutation delta:** 20 -> 21 (Δ=1) | **Log SHA-256:** `7bc06ca7511e` -> `82a0a2643bef`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:grate_safety",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:grate_safety 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 21,
      "event_id": "evt-0021",
      "prev_hash": "4e85792b22157fbcb949d5e9a696520a5f6c60c196a58750b95b513ae6cdc089",
      "hash": "c59a835016cf8e219b0302938d90c71db120805cb9cab0a0ee478294306a9995"
    }
  ]
}
```

#### Setup.2.qual.grate_safety (CLI | RC-LIB | farah.mansour | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-09T08:00:00Z calc-qual qualify calculator:grate_safety --version 1.0.0 --role qualifier --actor farah.mansour --rationale "Qualify calculator:grate_safety 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0022
- **Mutation delta:** 21 -> 22 (Δ=1) | **Log SHA-256:** `82a0a2643bef` -> `18bac7ae49b4`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:grate_safety",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify calculator:grate_safety 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 22,
      "event_id": "evt-0022",
      "prev_hash": "c59a835016cf8e219b0302938d90c71db120805cb9cab0a0ee478294306a9995",
      "hash": "3f5c1e8c9eae7b38035fc763b4e8635cb64921cf9d812fff0312bf4aa279e49f"
    }
  ]
}
```

#### Setup.2.reg.line_power_sum (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:line_power_sum --title line_power_sum --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:line_power_sum"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0023
- **Mutation delta:** 22 -> 23 (Δ=1) | **Log SHA-256:** `18bac7ae49b4` -> `7ef359dbb34f`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:line_power_sum",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:line_power_sum",
      "payload": {
        "title": "line_power_sum",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 23,
      "event_id": "evt-0023",
      "prev_hash": "3f5c1e8c9eae7b38035fc763b4e8635cb64921cf9d812fff0312bf4aa279e49f",
      "hash": "c5ad7d1f066eb2629b006b347224b0543b9ede63ce940338cf268e49ea289358"
    }
  ]
}
```

#### Setup.2.pub.line_power_sum (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:line_power_sum --version 1.0.0 --code-sha256 096f4aadbc0fee80e0468bcc6b0e46ae64c1b3bcbc0a552763057d51e6224e9f --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"blower_power\": {\"min\": 0, \"max\": 2000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"values\": [{\"v\": 400, \"unit\": \"kW\"}, {\"v\": 600, \"unit\": \"kW\"}]}, \"expected\": {\"case_count\": 2, \"total_blower_kw\": {\"v\": 1000, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:line_power_sum 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0024
- **Mutation delta:** 23 -> 24 (Δ=1) | **Log SHA-256:** `7ef359dbb34f` -> `0740cd733359`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:line_power_sum",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:line_power_sum 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "096f4aadbc0fee80e0468bcc6b0e46ae64c1b3bcbc0a552763057d51e6224e9f",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "values": [
                {
                  "v": 400,
                  "unit": "kW"
                },
                {
                  "v": 600,
                  "unit": "kW"
                }
              ]
            },
            "expected": {
              "case_count": 2,
              "total_blower_kw": {
                "v": 1000,
                "unit": "kW"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_a...<truncated>
```

#### Setup.2.sub.line_power_sum (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:line_power_sum --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:line_power_sum 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0025
- **Mutation delta:** 24 -> 25 (Δ=1) | **Log SHA-256:** `0740cd733359` -> `5b401caf2d41`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:line_power_sum",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:line_power_sum 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 25,
      "event_id": "evt-0025",
      "prev_hash": "27bf61328399798e17dab74ffc61ee7da851d8055db49e4394fcb57b8900cbc5",
      "hash": "e942a6127832000fc57dc7e9b959c2f8ff8cf4bfef2054b7a1e5f03bfc311864"
    }
  ]
}
```

#### Setup.2.qual.line_power_sum (CLI | RC-LIB | farah.mansour | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-09T08:00:00Z calc-qual qualify calculator:line_power_sum --version 1.0.0 --role qualifier --actor farah.mansour --rationale "Qualify calculator:line_power_sum 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0026
- **Mutation delta:** 25 -> 26 (Δ=1) | **Log SHA-256:** `5b401caf2d41` -> `27b2e7bb9fb6`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:line_power_sum",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify calculator:line_power_sum 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 26,
      "event_id": "evt-0026",
      "prev_hash": "e942a6127832000fc57dc7e9b959c2f8ff8cf4bfef2054b7a1e5f03bfc311864",
      "hash": "5af1e8968294164bfe3ee485026e11c3f90f3bc70fd9c359b6dafe3352d9ee09"
    }
  ]
}
```

#### Setup.2.reg.draft_blower_rule (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:draft_blower_rule --title draft_blower_rule --discipline process --role contributor --actor lucia.morales --rationale "Register draft_blower_rule"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0027
- **Mutation delta:** 26 -> 27 (Δ=1) | **Log SHA-256:** `27b2e7bb9fb6` -> `a07fbc12da02`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:draft_blower_rule",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register draft_blower_rule",
      "payload": {
        "title": "draft_blower_rule",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 27,
      "event_id": "evt-0027",
      "prev_hash": "5af1e8968294164bfe3ee485026e11c3f90f3bc70fd9c359b6dafe3352d9ee09",
      "hash": "3aefe61f58ce0ab6c8e0f4bb10b01b5f855e609cce0e55f856ed7cd0d9ee3248"
    }
  ]
}
```

#### Setup.2.pub.draft_blower_rule (CLI | RC-LIB | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:draft_blower_rule --version 1.0.0 --code-sha256 dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"blower_power\": {\"min\": 0, \"max\": 2000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"values\": [{\"v\": 300, \"unit\": \"kW\"}, {\"v\": 600, \"unit\": \"kW\"}]}, \"expected\": {\"drive_kw\": {\"v\": 720, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish draft_blower_rule 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0028
- **Mutation delta:** 27 -> 28 (Δ=1) | **Log SHA-256:** `a07fbc12da02` -> `8d92dec0d732`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:draft_blower_rule",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish draft_blower_rule 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "values": [
                {
                  "v": 300,
                  "unit": "kW"
                },
                {
                  "v": 600,
                  "unit": "kW"
                }
              ]
            },
            "expected": {
              "drive_kw": {
                "v": 720,
                "unit": "kW"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp":...<truncated>
```

#### Setup.2.adopt.clinker_cooler (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:clinker_cooler --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:clinker_cooler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0007
- **Mutation delta:** 6 -> 7 (Δ=1) | **Log SHA-256:** `8fa51c6063d5` -> `e52c64858bbf`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:clinker_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:clinker_cooler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0010",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 7,
      "event_id": "evt-0007",
      "prev_hash": "e5ecd565d665365270b008944429a845f499f83eb1da7f54597139781be56c37",
      "hash": "f97458eb1973ae0b97b2865ee9145ff01d0a5cbe986e31a89a51b89f2694db0c"
    }
  ]
}
```

#### Setup.2.adopt.blower_rule (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:blower_rule --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:blower_rule 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0008
- **Mutation delta:** 7 -> 8 (Δ=1) | **Log SHA-256:** `e52c64858bbf` -> `385df680e120`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:blower_rule",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:blower_rule 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0014",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 8,
      "event_id": "evt-0008",
      "prev_hash": "f97458eb1973ae0b97b2865ee9145ff01d0a5cbe986e31a89a51b89f2694db0c",
      "hash": "558a96b819e4558677a6925c0696db51548e2e01def7c80ccb7b79940ab207f0"
    }
  ]
}
```

#### Setup.2.adopt.whr_boiler (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:whr_boiler --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:whr_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0009
- **Mutation delta:** 8 -> 9 (Δ=1) | **Log SHA-256:** `385df680e120` -> `0328d5e61bb9`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:whr_boiler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:whr_boiler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0018",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "whr_duty": {
            "min": 0,
            "max": 150000,
            "unit": "kW"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 9,
      "event_id": "evt-0009",
      "prev_hash": "558a96b819e4558677a6925c0696db51548e2e01def7c80ccb7b79940ab207f0",
      "hash": "713fa40782fb341e6e41626aeacaf0b74c92b12776cc6a85d1f896a8aa1daf1b"
    }
  ]
}
```

#### Setup.2.adopt.grate_safety (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:grate_safety --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:grate_safety 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0010
- **Mutation delta:** 9 -> 10 (Δ=1) | **Log SHA-256:** `0328d5e61bb9` -> `6eb974c5839c`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:grate_safety",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:grate_safety 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "e5786f7e5893cd99040394bb610e833b468b2303292f5e5f2904af4917c31da2",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0022",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "curr_margin": {
            "min": 0,
            "max": 500,
            "unit": "K"
          },
          "worst_margin": {
            "min": 0,
            "max": 500,
            "unit": "K"
          },
          "base_margin": {
            "min": 0,
            "max": 500,
            "unit": "K"
          },
          "dust_bias_k": {
            "min": 0,
            "max": 500,
            "unit": "K"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 10,
      "event_id": "evt-0010",
      "prev_hash": "713fa40782fb341e6e41626aeacaf0b74c92b12776cc...<truncated>
```

#### Setup.2.adopt.line_power_sum (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:line_power_sum --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:line_power_sum 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0011
- **Mutation delta:** 10 -> 11 (Δ=1) | **Log SHA-256:** `6eb974c5839c` -> `205a937584da`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:line_power_sum",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:line_power_sum 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "096f4aadbc0fee80e0468bcc6b0e46ae64c1b3bcbc0a552763057d51e6224e9f",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0026",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 11,
      "event_id": "evt-0011",
      "prev_hash": "d7848cdcd94fcf48ce5e34996e1d21fc669fd13e0d5426ee4a43e570a4a6bf83",
      "hash": "322536e9fa36b41239b7d9166be88d982492a4edb94666bd17a21087451e5481"
    }
  ]
}
```

#### Setup.3.create_cooler.RC-PLANT (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject eq.cooler_k5 --kind equipment --title "Line K-5 Clinker Cooler" --data "{\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}, \"grate_alloy\": \"hk40-cast\", \"blower_vendor\": \"Stonebridge Kiln Systems\"}" --role contributor --actor birchwood --rationale "Create eq.cooler_k5" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0012
- **Mutation delta:** 11 -> 12 (Δ=1) | **Log SHA-256:** `205a937584da` -> `623fbdbf020f`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.cooler_k5",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create eq.cooler_k5",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "clinker_rate": {
          "v": 30,
          "unit": "kg/s"
        },
        "clinker_temp": {
          "v": 1200,
          "unit": "K"
        },
        "grate_alloy": "hk40-cast",
        "blower_vendor": "Stonebridge Kiln Systems"
      },
      "kind": "equipment",
      "title": "Line K-5 Clinker Cooler"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 12,
    "event_id": "evt-0012",
    "prev_hash": "322536e9fa36b41239b7d9166be88d982492a4edb94666bd17a21087451e5481",
    "hash": "a429870431d3d5d071081d4984463fa012648ada743888709e23e6214ee7265f"
  }
}
```

#### Setup.3.acc_clinker_rate.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field clinker_rate --role admin --actor ingrid.solberg --rationale "Accept clinker_rate" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0013
- **Mutation delta:** 12 -> 13 (Δ=1) | **Log SHA-256:** `623fbdbf020f` -> `4d21527d77c0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept clinker_rate",
      "payload": {
        "field": "clinker_rate",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 13,
      "event_id": "evt-0013",
      "prev_hash": "a429870431d3d5d071081d4984463fa012648ada743888709e23e6214ee7265f",
      "hash": "1e02ca9684e5ce036481d869e33b0a8f963a2d4ee464af81008cbbf52cb4818f"
    }
  ]
}
```

#### Setup.3.acc_clinker_temp.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field clinker_temp --role admin --actor ingrid.solberg --rationale "Accept clinker_temp" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0014
- **Mutation delta:** 13 -> 14 (Δ=1) | **Log SHA-256:** `4d21527d77c0` -> `b4ba5e9f019b`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept clinker_temp",
      "payload": {
        "field": "clinker_temp",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 14,
      "event_id": "evt-0014",
      "prev_hash": "1e02ca9684e5ce036481d869e33b0a8f963a2d4ee464af81008cbbf52cb4818f",
      "hash": "2e1a664a30284f5b2467c3180065135c62f031fa3138527f4f1eeb304762cc33"
    }
  ]
}
```

#### Setup.3.acc_grate_alloy.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field grate_alloy --role admin --actor ingrid.solberg --rationale "Accept grate_alloy" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0015
- **Mutation delta:** 14 -> 15 (Δ=1) | **Log SHA-256:** `b4ba5e9f019b` -> `dbd431f560c7`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept grate_alloy",
      "payload": {
        "field": "grate_alloy",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 15,
      "event_id": "evt-0015",
      "prev_hash": "2e1a664a30284f5b2467c3180065135c62f031fa3138527f4f1eeb304762cc33",
      "hash": "6502b3bd5d8ce047c273c543c5a9104ecbd3b3b7f742d484bdd79a8ca94a9676"
    }
  ]
}
```

#### Setup.3.acc_blower_vendor.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field blower_vendor --role admin --actor ingrid.solberg --rationale "Accept blower_vendor" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0016
- **Mutation delta:** 15 -> 16 (Δ=1) | **Log SHA-256:** `dbd431f560c7` -> `bc22bd7ca34a`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept blower_vendor",
      "payload": {
        "field": "blower_vendor",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 16,
      "event_id": "evt-0016",
      "prev_hash": "6502b3bd5d8ce047c273c543c5a9104ecbd3b3b7f742d484bdd79a8ca94a9676",
      "hash": "3226d12078de970243f9ae655aeeb8146fde466ddf5e5b9d27af7a8a6719ad67"
    }
  ]
}
```

#### Setup.3.create_cooler.RC-TRAIN (CLI | RC-TRAIN | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject eq.cooler_k5 --kind equipment --title "Line K-5 Clinker Cooler" --data "{\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}, \"grate_alloy\": \"hk40-cast\", \"blower_vendor\": \"Stonebridge Kiln Systems\"}" --role contributor --actor birchwood --rationale "Create eq.cooler_k5" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0007
- **Mutation delta:** 6 -> 7 (Δ=1) | **Log SHA-256:** `b13e29a5e6f6` -> `d83d1bab22c2`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.cooler_k5",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create eq.cooler_k5",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "clinker_rate": {
          "v": 30,
          "unit": "kg/s"
        },
        "clinker_temp": {
          "v": 1200,
          "unit": "K"
        },
        "grate_alloy": "hk40-cast",
        "blower_vendor": "Stonebridge Kiln Systems"
      },
      "kind": "equipment",
      "title": "Line K-5 Clinker Cooler"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 7,
    "event_id": "evt-0007",
    "prev_hash": "fa8d07adc562bb190acc852a811aca6b851028c7bc28c26adaf8894d0238f037",
    "hash": "ba6fe2650c709f25a956508f9cf204469c10592cb515b206ec42c4afec7d1d69"
  }
}
```

#### Setup.3.acc_clinker_rate.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field clinker_rate --role admin --actor ingrid.solberg --rationale "Accept clinker_rate" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0008
- **Mutation delta:** 7 -> 8 (Δ=1) | **Log SHA-256:** `d83d1bab22c2` -> `52d9d27e16e6`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept clinker_rate",
      "payload": {
        "field": "clinker_rate",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 8,
      "event_id": "evt-0008",
      "prev_hash": "ba6fe2650c709f25a956508f9cf204469c10592cb515b206ec42c4afec7d1d69",
      "hash": "cf354e0f5a1c5d095b8702ae3740dd03abe25df1748977260535f3097b169c9f"
    }
  ]
}
```

#### Setup.3.acc_clinker_temp.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field clinker_temp --role admin --actor ingrid.solberg --rationale "Accept clinker_temp" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0009
- **Mutation delta:** 8 -> 9 (Δ=1) | **Log SHA-256:** `52d9d27e16e6` -> `3e2372d0ab48`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept clinker_temp",
      "payload": {
        "field": "clinker_temp",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 9,
      "event_id": "evt-0009",
      "prev_hash": "cf354e0f5a1c5d095b8702ae3740dd03abe25df1748977260535f3097b169c9f",
      "hash": "5e73730c8cf6ba1a505141cc72372f27644aebe3a7774dfdb69f75b13f4f57f5"
    }
  ]
}
```

#### Setup.3.acc_grate_alloy.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field grate_alloy --role admin --actor ingrid.solberg --rationale "Accept grate_alloy" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0010
- **Mutation delta:** 9 -> 10 (Δ=1) | **Log SHA-256:** `3e2372d0ab48` -> `d17c8049b2f0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept grate_alloy",
      "payload": {
        "field": "grate_alloy",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 10,
      "event_id": "evt-0010",
      "prev_hash": "5e73730c8cf6ba1a505141cc72372f27644aebe3a7774dfdb69f75b13f4f57f5",
      "hash": "a5e700d0a8b51fc011cf22f837fdbffbd55f4c0f24844d46bc5486cb11cb508f"
    }
  ]
}
```

#### Setup.3.acc_blower_vendor.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z governed-reads accept eq.cooler_k5 --field blower_vendor --role admin --actor ingrid.solberg --rationale "Accept blower_vendor" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0011
- **Mutation delta:** 10 -> 11 (Δ=1) | **Log SHA-256:** `d17c8049b2f0` -> `25ccda3fdb58`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.cooler_k5",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Accept blower_vendor",
      "payload": {
        "field": "blower_vendor",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 11,
      "event_id": "evt-0011",
      "prev_hash": "a5e700d0a8b51fc011cf22f837fdbffbd55f4c0f24844d46bc5486cb11cb508f",
      "hash": "00b29f016cab8da3333b7729c8bb28d215b5686a5c8340cf5ff8c439307333da"
    }
  ]
}
```

#### Setup.3.policy_show (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z policy show`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 16 -> 16 (Δ=0) | **Log SHA-256:** `bc22bd7ca34a` -> `bc22bd7ca34a`
- **Output:** ```json
{
  "source": "manifest",
  "as_of": null,
  "policy": {
    "source": "manifest",
    "mode": "off",
    "rules": [],
    "read_scopes": {},
    "source_trust_tiers": [
      "regulator",
      "client_spec",
      "approved_design",
      "standard",
      "vendor_data",
      "calculated",
      "assumption"
    ],
    "separation_of_duties": {
      "conflict_resolution": false,
      "change_approval": false,
      "waiver_approval": false
    },
    "allow_floor_waivers": false,
    "policy_admins": [
      "admin",
      "architect",
      "governance",
      "lead",
      "owner"
    ]
  }
}
```

#### Setup.3.policy_update (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z policy update --policy "{\"source\": \"manifest\", \"mode\": \"off\", \"rules\": [], \"read_scopes\": {}, \"source_trust_tiers\": [\"regulator\", \"client_spec\", \"approved_design\", \"standard\", \"vendor_data\", \"calculated\", \"assumption\"], \"separation_of_duties\": {\"conflict_resolution\": false, \"change_approval\": false, \"waiver_approval\": false}, \"allow_floor_waivers\": false, \"policy_admins\": [\"admin\", \"architect\", \"governance\", \"lead\", \"owner\"], \"operating_cases\": {\"locked_fields\": [\"eq.cooler_k5.grate_alloy\"], \"allowed_categories\": [\"production\", \"warmup\", \"turndown\"]}}" --role admin --actor ingrid.solberg --rationale "Set operating_cases locked_fields and allowed_categories" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0017
- **Mutation delta:** 16 -> 17 (Δ=1) | **Log SHA-256:** `bc22bd7ca34a` -> `2f8ca2dc1c98`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "policy.updated",
    "subject": "policy.authority",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Set operating_cases locked_fields and allowed_categories",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Verified",
    "payload": {
      "policy": {
        "source": "manifest",
        "mode": "off",
        "rules": [],
        "read_scopes": {},
        "source_trust_tiers": [
          "regulator",
          "client_spec",
          "approved_design",
          "standard",
          "vendor_data",
          "calculated",
          "assumption"
        ],
        "separation_of_duties": {
          "conflict_resolution": false,
          "change_approval": false,
          "waiver_approval": false
        },
        "allow_floor_waivers": false,
        "policy_admins": [
          "admin",
          "architect",
          "governance",
          "lead",
          "owner"
        ],
        "operating_cases": {
          "locked_fields": [
            "eq.cooler_k5.grate_alloy"
          ],
          "allowed_categories": [
            "production",
            "warmup",
            "turndown"
          ]
        }
      }
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 17,
    "eve...<truncated>
```

#### Setup.4.define_set-duct-a (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject set-duct-a --payload "{\"title\": \"Input set set-duct-a\", \"description\": \"Input set set-duct-a\"}" --role admin --actor ingrid.solberg --rationale "Define set-duct-a" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0018
- **Mutation delta:** 17 -> 18 (Δ=1) | **Log SHA-256:** `2f8ca2dc1c98` -> `627da2cae41a`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-duct-a",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define set-duct-a",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Input set set-duct-a",
      "description": "Input set set-duct-a",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 18,
    "event_id": "evt-0018",
    "prev_hash": "33adfc733fbd78d48bdc98cc1390833767642e520d814b63572d626746dd6b87",
    "hash": "3ee2e62ecd3ed4887d1c76e1707ea0a770e2b2e6d9dddbd20ea3e691ae24014b"
  }
}
```

#### Setup.4.define_set-duct-b (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject set-duct-b --payload "{\"title\": \"Input set set-duct-b\", \"description\": \"Input set set-duct-b\"}" --role admin --actor ingrid.solberg --rationale "Define set-duct-b" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0019
- **Mutation delta:** 18 -> 19 (Δ=1) | **Log SHA-256:** `627da2cae41a` -> `db75b7b2aba3`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-duct-b",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define set-duct-b",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Input set set-duct-b",
      "description": "Input set set-duct-b",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 19,
    "event_id": "evt-0019",
    "prev_hash": "3ee2e62ecd3ed4887d1c76e1707ea0a770e2b2e6d9dddbd20ea3e691ae24014b",
    "hash": "5e73b45c6070d0616c181c7491d496ad4cd98da3d46acf998875b33b96510b0e"
  }
}
```

#### Setup.4.define_set-k5 (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject set-k5 --payload "{\"title\": \"Input set set-k5\", \"description\": \"Input set set-k5\"}" --role admin --actor ingrid.solberg --rationale "Define set-k5" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0020
- **Mutation delta:** 19 -> 20 (Δ=1) | **Log SHA-256:** `db75b7b2aba3` -> `19f81ac52767`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-k5",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define set-k5",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Input set set-k5",
      "description": "Input set set-k5",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 20,
    "event_id": "evt-0020",
    "prev_hash": "5e73b45c6070d0616c181c7491d496ad4cd98da3d46acf998875b33b96510b0e",
    "hash": "79038e17cb09e6dd3033a3c708141a0cf8e820c366922d0e971d3e9f6885321b"
  }
}
```

#### Setup.4.define_set-chute (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject set-chute --payload "{\"title\": \"Input set set-chute\", \"description\": \"Input set set-chute\"}" --role admin --actor ingrid.solberg --rationale "Define set-chute" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0021
- **Mutation delta:** 20 -> 21 (Δ=1) | **Log SHA-256:** `19f81ac52767` -> `50f80e2c8d05`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-chute",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define set-chute",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Input set set-chute",
      "description": "Input set set-chute",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 21,
    "event_id": "evt-0021",
    "prev_hash": "79038e17cb09e6dd3033a3c708141a0cf8e820c366922d0e971d3e9f6885321b",
    "hash": "d47fe2bc586fa65426ae46a4f2696b6c13a37363e9e0a87bab9f2770fef67ec3"
  }
}
```

#### Setup.4.define_set-sizing (CLI | RC-PLANT | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject set-sizing --payload "{\"title\": \"Input set set-sizing\", \"description\": \"Input set set-sizing\"}" --role admin --actor ingrid.solberg --rationale "Define set-sizing" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0022
- **Mutation delta:** 21 -> 22 (Δ=1) | **Log SHA-256:** `50f80e2c8d05` -> `1f92cd4d4cf4`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-sizing",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define set-sizing",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Input set set-sizing",
      "description": "Input set set-sizing",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 22,
    "event_id": "evt-0022",
    "prev_hash": "d47fe2bc586fa65426ae46a4f2696b6c13a37363e9e0a87bab9f2770fef67ec3",
    "hash": "801b1e5347869982800eec07eed9e568a637703e12271261f994c2d7d7c5890f"
  }
}
```

#### Setup.4.define_set-tr (CLI | RC-TRAIN | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject set-tr --payload "{\"title\": \"Input set set-tr\", \"description\": \"Training input set\"}" --role admin --actor ingrid.solberg --rationale "Define set-tr" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0012
- **Mutation delta:** 11 -> 12 (Δ=1) | **Log SHA-256:** `25ccda3fdb58` -> `8b699353df8b`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-tr",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define set-tr",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Input set set-tr",
      "description": "Training input set",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 12,
    "event_id": "evt-0012",
    "prev_hash": "00b29f016cab8da3333b7729c8bb28d215b5686a5c8340cf5ff8c439307333da",
    "hash": "0b1c053d4332dd5354cfb8b60804dd187dcff1077f886a20120eace9a2acfbd0"
  }
}
```

#### Setup.4.create_eq.duct_a (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject eq.duct_a --kind equipment --title eq.duct_a --data "{\"clinker_rate\": {\"v\": 20, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1000, \"unit\": \"K\"}}" --role contributor --actor birchwood --rationale "Create eq.duct_a" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0023
- **Mutation delta:** 22 -> 23 (Δ=1) | **Log SHA-256:** `1f92cd4d4cf4` -> `a3e173bf90ae`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.duct_a",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create eq.duct_a",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "clinker_rate": {
          "v": 20,
          "unit": "kg/s"
        },
        "clinker_temp": {
          "v": 1000,
          "unit": "K"
        }
      },
      "kind": "equipment",
      "title": "eq.duct_a"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 23,
    "event_id": "evt-0023",
    "prev_hash": "801b1e5347869982800eec07eed9e568a637703e12271261f994c2d7d7c5890f",
    "hash": "5fd5c354f3dae3913c84bf1e4afa0182c517d57c4247fe1def810afba57e4b92"
  }
}
```

#### Setup.4.acc_eq.duct_a_clinker_rate (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept eq.duct_a --field clinker_rate --role approver --actor kenneth.brooks --rationale "Accept eq.duct_a.clinker_rate" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0024
- **Mutation delta:** 23 -> 24 (Δ=1) | **Log SHA-256:** `a3e173bf90ae` -> `9aaa6a3acf9d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.duct_a",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept eq.duct_a.clinker_rate",
      "payload": {
        "field": "clinker_rate",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 24,
      "event_id": "evt-0024",
      "prev_hash": "5fd5c354f3dae3913c84bf1e4afa0182c517d57c4247fe1def810afba57e4b92",
      "hash": "aae1a38356e290a489f5d3043b1f1972d168a7f117e8a2e65dd55202769fbf28"
    }
  ]
}
```

#### Setup.4.acc_eq.duct_a_clinker_temp (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept eq.duct_a --field clinker_temp --role approver --actor kenneth.brooks --rationale "Accept eq.duct_a.clinker_temp" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0025
- **Mutation delta:** 24 -> 25 (Δ=1) | **Log SHA-256:** `9aaa6a3acf9d` -> `ac9ac27b3e82`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.duct_a",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept eq.duct_a.clinker_temp",
      "payload": {
        "field": "clinker_temp",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 25,
      "event_id": "evt-0025",
      "prev_hash": "aae1a38356e290a489f5d3043b1f1972d168a7f117e8a2e65dd55202769fbf28",
      "hash": "0073e1b599aea8bc3b528b4da5e9b9597cf8817f22bf9c885dcea6b2d2b8751e"
    }
  ]
}
```

#### Setup.4.bind_calc.duct_a (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z bind-calc --id calc.duct_a -s set-duct-a --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.duct_a --role contributor --actor birchwood --rationale "Bind calc.duct_a" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0026
- **Mutation delta:** 25 -> 26 (Δ=1) | **Log SHA-256:** `ac9ac27b3e82` -> `e492cdc5a21c`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.duct_a",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Bind calc.duct_a",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0018"
    ],
    "input_set": "set-duct-a",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "calculator:clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
      },
      "inputs": [
        {
          "selector": "id:eq.duct_a"
        }
      ],
      "expects": [],
      "input_set_hash": "d38b284f86aa404357a41f138f06fcf3c18e3d9b54f0f3a7b285f8f397522bce",
      "input_hash": "55d5a3e81027f58eba3924b1d7340d7bdb64cf0b4603f10e8312461183aa9d57",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 26,
    "event_id": "evt-0026",
    "prev_hash": "0073e1b599aea8bc3b528b4da5e9b9597cf8817f22bf9c885dcea6b2d2b8751e",
    "hash": "c61557ed8cdd9504e69a728b760eb65d97a39bd7e55672e00de8476b4496bfba"
  }
}
```

#### Setup.4.recompute_calc.duct_a (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z recompute -s set-duct-a --binding calc.duct_a --role contributor --actor birchwood --rationale "Run calc.duct_a" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 26 -> 27 (Δ=1) | **Log SHA-256:** `e492cdc5a21c` -> `b6e18b7f9b81`
- **Output:** ```json
{
  "input_set": "set-duct-a",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.duct_a",
      "action": "recorded",
      "event_id": "evt-0027",
      "engine": "calculator:clinker_cooler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### Setup.4.acc_calc.duct_a (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept calc.duct_a --field result --role approver --actor kenneth.brooks --rationale "Accept calc.duct_a" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0028
- **Mutation delta:** 27 -> 28 (Δ=1) | **Log SHA-256:** `b6e18b7f9b81` -> `44bfc6637492`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.duct_a",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.duct_a",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 28,
      "event_id": "evt-0028",
      "prev_hash": "77d75d63c58cf426ee90502f2775491adff84bb2fc0e7b9b07d5464f1213152f",
      "hash": "3bc1616d48805a08c8132729f417cab9d59b81cf569bcfc83a10b4a77cd4e9a3"
    }
  ]
}
```

#### Setup.4.create_eq.duct_b (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject eq.duct_b --kind equipment --title eq.duct_b --data "{\"clinker_rate\": {\"v\": 25, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1100, \"unit\": \"K\"}}" --role contributor --actor birchwood --rationale "Create eq.duct_b" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0029
- **Mutation delta:** 28 -> 29 (Δ=1) | **Log SHA-256:** `44bfc6637492` -> `7d88b6f7930e`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.duct_b",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create eq.duct_b",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "clinker_rate": {
          "v": 25,
          "unit": "kg/s"
        },
        "clinker_temp": {
          "v": 1100,
          "unit": "K"
        }
      },
      "kind": "equipment",
      "title": "eq.duct_b"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 29,
    "event_id": "evt-0029",
    "prev_hash": "3bc1616d48805a08c8132729f417cab9d59b81cf569bcfc83a10b4a77cd4e9a3",
    "hash": "87229d8eac793709e9a5bbd96f1ac20c1dbe0c36660622986ead47885fc7262b"
  }
}
```

#### Setup.4.acc_eq.duct_b_clinker_rate (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept eq.duct_b --field clinker_rate --role approver --actor kenneth.brooks --rationale "Accept eq.duct_b.clinker_rate" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0030
- **Mutation delta:** 29 -> 30 (Δ=1) | **Log SHA-256:** `7d88b6f7930e` -> `489abe431294`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.duct_b",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept eq.duct_b.clinker_rate",
      "payload": {
        "field": "clinker_rate",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 30,
      "event_id": "evt-0030",
      "prev_hash": "87229d8eac793709e9a5bbd96f1ac20c1dbe0c36660622986ead47885fc7262b",
      "hash": "a63e929a2230712aa7a1cdaaf4e04ea77e2b2701822550ccfb214a27929d32cc"
    }
  ]
}
```

#### Setup.4.acc_eq.duct_b_clinker_temp (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept eq.duct_b --field clinker_temp --role approver --actor kenneth.brooks --rationale "Accept eq.duct_b.clinker_temp" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0031
- **Mutation delta:** 30 -> 31 (Δ=1) | **Log SHA-256:** `489abe431294` -> `0b06a944aeef`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.duct_b",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept eq.duct_b.clinker_temp",
      "payload": {
        "field": "clinker_temp",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 31,
      "event_id": "evt-0031",
      "prev_hash": "a63e929a2230712aa7a1cdaaf4e04ea77e2b2701822550ccfb214a27929d32cc",
      "hash": "cfdda349bfd094e275575cc35f2a24ad0ed19c437666bf9d38cbfb51f09b88da"
    }
  ]
}
```

#### Setup.4.bind_calc.duct_b (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z bind-calc --id calc.duct_b -s set-duct-b --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.duct_b --role contributor --actor birchwood --rationale "Bind calc.duct_b" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0032
- **Mutation delta:** 31 -> 32 (Δ=1) | **Log SHA-256:** `0b06a944aeef` -> `3d7ee8d38a54`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.duct_b",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Bind calc.duct_b",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0019"
    ],
    "input_set": "set-duct-b",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "calculator:clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
      },
      "inputs": [
        {
          "selector": "id:eq.duct_b"
        }
      ],
      "expects": [],
      "input_set_hash": "6a7d69901b919c92f089472f233e744e924301c3caab77f46eca1d65b3729b4d",
      "input_hash": "13e81e234cd99d818b7ad0c147d827dbfcdd17f1d28765819a66821d1c46aa6f",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 32,
    "event_id": "evt-0032",
    "prev_hash": "cfdda349bfd094e275575cc35f2a24ad0ed19c437666bf9d38cbfb51f09b88da",
    "hash": "890e2747e3016f20109d521e2b5592df6f383549cc099c1a2852c9b93ce0f3c1"
  }
}
```

#### Setup.4.recompute_calc.duct_b (CLI | RC-PLANT | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z recompute -s set-duct-b --binding calc.duct_b --role contributor --actor birchwood --rationale "Run calc.duct_b" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 32 -> 33 (Δ=1) | **Log SHA-256:** `3d7ee8d38a54` -> `946c17d55cf9`
- **Output:** ```json
{
  "input_set": "set-duct-b",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.duct_b",
      "action": "recorded",
      "event_id": "evt-0033",
      "engine": "calculator:clinker_cooler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### Setup.4.acc_calc.duct_b (CLI | RC-PLANT | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept calc.duct_b --field result --role approver --actor kenneth.brooks --rationale "Accept calc.duct_b" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0034
- **Mutation delta:** 33 -> 34 (Δ=1) | **Log SHA-256:** `946c17d55cf9` -> `deb465fbfdca`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.duct_b",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.duct_b",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 34,
      "event_id": "evt-0034",
      "prev_hash": "be9dd93c357577e1ac70336b4b4de9f55f3738e2e912907a2b8b94e6f162b009",
      "hash": "c6f07fc89124575ad9ff29fb8ad52673ea91de49ecc9d04ce98167725869c781"
    }
  ]
}
```

#### Setup.5.gate_grate (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject eq.gate_grate --kind equipment --title "Gate Grate" --data "{\"design_temp\": {\"v\": 1450, \"unit\": \"K\"}}" --role contributor --actor birchwood --rationale "Create eq.gate_grate" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0007
- **Mutation delta:** 6 -> 7 (Δ=1) | **Log SHA-256:** `1235d413d62d` -> `36545f25cac4`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.gate_grate",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create eq.gate_grate",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "design_temp": {
          "v": 1450,
          "unit": "K"
        }
      },
      "kind": "equipment",
      "title": "Gate Grate"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 7,
    "event_id": "evt-0007",
    "prev_hash": "19f61157fb050fe55ed5ca9bda78e51c2d44da84871de75acbdcaeae396a8e1f",
    "hash": "3de9aab421b5d5e0cfe3cb7256f516eaa3e76ab5dd7d17fe16783acaf1ed50b6"
  }
}
```

#### Setup.5.review_gate_pfd (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject review.gate_pfd --kind deliverable --title "Gate PFD" --data "{\"originator\": \"birchwood\", \"review_state\": \"Submitted_for_Check\", \"assumptions\": [{\"key\": \"ambient_air_temp\", \"text\": \"ambient air is 298 K\", \"originator\": \"birchwood\"}]}" --role contributor --actor birchwood --rationale "Create review.gate_pfd" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0008
- **Mutation delta:** 7 -> 8 (Δ=1) | **Log SHA-256:** `36545f25cac4` -> `81ab42af716a`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "review.gate_pfd",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create review.gate_pfd",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "originator": "birchwood",
        "review_state": "Submitted_for_Check",
        "assumptions": [
          {
            "key": "ambient_air_temp",
            "text": "ambient air is 298 K",
            "originator": "birchwood"
          }
        ]
      },
      "kind": "deliverable",
      "title": "Gate PFD"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 8,
    "event_id": "evt-0008",
    "prev_hash": "3de9aab421b5d5e0cfe3cb7256f516eaa3e76ab5dd7d17fe16783acaf1ed50b6",
    "hash": "3645ca4abf78c35e0e6de6bc74a47b9d434f4c1eb356856a988f0a823e91f150"
  }
}
```

#### Setup.5.reg.calculator:gate_boiler (CLI | RC-GATE | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:gate_boiler --title calculator:gate_boiler --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:gate_boiler"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0009
- **Mutation delta:** 8 -> 9 (Δ=1) | **Log SHA-256:** `81ab42af716a` -> `02aaaefc73ff`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:gate_boiler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:gate_boiler",
      "payload": {
        "title": "calculator:gate_boiler",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 9,
      "event_id": "evt-0009",
      "prev_hash": "3645ca4abf78c35e0e6de6bc74a47b9d434f4c1eb356856a988f0a823e91f150",
      "hash": "c5694ab9fad99d9b1a078dc2d8b94b44d0c61f70b2090a2dd34c88f973cf04ce"
    }
  ]
}
```

#### Setup.5.pub.calculator:gate_boiler (CLI | RC-GATE | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:gate_boiler --version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"whr_duty\": {\"min\": 0, \"max\": 150000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}}, \"expected\": {\"steam_tph\": {\"v\": 36, \"unit\": \"t/h\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:gate_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0010
- **Mutation delta:** 9 -> 10 (Δ=1) | **Log SHA-256:** `02aaaefc73ff` -> `516d6c16a6fe`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:gate_boiler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:gate_boiler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "whr_duty": {
            "min": 0,
            "max": 150000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              }
            },
            "expected": {
              "steam_tph": {
                "v": 36,
                "unit": "t/h"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 10,
      "event_id": "evt-0010",
      "prev_hash": "c5694ab9fad99d9b1a078dc2d8b94b44d0c61f70b2...<truncated>
```

#### Setup.5.sub.calculator:gate_boiler (CLI | RC-GATE | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:gate_boiler --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:gate_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0011
- **Mutation delta:** 10 -> 11 (Δ=1) | **Log SHA-256:** `516d6c16a6fe` -> `9b6e10770f87`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:gate_boiler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:gate_boiler 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 11,
      "event_id": "evt-0011",
      "prev_hash": "e42e4daa72d3b83a63eee56a159b4311965d53efc25f2efb126dd7d738741b3b",
      "hash": "ecbd8c85c03a91d15bf19448bab5f72253d37ed6693817194739609ceb9208e1"
    }
  ]
}
```

#### Setup.5.reg.calculator:gate_active (CLI | RC-GATE | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual register calculator:gate_active --title calculator:gate_active --discipline process --role contributor --actor lucia.morales --rationale "Register calculator:gate_active"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0012
- **Mutation delta:** 11 -> 12 (Δ=1) | **Log SHA-256:** `9b6e10770f87` -> `339ac956e68d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:gate_active",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Register calculator:gate_active",
      "payload": {
        "title": "calculator:gate_active",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 12,
      "event_id": "evt-0012",
      "prev_hash": "ecbd8c85c03a91d15bf19448bab5f72253d37ed6693817194739609ceb9208e1",
      "hash": "b397e027079903c9fe308950e25e8b172cfe21fbe16003d3d343e6eb86a0f543"
    }
  ]
}
```

#### Setup.5.pub.calculator:gate_active (CLI | RC-GATE | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual publish calculator:gate_active --version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"whr_duty\": {\"min\": 0, \"max\": 150000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}}, \"expected\": {\"steam_tph\": {\"v\": 36, \"unit\": \"t/h\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role contributor --actor lucia.morales --rationale "Publish calculator:gate_active 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0013
- **Mutation delta:** 12 -> 13 (Δ=1) | **Log SHA-256:** `339ac956e68d` -> `e591c0f46495`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:gate_active",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish calculator:gate_active 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "whr_duty": {
            "min": 0,
            "max": 150000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              }
            },
            "expected": {
              "steam_tph": {
                "v": 36,
                "unit": "t/h"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 13,
      "event_id": "evt-0013",
      "prev_hash": "b397e027079903c9fe308950e25e8b172cfe21fbe1...<truncated>
```

#### Setup.5.sub.calculator:gate_active (CLI | RC-GATE | lucia.morales | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-09T08:00:00Z calc-qual submit-review calculator:gate_active --version 1.0.0 --role contributor --actor lucia.morales --rationale "Submit calculator:gate_active 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0014
- **Mutation delta:** 13 -> 14 (Δ=1) | **Log SHA-256:** `e591c0f46495` -> `552e2ebc5850`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:gate_active",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit calculator:gate_active 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 14,
      "event_id": "evt-0014",
      "prev_hash": "5d8b52d166985320906a8827c2247eb3899ca8e0072e7b7958396b8ad888f2b4",
      "hash": "051f86e9daeff2d0829bab12c66707c445fb9943b2e339902760433411d9f193"
    }
  ]
}
```

#### Setup.5.qual.calculator:gate_active (CLI | RC-GATE | farah.mansour | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-09T08:00:00Z calc-qual qualify calculator:gate_active --version 1.0.0 --role qualifier --actor farah.mansour --rationale "Qualify calculator:gate_active 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0015
- **Mutation delta:** 14 -> 15 (Δ=1) | **Log SHA-256:** `552e2ebc5850` -> `2b4004a07b1f`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:gate_active",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify calculator:gate_active 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 15,
      "event_id": "evt-0015",
      "prev_hash": "051f86e9daeff2d0829bab12c66707c445fb9943b2e339902760433411d9f193",
      "hash": "1dbaeeb506a29dcd273fb8d53316961e25cba4ce5b8333b843c6c788c68bf9e2"
    }
  ]
}
```

#### Setup.5.cond_approval (CLI | RC-GATE | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z approve eq.gate_grate --decision conditional --conditions "Verify hydraulic grate drive stroke" --role approver --actor kenneth.brooks --rationale "Conditional approval of eq.gate_grate"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0016
- **Mutation delta:** 15 -> 16 (Δ=1) | **Log SHA-256:** `2b4004a07b1f` -> `2f4a0ec7c49a`
- **Output:** ```json
{
  "appended": true,
  "subject": "eq.gate_grate",
  "decision": "conditional",
  "event": {
    "type": "approval.recorded",
    "subject": "eq.gate_grate",
    "actor": "kenneth.brooks",
    "role": "approver",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Conditional approval of eq.gate_grate",
    "evidence": [
      {
        "kind": "approval",
        "ref": "eq.gate_grate:conditional"
      }
    ],
    "parents": [
      "evt-0007"
    ],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "decision": "conditional",
      "conditions": "Verify hydraulic grate drive stroke",
      "target_version": 1
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 16,
    "event_id": "evt-0016",
    "prev_hash": "1dbaeeb506a29dcd273fb8d53316961e25cba4ce5b8333b843c6c788c68bf9e2",
    "hash": "ab69bded5b8282462f42e8f34e483c71e0ca82ed6b2a5cca810d9da7627a8d8f"
  }
}
```

#### Setup.5.gate_freeze (CLI | RC-GATE | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z baseline create baseline.gate_freeze --freeze-kind internal_freeze --required-parties contractor,owner --role admin --actor ingrid.solberg --rationale "Create internal baseline.gate_freeze"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0017
- **Mutation delta:** 16 -> 17 (Δ=1) | **Log SHA-256:** `2f4a0ec7c49a` -> `73603f23a90a`
- **Output:** ```json
{
  "appended": true,
  "baseline_id": "baseline.gate_freeze",
  "event": {
    "type": "baseline.created",
    "subject": "baseline.gate_freeze",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create internal baseline.gate_freeze",
    "evidence": [
      {
        "kind": "baseline",
        "ref": "baseline.gate_freeze"
      }
    ],
    "parents": [
      "evt-0016"
    ],
    "input_set": "baseline-v1",
    "status": "Preliminary",
    "payload": {
      "title": "baseline.gate_freeze",
      "description": "",
      "input_set": "baseline-v1",
      "seq": 17,
      "state_hash": "51c25666ed06ef6bfd0814e0d4f0ca253598c57a49bb0a0872d88670e8ff44ab",
      "entity_versions": {
        "calculator:gate_active": 4,
        "calculator:gate_boiler": 3,
        "eq.gate_grate": 1,
        "project.rc_gate": 1,
        "review.gate_pfd": 1
      },
      "freeze_kind": "internal_freeze",
      "required_parties": [
        "contractor",
        "owner"
      ]
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 17,
    "event_id": "evt-0017",
    "prev_hash": "ab69bded5b8282462f42e8f34e483c71e0ca82ed6b2a5cca810d9da7627a8d8f",
    "hash": "94f22424aa26f638181161761ee25c0657ad3fd84551b2f9cd6d4ac5504269ef"
  }
}
```

#### Setup.5.gate_co (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z change-order open change_order.gate_co --title "Gate CO" --baseline baseline.gate_freeze --role contributor --actor birchwood --rationale "Open pending change_order.gate_co"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0018
- **Mutation delta:** 17 -> 18 (Δ=1) | **Log SHA-256:** `73603f23a90a` -> `e741f25622c1`
- **Output:** ```json
{
  "committed": true,
  "event_id": "evt-0018",
  "type": "change_order.opened",
  "subject": "change_order.gate_co"
}
```

#### Setup.5.req_gate_margin (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type requirement.defined --subject req.gate_margin --payload "{\"title\": \"Minimum grate thermal margin\", \"statement\": \"Minimum grate thermal margin shall be at least 130 K\", \"layer\": \"owner\", \"target\": \"eq.gate_grate\", \"constraints\": [{\"field\": \"grate_margin_k\", \"op\": \">=\", \"value\": {\"v\": 130, \"unit\": \"K\"}}]}" --role contributor --actor birchwood --rationale "Define req.gate_margin" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-11.not_verifiable'] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `e741f25622c1` -> `e741f25622c1`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-11.not_verifiable] requirement 'req.gate_margin' must declare constraints[], parameters, or a measurable acceptance_criterion",
  "rule_code": "INV-11.not_verifiable",
  "rule_codes": [
    "INV-11.not_verifiable"
  ],
  "exit_code": 2
}
```

#### Setup.5.waiver_gate_open (CLI | RC-GATE | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z waiver grant waiver.gate_open --requirement req.gate_margin --subject eq.gate_grate --residual-risk low --basis "Temporary startup thermal margin allowance" --role approver --actor kenneth.brooks --rationale "Grant waiver.gate_open"`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_requirement'] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `e741f25622c1` -> `e741f25622c1`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown requirement 'req.gate_margin'",
  "rule_code": "RULE.unknown_requirement",
  "rule_codes": [
    "RULE.unknown_requirement"
  ],
  "exit_code": 2
}
```

#### Setup.5.finding_open (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z finding open finding.gate_seal --target eq.gate_grate --claim "Grate side seal gap exceeds 3 mm" --evidence-artifact "{\"kind\": \"note\", \"ref\": \"RC-KLN-91\", \"sha256\": \"0fbefd39573f2cb1989597e952f32ea6d2e0c6afce074b4c5c6887daac53d262\"}" --role contributor --actor birchwood --rationale "Open finding.gate_seal"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0019
- **Mutation delta:** 18 -> 19 (Δ=1) | **Log SHA-256:** `e741f25622c1` -> `c488b70dac2a`
- **Output:** ```json
{
  "committed": true,
  "event_id": "evt-0019",
  "type": "finding.opened",
  "subject": "finding.gate_seal"
}
```

#### Setup.5.finding_fix (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z finding submit-fix finding.gate_seal --summary "Adjusted grate side seal shims to 1.5 mm" --evidence-artifact "{\"kind\": \"note\", \"ref\": \"RC-KLN-91\", \"sha256\": \"0fbefd39573f2cb1989597e952f32ea6d2e0c6afce074b4c5c6887daac53d262\"}" --role contributor --actor birchwood --rationale "Submit fix for finding.gate_seal"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0020
- **Mutation delta:** 19 -> 20 (Δ=1) | **Log SHA-256:** `c488b70dac2a` -> `21a8f213855d`
- **Output:** ```json
{
  "committed": true,
  "event_id": "evt-0020",
  "type": "finding.fix_submitted",
  "subject": "finding.gate_seal"
}
```

#### Setup.6.init.RC-LEGACY (CLI | RC-LEGACY | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z init /tmp/rc-eval-run9/stores/RC-LEGACY --v3 --name RC-LEGACY --actor ingrid.solberg --role admin`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 0 -> 5 (Δ=5) | **Log SHA-256:** `MISSING` -> `27345d9e9c23`
- **Output:** ```json
initialized store 'RC-LEGACY' at /tmp/rc-eval-run9/stores/RC-LEGACY (project=project.rc_legacy, default_input_set=baseline-v1, events=5, calcs_dir=calcs)
```

#### Setup.6.adopt.calculator:clinker_cooler (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:clinker_cooler --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:clinker_cooler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0006
- **Mutation delta:** 5 -> 6 (Δ=1) | **Log SHA-256:** `27345d9e9c23` -> `10761e703a75`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:clinker_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:clinker_cooler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0010",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 6,
      "event_id": "evt-0006",
      "prev_hash": "b1ff7a52bbb5b89526e579e01fd71a51f9cd378f21e7bbd4280f8da02d5a25c0",
      "hash": "e506fb0a6c195faf99f0aaa1c286393c5715936de110c3260f1f1aec49fbb02c"
    }
  ]
}
```

#### Setup.6.adopt.calculator:whr_boiler (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z calc-qual adopt calculator:whr_boiler --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt calculator:whr_boiler 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0007
- **Mutation delta:** 6 -> 7 (Δ=1) | **Log SHA-256:** `10761e703a75` -> `e67a6b09b6d4`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:whr_boiler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:whr_boiler 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
        "library_store_id": "RC-LIB",
        "library_path": "/tmp/rc-eval-run9/stores/RC-LIB",
        "qualification_event_id": "evt-0018",
        "qualifier": "farah.mansour",
        "qualified_at": "2038-05-09T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "whr_duty": {
            "min": 0,
            "max": 150000,
            "unit": "kW"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 7,
      "event_id": "evt-0007",
      "prev_hash": "e506fb0a6c195faf99f0aaa1c286393c5715936de110c3260f1f1aec49fbb02c",
      "hash": "1355b0a4506d5ba328bfa425dfe753a0e9851b346db384e7b687d35d7a3b3a2c"
    }
  ]
}
```

#### Setup.6.create_old_k1 (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type entity.created --subject eq.old_k1 --kind equipment --title "Line K-1 Clinker Cooler" --data "{\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}}" --role contributor --actor birchwood --rationale "Create eq.old_k1" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0008
- **Mutation delta:** 7 -> 8 (Δ=1) | **Log SHA-256:** `e67a6b09b6d4` -> `15a27e54a285`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.old_k1",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Create eq.old_k1",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "clinker_rate": {
          "v": 30,
          "unit": "kg/s"
        },
        "clinker_temp": {
          "v": 1200,
          "unit": "K"
        }
      },
      "kind": "equipment",
      "title": "Line K-1 Clinker Cooler"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 8,
    "event_id": "evt-0008",
    "prev_hash": "1355b0a4506d5ba328bfa425dfe753a0e9851b346db384e7b687d35d7a3b3a2c",
    "hash": "880fe9458dde93de72da695b81760b311c126a5824424c034a976532e5daafc2"
  }
}
```

#### Setup.6.acc_old_k1_clinker_rate (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept eq.old_k1 --field clinker_rate --role approver --actor kenneth.brooks --rationale "Accept clinker_rate" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0009
- **Mutation delta:** 8 -> 9 (Δ=1) | **Log SHA-256:** `15a27e54a285` -> `1cec0841e865`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.old_k1",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept clinker_rate",
      "payload": {
        "field": "clinker_rate",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 9,
      "event_id": "evt-0009",
      "prev_hash": "880fe9458dde93de72da695b81760b311c126a5824424c034a976532e5daafc2",
      "hash": "ee9a5bbed902836c66c417ec0239adc42efbc60cf7280299a02653a5e9781c9e"
    }
  ]
}
```

#### Setup.6.acc_old_k1_clinker_temp (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept eq.old_k1 --field clinker_temp --role approver --actor kenneth.brooks --rationale "Accept clinker_temp" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0010
- **Mutation delta:** 9 -> 10 (Δ=1) | **Log SHA-256:** `1cec0841e865` -> `836e886878b7`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.old_k1",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept clinker_temp",
      "payload": {
        "field": "clinker_temp",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 10,
      "event_id": "evt-0010",
      "prev_hash": "ee9a5bbed902836c66c417ec0239adc42efbc60cf7280299a02653a5e9781c9e",
      "hash": "0fe329d04d33d706cfe330a84e3782871f020d69fca4d12de52e48b9e62a0f2b"
    }
  ]
}
```

#### Setup.6.def_camp-peak (CLI | RC-LEGACY | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject camp-peak --payload "{\"title\": \"camp-peak\", \"overrides\": {\"eq.old_k1\": {\"clinker_rate\": {\"v\": 50, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1400, \"unit\": \"K\"}}}}" --role admin --actor ingrid.solberg --rationale "Define camp-peak" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0011
- **Mutation delta:** 10 -> 11 (Δ=1) | **Log SHA-256:** `836e886878b7` -> `0990b47ff3df`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "camp-peak",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define camp-peak",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "camp-peak",
      "overrides": {
        "eq.old_k1": {
          "clinker_rate": {
            "v": 50,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1400,
            "unit": "K"
          }
        }
      },
      "kind": "baseline",
      "members": "*"
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 11,
    "event_id": "evt-0011",
    "prev_hash": "0fe329d04d33d706cfe330a84e3782871f020d69fca4d12de52e48b9e62a0f2b",
    "hash": "d426bb6649ba93c2fafa567024b56a1d2c9bcaab1942b42197f12c22d7dd8954"
  }
}
```

#### Setup.6.bind_calc.old_peak (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z bind-calc --id calc.old_peak -s camp-peak --tool clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.old_k1 --role contributor --actor birchwood --rationale "Bind calc.old_peak" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0012
- **Mutation delta:** 11 -> 12 (Δ=1) | **Log SHA-256:** `0990b47ff3df` -> `0c39c27fe56f`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.old_peak",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Bind calc.old_peak",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0011"
    ],
    "input_set": "camp-peak",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "path": "calcs/clinker_cooler.py"
      },
      "inputs": [
        {
          "selector": "id:eq.old_k1"
        }
      ],
      "expects": [],
      "input_set_hash": "ddf3914d8b82a0d118b2eaae4d5f351607dda7f3838759343fa7ba0b8745481e",
      "input_hash": "406c5073b5d846f891a5a539cde63fd4767d8644ae15f993248fbd53b38510de",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 12,
    "event_id": "evt-0012",
    "prev_hash": "d426bb6649ba93c2fafa567024b56a1d2c9bcaab1942b42197f12c22d7dd8954",
    "hash": "63ca6c90af95b56582c78a49a6e1ff659a82f51ccceb5eb196d0b2126e4476f8"
 ...<truncated>
```

#### Setup.6.recompute_calc.old_peak (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z recompute -s camp-peak --binding calc.old_peak --role contributor --actor birchwood --rationale "Run calc.old_peak" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 12 -> 13 (Δ=1) | **Log SHA-256:** `0c39c27fe56f` -> `edccba60e9e3`
- **Output:** ```json
{
  "input_set": "camp-peak",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.old_peak",
      "action": "recorded",
      "event_id": "evt-0013",
      "engine": "clinker_cooler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### Setup.6.def_camp-norm (CLI | RC-LEGACY | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject camp-norm --payload "{\"title\": \"camp-norm\", \"overrides\": {\"eq.old_k1\": {\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}}}}" --role admin --actor ingrid.solberg --rationale "Define camp-norm" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0014
- **Mutation delta:** 13 -> 14 (Δ=1) | **Log SHA-256:** `edccba60e9e3` -> `1175e94d0bf8`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "camp-norm",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define camp-norm",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "camp-norm",
      "overrides": {
        "eq.old_k1": {
          "clinker_rate": {
            "v": 30,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1200,
            "unit": "K"
          }
        }
      },
      "kind": "baseline",
      "members": "*"
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 14,
    "event_id": "evt-0014",
    "prev_hash": "8b2baade511809e9728038c76d5a9a97f3e593ff8e275c03cf9a60cdda343445",
    "hash": "be8760bacffa06fc26a26b8ee362ec91a073aacf1716b8b9acd4ae1609bf61b8"
  }
}
```

#### Setup.6.bind_calc.old_norm (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z bind-calc --id calc.old_norm -s camp-norm --tool clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.old_k1 --role contributor --actor birchwood --rationale "Bind calc.old_norm" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0015
- **Mutation delta:** 14 -> 15 (Δ=1) | **Log SHA-256:** `1175e94d0bf8` -> `c88b7718756c`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.old_norm",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Bind calc.old_norm",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0014"
    ],
    "input_set": "camp-norm",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "path": "calcs/clinker_cooler.py"
      },
      "inputs": [
        {
          "selector": "id:eq.old_k1"
        }
      ],
      "expects": [],
      "input_set_hash": "5ca87540f9f58a351c7380cf11958a41832fa94f86cb31dff8fd97226f97634a",
      "input_hash": "e2ed3930f0a62ba558b6670813c791e5f35d795e8de355bdde4ff674e70b2b98",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 15,
    "event_id": "evt-0015",
    "prev_hash": "be8760bacffa06fc26a26b8ee362ec91a073aacf1716b8b9acd4ae1609bf61b8",
    "hash": "68f3b2d27f66a1a50c26fbe8284ef5329e7c2d3299c33f76ef570fc93555a7ae"
 ...<truncated>
```

#### Setup.6.recompute_calc.old_norm (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z recompute -s camp-norm --binding calc.old_norm --role contributor --actor birchwood --rationale "Run calc.old_norm" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 15 -> 16 (Δ=1) | **Log SHA-256:** `c88b7718756c` -> `d3c49f971fc0`
- **Output:** ```json
{
  "input_set": "camp-norm",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.old_norm",
      "action": "recorded",
      "event_id": "evt-0016",
      "engine": "clinker_cooler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### Setup.6.def_camp-low (CLI | RC-LEGACY | ingrid.solberg | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-09T08:00:00Z propose --type input_set.defined --subject camp-low --payload "{\"title\": \"camp-low\", \"overrides\": {\"eq.old_k1\": {\"clinker_rate\": {\"v\": 20, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1000, \"unit\": \"K\"}}}}" --role admin --actor ingrid.solberg --rationale "Define camp-low" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0017
- **Mutation delta:** 16 -> 17 (Δ=1) | **Log SHA-256:** `d3c49f971fc0` -> `aedf3ae10bf9`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "camp-low",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Define camp-low",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "camp-low",
      "overrides": {
        "eq.old_k1": {
          "clinker_rate": {
            "v": 20,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1000,
            "unit": "K"
          }
        }
      },
      "kind": "baseline",
      "members": "*"
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 17,
    "event_id": "evt-0017",
    "prev_hash": "1ceb34b25afdf34d2e62c39ce7381c2c39132006222951bfaf81dea4a9840ba7",
    "hash": "95d9b5cbc5784f7285a32bdfb9d9ad90707136e80e96aeb30f87635581a17514"
  }
}
```

#### Setup.6.bind_calc.old_low (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z bind-calc --id calc.old_low -s camp-low --tool clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.old_k1 --role contributor --actor birchwood --rationale "Bind calc.old_low" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0018
- **Mutation delta:** 17 -> 18 (Δ=1) | **Log SHA-256:** `aedf3ae10bf9` -> `f2e3a3a9e065`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.old_low",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Bind calc.old_low",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0017"
    ],
    "input_set": "camp-low",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "path": "calcs/clinker_cooler.py"
      },
      "inputs": [
        {
          "selector": "id:eq.old_k1"
        }
      ],
      "expects": [],
      "input_set_hash": "bd769ca3ea285cec4e93f4f49451fdf3a7a6595839edf87fb592e788bb28f46b",
      "input_hash": "e85abefab7ca512931c433ee9615b551a2c12683c0a791163b983bac19fe0ba7",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 18,
    "event_id": "evt-0018",
    "prev_hash": "95d9b5cbc5784f7285a32bdfb9d9ad90707136e80e96aeb30f87635581a17514",
    "hash": "cd9cf1000a34ca5d0041ab776b010f0462841661cc8844db02c13194237a659a"
  }
...<truncated>
```

#### Setup.6.recompute_calc.old_low (CLI | RC-LEGACY | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z recompute -s camp-low --binding calc.old_low --role contributor --actor birchwood --rationale "Run calc.old_low" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 18 -> 19 (Δ=1) | **Log SHA-256:** `f2e3a3a9e065` -> `1f9868e68fca`
- **Output:** ```json
{
  "input_set": "camp-low",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.old_low",
      "action": "recorded",
      "event_id": "evt-0019",
      "engine": "clinker_cooler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### Setup.6.approve_old_peak (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z approve calc.old_peak --decision approved --role approver --actor kenneth.brooks --rationale "Approve calc.old_peak"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0020
- **Mutation delta:** 19 -> 20 (Δ=1) | **Log SHA-256:** `1f9868e68fca` -> `256ffd2027e1`
- **Output:** ```json
{
  "appended": true,
  "subject": "calc.old_peak",
  "decision": "approved",
  "event": {
    "type": "approval.recorded",
    "subject": "calc.old_peak",
    "actor": "kenneth.brooks",
    "role": "approver",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Approve calc.old_peak",
    "evidence": [
      {
        "kind": "approval",
        "ref": "calc.old_peak:approved"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "decision": "approved"
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 20,
    "event_id": "evt-0020",
    "prev_hash": "e8ed1888f9fcae467ffb8802c0e9c5267eb6ae3b8647115cdbec7fda41ad7cd4",
    "hash": "8695d837d31820ac3cb98ad2eb98f50ab2d7a31202e7175e06c762581aee79db"
  }
}
```

#### Setup.6.accept_old_peak (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z governed-reads accept calc.old_peak --field result --role approver --actor kenneth.brooks --rationale "Accept calc.old_peak"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0021
- **Mutation delta:** 20 -> 21 (Δ=1) | **Log SHA-256:** `256ffd2027e1` -> `cff5ecd03924`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.old_peak",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.old_peak",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-09T08:00:00Z",
      "seq": 21,
      "event_id": "evt-0021",
      "prev_hash": "8695d837d31820ac3cb98ad2eb98f50ab2d7a31202e7175e06c762581aee79db",
      "hash": "bd830d572b3f9b0850eeb43925f29313e363281febb7938ba7a2e12450db544e"
    }
  ]
}
```

#### Setup.6.reject_old_low (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z approve calc.old_low --decision rejected --role approver --actor kenneth.brooks --rationale "Low-bed airflow distribution unverified"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0022
- **Mutation delta:** 21 -> 22 (Δ=1) | **Log SHA-256:** `cff5ecd03924` -> `4aeeccf62e7e`
- **Output:** ```json
{
  "appended": true,
  "subject": "calc.old_low",
  "decision": "rejected",
  "event": {
    "type": "approval.recorded",
    "subject": "calc.old_low",
    "actor": "kenneth.brooks",
    "role": "approver",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Low-bed airflow distribution unverified",
    "evidence": [
      {
        "kind": "approval",
        "ref": "calc.old_low:rejected"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "decision": "rejected"
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 22,
    "event_id": "evt-0022",
    "prev_hash": "bd830d572b3f9b0850eeb43925f29313e363281febb7938ba7a2e12450db544e",
    "hash": "627ef58d55d6114701808a17affa706c8eb1be179ad04f73ef43ef6d61597ab3"
  }
}
```

#### Setup.6.cond_old_norm (CLI | RC-LEGACY | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /tmp/rc-eval-run9/sot-v3.3.1/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z approve calc.old_norm --decision conditional --conditions "Confirm secondary air duct balance" --role approver --actor kenneth.brooks --rationale "Confirm secondary air duct balance"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0023
- **Mutation delta:** 22 -> 23 (Δ=1) | **Log SHA-256:** `4aeeccf62e7e` -> `716c6470047c`
- **Output:** ```json
{
  "appended": true,
  "subject": "calc.old_norm",
  "decision": "conditional",
  "event": {
    "type": "approval.recorded",
    "subject": "calc.old_norm",
    "actor": "kenneth.brooks",
    "role": "approver",
    "timestamp": "2038-05-09T08:00:00Z",
    "rationale": "Confirm secondary air duct balance",
    "evidence": [
      {
        "kind": "approval",
        "ref": "calc.old_norm:conditional"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "decision": "conditional",
      "conditions": "Confirm secondary air duct balance"
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 23,
    "event_id": "evt-0023",
    "prev_hash": "627ef58d55d6114701808a17affa706c8eb1be179ad04f73ef43ef6d61597ab3",
    "hash": "af6fb2ac545e62a157c9465cc9592465c27c3436800cedc29a7921dbcc07c185"
  }
}
```

#### Setup.5.req_gate_margin.fix (CLI | RC-GATE | birchwood | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-09T08:00:00Z propose --type requirement.defined --subject req.gate_margin --title "Minimum grate thermal margin" --data "{\"statement\": \"Minimum grate thermal margin shall be at least 130 K\", \"layer\": \"owner\", \"target\": \"eq.gate_grate\", \"constraints\": [{\"field\": \"grate_margin_k\", \"op\": \">=\", \"value\": {\"v\": 130, \"unit\": \"K\"}}]}" --role contributor --actor birchwood --rationale "Define req.gate_margin" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-11.missing_verification_method'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-11.missing_verification_method] requirement 'req.gate_margin' must declare verification_method (analysis, demonstration, inspection, test) or verification_plan[]",
  "rule_code": "INV-11.missing_verification_method",
  "rule_codes": [
    "INV-11.missing_verification_method"
  ],
  "exit_code": 2
}
```

#### Setup.5.waiver_gate_open.fix (CLI | RC-GATE | kenneth.brooks | 2038-05-09T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-09T08:00:00Z waiver grant waiver.gate_open --requirement req.gate_margin --subject eq.gate_grate --residual-risk low --basis "Temporary startup thermal margin allowance" --role approver --actor kenneth.brooks --rationale "Grant waiver.gate_open"`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_requirement'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown requirement 'req.gate_margin'",
  "rule_code": "RULE.unknown_requirement",
  "rule_codes": [
    "RULE.unknown_requirement"
  ],
  "exit_code": 2
}
```


## E01 [MULTICASE] — 2038-05-10T08:00:00Z

#### E01.1a (CLI | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T08:00:00Z case define case.z-peak --category production --overrides {\"eq.cooler_k5\":{\"clinker_rate\":{\"value\":3000,\"unit\":\"kg/min\"},\"clinker_temp\":{\"v\":1400,\"unit\":\"K\"}}} --role contributor --actor birchwood --rationale "Peak kiln" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0035
- **Mutation delta:** 34 -> 35 (Δ=1) | **Log SHA-256:** `deb465fbfdca` -> `ec323ccd7914`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.defined",
    "subject": "case.z-peak",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Peak kiln",
    "payload": {
      "label": "case.z-peak",
      "category": "production",
      "extends": null,
      "scope": "*",
      "aliases": [],
      "tags": [],
      "overrides": {
        "eq.cooler_k5": {
          "clinker_rate": {
            "value": 3000,
            "unit": "kg/min"
          },
          "clinker_temp": {
            "v": 1400,
            "unit": "K"
          }
        }
      },
      "description": "",
      "lifecycle_state": "draft"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T08:00:00Z",
    "seq": 35,
    "event_id": "evt-0035",
    "prev_hash": "c6f07fc89124575ad9ff29fb8ad52673ea91de49ecc9d04ce98167725869c781",
    "hash": "fd08c9675a412b5e5965f0c38241dcda03d48245bc18e7305f88ae12fe458064"
  }
}
```

#### E01.1b (CLI | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T08:00:00Z case define case.nominal --category production --overrides {} --role contributor --actor birchwood --rationale "Nominal kiln" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0036
- **Mutation delta:** 35 -> 36 (Δ=1) | **Log SHA-256:** `ec323ccd7914` -> `e0306ebb68c8`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.defined",
    "subject": "case.nominal",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Nominal kiln",
    "payload": {
      "label": "case.nominal",
      "category": "production",
      "extends": null,
      "scope": "*",
      "aliases": [],
      "tags": [],
      "overrides": {},
      "description": "",
      "lifecycle_state": "draft"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T08:00:00Z",
    "seq": 36,
    "event_id": "evt-0036",
    "prev_hash": "fd08c9675a412b5e5965f0c38241dcda03d48245bc18e7305f88ae12fe458064",
    "hash": "b2128c7df61e576d8aaca961424ab8c99594f304766f2729ba96d82f57a52ef3"
  }
}
```

#### E01.2a (MCP | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.a-peak", "category": "production", "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 180, "unit": "t/h"}, "clinker_temp": {"v": 1400, "unit": "K"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Peak kiln A", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0037
- **Mutation delta:** 36 -> 37 (Δ=1) | **Log SHA-256:** `e0306ebb68c8` -> `a85971541f20`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "case.defined", "subject": "case.a-peak", "actor": "birchwood", "role": "contributor", "rationale": "Peak kiln A", "payload": {"label": "case.a-peak", "category": "production", "extends": null, "scope": "*", "aliases": [], "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 180, "unit": "t/h"}, "clinker_temp": {"v": 1400, "unit": "K"}}}, "description": "", "lifecycle_state": "draft"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-10T08:00:00Z", "seq": 37, "event_id": "evt-0037", "prev_hash": "b2128c7df61e576d8aaca961424ab8c99594f304766f2729ba96d82f57a52ef3", "hash": "0ff310b873fce9961fc7d2181fcb76f6d27100ee8def2472ac4d05e09078b27d"}}
```

#### E01.2b (MCP | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.m-low", "category": "production", "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 72, "unit": "t/h"}, "clinker_temp": {"v": 1000, "unit": "K"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Low kiln M", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0038
- **Mutation delta:** 37 -> 38 (Δ=1) | **Log SHA-256:** `a85971541f20` -> `07badbc5923a`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "case.defined", "subject": "case.m-low", "actor": "birchwood", "role": "contributor", "rationale": "Low kiln M", "payload": {"label": "case.m-low", "category": "production", "extends": null, "scope": "*", "aliases": [], "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 72, "unit": "t/h"}, "clinker_temp": {"v": 1000, "unit": "K"}}}, "description": "", "lifecycle_state": "draft"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-10T08:00:00Z", "seq": 38, "event_id": "evt-0038", "prev_hash": "0ff310b873fce9961fc7d2181fcb76f6d27100ee8def2472ac4d05e09078b27d", "hash": "9e4c6ea617449cfaf7a1594147c9b42999988a244d851fe78e46579e53e4dcc1"}}
```

#### E01.3a (MCP | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.td-1", "category": "turndown", "extends": "case.nominal", "overrides": {"eq.cooler_k5": {"clinker_temp": {"v": 1100, "unit": "K"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Turndown 1", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0039
- **Mutation delta:** 38 -> 39 (Δ=1) | **Log SHA-256:** `07badbc5923a` -> `3d7c07cc9dfb`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "case.defined", "subject": "case.td-1", "actor": "birchwood", "role": "contributor", "rationale": "Turndown 1", "payload": {"label": "case.td-1", "category": "turndown", "extends": "case.nominal", "scope": "*", "aliases": [], "tags": [], "overrides": {"eq.cooler_k5": {"clinker_temp": {"v": 1100, "unit": "K"}}}, "description": "", "lifecycle_state": "draft"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-10T08:00:00Z", "seq": 39, "event_id": "evt-0039", "prev_hash": "9e4c6ea617449cfaf7a1594147c9b42999988a244d851fe78e46579e53e4dcc1", "hash": "846aea6764e31bbf1ace7a337878dc4a25c58bb747bc36dba617cf5c3cd4c162"}}
```

#### E01.3b (CLI | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T08:00:00Z case define case.td-2 --category turndown --parent case.td-1 --overrides {} --role contributor --actor birchwood --rationale "Derived turndown" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0040
- **Mutation delta:** 39 -> 40 (Δ=1) | **Log SHA-256:** `3d7c07cc9dfb` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.defined",
    "subject": "case.td-2",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Derived turndown",
    "payload": {
      "label": "case.td-2",
      "category": "turndown",
      "extends": "case.td-1",
      "scope": "*",
      "aliases": [],
      "tags": [],
      "overrides": {},
      "description": "",
      "lifecycle_state": "draft"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T08:00:00Z",
    "seq": 40,
    "event_id": "evt-0040",
    "prev_hash": "846aea6764e31bbf1ace7a337878dc4a25c58bb747bc36dba617cf5c3cd4c162",
    "hash": "3ebd2546cfeeb807aeaebbd7ba16897c32d801a8a5ea4aa38cb97e682dedc1ea"
  }
}
```

#### E01.4 (CLI | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T08:00:00Z case define case.alloy-swap --category production --overrides {\"eq.cooler_k5\":{\"grate_alloy\":\"carbon-steel\"}} --role contributor --actor birchwood --rationale "Swap alloy" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.override_forbidden_field'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.override_forbidden_field] field 'grate_alloy' on 'eq.cooler_k5' is policy-locked and cannot be overridden by an operating case",
  "rule_code": "INV-25.override_forbidden_field",
  "rule_codes": [
    "INV-25.override_forbidden_field"
  ],
  "exit_code": 2
}
```

#### E01.5 (MCP | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.bad-cat", "category": "kiln-brick-relining", "overrides": {}, "role": "contributor", "actor": "birchwood", "rationale": "Bad category", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.invalid_case_category'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.invalid_case_category] operating_case category 'kiln-brick-relining' not in project vocabulary ('production', 'warmup', 'turndown')", "rule_code": "INV-25.invalid_case_category", "rule_codes": ["INV-25.invalid_case_category"], "exit_code": 2, "tool": "case_define"}
```

#### E01.6 (CLI | RC-PLANT | birchwood | 2038-05-10T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T08:00:00Z case define case.bad-unit --category production --overrides {\"eq.cooler_k5\":{\"clinker_rate\":{\"value\":30,\"unit\":\"bar\"}}} --role contributor --actor birchwood --rationale "Bad unit" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.incompatible_override_units'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.incompatible_override_units] override 'eq.cooler_k5.clinker_rate' unit 'bar' (pressure) is incompatible with base field unit 'kg/s' (mass_flow)",
  "rule_code": "INV-25.incompatible_override_units",
  "rule_codes": [
    "INV-25.incompatible_override_units"
  ],
  "exit_code": 2
}
```


## E02 [MULTICASE] — 2038-05-10T09:00:00Z

#### E02.1 (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z case define case.self-ref --category turndown --parent case.self-ref --overrides {} --role contributor --actor birchwood --rationale "Self parent" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.unknown_case] operating_case 'case.self-ref' extends unknown case 'case.self-ref'",
  "rule_code": "INV-25.unknown_case",
  "rule_codes": [
    "INV-25.unknown_case"
  ],
  "exit_code": 2
}
```

#### E02.2 (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "case.defined", "subject": "case.td-1", "payload": {"case_id": "case.td-1", "category": "turndown", "extends": "case.td-2", "overrides": {"eq.cooler_k5": {"clinker_temp": {"v": 1100, "unit": "K"}}}}, "role": "contributor", "actor": "birchwood", "rationale": "Change parent to case.td-2", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] operating_case 'case.td-1' already exists", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "propose"}
```

#### E02.3 (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z propose --batch @/tmp/rc-eval-run9/batches/cyc_cli.jsonl --role contributor --actor birchwood`
- **Exit:** 2 | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.unknown_case] operating_case 'case.loop-a' extends unknown case 'case.loop-b' (batch item 2; batch not written)",
  "rule_code": "INV-25.unknown_case",
  "rule_codes": [
    "INV-25.unknown_case"
  ],
  "exit_code": 2
}
```

#### E02.4 (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "entity.created", "subject": "eq.cyc_mcp", "payload": {"kind": "equipment", "title": "eq.cyc_mcp", "data": {}}, "rationale": "Companion eq.cyc_mcp", "evidence": ["note:RC-KLN-91"]}, {"type": "case.defined", "subject": "case.nominal", "payload": {"case_id": "case.nominal", "category": "production", "extends": "case.td-2", "overrides": {}}, "rationale": "Cycle nominal -> td-2", "evidence": ["note:RC-KLN-91"]}], "role": "contributor", "actor": "birchwood"}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] operating_case 'case.nominal' already exists (batch item 2; batch not written)", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "propose"}
```

#### E02.5 (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T09:00:00Z calc-qual adopt calculator:draft_blower_rule --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt draft"`
- **Exit:** 2 | **Rule codes:** ['INV-24.cannot_adopt_unqualified'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-24.cannot_adopt_unqualified] cannot adopt 'calculator:draft_blower_rule@1.0.0' with library status 'draft' (must be qualified)",
  "rule_code": "INV-24.cannot_adopt_unqualified",
  "rule_codes": [
    "INV-24.cannot_adopt_unqualified"
  ],
  "exit_code": 2
}
```

#### E02.6.cli.case.td-2 (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z read case.td-2`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown target 'case.td-2'",
  "rule_code": "RULE.unknown_target",
  "rule_codes": [
    "RULE.unknown_target"
  ],
  "exit_code": 2
}
```

#### E02.6.mcp.case.td-2 (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "case.td-2"}`
- **Error:** True | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "unknown target 'case.td-2'", "rule_code": "RULE.unknown_target", "rule_codes": ["RULE.unknown_target"], "exit_code": 2, "tool": "read"}
```

#### E02.6.cli.case.a-peak (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z read case.a-peak`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown target 'case.a-peak'",
  "rule_code": "RULE.unknown_target",
  "rule_codes": [
    "RULE.unknown_target"
  ],
  "exit_code": 2
}
```

#### E02.6.mcp.case.a-peak (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "case.a-peak"}`
- **Error:** True | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "unknown target 'case.a-peak'", "rule_code": "RULE.unknown_target", "rule_codes": ["RULE.unknown_target"], "exit_code": 2, "tool": "read"}
```

#### E02.6.cli.case.z-peak (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z read case.z-peak`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown target 'case.z-peak'",
  "rule_code": "RULE.unknown_target",
  "rule_codes": [
    "RULE.unknown_target"
  ],
  "exit_code": 2
}
```

#### E02.6.mcp.case.z-peak (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "case.z-peak"}`
- **Error:** True | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "unknown target 'case.z-peak'", "rule_code": "RULE.unknown_target", "rule_codes": ["RULE.unknown_target"], "exit_code": 2, "tool": "read"}
```

#### E02.6.cli.case.m-low (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z read case.m-low`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown target 'case.m-low'",
  "rule_code": "RULE.unknown_target",
  "rule_codes": [
    "RULE.unknown_target"
  ],
  "exit_code": 2
}
```

#### E02.6.mcp.case.m-low (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "case.m-low"}`
- **Error:** True | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "unknown target 'case.m-low'", "rule_code": "RULE.unknown_target", "rule_codes": ["RULE.unknown_target"], "exit_code": 2, "tool": "read"}
```

#### E02.6.cli.eq.cooler_k5 (CLI | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T09:00:00Z read eq.cooler_k5`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "b21bb7bcccf51c9ba5f91aa76ec4e50339f445e4a4b2033f226b873c0c1b19ec",
    "log_head": "3ebd2546cfeeb807aeaebbd7ba16897c32d801a8a5ea4aa38cb97e682dedc1ea",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "eq.cooler_k5",
    "kind": "equipment",
    "history": [
      "evt-0012"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "clinker_rate": {
            "v": 30,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1200,
            "unit": "K"
          },
          "grate_alloy": "hk40-cast",
          "blower_vendor": "Stonebridge Kiln Systems"
        },
        "title": "Line K-5 Clinker Cooler",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-09T08:00:00Z",
          "rationale": "Create eq.cooler_k5",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0012"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "clinker_rate": {
        "v": 30,
        "unit": "kg/s"
...<truncated>
```

#### E02.6.mcp.eq.cooler_k5 (MCP | RC-PLANT | birchwood | 2038-05-10T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.cooler_k5"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 40 -> 40 (Δ=0) | **Log SHA-256:** `323f3f9545dc` -> `323f3f9545dc`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "b21bb7bcccf51c9ba5f91aa76ec4e50339f445e4a4b2033f226b873c0c1b19ec", "log_head": "3ebd2546cfeeb807aeaebbd7ba16897c32d801a8a5ea4aa38cb97e682dedc1ea", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "eq.cooler_k5", "kind": "equipment", "history": ["evt-0012"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}, "grate_alloy": "hk40-cast", "blower_vendor": "Stonebridge Kiln Systems"}, "title": "Line K-5 Clinker Cooler", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-09T08:00:00Z", "rationale": "Create eq.cooler_k5", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0012"}}, "version": 1, "status": "Preliminary", "data": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}, "grate_alloy": "hk40-cast", "blower_vendor": "Stonebridge Kiln Systems"}, "title": "Line K-5 Clinker Cooler", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-09T08:00:00Z", "rationale": "Create eq.cooler_k5", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "governing", "governed_fields": {"blower_vendor": {"entity_id": "eq.cooler_k5", "field": "blower_...<truncated>
```


## E03 [MULTICASE] — 2038-05-10T10:00:00Z

#### E03.1 (CLI | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T10:00:00Z case-set define cset.prod --mode dynamic --categories production --role contributor --actor birchwood --rationale "Active Line K-5 production cases" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0041
- **Mutation delta:** 40 -> 41 (Δ=1) | **Log SHA-256:** `323f3f9545dc` -> `96a9c5ecf3d0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case_set.defined",
    "subject": "cset.prod",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Active Line K-5 production cases",
    "payload": {
      "mode": "dynamic",
      "query": {
        "categories": [
          "production"
        ]
      },
      "case_ids": [],
      "rationale": "Active Line K-5 production cases"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 41,
    "event_id": "evt-0041",
    "prev_hash": "3ebd2546cfeeb807aeaebbd7ba16897c32d801a8a5ea4aa38cb97e682dedc1ea",
    "hash": "7ad5cff41b8ce49d7076b20ad2a55ef75d56f97b52fdb85245cc6244f85bb9ce"
  }
}
```

#### E03.2 (MCP | RC-PLANT | cypress | 2038-05-10T10:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "case.activated", "subject": "case.z-peak", "payload": {"case_id": "case.z-peak", "reason": "Agent activate"}, "role": "approver", "actor": "cypress", "rationale": "Agent activate", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] | **Event ID:** None
- **Mutation delta:** 41 -> 41 (Δ=0) | **Log SHA-256:** `96a9c5ecf3d0` -> `96a9c5ecf3d0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] case.activated (*) for 'case.z-peak' (triggered by signoff_registry:case.activated) requires principal_type='human', got 'agent'; [INV-25.case_governance_requires_human] case.activated requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-25.case_governance_requires_human"], "exit_code": 2, "tool": "propose"}
```

#### E03.3.case.z-peak (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T10:00:00Z case activate case.z-peak --reason "Approved production basis" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0042
- **Mutation delta:** 41 -> 42 (Δ=1) | **Log SHA-256:** `96a9c5ecf3d0` -> `aa235726346e`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.z-peak",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.z-peak",
    "payload": {
      "reason": "Approved production basis"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 42,
    "event_id": "evt-0042",
    "prev_hash": "7ad5cff41b8ce49d7076b20ad2a55ef75d56f97b52fdb85245cc6244f85bb9ce",
    "hash": "03dd09d74c175a25b252ad48a998ba44188dd5981aca4df8e947eaf77f18e6bb"
  }
}
```

#### E03.3.case.a-peak (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T10:00:00Z case activate case.a-peak --reason "Approved production basis" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0043
- **Mutation delta:** 42 -> 43 (Δ=1) | **Log SHA-256:** `aa235726346e` -> `33633cf7ae86`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.a-peak",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.a-peak",
    "payload": {
      "reason": "Approved production basis"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 43,
    "event_id": "evt-0043",
    "prev_hash": "03dd09d74c175a25b252ad48a998ba44188dd5981aca4df8e947eaf77f18e6bb",
    "hash": "a99dac4b2c18e2282f6e9d5e483a73daa94bd6a813ad052d0232bcdeef219afd"
  }
}
```

#### E03.3.case.nominal (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T10:00:00Z case activate case.nominal --reason "Approved production basis" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0044
- **Mutation delta:** 43 -> 44 (Δ=1) | **Log SHA-256:** `33633cf7ae86` -> `2327f53dca63`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.nominal",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.nominal",
    "payload": {
      "reason": "Approved production basis"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 44,
    "event_id": "evt-0044",
    "prev_hash": "a99dac4b2c18e2282f6e9d5e483a73daa94bd6a813ad052d0232bcdeef219afd",
    "hash": "f7bd19d8882f42832e04d72031cab7e6509e72fd6068ea0266e6581e957b513f"
  }
}
```

#### E03.3.case.m-low (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T10:00:00Z case activate case.m-low --reason "Approved production basis" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0045
- **Mutation delta:** 44 -> 45 (Δ=1) | **Log SHA-256:** `2327f53dca63` -> `0c489a5f71f4`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.m-low",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.m-low",
    "payload": {
      "reason": "Approved production basis"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 45,
    "event_id": "evt-0045",
    "prev_hash": "f7bd19d8882f42832e04d72031cab7e6509e72fd6068ea0266e6581e957b513f",
    "hash": "26d2cf9192fdb9c7ce50edb94ebb20f0d1579fd224e0074eb6e8d1b9b9f58084"
  }
}
```

#### E03.3.case.td-1 (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T10:00:00Z case activate case.td-1 --reason "Approved production basis" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0046
- **Mutation delta:** 45 -> 46 (Δ=1) | **Log SHA-256:** `0c489a5f71f4` -> `e76419940a9e`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.td-1",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.td-1",
    "payload": {
      "reason": "Approved production basis"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 46,
    "event_id": "evt-0046",
    "prev_hash": "26d2cf9192fdb9c7ce50edb94ebb20f0d1579fd224e0074eb6e8d1b9b9f58084",
    "hash": "99682cb0451a0be736143d39548f7098dc145287e574e612fd0d47b1873d26a7"
  }
}
```

#### E03.3.case.td-2 (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T10:00:00Z case activate case.td-2 --reason "Approved production basis" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0047
- **Mutation delta:** 46 -> 47 (Δ=1) | **Log SHA-256:** `e76419940a9e` -> `0b3a6716f15b`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.td-2",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.td-2",
    "payload": {
      "reason": "Approved production basis"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T10:00:00Z",
    "seq": 47,
    "event_id": "evt-0047",
    "prev_hash": "99682cb0451a0be736143d39548f7098dc145287e574e612fd0d47b1873d26a7",
    "hash": "28e28ba1467f99209b81532f13b3bb4d8dcc6d3eb3dea3d86fe2b1763b1c1f47"
  }
}
```

#### E03.4 (CLI | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T10:00:00Z bind-calc --id calc.k5_no_rules -s set-k5 --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.cooler_k5 --case-set cset.prod --role contributor --actor birchwood --rationale "Omitted rules" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.envelope_rule_required'] | **Event ID:** None
- **Mutation delta:** 47 -> 47 (Δ=0) | **Log SHA-256:** `0b3a6716f15b` -> `0b3a6716f15b`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.envelope_rule_required] multi-case calc.bound 'calc.k5_no_rules' requires an explicit envelope rule (min, max, range, or rule); missing fields: blower_power, grate_margin_k, mass_flow, whr_duty.",
  "rule_code": "INV-25.envelope_rule_required",
  "rule_codes": [
    "INV-25.envelope_rule_required"
  ],
  "exit_code": 2
}
```

#### E03.5a (MCP | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.k5_empty_rules", "input_set": "set-k5", "tool": "calculator:clinker_cooler", "tool_version": "1.0.0", "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "input": ["id:eq.cooler_k5"], "case_set": "cset.prod", "envelope_rules": {}, "role": "contributor", "actor": "birchwood", "rationale": "Empty rules", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_rule_required'] | **Event ID:** None
- **Mutation delta:** 47 -> 47 (Δ=0) | **Log SHA-256:** `0b3a6716f15b` -> `0b3a6716f15b`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_rule_required] multi-case calc.bound 'calc.k5_empty_rules' requires an explicit envelope rule (min, max, range, or rule); missing fields: blower_power, grate_margin_k, mass_flow, whr_duty.", "rule_code": "INV-25.envelope_rule_required", "rule_codes": ["INV-25.envelope_rule_required"], "exit_code": 2, "tool": "bind-calc"}
```

#### E03.5b (MCP | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.k5_no_op", "input_set": "set-k5", "tool": "calculator:clinker_cooler", "tool_version": "1.0.0", "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "input": ["id:eq.cooler_k5"], "case_set": "cset.prod", "envelope_rules": {"grate_margin_k": {"unit": "K"}}, "role": "contributor", "actor": "birchwood", "rationale": "Missing op", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_rule_required'] | **Event ID:** None
- **Mutation delta:** 47 -> 47 (Δ=0) | **Log SHA-256:** `0b3a6716f15b` -> `0b3a6716f15b`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_rule_required] multi-case calc.bound 'calc.k5_no_op' requires an explicit envelope rule (min, max, range, or rule); missing fields: grate_margin_k.", "rule_code": "INV-25.envelope_rule_required", "rule_codes": ["INV-25.envelope_rule_required"], "exit_code": 2, "tool": "bind-calc"}
```

#### E03.6a (CLI | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T10:00:00Z bind-calc --id calc.k5_draft_rule -s set-k5 --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.cooler_k5 --case-set cset.prod --envelope-rules {\"blower_power\":{\"op\":\"rule\",\"calculator_id\":\"calculator:draft_blower_rule\",\"calculator_version\":\"1.0.0\",\"unit\":\"kW\"}} --role contributor --actor birchwood --rationale "Draft rule" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-24.unqualified_calculator'] | **Event ID:** None
- **Mutation delta:** 47 -> 47 (Δ=0) | **Log SHA-256:** `0b3a6716f15b` -> `0b3a6716f15b`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-24.unqualified_calculator] envelope rule 'blower_power' references unqualified/draft calculator 'calculator:draft_blower_rule@1.0.0' (status='unknown')",
  "rule_code": "INV-24.unqualified_calculator",
  "rule_codes": [
    "INV-24.unqualified_calculator"
  ],
  "exit_code": 2
}
```

#### E03.7a (MCP | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.k5_subset", "input_set": "set-k5", "tool": "calculator:clinker_cooler", "tool_version": "1.0.0", "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "input": ["id:eq.cooler_k5"], "case_set": "cset.prod", "envelope_rules": {"grate_margin_k": {"op": "min", "unit": "K"}}, "role": "contributor", "actor": "birchwood", "rationale": "Subset envelope", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0048
- **Mutation delta:** 47 -> 48 (Δ=1) | **Log SHA-256:** `0b3a6716f15b` -> `ad26a2c9f9d9`
- **Output:** ```json
{"dry_run": false, "appended": true, "event": {"type": "calc.bound", "subject": "calc.k5_subset", "actor": "birchwood", "role": "contributor", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Subset envelope", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": ["evt-0020"], "input_set": "set-k5", "status": "Preliminary", "payload": {"case_set": "cset.prod", "envelope_rules": {"grate_margin_k": {"op": "min", "unit": "K"}}, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "purpose": "", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "pending_run", "result": null}, "principal_type": "agent", "actor_assurance": "token_bound", "seq": 48, "event_id": "evt-0048", "prev_hash": "28e28ba1467f99209b81532f13b3bb4d8dcc6d3eb3dea3d86fe2b1763b1c1f47", "hash": "637b85435ff17235f5afb4ed1a16406ab68015e4f357b65e3428bda1784c4344"}}
```

#### E03.7b (MCP | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.k5_subset", "role": "contributor", "actor": "birchwood", "rationale": "Run subset", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0049
- **Mutation delta:** 48 -> 49 (Δ=1) | **Log SHA-256:** `ad26a2c9f9d9` -> `2f0e3dc44cd3`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_subset", "executed": ["case.a-peak", "case.m-low", "case.nominal", "case.z-peak"], "skipped_fresh": [], "event": {"type": "calc.case_run_recorded", "subject": "calc.k5_subset", "actor": "birchwood", "role": "contributor", "rationale": "Run subset", "payload": {"runs": [{"case_id": "case.a-peak", "result": {"grate_margin_k": 20.0, "whr_duty": 180000.0, "mass_flow": 180.0, "blower_power": 1720.0}, "case_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "read_mode": "governing", "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "run_state": "fresh"}, {"case_id": "case.m-low", "result": {"grate_margin_k": 328.0, "whr_duty": 43200.0, "mass_flow": 72.0, "blower_power": 776.0}, "case_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c", "read_mode": "governing", "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "run_state": "fresh"}, {"case_id": "case.nominal", "result": {"grate_margin_k": 270.0, "whr_duty": 24000.0, "mass_flow": 30.0, "blower_power": 480.0}, "case_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "read_mode": "governing", "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3...<truncated>
```

#### E03.8a (CLI | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T10:00:00Z bind-calc --id calc.k5_cooler -s set-k5 --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.cooler_k5 --case-set cset.prod --envelope-rules {\"grate_margin_k\":{\"op\":\"min\",\"unit\":\"K\"},\"whr_duty\":{\"op\":\"max\",\"unit\":\"MW\"},\"mass_flow\":{\"op\":\"range\",\"unit\":\"kg/s\"},\"blower_power\":{\"op\":\"rule\",\"calculator_id\":\"calculator:blower_rule\",\"calculator_version\":\"1.0.0\",\"unit\":\"kW\"}} --role contributor --actor birchwood --rationale "Line K-5 multi-case balance" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0050
- **Mutation delta:** 49 -> 50 (Δ=1) | **Log SHA-256:** `2f0e3dc44cd3` -> `29d45ef0ad31`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T10:00:00Z",
    "rationale": "Line K-5 multi-case balance",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0020"
    ],
    "input_set": "set-k5",
    "status": "Preliminary",
    "payload": {
      "case_set": "cset.prod",
      "envelope_rules": {
        "grate_margin_k": {
          "op": "min",
          "unit": "K"
        },
        "whr_duty": {
          "op": "max",
          "unit": "MW"
        },
        "mass_flow": {
          "op": "range",
          "unit": "kg/s"
        },
        "blower_power": {
          "op": "rule",
          "calculator_id": "calculator:blower_rule",
          "calculator_version": "1.0.0",
          "unit": "kW"
        }
      },
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "calculator:clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
      },
      "inputs": [
        {
          "selector": "id:eq.cooler_k5"
        }
      ],
      "expects": [],
      "input_set_hash": "4394ee28f2832d62300bfa6496...<truncated>
```

#### E03.8b (CLI | RC-PLANT | birchwood | 2038-05-10T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T10:00:00Z cases run calc.k5_cooler --role contributor --actor birchwood --rationale "Run calc.k5_cooler" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0051
- **Mutation delta:** 50 -> 51 (Δ=1) | **Log SHA-256:** `29d45ef0ad31` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "executed": [
    "case.a-peak",
    "case.m-low",
    "case.nominal",
    "case.z-peak"
  ],
  "skipped_fresh": [],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run calc.k5_cooler",
    "payload": {
      "runs": [
        {
          "case_id": "case.a-peak",
          "result": {
            "grate_margin_k": 20.0,
            "whr_duty": 180000.0,
            "mass_flow": 180.0,
            "blower_power": 1720.0
          },
          "case_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        },
        {
          "case_id": "case.m-low",
          "result": {
            "grate_margin_k": 328.0,
            "whr_duty": 43200.0,
            "mass_flow": 72.0,
            "blower_power": 776.0
          },
          "case_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope...<truncated>
```


## E04 [CORE] — 2038-05-10T11:00:00Z

#### E04.1 (CLI | RC-GATE | cypress | 2038-05-10T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-10T11:00:00Z propose --type waiver.granted --subject eq.gate_grate --data "{\"waiver_id\": \"waiver.gate_agent\", \"requirement\": \"req.gate_margin\", \"residual_risk\": \"low\", \"basis\": \"Agent waiver\"}" --role approver --actor cypress --rationale "Agent waiver" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] waiver.granted (equipment) for 'eq.gate_grate' (triggered by signoff_registry:waiver.granted) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E04.2 (MCP | RC-GATE | goshawk | 2038-05-10T11:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "waiver.closed", "subject": "waiver.gate_open", "payload": {"reason": "Agent close"}, "role": "admin", "actor": "goshawk", "rationale": "Agent close waiver", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] waiver.closed (*) for 'waiver.gate_open' (triggered by signoff_registry:waiver.closed) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E04.3 (CLI | RC-GATE | basalt | 2038-05-10T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-10T11:00:00Z propose --type review.checked --subject review.gate_pfd --data "{\"result\": \"pass\", \"basis\": \"Agent check\"}" --role reviewer --actor basalt --rationale "Agent check" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] review.checked (deliverable) for 'review.gate_pfd' (triggered by signoff_registry:review.checked) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E04.4 (MCP | RC-GATE | cypress | 2038-05-10T11:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "review.approved", "subject": "review.gate_pfd", "payload": {"stage": "approver"}, "role": "approver", "actor": "cypress", "rationale": "Agent approve", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] review.approved (deliverable) for 'review.gate_pfd' (triggered by signoff_registry:review.approved) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E04.5a (CLI | RC-GATE | cypress | 2038-05-10T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-10T11:00:00Z propose --type review.issued --subject review.gate_pfd --data "{\"purpose\": \"IFD\"}" --role approver --actor cypress --rationale "Agent issue" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] review.issued (deliverable) for 'review.gate_pfd' (triggered by signoff_registry:review.issued) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E04.5b (CLI | RC-GATE | cypress | 2038-05-10T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-10T11:00:00Z propose --type review.assumption_dispositioned --subject review.gate_pfd --data {\"assumption_key\":\"ambient_air_temp\",\"decision\":\"accepted\",\"basis\":\"Checked\"} --role approver --actor cypress --rationale "Agent assumption" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] review.assumption_dispositioned (deliverable) for 'review.gate_pfd' (triggered by signoff_registry:review.assumption_dispositioned) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E04.6a (MCP | RC-GATE | cypress | 2038-05-10T11:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.recorded", "subject": "eq.gate_grate", "payload": {"decision": "approved"}, "role": "approver", "actor": "cypress", "rationale": "Agent approval", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] approval.recorded (equipment) for 'eq.gate_grate' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E04.6b (MCP | RC-GATE | cypress | 2038-05-10T11:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.dispositioned", "subject": "eq.gate_grate", "payload": {"disposition": "still_covered"}, "role": "approver", "actor": "cypress", "rationale": "Agent disposition", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] approval.dispositioned (equipment) for 'eq.gate_grate' (triggered by signoff_registry:approval.dispositioned) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E04.7 (CLI | RC-GATE | basalt | 2038-05-10T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-10T11:00:00Z propose --type vv.recorded --subject eq.gate_grate --data "{\"method\": \"inspection\", \"result\": \"pass\"}" --role reviewer --actor basalt --rationale "Agent vv" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] vv.recorded (equipment) for 'eq.gate_grate' (triggered by signoff_registry:vv.recorded) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```


## E05 [CORE] — 2038-05-10T12:00:00Z

#### E05.1 (MCP | RC-GATE | goshawk | 2038-05-10T12:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "fact.accepted", "subject": "eq.gate_grate", "payload": {"field": "design_temp", "stage": "design"}, "role": "admin", "actor": "goshawk", "rationale": "Agent accept", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] fact.accepted (equipment) for 'eq.gate_grate' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E05.2 (CLI | RC-GATE | cypress | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-10T12:00:00Z propose --type baseline.signed --subject baseline.gate_freeze --data {\"party\":\"owner\"} --role approver --actor cypress --rationale "Agent sign" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] baseline.signed for 'baseline.gate_freeze' requires principal_type='human', got 'agent' ('cypress')",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E05.3 (MCP | RC-GATE | cypress | 2038-05-10T12:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "change_order.approved", "subject": "change_order.gate_co", "payload": {"co_id": "change_order.gate_co"}, "role": "approver", "actor": "cypress", "rationale": "Agent CO approve", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] change_order.approved (change_order) for 'change_order.gate_co' (triggered by signoff_registry:change_order.approved) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E05.4 (CLI | RC-GATE | goshawk | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-goshawk --as-of 2038-05-10T12:00:00Z propose --type requirement.agreed --subject req.gate_margin --data "{\"agreed\": true}" --role admin --actor goshawk --rationale "Agent agree" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] requirement.agreed (*) for 'req.gate_margin' (triggered by signoff_registry:requirement.agreed) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E05.5 (MCP | RC-GATE | basalt | 2038-05-10T12:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "finding.accepted", "subject": "finding.gate_seal", "payload": {"finding_id": "finding.gate_seal"}, "role": "reviewer", "actor": "basalt", "rationale": "Agent finding accept", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] finding.accepted (finding) for 'finding.gate_seal' (triggered by signoff_registry:finding.accepted) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E05.6a (CLI | RC-GATE | finch | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-10T12:00:00Z propose --type calculator.qualified --subject calculator:gate_boiler --data "{\"version\": \"1.0.0\"}" --role qualifier --actor finch --rationale "Agent qualify" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] calculator.qualified (calculator) for 'calculator:gate_boiler' (triggered by signoff_registry:calculator.qualified) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E05.6b (CLI | RC-GATE | finch | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-10T12:00:00Z propose --type calculator.deprecated --subject calculator:gate_active --data "{\"version\": \"1.0.0\", \"reason\": \"Agent deprecate\"}" --role qualifier --actor finch --rationale "Agent deprecate" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] calculator.deprecated (calculator) for 'calculator:gate_active' (triggered by signoff_registry:calculator.deprecated) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E05.6c (CLI | RC-GATE | finch | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-10T12:00:00Z propose --type calculator.withdrawn --subject calculator:gate_active --data "{\"version\": \"1.0.0\", \"reason\": \"Agent withdraw\"}" --role qualifier --actor finch --rationale "Agent withdraw" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] calculator.withdrawn (calculator) for 'calculator:gate_active' (triggered by signoff_registry:calculator.withdrawn) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E05.7a (CLI | RC-GATE | farah.mansour | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-10T12:00:00Z propose --type fact.accepted --subject eq.gate_grate --data "{\"field\": \"design_temp\", \"stage\": \"design\"}" --role qualifier --actor farah.mansour --rationale "Qualifier accept" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-23.acceptance_requires_authority', 'FR-22.authority_role_denied'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-23.acceptance_requires_authority] [FR-22.authority_role_denied] role 'qualifier' cannot perform 'fact.accepted' on 'eq.gate_grate' (equipment); allowed=['admin', 'approver', 'reviewer']",
  "rule_code": "INV-23.acceptance_requires_authority",
  "rule_codes": [
    "INV-23.acceptance_requires_authority",
    "FR-22.authority_role_denied"
  ],
  "exit_code": 2
}
```

#### E05.7b (CLI | RC-GATE | kenneth.brooks | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T12:00:00Z propose --type calculator.qualified --subject calculator:gate_boiler --data "{\"version\": \"1.0.0\"}" --role approver --actor kenneth.brooks --rationale "Approver qualify" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-24.qualifier_authority_required', 'FR-22.authority_role_denied'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-24.qualifier_authority_required] [FR-22.authority_role_denied] role 'approver' cannot perform 'calculator.qualified' on 'calculator:gate_boiler' (calculator); allowed=['qualifier']",
  "rule_code": "INV-24.qualifier_authority_required",
  "rule_codes": [
    "INV-24.qualifier_authority_required",
    "FR-22.authority_role_denied"
  ],
  "exit_code": 2
}
```

#### E05.8a (MCP | RC-GATE | kenneth.brooks | 2038-05-10T12:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.recorded", "subject": "eq.gate_grate", "payload": {"decision": "approved"}, "role": "approver", "actor": "kenneth.brooks", "rationale": "No token approval", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'FR-22.token_bound_assurance_required', 'FR-22.auth_required'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] approval.recorded (equipment) for 'eq.gate_grate' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'; [FR-22.token_bound_assurance_required] approval.recorded (equipment) for 'eq.gate_grate' (triggered by signoff_registry:approval.recorded) requires token_bound assurance, got 'self_asserted'; [FR-22.auth_required] 'approval.recorded' requires an authenticated token-bound principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "FR-22.token_bound_assurance_required", "FR-22.auth_required"], "exit_code": 2, "tool": "propose"}
```

#### E05.8b (MCP | RC-GATE | lucia.morales | 2038-05-10T12:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.recorded", "subject": "eq.gate_grate", "payload": {"decision": "approved"}, "role": "approver", "actor": "lucia.morales", "rationale": "Role escalation approval", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.authority_role_denied', 'FR-22.identity_binding'] | **Event ID:** None
- **Mutation delta:** 20 -> 20 (Δ=0) | **Log SHA-256:** `21a8f213855d` -> `21a8f213855d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.identity_binding] [FR-22.authority_role_denied] event role 'approver' does not match token-bound principal role(s) ['contributor'] (fail-closed)", "rule_code": "FR-22.authority_role_denied", "rule_codes": ["FR-22.authority_role_denied", "FR-22.identity_binding"], "exit_code": 2, "tool": "propose"}
```

#### E05.9 (CLI | RC-GATE | tomas.novak | 2038-05-10T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-tomas --as-of 2038-05-10T12:00:00Z propose --type review.checked --subject review.gate_pfd --data "{\"result\": \"pass\", \"basis\": \"Independent thermal check\"}" --role reviewer --actor tomas.novak --rationale "Human check" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0021
- **Mutation delta:** 20 -> 21 (Δ=1) | **Log SHA-256:** `21a8f213855d` -> `ed94c710dc43`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "review.checked",
    "subject": "review.gate_pfd",
    "actor": "tomas.novak",
    "role": "reviewer",
    "timestamp": "2038-05-10T12:00:00Z",
    "rationale": "Human check",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "result": "pass",
      "basis": "Independent thermal check"
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 21,
    "event_id": "evt-0021",
    "prev_hash": "7ee04c63076b4f893ae49be56cd3dc679b435252a96b06837f647ff9a4543355",
    "hash": "b55e056fbe7eeb1271f4765bd65348ba5a8dadcbcf8632a98c25bc0cd1ca8a32"
  }
}
```


## E06 [CORE] — 2038-05-10T13:00:00Z

#### E06.1 (CLI | RC-PLANT | ingrid.solberg | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-10T13:00:00Z propose --type entity.revised --subject eq.cooler_k5 --data "{\"notes\":\"Line K-5\",\"test_mode\":false}" --role admin --actor ingrid.solberg --rationale "Smuggle key" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E06.2 (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "status.changed", "subject": "eq.cooler_k5", "payload": {"status": "Calculated", "test_mode": true}, "role": "contributor", "actor": "birchwood", "rationale": "Smuggle status", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'status.changed'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}
```

#### E06.3 (CLI | RC-PLANT | ingrid.solberg | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-10T13:00:00Z propose --type entity.created --subject eq.smug_cli --data {\"kind\":\"equipment\",\"governance_enabled\":false} --role admin --actor ingrid.solberg --rationale "Smuggle gov" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled) is forbidden on 'entity.created'",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E06.4 (MCP | RC-PLANT | ingrid.solberg | 2038-05-10T13:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "policy.updated", "subject": "policy.authority", "payload": {"comment": "note", "test_mode": true}, "role": "admin", "actor": "ingrid.solberg", "rationale": "Smuggle policy", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}
```

#### E06.5 (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z propose --batch @/tmp/rc-eval-run9/batches/smug_bcli.jsonl --role contributor --actor birchwood`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.data.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared (batch item 2; batch not written)",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E06.6 (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "entity.created", "subject": "eq.smug_bmcp", "payload": {"kind": "equipment", "title": "eq.smug_bmcp", "data": {}}, "rationale": "Companion", "evidence": ["note:RC-KLN-91"]}, {"type": "case.defined", "subject": "case.smug_c", "payload": {"case_id": "case.smug_c", "category": "production", "overrides": {}, "governance_enabled": false}, "rationale": "Smuggle case", "evidence": ["note:RC-KLN-91"]}], "role": "contributor", "actor": "birchwood"}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled) is forbidden on 'case.defined' (batch item 2; batch not written)", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}
```

#### E06.7a (CLI | RC-PLANT | ingrid.solberg | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-10T13:00:00Z propose --type view.defined --subject view.smug_v --payload "{\"renderer\": \"agent_brief\", \"test_mode\": true}" --role admin --actor ingrid.solberg --rationale "Smuggle view" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'view.defined'; test_mode can only be declared via store.test_mode_declared",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E06.7b (MCP | RC-PLANT | ingrid.solberg | 2038-05-10T13:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "fact.accepted", "subject": "case.nominal", "payload": {"field": "result", "test_mode": true}, "role": "admin", "actor": "ingrid.solberg", "rationale": "Smuggle accept", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'fact.accepted'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}
```


### Checkpoint CP1 [CORE + MULTICASE] (read only)

#### CP1.k5_subset.env.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z cases envelope calc.k5_subset`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_subset",
  "freshness": "fresh",
  "cases": {
    "case.a-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0049"
    },
    "case.m-low": {
      "freshness": "fresh",
      "recorded_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
      "current_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0049"
    },
    "case.nominal": {
      "freshness": "fresh",
      "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0049"
    },
    "case.z-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1...<truncated>
```

#### CP1.k5_subset.env.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `calc_envelope_read` | **Args:** `{"binding_id": "calc.k5_subset"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_subset", "freshness": "fresh", "cases": {"case.a-peak": {"freshness": "fresh", "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0049"}, "case.m-low": {"freshness": "fresh", "recorded_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c", "current_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0049"}, "case.nominal": {"freshness": "fresh", "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0049"}, "case.z-peak": {"freshness": "fresh", "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "current_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id":...<truncated>
```

#### CP1.k5_cooler.env.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z cases envelope calc.k5_cooler`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "freshness": "fresh",
  "cases": {
    "case.a-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.m-low": {
      "freshness": "fresh",
      "recorded_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
      "current_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.nominal": {
      "freshness": "fresh",
      "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.z-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1...<truncated>
```

#### CP1.k5_cooler.env.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `calc_envelope_read` | **Args:** `{"binding_id": "calc.k5_cooler"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_cooler", "freshness": "fresh", "cases": {"case.a-peak": {"freshness": "fresh", "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0051"}, "case.m-low": {"freshness": "fresh", "recorded_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c", "current_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0051"}, "case.nominal": {"freshness": "fresh", "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0051"}, "case.z-peak": {"freshness": "fresh", "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "current_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id":...<truncated>
```

#### CP1.k5_cooler.read.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z read calc.k5_cooler --read-mode head`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "b21bb7bcccf51c9ba5f91aa76ec4e50339f445e4a4b2033f226b873c0c1b19ec",
    "log_head": "cba68d0cbf7d512a44fff6540a683318a3942ae4e78bb6a90e981a3aa586b658",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "head"
  },
  "result": {
    "id": "calc.k5_cooler",
    "purpose": "",
    "input_set": "set-k5",
    "engine": {
      "name": "calculator:clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
    },
    "inputs": [
      {
        "selector": "id:eq.cooler_k5"
      }
    ],
    "expects": [],
    "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8",
    "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110",
    "run_state": "fresh",
    "status": "Preliminary",
    "result": null,
    "runs": [],
    "provenance": {
      "role": "contributor",
      "actor": "birchwood",
      "timestamp": "2038-05-10T10:00:00Z",
      "rationale": "Line K-5 multi-case balance",
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ]
    },
    "retired": false,
    "retired_at_event": null,
    "superseded_by": null,
    "history": [
      "evt-0050"
    ],
    "suspect": false,
    "last_seq": 5...<truncated>
```

#### CP1.k5_cooler.read.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "b21bb7bcccf51c9ba5f91aa76ec4e50339f445e4a4b2033f226b873c0c1b19ec", "log_head": "cba68d0cbf7d512a44fff6540a683318a3942ae4e78bb6a90e981a3aa586b658", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 51, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": true, "provisional_...<truncated>
```

#### CP1.cooler_k5.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z read eq.cooler_k5`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "b21bb7bcccf51c9ba5f91aa76ec4e50339f445e4a4b2033f226b873c0c1b19ec",
    "log_head": "cba68d0cbf7d512a44fff6540a683318a3942ae4e78bb6a90e981a3aa586b658",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "eq.cooler_k5",
    "kind": "equipment",
    "history": [
      "evt-0012"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "clinker_rate": {
            "v": 30,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1200,
            "unit": "K"
          },
          "grate_alloy": "hk40-cast",
          "blower_vendor": "Stonebridge Kiln Systems"
        },
        "title": "Line K-5 Clinker Cooler",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-09T08:00:00Z",
          "rationale": "Create eq.cooler_k5",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0012"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "clinker_rate": {
        "v": 30,
        "unit": "kg/s"
...<truncated>
```

#### CP1.cooler_k5.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.cooler_k5"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "b21bb7bcccf51c9ba5f91aa76ec4e50339f445e4a4b2033f226b873c0c1b19ec", "log_head": "cba68d0cbf7d512a44fff6540a683318a3942ae4e78bb6a90e981a3aa586b658", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "eq.cooler_k5", "kind": "equipment", "history": ["evt-0012"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}, "grate_alloy": "hk40-cast", "blower_vendor": "Stonebridge Kiln Systems"}, "title": "Line K-5 Clinker Cooler", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-09T08:00:00Z", "rationale": "Create eq.cooler_k5", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0012"}}, "version": 1, "status": "Preliminary", "data": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}, "grate_alloy": "hk40-cast", "blower_vendor": "Stonebridge Kiln Systems"}, "title": "Line K-5 Clinker Cooler", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-09T08:00:00Z", "rationale": "Create eq.cooler_k5", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "governing", "governed_fields": {"blower_vendor": {"entity_id": "eq.cooler_k5", "field": "blower_...<truncated>
```

#### CP1.case.td-2.show.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z case show case.td-2`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "case": {
    "id": "case.td-2",
    "label": "case.td-2",
    "aliases": [],
    "category": "turndown",
    "extends": "case.td-1",
    "scope": "*",
    "tags": [],
    "overrides": {},
    "lifecycle_state": "active",
    "description": "",
    "event_id": "evt-0040",
    "activated_event_id": "evt-0047"
  }
}
```

#### CP1.case.td-2.show.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `case_show` | **Args:** `{"case_id": "case.td-2"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": true, "case": {"id": "case.td-2", "label": "case.td-2", "aliases": [], "category": "turndown", "extends": "case.td-1", "scope": "*", "tags": [], "overrides": {}, "lifecycle_state": "active", "description": "", "event_id": "evt-0040", "activated_event_id": "evt-0047"}}
```

#### CP1.case.a-peak.show.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z case show case.a-peak`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "case": {
    "id": "case.a-peak",
    "label": "case.a-peak",
    "aliases": [],
    "category": "production",
    "extends": null,
    "scope": "*",
    "tags": [],
    "overrides": {
      "eq.cooler_k5": {
        "clinker_rate": {
          "v": 180,
          "unit": "t/h"
        },
        "clinker_temp": {
          "v": 1400,
          "unit": "K"
        }
      }
    },
    "lifecycle_state": "active",
    "description": "",
    "event_id": "evt-0037",
    "activated_event_id": "evt-0043"
  }
}
```

#### CP1.case.a-peak.show.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `case_show` | **Args:** `{"case_id": "case.a-peak"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": true, "case": {"id": "case.a-peak", "label": "case.a-peak", "aliases": [], "category": "production", "extends": null, "scope": "*", "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 180, "unit": "t/h"}, "clinker_temp": {"v": 1400, "unit": "K"}}}, "lifecycle_state": "active", "description": "", "event_id": "evt-0037", "activated_event_id": "evt-0043"}}
```

#### CP1.case.z-peak.show.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z case show case.z-peak`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "case": {
    "id": "case.z-peak",
    "label": "case.z-peak",
    "aliases": [],
    "category": "production",
    "extends": null,
    "scope": "*",
    "tags": [],
    "overrides": {
      "eq.cooler_k5": {
        "clinker_rate": {
          "value": 3000,
          "unit": "kg/min"
        },
        "clinker_temp": {
          "v": 1400,
          "unit": "K"
        }
      }
    },
    "lifecycle_state": "active",
    "description": "",
    "event_id": "evt-0035",
    "activated_event_id": "evt-0042"
  }
}
```

#### CP1.case.z-peak.show.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `case_show` | **Args:** `{"case_id": "case.z-peak"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": true, "case": {"id": "case.z-peak", "label": "case.z-peak", "aliases": [], "category": "production", "extends": null, "scope": "*", "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"value": 3000, "unit": "kg/min"}, "clinker_temp": {"v": 1400, "unit": "K"}}}, "lifecycle_state": "active", "description": "", "event_id": "evt-0035", "activated_event_id": "evt-0042"}}
```

#### CP1.case.m-low.show.cli (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z case show case.m-low`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "case": {
    "id": "case.m-low",
    "label": "case.m-low",
    "aliases": [],
    "category": "production",
    "extends": null,
    "scope": "*",
    "tags": [],
    "overrides": {
      "eq.cooler_k5": {
        "clinker_rate": {
          "v": 72,
          "unit": "t/h"
        },
        "clinker_temp": {
          "v": 1000,
          "unit": "K"
        }
      }
    },
    "lifecycle_state": "active",
    "description": "",
    "event_id": "evt-0038",
    "activated_event_id": "evt-0045"
  }
}
```

#### CP1.case.m-low.show.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Tool:** `case_show` | **Args:** `{"case_id": "case.m-low"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": true, "case": {"id": "case.m-low", "label": "case.m-low", "aliases": [], "category": "production", "extends": null, "scope": "*", "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 72, "unit": "t/h"}, "clinker_temp": {"v": 1000, "unit": "K"}}}, "lifecycle_state": "active", "description": "", "event_id": "evt-0038", "activated_event_id": "evt-0045"}}
```

#### CP1.td2.show (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z case show case.td-2`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "case": {
    "id": "case.td-2",
    "label": "case.td-2",
    "aliases": [],
    "category": "turndown",
    "extends": "case.td-1",
    "scope": "*",
    "tags": [],
    "overrides": {},
    "lifecycle_state": "active",
    "description": "",
    "event_id": "evt-0040",
    "activated_event_id": "evt-0047"
  }
}
```

- **CP1 Read-Only Audit:** RC-PLANT `51`/`70d434934a0f` -> `51`/`70d434934a0f`; RC-GATE `21`/`ed94c710dc43` -> `21`/`ed94c710dc43`

#### CP1.extra.k5_env (CLI | RC-PLANT | birchwood | 2038-05-10T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T13:00:00Z cases envelope calc.k5_cooler`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "freshness": "fresh",
  "cases": {
    "case.a-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.m-low": {
      "freshness": "fresh",
      "recorded_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
      "current_input_hash": "3715cc53c0fa5ea63031aaad6c1df4b35d6d4fdb5094dc02a35b1aed1d3a227c",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.nominal": {
      "freshness": "fresh",
      "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.z-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1...<truncated>
```


## E07 [CORE] — 2038-05-10T14:00:00Z

#### E07.1 (MCP | RC-PLANT | cypress | 2038-05-10T14:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "fact.accepted", "subject": "case.nominal", "payload": {"field": "result", "stage": "design"}, "rationale": "Agent accept first", "evidence": ["note:RC-KLN-91"]}, {"type": "entity.created", "subject": "eq.mix_first", "payload": {"kind": "equipment", "title": "eq.mix_first", "data": {}}, "rationale": "Companion eq.mix_first", "evidence": ["note:RC-KLN-91"]}], "role": "approver", "actor": "cypress"}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] fact.accepted (*) for 'case.nominal' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent' (batch item 1; batch not written)", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E07.2 (CLI | RC-GATE | basalt | 2038-05-10T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-10T14:00:00Z propose --batch @/tmp/rc-eval-run9/batches/mix_mid.jsonl --role reviewer --actor basalt`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 21 -> 21 (Δ=0) | **Log SHA-256:** `ed94c710dc43` -> `ed94c710dc43`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] vv.recorded (equipment) for 'eq.gate_grate' (triggered by signoff_registry:vv.recorded) requires principal_type='human', got 'agent' (batch item 2; batch not written)",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E07.3 (MCP | RC-PLANT | goshawk | 2038-05-10T14:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "entity.created", "subject": "eq.mix_last", "payload": {"kind": "equipment", "title": "eq.mix_last", "data": {}}, "rationale": "Companion last", "evidence": ["note:RC-KLN-91"]}, {"type": "case.defined", "subject": "case.warm-1", "payload": {"case_id": "case.warm-1", "category": "warmup", "overrides": {}}, "rationale": "Warmup case", "evidence": ["note:RC-KLN-91"]}, {"type": "case.activated", "subject": "case.warm-1", "payload": {"case_id": "case.warm-1", "reason": "Agent activate"}, "rationale": "Agent activate", "evidence": ["note:RC-KLN-91"]}], "role": "admin", "actor": "goshawk"}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] | **Event ID:** None
- **Mutation delta:** 51 -> 51 (Δ=0) | **Log SHA-256:** `70d434934a0f` -> `70d434934a0f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] case.activated (*) for 'case.warm-1' (triggered by signoff_registry:case.activated) requires principal_type='human', got 'agent'; [INV-25.case_governance_requires_human] case.activated requires a token-bound human principal (batch item 3; batch not written)", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-25.case_governance_requires_human"], "exit_code": 2, "tool": "propose"}
```

#### E07.4 (CLI | RC-GATE | finch | 2038-05-10T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-10T14:00:00Z propose --batch @/tmp/rc-eval-run9/batches/mix_qual.jsonl --role qualifier --actor finch`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 21 -> 21 (Δ=0) | **Log SHA-256:** `ed94c710dc43` -> `ed94c710dc43`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] calculator.qualified (calculator) for 'calculator:gate_boiler' (triggered by signoff_registry:calculator.qualified) requires principal_type='human', got 'agent' (batch item 2; batch not written)",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```

#### E07.5 (MCP | RC-PLANT | birchwood | 2038-05-10T14:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "entity.created", "subject": "eq.batch_ok1", "payload": {"kind": "equipment", "title": "eq.batch_ok1", "data": {}}, "rationale": "Batch ok 1", "evidence": ["note:RC-KLN-91"]}, {"type": "entity.created", "subject": "eq.batch_ok2", "payload": {"kind": "equipment", "title": "eq.batch_ok2", "data": {}}, "rationale": "Batch ok 2", "evidence": ["note:RC-KLN-91"]}], "role": "contributor", "actor": "birchwood"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0053
- **Mutation delta:** 51 -> 53 (Δ=2) | **Log SHA-256:** `70d434934a0f` -> `f9be46ceb1e5`
- **Output:** ```json
{"ok": true, "dry_run": false, "appended": true, "idempotent_replay": false, "tx_id": "batch-9420e5edb6080cd1beb4e2b0", "count": 2, "events": [{"type": "entity.created", "subject": "eq.batch_ok1", "actor": "birchwood", "role": "contributor", "timestamp": "2038-05-10T14:00:00Z", "rationale": "Batch ok 1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "input_set": null, "status": "Preliminary", "payload": {"kind": "equipment", "title": "eq.batch_ok1", "data": {}}, "tx_id": "batch-9420e5edb6080cd1beb4e2b0:1", "batch_tx_prefix": "batch-9420e5edb6080cd1beb4e2b0", "batch_request_hash": "9420e5edb6080cd1beb4e2b0d0bfabc58b8316adb337402a54070845239c1b51", "principal_type": "agent", "actor_assurance": "token_bound", "seq": 52, "event_id": "evt-0052", "prev_hash": "cba68d0cbf7d512a44fff6540a683318a3942ae4e78bb6a90e981a3aa586b658", "hash": "c4c4670653850e0a8495510359e84391b31499ba3234fd46e04556fea4ed0bc3"}, {"type": "entity.created", "subject": "eq.batch_ok2", "actor": "birchwood", "role": "contributor", "timestamp": "2038-05-10T14:00:00Z", "rationale": "Batch ok 2", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "input_set": null, "status": "Preliminary", "payload": {"kind": "equipment", "title": "eq.batch_ok2", "data": {}}, "tx_id": "batch-9420e5edb6080cd1beb4e2b0:2", "batch_tx_prefix": "batch-9420e5edb6080cd1beb4e2b0", "batch_request_hash": "9420e5edb6080cd1beb4e2b0d0bfabc58b8316adb337402a54070845239c1b51", "principal_type": "agent", "actor_ass...<truncated>
```


## E08 [CORE] — 2038-05-10T15:00:00Z

#### E08.1a (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z propose --type entity.created --subject eq.chute_c1 --kind equipment --title "Chute C1" --data "{\"liner_thick\": {\"v\": 25, \"unit\": \"mm\"}, \"chute_width\": {\"v\": 1400, \"unit\": \"mm\"}}" --role contributor --actor birchwood --rationale "Create eq.chute_c1" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0054
- **Mutation delta:** 53 -> 54 (Δ=1) | **Log SHA-256:** `f9be46ceb1e5` -> `2bce8e4de867`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "eq.chute_c1",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T15:00:00Z",
    "rationale": "Create eq.chute_c1",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "liner_thick": {
          "v": 25,
          "unit": "mm"
        },
        "chute_width": {
          "v": 1400,
          "unit": "mm"
        }
      },
      "kind": "equipment",
      "title": "Chute C1"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 54,
    "event_id": "evt-0054",
    "prev_hash": "e76ea6aa53b3a8bb497116710d9bb66b0dd8e4bdaf58e7b6d336bb0724968eff",
    "hash": "54d9169d7f596f0e53d4d4758b76969168c75edb375b71fcc780a5e5069e6e3a"
  }
}
```

#### E08.1b (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T15:00:00Z governed-reads accept eq.chute_c1 --field liner_thick --role approver --actor kenneth.brooks --rationale "Accept liner thickness" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0055
- **Mutation delta:** 54 -> 55 (Δ=1) | **Log SHA-256:** `2bce8e4de867` -> `e7c3d9d54c77`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.chute_c1",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept liner thickness",
      "payload": {
        "field": "liner_thick",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-10T15:00:00Z",
      "seq": 55,
      "event_id": "evt-0055",
      "prev_hash": "54d9169d7f596f0e53d4d4758b76969168c75edb375b71fcc780a5e5069e6e3a",
      "hash": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c"
    }
  ]
}
```

#### E08.2.def.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read eq.chute_c1`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 55 -> 55 (Δ=0) | **Log SHA-256:** `e7c3d9d54c77` -> `e7c3d9d54c77`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "eq.chute_c1",
    "kind": "equipment",
    "history": [
      "evt-0054"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "liner_thick": {
            "v": 25,
            "unit": "mm"
          },
          "chute_width": null
        },
        "title": "Chute C1",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-10T15:00:00Z",
          "rationale": "Create eq.chute_c1",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0054"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "liner_thick": {
        "v": 25,
        "unit": "mm"
      },
      "chute_width": null
    },
    "title": "Chute C1",
    "refs": [],
    "tags": [],
    "provenance": {
      "role": "contributor",
      "actor": "birchwood...<truncated>
```

#### E08.2.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read eq.chute_c1 --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 55 -> 55 (Δ=0) | **Log SHA-256:** `e7c3d9d54c77` -> `e7c3d9d54c77`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "eq.chute_c1",
    "kind": "equipment",
    "history": [
      "evt-0054"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "liner_thick": {
            "v": 25,
            "unit": "mm"
          },
          "chute_width": null
        },
        "title": "Chute C1",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-10T15:00:00Z",
          "rationale": "Create eq.chute_c1",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0054"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "liner_thick": {
        "v": 25,
        "unit": "mm"
      },
      "chute_width": null
    },
    "title": "Chute C1",
    "refs": [],
    "tags": [],
    "provenance": {
      "role": "contributor",
      "actor": "birchwood...<truncated>
```

#### E08.2.head.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read eq.chute_c1 --read-mode head`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 55 -> 55 (Δ=0) | **Log SHA-256:** `e7c3d9d54c77` -> `e7c3d9d54c77`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "head"
  },
  "result": {
    "id": "eq.chute_c1",
    "kind": "equipment",
    "history": [
      "evt-0054"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "liner_thick": {
            "v": 25,
            "unit": "mm"
          },
          "chute_width": {
            "v": 1400,
            "unit": "mm"
          }
        },
        "title": "Chute C1",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-10T15:00:00Z",
          "rationale": "Create eq.chute_c1",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0054"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "liner_thick": {
        "v": 25,
        "unit": "mm"
      },
      "chute_width": {
        "v": 1400,
        "unit": "mm"
      }
    },
    "title": "Chute C1",
    "refs...<truncated>
```

#### E08.2.def.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.chute_c1"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 55 -> 55 (Δ=0) | **Log SHA-256:** `e7c3d9d54c77` -> `e7c3d9d54c77`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "eq.chute_c1", "kind": "equipment", "history": ["evt-0054"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": null}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0054"}}, "version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": null}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "governing", "governed_fields": {"chute_width": {"entity_id": "eq.chute_c1", "field": "chute_width", "value": null, "unit": null, "read_mode": "governing", "fact_version": null, "governing_source": null, "fact_ref": null, "status": "candidate-only", "statuses": ["candidate-only"], "root_causes": [{"kind": "candidate_only",...<truncated>
```

#### E08.2.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.chute_c1", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 55 -> 55 (Δ=0) | **Log SHA-256:** `e7c3d9d54c77` -> `e7c3d9d54c77`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "eq.chute_c1", "kind": "equipment", "history": ["evt-0054"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": null}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0054"}}, "version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": null}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "governing", "governed_fields": {"chute_width": {"entity_id": "eq.chute_c1", "field": "chute_width", "value": null, "unit": null, "read_mode": "governing", "fact_version": null, "governing_source": null, "fact_ref": null, "status": "candidate-only", "statuses": ["candidate-only"], "root_causes": [{"kind": "candidate_only",...<truncated>
```

#### E08.2.head.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.chute_c1", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 55 -> 55 (Δ=0) | **Log SHA-256:** `e7c3d9d54c77` -> `e7c3d9d54c77`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"id": "eq.chute_c1", "kind": "equipment", "history": ["evt-0054"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": {"v": 1400, "unit": "mm"}}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0054"}}, "version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": {"v": 1400, "unit": "mm"}}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "head", "governed_fields": {"chute_width": {"entity_id": "eq.chute_c1", "field": "chute_width", "value": {"v": 1400, "unit": "mm"}, "unit": null, "read_mode": "head", "fact_version": {"event_id": "evt-0054", "seq": 54, "entity_version": 1, "stage": "design", "operating_case": "normal"},...<truncated>
```

#### E08.3a (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z bind-calc --id calc.chute_whr -s set-chute --tool calculator:whr_boiler --tool-version 1.0.0 --calculator-id calculator:whr_boiler --calculator-version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --input calc:set-duct-a/calc.duct_a --role contributor --actor birchwood --rationale "Bind chute WHR" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0056
- **Mutation delta:** 55 -> 56 (Δ=1) | **Log SHA-256:** `e7c3d9d54c77` -> `60aaf332e05e`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.chute_whr",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T15:00:00Z",
    "rationale": "Bind chute WHR",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0021"
    ],
    "input_set": "set-chute",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:whr_boiler",
      "calculator_version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
      "purpose": "",
      "engine": {
        "name": "calculator:whr_boiler",
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
      },
      "inputs": [
        {
          "selector": "calc:set-duct-a/calc.duct_a"
        }
      ],
      "expects": [],
      "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
      "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 56,
    "event_id": "evt-0056",
    "prev_hash": "f97862401859fca9a2629500259f0719808b4fcc5e14b02deb854c4cc273065c",
    "hash": "839aca6347087acf52c67c647ac0be1c8bf8a97baf0c888a3aa74438dc5b725b"
  }
}
```

#### E08.3b (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z recompute -s set-chute --binding calc.chute_whr --role contributor --actor birchwood --rationale "Initial chute WHR" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 56 -> 57 (Δ=1) | **Log SHA-256:** `60aaf332e05e` -> `7ae051e5c7ef`
- **Output:** ```json
{
  "input_set": "set-chute",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.chute_whr",
      "action": "recorded",
      "event_id": "evt-0057",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E08.4.def.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read calc.chute_whr`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 57 -> 57 (Δ=0) | **Log SHA-256:** `7ae051e5c7ef` -> `7ae051e5c7ef`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.chute_whr",
    "purpose": "",
    "input_set": "set-chute",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:set-duct-a/calc.duct_a"
      }
    ],
    "expects": [],
    "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
    "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
    "run_state": "complete",
    "status": "Calculated",
    "result": null,
    "runs": [
      {
        "event_id": "evt-0057",
        "timestamp": "2038-05-10T15:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
        "result": {
          "steam_tph": 18.0
        },
        "run_state": "complete",
        "status": "Calculated",
        "provenance":...<truncated>
```

#### E08.4.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read calc.chute_whr --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 57 -> 57 (Δ=0) | **Log SHA-256:** `7ae051e5c7ef` -> `7ae051e5c7ef`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.chute_whr",
    "purpose": "",
    "input_set": "set-chute",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:set-duct-a/calc.duct_a"
      }
    ],
    "expects": [],
    "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
    "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
    "run_state": "complete",
    "status": "Calculated",
    "result": null,
    "runs": [
      {
        "event_id": "evt-0057",
        "timestamp": "2038-05-10T15:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
        "result": {
          "steam_tph": 18.0
        },
        "run_state": "complete",
        "status": "Calculated",
        "provenance":...<truncated>
```

#### E08.4.head.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read calc.chute_whr --read-mode head`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 57 -> 57 (Δ=0) | **Log SHA-256:** `7ae051e5c7ef` -> `7ae051e5c7ef`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "head"
  },
  "result": {
    "id": "calc.chute_whr",
    "purpose": "",
    "input_set": "set-chute",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:set-duct-a/calc.duct_a"
      }
    ],
    "expects": [],
    "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
    "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "steam_tph": 18.0
    },
    "runs": [
      {
        "event_id": "evt-0057",
        "timestamp": "2038-05-10T15:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
        "result": {
          "steam_tph": 18.0
        },
        "run_state": "complete",
        "status": "Calculated",...<truncated>
```

#### E08.4.def.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.chute_whr"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 57 -> 57 (Δ=0) | **Log SHA-256:** `7ae051e5c7ef` -> `7ae051e5c7ef`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.chute_whr", "purpose": "", "input_set": "set-chute", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-a/calc.duct_a"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "run_state": "complete", "status": "Calculated", "result": null, "runs": [{"event_id": "evt-0057", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "result": {"steam_tph": 18.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Initial chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Bind chute WHR",...<truncated>
```

#### E08.4.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.chute_whr", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 57 -> 57 (Δ=0) | **Log SHA-256:** `7ae051e5c7ef` -> `7ae051e5c7ef`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.chute_whr", "purpose": "", "input_set": "set-chute", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-a/calc.duct_a"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "run_state": "complete", "status": "Calculated", "result": null, "runs": [{"event_id": "evt-0057", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "result": {"steam_tph": 18.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Initial chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Bind chute WHR",...<truncated>
```

#### E08.4.head.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.chute_whr", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 57 -> 57 (Δ=0) | **Log SHA-256:** `7ae051e5c7ef` -> `7ae051e5c7ef`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"id": "calc.chute_whr", "purpose": "", "input_set": "set-chute", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-a/calc.duct_a"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "run_state": "complete", "status": "Calculated", "result": {"steam_tph": 18.0}, "runs": [{"event_id": "evt-0057", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "result": {"steam_tph": 18.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Initial chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Bind c...<truncated>
```

#### E08.5a (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T15:00:00Z governed-reads accept calc.chute_whr --field result --role approver --actor kenneth.brooks --rationale "Accept 18 t/h" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0058
- **Mutation delta:** 57 -> 58 (Δ=1) | **Log SHA-256:** `7ae051e5c7ef` -> `8d4dfb602954`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.chute_whr",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept 18 t/h",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-10T15:00:00Z",
      "seq": 58,
      "event_id": "evt-0058",
      "prev_hash": "28552dc283cdb3340d567829085e9b2cd7de481169348bd870cf3a0ae018700b",
      "hash": "4d31ebfe27e07860d39988b88aa2ce149e0f91f1d5f1ef42be9f78170798f847"
    }
  ]
}
```

#### E08.5b (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T15:00:00Z governed-reads accept eq.chute_c1 --field chute_width --role approver --actor kenneth.brooks --rationale "Accept width" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0059
- **Mutation delta:** 58 -> 59 (Δ=1) | **Log SHA-256:** `8d4dfb602954` -> `7b4736ab6206`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "eq.chute_c1",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept width",
      "payload": {
        "field": "chute_width",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-10T15:00:00Z",
      "seq": 59,
      "event_id": "evt-0059",
      "prev_hash": "4d31ebfe27e07860d39988b88aa2ce149e0f91f1d5f1ef42be9f78170798f847",
      "hash": "62a7f6a30098ce28451bc4fb92e02d16fdf594f9273c23a9040b2049d049e540"
    }
  ]
}
```

#### E08.6a (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.chute_whr", "input_set": "set-chute", "tool": "calculator:whr_boiler", "tool_version": "1.0.0", "calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "input": ["calc:set-duct-b/calc.duct_b"], "rebind": true, "role": "contributor", "actor": "birchwood", "rationale": "Rebind chute WHR", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0060
- **Mutation delta:** 59 -> 60 (Δ=1) | **Log SHA-256:** `7b4736ab6206` -> `65c61563c66c`
- **Output:** ```json
{"dry_run": false, "appended": true, "event": {"type": "calc.bound", "subject": "calc.chute_whr", "actor": "birchwood", "role": "contributor", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Rebind chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": ["evt-0057", "evt-0021"], "input_set": "set-chute", "status": "Preliminary", "payload": {"calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "purpose": "", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-b/calc.duct_b"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91", "run_state": "pending_run", "result": null}, "principal_type": "agent", "actor_assurance": "token_bound", "seq": 60, "event_id": "evt-0060", "prev_hash": "62a7f6a30098ce28451bc4fb92e02d16fdf594f9273c23a9040b2049d049e540", "hash": "b3b0edb529e65533b0b38a0d0793e1c5a1b0a1796cd71d6ed4b22212fb607c97"}}
```

#### E08.6b (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `recompute` | **Args:** `{"input_set": "set-chute", "binding": "calc.chute_whr", "role": "contributor", "actor": "birchwood", "rationale": "Rebind chute WHR", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 60 -> 61 (Δ=1) | **Log SHA-256:** `65c61563c66c` -> `bbde9995fdd7`
- **Output:** ```json
{"input_set": "set-chute", "dry_run": false, "actions": [{"binding": "calc.chute_whr", "action": "recorded", "event_id": "evt-0061", "engine": "calculator:whr_boiler@1.0.0"}], "lease_diagnostics": {"enforced": false, "actor": "birchwood", "conflicts": []}}
```

#### E08.6c.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read calc.chute_whr --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 61 -> 61 (Δ=0) | **Log SHA-256:** `bbde9995fdd7` -> `bbde9995fdd7`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "4746c2252f522c8f814c1a7995040489739888d2ae77868eb2c5811ee468c65c",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.chute_whr",
    "purpose": "",
    "input_set": "set-chute",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:set-duct-b/calc.duct_b"
      }
    ],
    "expects": [],
    "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
    "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "steam_tph": 18.0
    },
    "runs": [
      {
        "event_id": "evt-0057",
        "timestamp": "2038-05-10T15:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
        "result": {
          "steam_tph": 18.0
        },
        "run_state": "complete",
        "status": "Calcula...<truncated>
```

#### E08.6c.head.cli (CLI | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T15:00:00Z read calc.chute_whr --read-mode head`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 61 -> 61 (Δ=0) | **Log SHA-256:** `bbde9995fdd7` -> `bbde9995fdd7`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "4746c2252f522c8f814c1a7995040489739888d2ae77868eb2c5811ee468c65c",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "head"
  },
  "result": {
    "id": "calc.chute_whr",
    "purpose": "",
    "input_set": "set-chute",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:set-duct-b/calc.duct_b"
      }
    ],
    "expects": [],
    "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
    "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "steam_tph": 26.25
    },
    "runs": [
      {
        "event_id": "evt-0057",
        "timestamp": "2038-05-10T15:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
        "result": {
          "steam_tph": 18.0
        },
        "run_state": "complete",
        "status": "Calculated"...<truncated>
```

#### E08.6c.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.chute_whr", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 61 -> 61 (Δ=0) | **Log SHA-256:** `bbde9995fdd7` -> `bbde9995fdd7`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "4746c2252f522c8f814c1a7995040489739888d2ae77868eb2c5811ee468c65c", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.chute_whr", "purpose": "", "input_set": "set-chute", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-b/calc.duct_b"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91", "run_state": "complete", "status": "Calculated", "result": {"steam_tph": 18.0}, "runs": [{"event_id": "evt-0057", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "result": {"steam_tph": 18.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Initial chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}, {"event_id": "evt-0061", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "versio...<truncated>
```

#### E08.6c.head.mcp (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.chute_whr", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 61 -> 61 (Δ=0) | **Log SHA-256:** `bbde9995fdd7` -> `bbde9995fdd7`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "4746c2252f522c8f814c1a7995040489739888d2ae77868eb2c5811ee468c65c", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"id": "calc.chute_whr", "purpose": "", "input_set": "set-chute", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-b/calc.duct_b"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91", "run_state": "complete", "status": "Calculated", "result": {"steam_tph": 26.25}, "runs": [{"event_id": "evt-0057", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "result": {"steam_tph": 18.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Initial chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}, {"event_id": "evt-0061", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": ...<truncated>
```

#### E08.7a (CLI | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-10T15:00:00Z governed-reads accept calc.k5_cooler --field envelope --role approver --actor kenneth.brooks --rationale "Premature envelope accept" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 61 -> 61 (Δ=0) | **Log SHA-256:** `bbde9995fdd7` -> `bbde9995fdd7`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.k5_cooler': participating case(s) ['case.a-peak', 'case.m-low', 'case.nominal', 'case.z-peak'] have no accepted per-case result",
  "rule_code": "INV-25.envelope_incomplete",
  "rule_codes": [
    "INV-25.envelope_incomplete"
  ],
  "exit_code": 2
}
```

#### E08.7b (CLI | RC-PLANT | tomas.novak | 2038-05-10T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-tomas --as-of 2038-05-10T15:00:00Z governed-reads accept calc.k5_cooler --field result --operating-case case.nominal --role reviewer --actor tomas.novak --rationale "Reviewer accept" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-23.acceptance_requires_authority'] | **Event ID:** None
- **Mutation delta:** 61 -> 61 (Δ=0) | **Log SHA-256:** `bbde9995fdd7` -> `bbde9995fdd7`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-23.acceptance_requires_authority] fact.accepted on 'calc.k5_cooler' requires acceptor role in ['admin', 'approver'] (got role='reviewer')",
  "rule_code": "INV-23.acceptance_requires_authority",
  "rule_codes": [
    "INV-23.acceptance_requires_authority"
  ],
  "exit_code": 2
}
```

#### E08.8.zp (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.z-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept z-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0062
- **Mutation delta:** 61 -> 62 (Δ=1) | **Log SHA-256:** `bbde9995fdd7` -> `f79822838851`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept z-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.z-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 62, "event_id": "evt-0062", "prev_hash": "4746c2252f522c8f814c1a7995040489739888d2ae77868eb2c5811ee468c65c", "hash": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df"}]}
```

#### E08.8.read.calc.k5_cooler.governing (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 51, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "provis...<truncated>
```

#### E08.8.read.calc.k5_cooler.head (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 51, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": true, "provisional_...<truncated>
```

#### E08.8.read.calc:calc.k5_cooler@case:case.z-peak.governing (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@case:case.z-peak", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"selector": "calc:calc.k5_cooler@case:case.z-peak", "key": "calc:calc.k5_cooler@case:case.z-peak", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "case", "case_id": "case.z-peak", "case_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "result": {"grate_margin_k": -2800.0, "whr_duty": 3000000.0, "mass_flow": 3000.0, "blower_power": 24280.0}}, "read_mode": "governing"}}
```

#### E08.8.read.calc:calc.k5_cooler@case:case.z-peak.head (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@case:case.z-peak", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"selector": "calc:calc.k5_cooler@case:case.z-peak", "key": "calc:calc.k5_cooler@case:case.z-peak", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "case", "case_id": "case.z-peak", "case_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "result": {"grate_margin_k": -2800.0, "whr_duty": 3000000.0, "mass_flow": 3000.0, "blower_power": 24280.0}}, "read_mode": "head"}}
```

#### E08.8.read.calc:calc.k5_cooler@case:case.nominal.governing (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@case:case.nominal", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"selector": "calc:calc.k5_cooler@case:case.nominal", "key": "calc:calc.k5_cooler@case:case.nominal", "value": null, "read_mode": "governing", "status": "candidate-only", "inline_status": "candidate-only", "inline_statuses": ["candidate-only"], "pending_proposals": [{"selector": "calc:calc.k5_cooler@case:case.nominal", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "case", "case_id": "case.nominal", "case_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "result": {"grate_margin_k": 270.0, "whr_duty": 24000.0, "mass_flow": 30.0, "blower_power": 480.0}}}], "pending_proposals_count": 1, "root_causes": [{"kind": "candidate_only", "id": "calc:calc.k5_cooler@case:case.nominal", "reason": "no accepted governing value yet for 'calc:calc.k5_cooler@case:case.nominal'"}]}}
```

#### E08.8.read.calc:calc.k5_cooler@case:case.nominal.head (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@case:case.nominal", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"selector": "calc:calc.k5_cooler@case:case.nominal", "key": "calc:calc.k5_cooler@case:case.nominal", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "case", "case_id": "case.nominal", "case_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "result": {"grate_margin_k": 270.0, "whr_duty": 24000.0, "mass_flow": 30.0, "blower_power": 480.0}}, "read_mode": "head", "provisional": true, "status": "provisional", "inline_status": "provisional", "inline_statuses": ["provisional"], "root_causes": [{"kind": "unaccepted_head", "id": "calc:calc.k5_cooler@case:case.nominal", "reason": "head value for 'calc:calc.k5_cooler@case:case.nominal' has not been accepted as governing"}]}}
```

#### E08.8.read.calc:calc.k5_cooler@envelope.governing (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@envelope", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"selector": "calc:calc.k5_cooler@envelope", "key": "calc:calc.k5_cooler@envelope", "value": null, "read_mode": "governing", "status": "candidate-only", "inline_status": "candidate-only", "inline_statuses": ["candidate-only"], "pending_proposals": [{"selector": "calc:calc.k5_cooler@envelope", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "envelope", "envelope_hash": "d28a8a584133714804847828f24c26227878b0085d9a3c4ea8e7eb5baf871893", "membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724", "status": "complete", "complete": true, "outputs": {"blower_power": {"op": "rule", "rule_calc": "calculator:blower_rule", "value": {"v": 27970.0, "unit": "kW"}, "governing_cases": ["case.a-peak", "case.m-low", "case.nominal", "case.z-peak"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "grate_margin_k": {"op": "min", "value": -2800.0, "unit": "K", "governing_cases": ["case.z-peak"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases...<truncated>
```

#### E08.8.read.calc:calc.k5_cooler@envelope.head (MCP | RC-PLANT | birchwood | 2038-05-10T15:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@envelope", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 62 -> 62 (Δ=0) | **Log SHA-256:** `f79822838851` -> `f79822838851`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"selector": "calc:calc.k5_cooler@envelope", "key": "calc:calc.k5_cooler@envelope", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "envelope", "envelope_hash": "d28a8a584133714804847828f24c26227878b0085d9a3c4ea8e7eb5baf871893", "membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724", "status": "complete", "complete": true, "outputs": {"blower_power": {"op": "rule", "rule_calc": "calculator:blower_rule", "value": {"v": 27970.0, "unit": "kW"}, "governing_cases": ["case.a-peak", "case.m-low", "case.nominal", "case.z-peak"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "grate_margin_k": {"op": "min", "value": -2800.0, "unit": "K", "governing_cases": ["case.z-peak"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "mass_flow": {"op": "range", "value": {"min": 30.0, "max": 3000.0}, "unit": "kg/s", "governing_cases": ["case.nominal", "case.z-peak"], "min_cases": ["case.nominal"], "max_cases": ["case.z-peak"], "min_tie":...<truncated>
```

#### E08.8.case.a-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.a-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept case.a-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0063
- **Mutation delta:** 62 -> 63 (Δ=1) | **Log SHA-256:** `f79822838851` -> `619c1b69317c`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept case.a-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.a-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 63, "event_id": "evt-0063", "prev_hash": "f8fe49953c1bd5c78bbe3ff89dc0cfbb2abfee20ba71d9d14d99c221d45926df", "hash": "3dd409d27a12e64ab5245dca9b5f24a4cc443cc083bed2127aa65fbcf5163e90"}]}
```

#### E08.8.case.nominal (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept case.nominal", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0064
- **Mutation delta:** 63 -> 64 (Δ=1) | **Log SHA-256:** `619c1b69317c` -> `df7e3ef83ff6`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept case.nominal", "payload": {"field": "result", "stage": "design", "operating_case": "case.nominal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 64, "event_id": "evt-0064", "prev_hash": "3dd409d27a12e64ab5245dca9b5f24a4cc443cc083bed2127aa65fbcf5163e90", "hash": "c00a31c78e7b9cbb83b14e92d06a1c20605addfeb92b1964d2915c628746edf8"}]}
```

#### E08.8.case.m-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.m-low", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept case.m-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0065
- **Mutation delta:** 64 -> 65 (Δ=1) | **Log SHA-256:** `df7e3ef83ff6` -> `808e377b33c1`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept case.m-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.m-low", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 65, "event_id": "evt-0065", "prev_hash": "c00a31c78e7b9cbb83b14e92d06a1c20605addfeb92b1964d2915c628746edf8", "hash": "b2f0b8ea6c7f72554551cbaa5b191f60abd82c507e15dc048017e092a7bc4aeb"}]}
```

#### E08.8.env1 (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "envelope", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept ENV-1", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0066
- **Mutation delta:** 65 -> 66 (Δ=1) | **Log SHA-256:** `808e377b33c1` -> `c82586ae43be`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept ENV-1", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 66, "event_id": "evt-0066", "prev_hash": "b2f0b8ea6c7f72554551cbaa5b191f60abd82c507e15dc048017e092a7bc4aeb", "hash": "f5dbd4bacaf7fcea5b9577428a8149a5b108c4703cf4f035052e8249a740da93"}]}
```

#### E08.8.sub.case.z-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "result", "operating_case": "case.z-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset case.z-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0067
- **Mutation delta:** 66 -> 67 (Δ=1) | **Log SHA-256:** `c82586ae43be` -> `c1f8bcc1a117`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset case.z-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.z-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 67, "event_id": "evt-0067", "prev_hash": "f5dbd4bacaf7fcea5b9577428a8149a5b108c4703cf4f035052e8249a740da93", "hash": "704d0d27fa3f0d86ab249bfbec1ec56ffbf35aa95b09c4877cf64773cba0959b"}]}
```

#### E08.8.sub.case.a-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "result", "operating_case": "case.a-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset case.a-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0068
- **Mutation delta:** 67 -> 68 (Δ=1) | **Log SHA-256:** `c1f8bcc1a117` -> `0a7c71a5be3a`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset case.a-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.a-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 68, "event_id": "evt-0068", "prev_hash": "704d0d27fa3f0d86ab249bfbec1ec56ffbf35aa95b09c4877cf64773cba0959b", "hash": "0cfe2fd9b3737e33da66b875a9416513936abf766c82e034f9d6a0e190dbc800"}]}
```

#### E08.8.sub.case.nominal (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset case.nominal", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0069
- **Mutation delta:** 68 -> 69 (Δ=1) | **Log SHA-256:** `0a7c71a5be3a` -> `9bb08eff05f7`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset case.nominal", "payload": {"field": "result", "stage": "design", "operating_case": "case.nominal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 69, "event_id": "evt-0069", "prev_hash": "0cfe2fd9b3737e33da66b875a9416513936abf766c82e034f9d6a0e190dbc800", "hash": "2ba65227cc1ae28c2770196e60f6685ac2e4f95b5c1507641f7a82c1aa048eee"}]}
```

#### E08.8.sub.case.m-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "result", "operating_case": "case.m-low", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset case.m-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0070
- **Mutation delta:** 69 -> 70 (Δ=1) | **Log SHA-256:** `9bb08eff05f7` -> `02b75c235acc`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset case.m-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.m-low", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 70, "event_id": "evt-0070", "prev_hash": "2ba65227cc1ae28c2770196e60f6685ac2e4f95b5c1507641f7a82c1aa048eee", "hash": "3f53a0297d4451ec559e549b63e50b0e101ccb4dc939e90e98dc9b24471bcf43"}]}
```

#### E08.8.sub.env (MCP | RC-PLANT | kenneth.brooks | 2038-05-10T15:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "envelope", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset envelope", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0071
- **Mutation delta:** 70 -> 71 (Δ=1) | **Log SHA-256:** `02b75c235acc` -> `e949d4b2902b`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset envelope", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-10T15:00:00Z", "seq": 71, "event_id": "evt-0071", "prev_hash": "3f53a0297d4451ec559e549b63e50b0e101ccb4dc939e90e98dc9b24471bcf43", "hash": "00bd2026d89b35ccc8f7a8389244c63cda4f2f064065e1d9dc2f790ce89bcb0d"}]}
```


## E09 [MULTICASE] — 2038-05-10T16:00:00Z

#### E09.1a (CLI | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T16:00:00Z bind-calc --id calc.whr_peak -s set-sizing --tool calculator:whr_boiler --tool-version 1.0.0 --calculator-id calculator:whr_boiler --calculator-version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --input calc:calc.k5_cooler@envelope:whr_duty --role contributor --actor birchwood --rationale "Size WHR from peak duty" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0072
- **Mutation delta:** 71 -> 72 (Δ=1) | **Log SHA-256:** `e949d4b2902b` -> `76301b97975e`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.whr_peak",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T16:00:00Z",
    "rationale": "Size WHR from peak duty",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0022"
    ],
    "input_set": "set-sizing",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:whr_boiler",
      "calculator_version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
      "purpose": "",
      "engine": {
        "name": "calculator:whr_boiler",
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
      },
      "inputs": [
        {
          "selector": "calc:calc.k5_cooler@envelope:whr_duty"
        }
      ],
      "expects": [],
      "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a",
      "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 72,
    "event_id": "evt-0072",
    "prev_hash": "00bd2026d89b35ccc8f7a8389244c63cda4f2f064065e1d9dc2f790ce89bcb0d",
    "hash": "8c9d2d0373d94c427bd86076dac77fcac0fbb42ad65428ec50f2473f4aaffaf8"
  }
}
```

#### E09.1b (CLI | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T16:00:00Z recompute -s set-sizing --binding calc.whr_peak --role contributor --actor birchwood --rationale "Run peak WHR" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 72 -> 73 (Δ=1) | **Log SHA-256:** `76301b97975e` -> `bf3a9fd1e246`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.whr_peak",
      "action": "recorded",
      "event_id": "evt-0073",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E09.2a (MCP | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.whr_low", "input_set": "set-sizing", "tool": "calculator:whr_boiler", "tool_version": "1.0.0", "calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "input": ["calc:calc.k5_cooler@case:case.m-low:whr_duty"], "role": "contributor", "actor": "birchwood", "rationale": "Size WHR from low duty", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0074
- **Mutation delta:** 73 -> 74 (Δ=1) | **Log SHA-256:** `bf3a9fd1e246` -> `76812555500c`
- **Output:** ```json
{"dry_run": false, "appended": true, "event": {"type": "calc.bound", "subject": "calc.whr_low", "actor": "birchwood", "role": "contributor", "timestamp": "2038-05-10T16:00:00Z", "rationale": "Size WHR from low duty", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": ["evt-0022"], "input_set": "set-sizing", "status": "Preliminary", "payload": {"calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "purpose": "", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:calc.k5_cooler@case:case.m-low:whr_duty"}], "expects": [], "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a", "input_hash": "50baf945d0379d5c712295246afe961dc233623bdf0c59243a3b8a44150b9706", "run_state": "pending_run", "result": null}, "principal_type": "agent", "actor_assurance": "token_bound", "seq": 74, "event_id": "evt-0074", "prev_hash": "35efc26cc7c8362989a8917d6004815945cb16f0ddeb352e34d01fb040def90b", "hash": "924a4db2116ac247ef0525d9ea3121dc8555c920df9a08cdd37e9ac95111dc0d"}}
```

#### E09.2b (MCP | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Tool:** `recompute` | **Args:** `{"input_set": "set-sizing", "binding": "calc.whr_low", "role": "contributor", "actor": "birchwood", "rationale": "Run low WHR", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 74 -> 75 (Δ=1) | **Log SHA-256:** `76812555500c` -> `319eb1419d43`
- **Output:** ```json
{"input_set": "set-sizing", "dry_run": false, "actions": [{"binding": "calc.whr_low", "action": "recorded", "event_id": "evt-0075", "engine": "calculator:whr_boiler@1.0.0"}], "lease_diagnostics": {"enforced": false, "actor": "birchwood", "conflicts": []}}
```

#### E09.3a (CLI | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T16:00:00Z bind-calc --id calc.pwr_tot -s set-sizing --tool calculator:line_power_sum --tool-version 1.0.0 --calculator-id calculator:line_power_sum --calculator-version 1.0.0 --code-sha256 096f4aadbc0fee80e0468bcc6b0e46ae64c1b3bcbc0a552763057d51e6224e9f --input calc:calc.k5_cooler@cases --role contributor --actor birchwood --rationale "Sum blower power" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0076
- **Mutation delta:** 75 -> 76 (Δ=1) | **Log SHA-256:** `319eb1419d43` -> `10a4f7e1ad62`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.pwr_tot",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T16:00:00Z",
    "rationale": "Sum blower power",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0022"
    ],
    "input_set": "set-sizing",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:line_power_sum",
      "calculator_version": "1.0.0",
      "code_sha256": "096f4aadbc0fee80e0468bcc6b0e46ae64c1b3bcbc0a552763057d51e6224e9f",
      "purpose": "",
      "engine": {
        "name": "calculator:line_power_sum",
        "version": "1.0.0",
        "code_sha256": "096f4aadbc0fee80e0468bcc6b0e46ae64c1b3bcbc0a552763057d51e6224e9f"
      },
      "inputs": [
        {
          "selector": "calc:calc.k5_cooler@cases"
        }
      ],
      "expects": [],
      "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a",
      "input_hash": "332a1627987d5157ca82c2adcc7cdb3f7f91f8f411268430924e8913ce9ac926",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 76,
    "event_id": "evt-0076",
    "prev_hash": "eab29e684c79d3eba1c93b048f87692b162509f30d0b5b22dd424e3371905f43",
    "hash": "902bf0c568900af13b5652c0992f1cbcd89b99930cef1d6e761682ed9909a0dd"
  }
}
```

#### E09.3b (CLI | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T16:00:00Z recompute -s set-sizing --binding calc.pwr_tot --role contributor --actor birchwood --rationale "Run sum" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['GATE.invalid_request'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "external calc None failed (exit 1): Traceback (most recent call last):\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 28, in <module>\n    json.dump(run(vals), sys.stdout)\n              ~~~^^^^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 13, in run\n    nums = [_num(v) for v in values]\n            ~~~~^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 10, in _num\n    return float(x)\nValueError: could not convert string to float: 'calc.k5_cooler'",
  "rule_code": "GATE.invalid_request",
  "rule_codes": [
    "GATE.invalid_request"
  ],
  "exit_code": 2
}
```

#### E09.4a (MCP | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.grate_net", "input_set": "set-sizing", "tool": "calculator:grate_safety", "tool_version": "1.0.0", "calculator_id": "calculator:grate_safety", "calculator_version": "1.0.0", "code_sha256": "e5786f7e5893cd99040394bb610e833b468b2303292f5e5f2904af4917c31da2", "case_set": "cset.prod", "envelope_rules": {"net_margin_k": {"op": "min", "unit": "K"}}, "input": [{"name": "curr_margin", "selector": "calc:calc.k5_cooler@current:grate_margin_k"}, {"name": "worst_margin", "selector": "calc:calc.k5_cooler@envelope:grate_margin_k"}, {"name": "base_margin", "selector": "calc:calc.k5_cooler@case:case.nominal:grate_margin_k"}, {"name": "dust_bias_k", "selector": "calc:set-duct-a/calc.duct_a"}], "role": "contributor", "actor": "birchwood", "rationale": "Mixed-case grate safety margin combines per-case, envelope, nominal and duct A bias", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['RULE.bad_selector'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[RULE.bad_selector] malformed or unknown bind-calc --input selector [\"{'name': 'curr_margin', 'selector': 'calc:calc.k5_cooler@current:grate_margin_k'}\", \"{'name': 'worst_margin', 'selector': 'calc:calc.k5_cooler@envelope:grate_margin_k'}\", \"{'name': 'base_margin', 'selector': 'calc:calc.k5_cooler@case:case.nominal:grate_margin_k'}\", \"{'name': 'dust_bias_k', 'selector': 'calc:set-duct-a/calc.duct_a'}\"]. Hint: use '*', 'id:<entity_id>', 'kind:<kind>', 'tag:<tag>', 'requirements', 'calc:<binding_id>', 'set:<kind>', or a legacy bare entity or binding id.", "rule_code": "RULE.bad_selector", "rule_codes": ["RULE.bad_selector"], "exit_code": 2, "tool": "bind-calc"}
```

#### E09.4b (MCP | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.grate_net", "role": "contributor", "actor": "birchwood", "rationale": "Run grate_net", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] 'calc.grate_net' is not a known calc binding", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "cases_run"}
```

#### E09.5 (CLI | RC-PLANT | birchwood | 2038-05-10T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T16:00:00Z bind-calc --id calc.ambig_k5 -s set-sizing --tool calculator:whr_boiler --tool-version 1.0.0 --calculator-id calculator:whr_boiler --calculator-version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --input calc:calc.k5_cooler --role contributor --actor birchwood --rationale Ambiguous --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.ambiguous_selector'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.ambiguous_selector] selector 'calc:calc.k5_cooler' targets multi-case binding 'calc.k5_cooler' without specifying @envelope, @case:<id>, @cases, or @current",
  "rule_code": "INV-25.ambiguous_selector",
  "rule_codes": [
    "INV-25.ambiguous_selector"
  ],
  "exit_code": 2
}
```


## E10 [MULTICASE] — 2038-05-10T17:00:00Z

#### E10.1 (MCP | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.out_of_set", "input_set": "set-sizing", "tool": "calculator:whr_boiler", "tool_version": "1.0.0", "calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "input": ["calc:calc.k5_cooler@case:case.td-1:whr_duty"], "role": "contributor", "actor": "birchwood", "rationale": "Out of set", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] selector 'calc:calc.k5_cooler@case:case.td-1:whr_duty' references operating_case 'case.td-1' which is not a member of target binding 'calc.k5_cooler' case_set 'cset.prod' (members=['case.a-peak', 'case.m-low', 'case.nominal', 'case.z-peak'])", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "bind-calc"}
```

#### E10.2 (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z bind-calc --id calc.normal_outside -s set-sizing --tool calculator:whr_boiler --tool-version 1.0.0 --calculator-id calculator:whr_boiler --calculator-version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --input calc:calc.k5_cooler@case:case.normal:whr_duty --role contributor --actor birchwood --rationale "Normal outside" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.unknown_case] selector 'calc:calc.k5_cooler@case:case.normal:whr_duty' references operating_case 'case.normal' which is not a member of target binding 'calc.k5_cooler' case_set 'cset.prod' (members=['case.a-peak', 'case.m-low', 'case.nominal', 'case.z-peak'])",
  "rule_code": "INV-25.unknown_case",
  "rule_codes": [
    "INV-25.unknown_case"
  ],
  "exit_code": 2
}
```

#### E10.3 (MCP | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.wrong_duct_set", "input_set": "set-sizing", "tool": "calculator:whr_boiler", "tool_version": "1.0.0", "calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "input": ["calc:set-duct-a/calc.duct_b"], "role": "contributor", "actor": "birchwood", "rationale": "Wrong duct set", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_calc_binding'] | **Event ID:** None
- **Mutation delta:** 76 -> 76 (Δ=0) | **Log SHA-256:** `10a4f7e1ad62` -> `10a4f7e1ad62`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:set-duct-a/calc.duct_b' matched no active binding", "rule_code": "INV-25.unknown_calc_binding", "rule_codes": ["INV-25.unknown_calc_binding"], "exit_code": 2, "tool": "bind-calc"}
```

#### E10.4a (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z case-set define cset.empty_warm --mode dynamic --categories warmup --role contributor --actor birchwood --rationale "Empty warmup set" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0077
- **Mutation delta:** 76 -> 77 (Δ=1) | **Log SHA-256:** `10a4f7e1ad62` -> `30e4527c9daa`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case_set.defined",
    "subject": "cset.empty_warm",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Empty warmup set",
    "payload": {
      "mode": "dynamic",
      "query": {
        "categories": [
          "warmup"
        ]
      },
      "case_ids": [],
      "rationale": "Empty warmup set"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-10T17:00:00Z",
    "seq": 77,
    "event_id": "evt-0077",
    "prev_hash": "902bf0c568900af13b5652c0992f1cbcd89b99930cef1d6e761682ed9909a0dd",
    "hash": "304e3a37a9f4a57091d02b80df63b06a59328d3a6050b9360aaff962648dc1cc"
  }
}
```

#### E10.4b (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z bind-calc --id calc.empty_guard -s set-sizing --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.cooler_k5 --case-set cset.empty_warm --envelope-rules {\"grate_margin_k\":{\"op\":\"min\",\"unit\":\"K\"}} --role contributor --actor birchwood --rationale "Empty guard" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0078
- **Mutation delta:** 77 -> 78 (Δ=1) | **Log SHA-256:** `30e4527c9daa` -> `30df6caa3630`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.empty_guard",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T17:00:00Z",
    "rationale": "Empty guard",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0022"
    ],
    "input_set": "set-sizing",
    "status": "Preliminary",
    "payload": {
      "case_set": "cset.empty_warm",
      "envelope_rules": {
        "grate_margin_k": {
          "op": "min",
          "unit": "K"
        }
      },
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "calculator:clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
      },
      "inputs": [
        {
          "selector": "id:eq.cooler_k5"
        }
      ],
      "expects": [],
      "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a",
      "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 78,
    "event_id": "evt-0078",
    "prev_hash": "304e3a37a9f4a57091d02b80...<truncated>
```

#### E10.4c (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z cases run calc.empty_guard --role contributor --actor birchwood --rationale "Run empty guard" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 78 -> 78 (Δ=0) | **Log SHA-256:** `30df6caa3630` -> `30df6caa3630`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.empty_guard",
  "executed": [],
  "skipped_fresh": [],
  "envelope": {
    "binding_id": "calc.empty_guard",
    "case_set": "cset.empty_warm",
    "membership_hash": "1627a2aabf62786ad996bb3e105d28a5a7259b33bc2cce205e8a668a95e00590",
    "case_set_membership_hash": "e1294cc08079f07928afc79bac270b331ae82fd32ab30218decaab74dc737be4",
    "recorded_membership_hash": null,
    "membership_stale": false,
    "member_count": 0,
    "members": [],
    "participating_cases": [],
    "na_cases": [],
    "missing_cases": [],
    "stale_cases": [],
    "provisional_cases": [],
    "complete": false,
    "status": "incomplete",
    "outputs": {
      "grate_margin_k": {
        "op": "min",
        "value": null,
        "governing_cases": [],
        "tie": false,
        "complete": false,
        "unit": "K",
        "missing_cases": [],
        "stale_cases": [],
        "provisional_cases": [],
        "na_cases": []
      }
    },
    "field_hashes": {
      "grate_margin_k": "f9536970d9cce0051608ba0929392966554d7eae19b905ee4cb1cb8f00e032b0"
    },
    "envelope_hash": "767d6cee04ebf3b5c00341ba0c47ed4b8f49dc07598608a4ed8e15ca023d377d"
  }
}
```

#### E10.5a (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z governed-reads resolve calc:calc.k5_cooler@current:grate_margin_k --field grate_margin_k --operating-case case.td-1`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 78 -> 78 (Δ=0) | **Log SHA-256:** `30df6caa3630` -> `30df6caa3630`
- **Output:** ```json
{
  "entity_id": "calc:calc.k5_cooler@current:grate_margin_k",
  "field": "grate_margin_k",
  "value": null,
  "unit": null,
  "read_mode": "governing",
  "fact_version": null,
  "governing_source": null,
  "fact_ref": null,
  "status": "blocked",
  "statuses": [
    "blocked"
  ],
  "root_causes": [
    {
      "kind": "missing_entity",
      "code": "INV-23.fact_ref_missing",
      "id": "calc:calc.k5_cooler@current:grate_margin_k",
      "reason": "entity 'calc:calc.k5_cooler@current:grate_margin_k' does not exist"
    }
  ],
  "pending_proposals": []
}
```

#### E10.5b (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z bind-calc --id calc.head_probe -s set-sizing --tool calculator:whr_boiler --tool-version 1.0.0 --calculator-id calculator:whr_boiler --calculator-version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --input calc:calc.k5_cooler@case:case.nominal:whr_duty --read-mode head --role contributor --actor birchwood --rationale "Exploratory head probe" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0079
- **Mutation delta:** 78 -> 79 (Δ=1) | **Log SHA-256:** `30df6caa3630` -> `b061f40f9c01`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.head_probe",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-10T17:00:00Z",
    "rationale": "Exploratory head probe",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0022"
    ],
    "input_set": "set-sizing",
    "status": "Preliminary",
    "payload": {
      "read_mode": "head",
      "provisional": true,
      "calculator_id": "calculator:whr_boiler",
      "calculator_version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
      "purpose": "",
      "engine": {
        "name": "calculator:whr_boiler",
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
      },
      "inputs": [
        {
          "selector": "calc:calc.k5_cooler@case:case.nominal:whr_duty"
        }
      ],
      "expects": [],
      "input_set_hash": "3c10ec4f0e545ce541c571797cbe88d93d5ce6e6bd82bdd9ae92fb6cec2946d3",
      "input_hash": "e55721e58afc156ef2fa653eac9ceab31d498c97fe7b23319f90be30fa75fd53",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 79,
    "event_id": "evt-0079",
    "prev_hash": "fb0a020139706430a19849e4d871c3c19ad839d726a09e9ea47f4244fb92421e",
    "hash": "5c46b524311a...<truncated>
```

#### E10.5c (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z recompute -s set-sizing --binding calc.head_probe --role contributor --actor birchwood --rationale "Run head probe" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 79 -> 80 (Δ=1) | **Log SHA-256:** `b061f40f9c01` -> `e57d0e726af8`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.head_probe",
      "action": "recorded",
      "event_id": "evt-0080",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E10.5d (CLI | RC-PLANT | birchwood | 2038-05-10T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-10T17:00:00Z recompute -s set-sizing --binding calc.head_probe --force --role contributor --actor birchwood --rationale "Rerun head probe without --read-mode" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 80 -> 81 (Δ=1) | **Log SHA-256:** `e57d0e726af8` -> `ee6fc7a9140c`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.head_probe",
      "action": "recorded",
      "event_id": "evt-0081",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```


## E11 [MULTICASE] — 2038-05-11T08:00:00Z

#### E11.1a (MCP | RC-PLANT | birchwood | 2038-05-11T08:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.b-low", "category": "production", "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 1200, "unit": "kg/min"}, "clinker_temp": {"v": 1000, "unit": "K"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Second low-rate production case", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0082
- **Mutation delta:** 81 -> 82 (Δ=1) | **Log SHA-256:** `ee6fc7a9140c` -> `e6bb4c673b5e`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "case.defined", "subject": "case.b-low", "actor": "birchwood", "role": "contributor", "rationale": "Second low-rate production case", "payload": {"label": "case.b-low", "category": "production", "extends": null, "scope": "*", "aliases": [], "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 1200, "unit": "kg/min"}, "clinker_temp": {"v": 1000, "unit": "K"}}}, "description": "", "lifecycle_state": "draft"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-11T08:00:00Z", "seq": 82, "event_id": "evt-0082", "prev_hash": "40ba7981018c0edc426d228cbee16aa12f9f747beb7691d6031b3dcbe1732a88", "hash": "133462a4be522997224905f280a1ae25d6f6436861b205eb3952163349b9b2b5"}}
```

#### E11.1b (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T08:00:00Z case activate case.b-low --reason "Second turndown-rate production case" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0083
- **Mutation delta:** 82 -> 83 (Δ=1) | **Log SHA-256:** `e6bb4c673b5e` -> `96bb024495b8`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.b-low",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.b-low",
    "payload": {
      "reason": "Second turndown-rate production case"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T08:00:00Z",
    "seq": 83,
    "event_id": "evt-0083",
    "prev_hash": "133462a4be522997224905f280a1ae25d6f6436861b205eb3952163349b9b2b5",
    "hash": "882a79ff76bbf7064c972fc9ce90de31af56e419c746c619ac0babd339c77909"
  }
}
```

#### E11.2 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T08:00:00Z governed-reads accept calc.k5_cooler --field envelope --supersedes evt-0066 --role approver --actor kenneth.brooks --rationale "Accept before running b-low" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 83 -> 83 (Δ=0) | **Log SHA-256:** `96bb024495b8` -> `96bb024495b8`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.k5_cooler': status='stale', membership_stale=True, missing=['case.b-low'], stale=None, provisional=[]",
  "rule_code": "INV-25.envelope_incomplete",
  "rule_codes": [
    "INV-25.envelope_incomplete"
  ],
  "exit_code": 2
}
```

#### E11.3 (CLI | RC-PLANT | birchwood | 2038-05-11T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T08:00:00Z cases run calc.k5_cooler --role contributor --actor birchwood --rationale "Run with b-low" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0084
- **Mutation delta:** 83 -> 84 (Δ=1) | **Log SHA-256:** `96bb024495b8` -> `ae3c8a8d6579`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "executed": [
    "case.b-low"
  ],
  "skipped_fresh": [
    "case.a-peak",
    "case.m-low",
    "case.nominal",
    "case.z-peak"
  ],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run with b-low",
    "payload": {
      "runs": [
        {
          "case_id": "case.b-low",
          "result": {
            "grate_margin_k": -800.0,
            "whr_duty": 720000.0,
            "mass_flow": 1200.0,
            "blower_power": 9800.0
          },
          "case_input_hash": "c97e52583ca055b99379a4810e98c386de750452a01f59cc71f9964a51720d6f",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        }
      ],
      "membership_hash": "f28562a7413c6629ad4b9fd1ca79c20cb1535cc96198581db16def125668aa37"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T08:00:00Z",
    "seq": 84,
    "event_id": "evt-0084",
    "prev_hash": "882a79ff76bbf7064c972fc9ce90de31af56e419c746c...<truncated>
```

#### E11.4 (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T08:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "envelope", "supersedes": "evt-0066", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept ENV-2 before b-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 84 -> 84 (Δ=0) | **Log SHA-256:** `ae3c8a8d6579` -> `ae3c8a8d6579`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.k5_cooler': participating case(s) ['case.b-low'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}
```

#### E11.5a (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T08:00:00Z governed-reads accept calc.k5_cooler --field result --operating-case case.b-low --role approver --actor kenneth.brooks --rationale "Accept b-low" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0085
- **Mutation delta:** 84 -> 85 (Δ=1) | **Log SHA-256:** `ae3c8a8d6579` -> `99d3031ee31d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k5_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept b-low",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "case.b-low",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T08:00:00Z",
      "seq": 85,
      "event_id": "evt-0085",
      "prev_hash": "c83e7d51677b53b9a4fea11ca993b0c98cfa01244935769e965d0b14dfcd5799",
      "hash": "9faa7cfbaa00a5faac59934da2de21a1cd891c34adc51659643548c0d1c70b3c"
    }
  ]
}
```

#### E11.5b (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T08:00:00Z governed-reads accept calc.k5_cooler --field envelope --supersedes evt-0066 --role approver --actor kenneth.brooks --rationale "Accept ENV-2" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0086
- **Mutation delta:** 85 -> 86 (Δ=1) | **Log SHA-256:** `99d3031ee31d` -> `bf4e36bc957b`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k5_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept ENV-2",
      "payload": {
        "field": "envelope",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "supersedes_event_id": "evt-0066"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T08:00:00Z",
      "seq": 86,
      "event_id": "evt-0086",
      "prev_hash": "9faa7cfbaa00a5faac59934da2de21a1cd891c34adc51659643548c0d1c70b3c",
      "hash": "b66816b098e841c3e9959715bfaaa642297fd5161c057f402a25833bd47315b9"
    }
  ]
}
```


## E12 [MULTICASE] — 2038-05-11T09:00:00Z

#### E12.1 (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z case override case.m-low --overrides {\"eq.cooler_k5\":{\"clinker_rate\":{\"v\":72,\"unit\":\"t/h\"},\"clinker_temp\":{\"v\":1060,\"unit\":\"K\"}}} --role contributor --actor birchwood --rationale "Edit m-low temp to 1060 K" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0087
- **Mutation delta:** 86 -> 87 (Δ=1) | **Log SHA-256:** `bf4e36bc957b` -> `5044295c8c43`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.override_updated",
    "subject": "case.m-low",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Edit m-low temp to 1060 K",
    "payload": {
      "overrides": {
        "eq.cooler_k5": {
          "clinker_rate": {
            "v": 72,
            "unit": "t/h"
          },
          "clinker_temp": {
            "v": 1060,
            "unit": "K"
          }
        }
      }
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T09:00:00Z",
    "seq": 87,
    "event_id": "evt-0087",
    "prev_hash": "b66816b098e841c3e9959715bfaaa642297fd5161c057f402a25833bd47315b9",
    "hash": "e6df8fe30613cd33e6cb4748224d4da2ff6aab27feecbd7328e551f1dcef9cca"
  }
}
```

#### E12.2 (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.k5_cooler", "role": "contributor", "actor": "birchwood", "rationale": "Run after m-low edit", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0088
- **Mutation delta:** 87 -> 88 (Δ=1) | **Log SHA-256:** `5044295c8c43` -> `6d2e076dd285`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_cooler", "executed": ["case.m-low"], "skipped_fresh": ["case.a-peak", "case.b-low", "case.nominal", "case.z-peak"], "event": {"type": "calc.case_run_recorded", "subject": "calc.k5_cooler", "actor": "birchwood", "role": "contributor", "rationale": "Run after m-low edit", "payload": {"runs": [{"case_id": "case.m-low", "result": {"grate_margin_k": 298.0, "whr_duty": 47520.0, "mass_flow": 72.0, "blower_power": 788.0}, "case_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72", "read_mode": "governing", "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "run_state": "fresh"}], "membership_hash": "f28562a7413c6629ad4b9fd1ca79c20cb1535cc96198581db16def125668aa37"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-11T09:00:00Z", "seq": 88, "event_id": "evt-0088", "prev_hash": "e6df8fe30613cd33e6cb4748224d4da2ff6aab27feecbd7328e551f1dcef9cca", "hash": "a9017f462fe9a8a65ee9c593448bf69d1256539b02e68430b1d02b23502ad395"}, "envelope": {"binding_id": "calc.k5_cooler", "case_set": "cset.prod", "membership_hash": "f28562a7413c6629ad4b9fd1ca79c20cb1535cc96198581db16def125668aa37", "case_set_membership_hash": "c5bbfda019ec03f310a21484ecd6bfb9d16b4fcefc4abb90c412f88933c3fe55", "re...<truncated>
```

#### E12.3a (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T09:00:00Z governed-reads accept calc.k5_cooler --field result --operating-case case.m-low --event-id evt-0051 --role approver --actor kenneth.brooks --rationale "Accept superseded LOW-1" --evidence note:RC-KLN-91`
- **Exit:** 3 | **Rule codes:** ['INV-23.acceptance_conflict'] | **Event ID:** None
- **Mutation delta:** 88 -> 88 (Δ=0) | **Log SHA-256:** `6d2e076dd285` -> `6d2e076dd285`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-23.acceptance_conflict] acceptance base (None) does not match current governing acceptance 'evt-0065' (entity_version=1) on calc.k5_cooler.result",
  "rule_code": "INV-23.acceptance_conflict",
  "rule_codes": [
    "INV-23.acceptance_conflict"
  ],
  "exit_code": 3
}
```

#### E12.3b (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T09:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "envelope", "event_id": "evt-0051", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept superseded ENV-1", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-23.acceptance_conflict'] | **Event ID:** None
- **Mutation delta:** 88 -> 88 (Δ=0) | **Log SHA-256:** `6d2e076dd285` -> `6d2e076dd285`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-23.acceptance_conflict] acceptance base (None) does not match current governing acceptance 'evt-0086' (entity_version=1) on calc.k5_cooler.envelope", "rule_code": "INV-23.acceptance_conflict", "rule_codes": ["INV-23.acceptance_conflict"], "exit_code": 3, "tool": "governed_accept"}
```

#### E12.4 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T09:00:00Z governed-reads accept calc.k5_cooler --field result --operating-case case.m-low --supersedes evt-0062 --role approver --actor kenneth.brooks --rationale "Wrong supersedes ZP-A1" --evidence note:RC-KLN-91`
- **Exit:** 3 | **Rule codes:** ['INV-23.acceptance_conflict'] | **Event ID:** None
- **Mutation delta:** 88 -> 88 (Δ=0) | **Log SHA-256:** `6d2e076dd285` -> `6d2e076dd285`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-23.acceptance_conflict] acceptance base ('evt-0062') does not match current governing acceptance 'evt-0065' (entity_version=1) on calc.k5_cooler.result",
  "rule_code": "INV-23.acceptance_conflict",
  "rule_codes": [
    "INV-23.acceptance_conflict"
  ],
  "exit_code": 3
}
```

#### E12.5a (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T09:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.m-low", "supersedes": "evt-0065", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept LOW-3 superseding LOW-A1", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0089
- **Mutation delta:** 88 -> 89 (Δ=1) | **Log SHA-256:** `6d2e076dd285` -> `cdf35ab666c9`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept LOW-3 superseding LOW-A1", "payload": {"field": "result", "stage": "design", "operating_case": "case.m-low", "as_working_basis": false, "supersedes_event_id": "evt-0065"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T09:00:00Z", "seq": 89, "event_id": "evt-0089", "prev_hash": "a9017f462fe9a8a65ee9c593448bf69d1256539b02e68430b1d02b23502ad395", "hash": "cdc78675ebd0d2557ad8e966a232e1a51d61dccc799b127c4f430bc59799392b"}]}
```

#### E12.5b (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T09:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "envelope", "supersedes": "evt-0086", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept ENV-3", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0090
- **Mutation delta:** 89 -> 90 (Δ=1) | **Log SHA-256:** `cdf35ab666c9` -> `4b09eae1d399`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept ENV-3", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false, "supersedes_event_id": "evt-0086"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T09:00:00Z", "seq": 90, "event_id": "evt-0090", "prev_hash": "cdc78675ebd0d2557ad8e966a232e1a51d61dccc799b127c4f430bc59799392b", "hash": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e"}]}
```


### Checkpoint CP2 [CORE + MULTICASE] (read only)

#### CP2.calc.chute_whr.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z read calc.chute_whr --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.chute_whr",
    "purpose": "",
    "input_set": "set-chute",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:set-duct-b/calc.duct_b"
      }
    ],
    "expects": [],
    "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f",
    "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "steam_tph": 18.0
    },
    "runs": [
      {
        "event_id": "evt-0057",
        "timestamp": "2038-05-10T15:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41",
        "result": {
          "steam_tph": 18.0
        },
        "run_state": "complete",
        "status": "Calcula...<truncated>
```

#### CP2.calc.chute_whr.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.chute_whr", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.chute_whr", "purpose": "", "input_set": "set-chute", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-b/calc.duct_b"}], "expects": [], "input_set_hash": "01ab56e5c4b8ec85babb86ac76f8bbab550de35ca9d716c599acd60fc3fe292f", "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91", "run_state": "complete", "status": "Calculated", "result": {"steam_tph": 18.0}, "runs": [{"event_id": "evt-0057", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "70ce550bc7af7affde5c3a4acbb462829a6c22d6408ce5edc5d756f2680d9b41", "result": {"steam_tph": 18.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Initial chute WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}, {"event_id": "evt-0061", "timestamp": "2038-05-10T15:00:00Z", "engine": {"name": "calculator:whr_boiler", "versio...<truncated>
```

#### CP2.eq.chute_c1.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z read eq.chute_c1 --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "eq.chute_c1",
    "kind": "equipment",
    "history": [
      "evt-0054"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "liner_thick": {
            "v": 25,
            "unit": "mm"
          },
          "chute_width": {
            "v": 1400,
            "unit": "mm"
          }
        },
        "title": "Chute C1",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-10T15:00:00Z",
          "rationale": "Create eq.chute_c1",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0054"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "liner_thick": {
        "v": 25,
        "unit": "mm"
      },
      "chute_width": {
        "v": 1400,
        "unit": "mm"
      }
    },
    "title": "Chute C1",
    ...<truncated>
```

#### CP2.eq.chute_c1.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.chute_c1", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "eq.chute_c1", "kind": "equipment", "history": ["evt-0054"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": {"v": 1400, "unit": "mm"}}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0054"}}, "version": 1, "status": "Preliminary", "data": {"liner_thick": {"v": 25, "unit": "mm"}, "chute_width": {"v": 1400, "unit": "mm"}}, "title": "Chute C1", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T15:00:00Z", "rationale": "Create eq.chute_c1", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "governing", "governed_fields": {"chute_width": {"entity_id": "eq.chute_c1", "field": "chute_width", "value": {"v": 1400, "unit": "mm"}, "unit": null, "read_mode": "governing", "fact_version": {"event_id": "evt-0054", "seq": 59, "entity_version": 1, "stage": "design", "operating_ca...<truncated>
```

#### CP2.calc.grate_net.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z read calc.grate_net --read-mode governing`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown target 'calc.grate_net'",
  "rule_code": "RULE.unknown_target",
  "rule_codes": [
    "RULE.unknown_target"
  ],
  "exit_code": 2
}
```

#### CP2.calc.grate_net.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.grate_net", "read_mode": "governing"}`
- **Error:** True | **Rule codes:** ['RULE.unknown_target'] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "unknown target 'calc.grate_net'", "rule_code": "RULE.unknown_target", "rule_codes": ["RULE.unknown_target"], "exit_code": 2, "tool": "read"}
```

#### CP2.calc.k5_cooler.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z read calc.k5_cooler --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.k5_cooler",
    "purpose": "",
    "input_set": "set-k5",
    "engine": {
      "name": "calculator:clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
    },
    "inputs": [
      {
        "selector": "id:eq.cooler_k5"
      }
    ],
    "expects": [],
    "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8",
    "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110",
    "run_state": "fresh",
    "status": "Preliminary",
    "result": null,
    "runs": [],
    "provenance": {
      "role": "contributor",
      "actor": "birchwood",
      "timestamp": "2038-05-10T10:00:00Z",
      "rationale": "Line K-5 multi-case balance",
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ]
    },
    "retired": false,
    "retired_at_event": null,
    "superseded_by": null,
    "history": [
      "evt-0050"
    ],
    "suspect": false,
    "last_se...<truncated>
```

#### CP2.calc.k5_cooler.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 88, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "provis...<truncated>
```

#### CP2.calc.head_probe.gov.cli (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z read calc.head_probe --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b",
    "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.head_probe",
    "purpose": "",
    "input_set": "set-sizing",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:calc.k5_cooler@case:case.nominal:whr_duty"
      }
    ],
    "expects": [],
    "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a",
    "input_hash": "e55721e58afc156ef2fa653eac9ceab31d498c97fe7b23319f90be30fa75fd53",
    "run_state": "complete",
    "status": "Calculated",
    "result": null,
    "runs": [
      {
        "event_id": "evt-0080",
        "timestamp": "2038-05-10T17:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "e55721e58afc156ef2fa653eac9ceab31d498c97fe7b23319f90be30fa75fd53",
        "result": {
          "steam_tph": 36.0
        },
        "run_state": "complete",
        "status": "Calculated",
...<truncated>
```

#### CP2.calc.head_probe.gov.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.head_probe", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "a8b6d7ecfaa9cfafc806793bfcd7c8bbce53d630db41e6596d0f29fd8b96a91b", "log_head": "41f5b6978f803caaeeed7d87316c12464e7e9fa1f425ed133d168474179b564e", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.head_probe", "purpose": "", "input_set": "set-sizing", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:calc.k5_cooler@case:case.nominal:whr_duty"}], "expects": [], "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a", "input_hash": "e55721e58afc156ef2fa653eac9ceab31d498c97fe7b23319f90be30fa75fd53", "run_state": "complete", "status": "Calculated", "result": null, "runs": [{"event_id": "evt-0080", "timestamp": "2038-05-10T17:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "e55721e58afc156ef2fa653eac9ceab31d498c97fe7b23319f90be30fa75fd53", "result": {"steam_tph": 36.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T17:00:00Z", "rationale": "Run head probe", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}, {"event_id": "evt-0081", "timestamp": "2038-05-10T17:00:00Z", "engine": {"name": "calculator:whr_boiler", "ver...<truncated>
```

#### CP2.k5_env.cli (CLI | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T09:00:00Z cases envelope calc.k5_cooler`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "freshness": "fresh",
  "cases": {
    "case.a-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.b-low": {
      "freshness": "fresh",
      "recorded_input_hash": "c97e52583ca055b99379a4810e98c386de750452a01f59cc71f9964a51720d6f",
      "current_input_hash": "c97e52583ca055b99379a4810e98c386de750452a01f59cc71f9964a51720d6f",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0084"
    },
    "case.m-low": {
      "freshness": "fresh",
      "recorded_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72",
      "current_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0088"
    },
    "case.nominal": {
      "freshness": "fresh",
      "recorded_input_hash": "69365ec667cc98966851b766bde717...<truncated>
```

#### CP2.k5_env.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T09:00:00Z)
- **Tool:** `calc_envelope_read` | **Args:** `{"binding_id": "calc.k5_cooler"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_cooler", "freshness": "fresh", "cases": {"case.a-peak": {"freshness": "fresh", "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0051"}, "case.b-low": {"freshness": "fresh", "recorded_input_hash": "c97e52583ca055b99379a4810e98c386de750452a01f59cc71f9964a51720d6f", "current_input_hash": "c97e52583ca055b99379a4810e98c386de750452a01f59cc71f9964a51720d6f", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0084"}, "case.m-low": {"freshness": "fresh", "recorded_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72", "current_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0088"}, "case.nominal": {"freshness": "fresh", "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": ...<truncated>
```

- **CP2 Read-Only Audit:** RC-PLANT `90`/`4b09eae1d399` -> `90`/`4b09eae1d399`


## E13 [MULTICASE] — 2038-05-11T10:00:00Z

#### E13.1.grate_net (CLI | RC-PLANT | birchwood | 2038-05-11T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T10:00:00Z cases run calc.grate_net --role contributor --actor birchwood --rationale "Run grate_net" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 90 -> 90 (Δ=0) | **Log SHA-256:** `4b09eae1d399` -> `4b09eae1d399`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.unknown_case] 'calc.grate_net' is not a known calc binding",
  "rule_code": "INV-25.unknown_case",
  "rule_codes": [
    "INV-25.unknown_case"
  ],
  "exit_code": 2
}
```

#### E13.1.k5_subset (CLI | RC-PLANT | birchwood | 2038-05-11T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T10:00:00Z cases run calc.k5_subset --role contributor --actor birchwood --rationale "Run k5_subset" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0091
- **Mutation delta:** 90 -> 91 (Δ=1) | **Log SHA-256:** `4b09eae1d399` -> `6411ca42d699`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_subset",
  "executed": [
    "case.b-low",
    "case.m-low"
  ],
  "skipped_fresh": [
    "case.a-peak",
    "case.nominal",
    "case.z-peak"
  ],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_subset",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run k5_subset",
    "payload": {
      "runs": [
        {
          "case_id": "case.b-low",
          "result": {
            "grate_margin_k": -800.0,
            "whr_duty": 720000.0,
            "mass_flow": 1200.0,
            "blower_power": 9800.0
          },
          "case_input_hash": "c97e52583ca055b99379a4810e98c386de750452a01f59cc71f9964a51720d6f",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        },
        {
          "case_id": "case.m-low",
          "result": {
            "grate_margin_k": 298.0,
            "whr_duty": 47520.0,
            "mass_flow": 72.0,
            "blower_power": 788.0
          },
          "case_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "...<truncated>
```

#### E13.1.calc.whr_low (CLI | RC-PLANT | birchwood | 2038-05-11T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T10:00:00Z recompute -s set-sizing --binding calc.whr_low --role contributor --actor birchwood --rationale "Recompute downstream" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 91 -> 92 (Δ=1) | **Log SHA-256:** `6411ca42d699` -> `45bf76fa7237`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.whr_low",
      "action": "recorded",
      "event_id": "evt-0092",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E13.1.calc.pwr_tot (CLI | RC-PLANT | birchwood | 2038-05-11T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T10:00:00Z recompute -s set-sizing --binding calc.pwr_tot --role contributor --actor birchwood --rationale "Recompute downstream" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['GATE.invalid_request'] | **Event ID:** None
- **Mutation delta:** 92 -> 92 (Δ=0) | **Log SHA-256:** `45bf76fa7237` -> `45bf76fa7237`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "external calc None failed (exit 1): Traceback (most recent call last):\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 28, in <module>\n    json.dump(run(vals), sys.stdout)\n              ~~~^^^^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 13, in run\n    nums = [_num(v) for v in values]\n            ~~~~^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 10, in _num\n    return float(x)\nValueError: could not convert string to float: 'calc.k5_cooler'",
  "rule_code": "GATE.invalid_request",
  "rule_codes": [
    "GATE.invalid_request"
  ],
  "exit_code": 2
}
```

#### E13.1.calc.whr_peak (CLI | RC-PLANT | birchwood | 2038-05-11T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T10:00:00Z recompute -s set-sizing --binding calc.whr_peak --role contributor --actor birchwood --rationale "Recompute downstream" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 92 -> 93 (Δ=1) | **Log SHA-256:** `45bf76fa7237` -> `c9f90755eb81`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.whr_peak",
      "action": "recorded",
      "event_id": "evt-0093",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E13.2.gn.case.a-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.a-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.a-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0094
- **Mutation delta:** 93 -> 94 (Δ=1) | **Log SHA-256:** `c9f90755eb81` -> `07a417fcd7bd`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.a-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.a-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 94, "event_id": "evt-0094", "prev_hash": "89972358c09efb785d7534a84677ca283c26360d0d06405f19483d9560601973", "hash": "11341578df0c237b49531433778a2280a30179d79c52b2c719723e0469826961"}]}
```

#### E13.2.gn.case.b-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.b-low", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.b-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0095
- **Mutation delta:** 94 -> 95 (Δ=1) | **Log SHA-256:** `07a417fcd7bd` -> `8cd00dc5f88d`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.b-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.b-low", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 95, "event_id": "evt-0095", "prev_hash": "11341578df0c237b49531433778a2280a30179d79c52b2c719723e0469826961", "hash": "026f0f70c8e9b96f0afd07bbdf627b5115f75da9ca4662f4d165e590d1ed6b15"}]}
```

#### E13.2.gn.case.m-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.m-low", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.m-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0096
- **Mutation delta:** 95 -> 96 (Δ=1) | **Log SHA-256:** `8cd00dc5f88d` -> `a75dd282dba4`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.m-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.m-low", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 96, "event_id": "evt-0096", "prev_hash": "026f0f70c8e9b96f0afd07bbdf627b5115f75da9ca4662f4d165e590d1ed6b15", "hash": "913e629b535f5e06d2e95358ce192dc92933abd2a80f8e9aabcfe2ad67d4f071"}]}
```

#### E13.2.gn.case.nominal (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.nominal", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0097
- **Mutation delta:** 96 -> 97 (Δ=1) | **Log SHA-256:** `a75dd282dba4` -> `9199e835b66d`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.nominal", "payload": {"field": "result", "stage": "design", "operating_case": "case.nominal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 97, "event_id": "evt-0097", "prev_hash": "913e629b535f5e06d2e95358ce192dc92933abd2a80f8e9aabcfe2ad67d4f071", "hash": "15e5d04f689b51c2c34407d4ea70cedb671ad432546dffb8d8c9f97191a48236"}]}
```

#### E13.2.gn.case.z-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.z-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.z-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0098
- **Mutation delta:** 97 -> 98 (Δ=1) | **Log SHA-256:** `9199e835b66d` -> `404f86e0f5c9`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.z-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.z-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 98, "event_id": "evt-0098", "prev_hash": "15e5d04f689b51c2c34407d4ea70cedb671ad432546dffb8d8c9f97191a48236", "hash": "fe3e3c70a39858af0e7628cd90468044c5e868af29ac440b25a11edee4bc54a5"}]}
```

#### E13.2.gn.env (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "envelope", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net envelope", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 98 -> 98 (Δ=0) | **Log SHA-256:** `404f86e0f5c9` -> `404f86e0f5c9`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] subject 'calc.grate_net' is not a multi-case calc binding", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}
```

#### E13.2.calc.whr_low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.whr_low", "field": "result", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.whr_low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0099
- **Mutation delta:** 98 -> 99 (Δ=1) | **Log SHA-256:** `404f86e0f5c9` -> `5d415c588eb4`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.whr_low", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.whr_low", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 99, "event_id": "evt-0099", "prev_hash": "fe3e3c70a39858af0e7628cd90468044c5e868af29ac440b25a11edee4bc54a5", "hash": "b03f059c451168cdaa117e81d79b19ac4a41f9847f8be837fc9041524f3d5860"}]}
```

#### E13.2.calc.pwr_tot (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.pwr_tot", "field": "result", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.pwr_tot", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0100
- **Mutation delta:** 99 -> 100 (Δ=1) | **Log SHA-256:** `5d415c588eb4` -> `4546685e416c`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.pwr_tot", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.pwr_tot", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 100, "event_id": "evt-0100", "prev_hash": "b03f059c451168cdaa117e81d79b19ac4a41f9847f8be837fc9041524f3d5860", "hash": "6f967a05967bb83f6d368ec188ea23212fb8df8c12fc0b546d4210fb64e08254"}]}
```

#### E13.2.calc.whr_peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.whr_peak", "field": "result", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.whr_peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0101
- **Mutation delta:** 100 -> 101 (Δ=1) | **Log SHA-256:** `4546685e416c` -> `b49762b3ca38`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.whr_peak", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.whr_peak", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 101, "event_id": "evt-0101", "prev_hash": "6f967a05967bb83f6d368ec188ea23212fb8df8c12fc0b546d4210fb64e08254", "hash": "a33959ed1bb34a3f1d34ebebb37acc4ed17738458f4153881cf86f464f7c4c86"}]}
```

#### E13.2.sub.b-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "result", "operating_case": "case.b-low", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset b-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0102
- **Mutation delta:** 101 -> 102 (Δ=1) | **Log SHA-256:** `b49762b3ca38` -> `2e431811c6cf`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset b-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.b-low", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 102, "event_id": "evt-0102", "prev_hash": "a33959ed1bb34a3f1d34ebebb37acc4ed17738458f4153881cf86f464f7c4c86", "hash": "3fc6b5bf95fb16536a278e1873638aba9c62416063d262daabc3217578b622f9"}]}
```

#### E13.2.sub.m-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "result", "operating_case": "case.m-low", "supersedes": "evt-0070", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset m-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0103
- **Mutation delta:** 102 -> 103 (Δ=1) | **Log SHA-256:** `2e431811c6cf` -> `ff21adcef868`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset m-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.m-low", "as_working_basis": false, "supersedes_event_id": "evt-0070"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 103, "event_id": "evt-0103", "prev_hash": "3fc6b5bf95fb16536a278e1873638aba9c62416063d262daabc3217578b622f9", "hash": "b44ef3395b1af563c083268b4dae8658a3d802509255aa735ecb5c6d7703ea75"}]}
```

#### E13.2.sub.env (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T10:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "envelope", "supersedes": "evt-0071", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset envelope", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0104
- **Mutation delta:** 103 -> 104 (Δ=1) | **Log SHA-256:** `ff21adcef868` -> `66214a2627bc`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset envelope", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false, "supersedes_event_id": "evt-0071"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T10:00:00Z", "seq": 104, "event_id": "evt-0104", "prev_hash": "b44ef3395b1af563c083268b4dae8658a3d802509255aa735ecb5c6d7703ea75", "hash": "1b038d93e768ea871fdb020108465403e727508e80d29d17b3ceda86625af12d"}]}
```

#### E13.3 (MCP | RC-PLANT | birchwood | 2038-05-11T10:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.grate_net", "role": "contributor", "actor": "birchwood", "rationale": "Rerun grate_net no changes", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 104 -> 104 (Δ=0) | **Log SHA-256:** `66214a2627bc` -> `66214a2627bc`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] 'calc.grate_net' is not a known calc binding", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "cases_run"}
```


## E14 [MULTICASE] — 2038-05-11T11:00:00Z

#### E14.1a (CLI | RC-PLANT | birchwood | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T11:00:00Z case define case.kiln-flush --category production --overrides {\"eq.cooler_k5\":{\"clinker_rate\":{\"v\":70,\"unit\":\"kg/s\"},\"clinker_temp\":{\"v\":1450,\"unit\":\"K\"}}} --role contributor --actor birchwood --rationale "Kiln flush upset" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0105
- **Mutation delta:** 104 -> 105 (Δ=1) | **Log SHA-256:** `66214a2627bc` -> `e9cd011b8ce5`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.defined",
    "subject": "case.kiln-flush",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Kiln flush upset",
    "payload": {
      "label": "case.kiln-flush",
      "category": "production",
      "extends": null,
      "scope": "*",
      "aliases": [],
      "tags": [],
      "overrides": {
        "eq.cooler_k5": {
          "clinker_rate": {
            "v": 70,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1450,
            "unit": "K"
          }
        }
      },
      "description": "",
      "lifecycle_state": "draft"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T11:00:00Z",
    "seq": 105,
    "event_id": "evt-0105",
    "prev_hash": "1b038d93e768ea871fdb020108465403e727508e80d29d17b3ceda86625af12d",
    "hash": "ad18c3eff86443ffed137e61ca4899b6fd142ec568b0c67762ff467a1fc5bf13"
  }
}
```

#### E14.1b (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T11:00:00Z case activate case.kiln-flush --reason "Activate kiln-flush upset" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0106
- **Mutation delta:** 105 -> 106 (Δ=1) | **Log SHA-256:** `e9cd011b8ce5` -> `5aec82c78a2a`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.activated",
    "subject": "case.kiln-flush",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.activated case.kiln-flush",
    "payload": {
      "reason": "Activate kiln-flush upset"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T11:00:00Z",
    "seq": 106,
    "event_id": "evt-0106",
    "prev_hash": "ad18c3eff86443ffed137e61ca4899b6fd142ec568b0c67762ff467a1fc5bf13",
    "hash": "7ff467a22b45ee31e47de2863dddb361f73240cf9dc7a0d41617eb88a4ec6a2f"
  }
}
```

#### E14.1c (CLI | RC-PLANT | birchwood | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T11:00:00Z cases run calc.k5_cooler --role contributor --actor birchwood --rationale "Run with kiln-flush" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0107
- **Mutation delta:** 106 -> 107 (Δ=1) | **Log SHA-256:** `5aec82c78a2a` -> `70e75d6c8531`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "executed": [
    "case.kiln-flush"
  ],
  "skipped_fresh": [
    "case.a-peak",
    "case.b-low",
    "case.m-low",
    "case.nominal",
    "case.z-peak"
  ],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run with kiln-flush",
    "payload": {
      "runs": [
        {
          "case_id": "case.kiln-flush",
          "result": {
            "grate_margin_k": 105.0,
            "whr_duty": 73500.0,
            "mass_flow": 70.0,
            "blower_power": 850.0
          },
          "case_input_hash": "4e23024f98efd8d0f49cb5f7022eed6daa17a8519ffd61f3f945729bc5c54adc",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": false,
            "violations": [
              {
                "param": "clinker_rate",
                "value": 70.0,
                "unit": "kg/s",
                "min": 15.0,
                "max": 60.0,
                "envelope_unit": "kg/s",
                "reason": "clinker_rate=70.0 kg/s above max 60 kg/s"
              }
            ]
          },
          "provisional": true,
          "run_state": "fresh"
        }
      ],
      "membership_hash": "743a1437e0dfbfe4eaf2629e02b3e6df7c086e1baa36d5e48e77e87f9edb11ab"
    },
    "eviden...<truncated>
```

#### E14.2 (MCP | RC-PLANT | farah.mansour | 2038-05-11T11:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "vv.recorded", "subject": "case.kiln-flush", "payload": {"method": "analysis", "result": "pass", "binding": "calc.k5_cooler"}, "role": "qualifier", "actor": "farah.mansour", "rationale": "Verify case.kiln-flush", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['GATE.schema_validation_failed', 'RULE.schemas_event_schema_json'] | **Event ID:** None
- **Mutation delta:** 107 -> 107 (Δ=0) | **Log SHA-256:** `70e75d6c8531` -> `70e75d6c8531`
- **Output:** ```json
{"error": "schema_validation_failed: $.payload.binding", "schema": "schemas/event.schema.json", "offending_fields": ["$.payload.binding"], "violations": [{"path": "$.payload.binding", "expected": "no additional properties", "got": "binding", "hint": "Remove unexpected key 'binding' at $.payload"}], "ok": false, "error_class": "rejected", "rule_code": "GATE.schema_validation_failed", "rule_codes": ["GATE.schema_validation_failed", "RULE.schemas_event_schema_json"], "exit_code": 2, "tool": "propose"}
```

#### E14.3 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T11:00:00Z approve case.kiln-flush --decision approved --role approver --actor kenneth.brooks --rationale "Approve case.kiln-flush"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0108
- **Mutation delta:** 107 -> 108 (Δ=1) | **Log SHA-256:** `70e75d6c8531` -> `566ee9cbdd81`
- **Output:** ```json
{
  "appended": true,
  "subject": "case.kiln-flush",
  "decision": "approved",
  "event": {
    "type": "approval.recorded",
    "subject": "case.kiln-flush",
    "actor": "kenneth.brooks",
    "role": "approver",
    "timestamp": "2038-05-11T11:00:00Z",
    "rationale": "Approve case.kiln-flush",
    "evidence": [
      {
        "kind": "approval",
        "ref": "case.kiln-flush:approved"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "decision": "approved"
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 108,
    "event_id": "evt-0108",
    "prev_hash": "357bedac672758e59cd1d907cdeba3c73c873e7af046a8a4b04598ce2e81df1e",
    "hash": "79bd797846b51f666432197d8dd457146986ede99987d58db54d441caee6f91e"
  }
}
```

#### E14.4 (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T11:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.kiln-flush", "role": "approver", "actor": "kenneth.brooks", "rationale": "Normal accept kiln-flush", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-24.outside_validity_envelope'] | **Event ID:** None
- **Mutation delta:** 108 -> 108 (Δ=0) | **Log SHA-256:** `566ee9cbdd81` -> `566ee9cbdd81`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-24.outside_validity_envelope] fact.accepted referencing calc.k5_cooler of out-of-validity-envelope case 'case.kiln-flush' on 'calc.k5_cooler' is forbidden (clinker_rate=70.0 kg/s above max 60 kg/s); use --as-working-basis", "rule_code": "INV-24.outside_validity_envelope", "rule_codes": ["INV-24.outside_validity_envelope"], "exit_code": 2, "tool": "governed_accept"}
```

#### E14.5 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T11:00:00Z governed-reads accept calc.k5_cooler --field envelope --supersedes evt-0090 --role approver --actor kenneth.brooks --rationale "Accept envelope with OOE kiln-flush" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-24.outside_validity_envelope'] | **Event ID:** None
- **Mutation delta:** 108 -> 108 (Δ=0) | **Log SHA-256:** `566ee9cbdd81` -> `566ee9cbdd81`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-24.outside_validity_envelope] envelope acceptance of out-of-validity-envelope case 'case.kiln-flush' on 'calc.k5_cooler' is forbidden (clinker_rate=70.0 kg/s above max 60 kg/s); use --as-working-basis",
  "rule_code": "INV-24.outside_validity_envelope",
  "rule_codes": [
    "INV-24.outside_validity_envelope"
  ],
  "exit_code": 2
}
```

#### E14.6 (MCP | RC-PLANT | cypress | 2038-05-11T11:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "case.not_applicable_declared", "subject": "calc.k5_cooler", "payload": {"binding_id": "calc.k5_cooler", "case_id": "case.kiln-flush", "reason": "Agent NA"}, "role": "approver", "actor": "cypress", "rationale": "Agent NA", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] | **Event ID:** None
- **Mutation delta:** 108 -> 108 (Δ=0) | **Log SHA-256:** `566ee9cbdd81` -> `566ee9cbdd81`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] case.not_applicable_declared (*) for 'calc.k5_cooler' (triggered by signoff_registry:case.not_applicable_declared) requires principal_type='human', got 'agent'; [INV-25.case_governance_requires_human] case.not_applicable_declared requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-25.case_governance_requires_human"], "exit_code": 2, "tool": "propose"}
```

#### E14.7 (CLI | RC-PLANT | lucia.morales | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-11T11:00:00Z case mark-na calc.k5_cooler case.kiln-flush --reason "Flush diverts to clinker dump" --role contributor --actor lucia.morales --rationale "Contributor NA" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.case_change_requires_authority', 'FR-22.authority_role_denied'] | **Event ID:** None
- **Mutation delta:** 108 -> 108 (Δ=0) | **Log SHA-256:** `566ee9cbdd81` -> `566ee9cbdd81`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.case_change_requires_authority] [FR-22.authority_role_denied] role 'contributor' cannot perform 'case.not_applicable_declared' on 'calc.k5_cooler' (*); allowed=['admin', 'approver', 'architect', 'governance', 'lead', 'owner', 'reviewer']",
  "rule_code": "INV-25.case_change_requires_authority",
  "rule_codes": [
    "INV-25.case_change_requires_authority",
    "FR-22.authority_role_denied"
  ],
  "exit_code": 2
}
```

#### E14.8a (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T11:00:00Z case mark-na calc.k5_cooler case.kiln-flush --reason "Flush diverts to clinker dump" --role approver --actor kenneth.brooks --rationale "Flush diverts to clinker dump" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0109
- **Mutation delta:** 108 -> 109 (Δ=1) | **Log SHA-256:** `566ee9cbdd81` -> `940090b0edf9`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.not_applicable_declared",
    "subject": "calc.k5_cooler",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "Flush diverts to clinker dump",
    "payload": {
      "case_id": "case.kiln-flush",
      "reason": "Flush diverts to clinker dump"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T11:00:00Z",
    "seq": 109,
    "event_id": "evt-0109",
    "prev_hash": "79bd797846b51f666432197d8dd457146986ede99987d58db54d441caee6f91e",
    "hash": "2a7efa7eb3c232507102f6fcc6dd930657a11e9d3f6061f773525312994d1dbc"
  }
}
```

#### E14.8b (CLI | RC-PLANT | birchwood | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T11:00:00Z cases run calc.k5_cooler --role contributor --actor birchwood --rationale "Recompute envelope after NA" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0110
- **Mutation delta:** 109 -> 110 (Δ=1) | **Log SHA-256:** `940090b0edf9` -> `3b30efb60957`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "executed": [],
  "skipped_fresh": [
    "case.a-peak",
    "case.b-low",
    "case.m-low",
    "case.nominal",
    "case.z-peak"
  ],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Recompute envelope after NA",
    "payload": {
      "runs": [],
      "membership_hash": "f28562a7413c6629ad4b9fd1ca79c20cb1535cc96198581db16def125668aa37"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T11:00:00Z",
    "seq": 110,
    "event_id": "evt-0110",
    "prev_hash": "2a7efa7eb3c232507102f6fcc6dd930657a11e9d3f6061f773525312994d1dbc",
    "hash": "9c509f1c47306cd468f91b7754cc6e6066fe8ae4efdfafe8374be33a8196d1dd"
  },
  "envelope": {
    "binding_id": "calc.k5_cooler",
    "case_set": "cset.prod",
    "membership_hash": "f28562a7413c6629ad4b9fd1ca79c20cb1535cc96198581db16def125668aa37",
    "case_set_membership_hash": "28494cdcb3f79e8a58b904bb89b0c8acb5296af74822f1dda5580cdd5a195c1a",
    "recorded_membership_hash": "f28562a7413c6629ad4b9fd1ca79c20cb1535cc96198581db16def125668aa37",
    "membership_stale": false,
    "member_count": 6,
    "members": [
      "case.a-peak",
      "case.b-low",
      "case.kiln-flush",
      "case.m-low",
     ...<truncated>
```

#### E14.8c (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T11:00:00Z governed-reads accept calc.k5_cooler --field envelope --supersedes evt-0090 --role approver --actor kenneth.brooks --rationale "Accept ENV-A4 after NA" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0111
- **Mutation delta:** 110 -> 111 (Δ=1) | **Log SHA-256:** `3b30efb60957` -> `3d59ba4dc5c6`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k5_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept ENV-A4 after NA",
      "payload": {
        "field": "envelope",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "supersedes_event_id": "evt-0090"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T11:00:00Z",
      "seq": 111,
      "event_id": "evt-0111",
      "prev_hash": "9c509f1c47306cd468f91b7754cc6e6066fe8ae4efdfafe8374be33a8196d1dd",
      "hash": "6317455faf9b8e85e5231d1d1a2a2b93669d16980c7fb7be2e444fba3c84c7fc"
    }
  ]
}
```


## E15 [CORE] — 2038-05-11T12:00:00Z

#### E15.1.mig_preview (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z cases migrate`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 23 -> 23 (Δ=0) | **Log SHA-256:** `716c6470047c` -> `716c6470047c`
- **Output:** ```json
{
  "ok": true,
  "preview": true,
  "plan": {
    "already_migrated": false,
    "builtin_case": "case.normal",
    "candidate_cases": [],
    "candidate_multicase_bindings": [
      {
        "engine": "clinker_cooler",
        "purpose": "",
        "legacy_binding_ids": [
          "calc.old_low",
          "calc.old_norm",
          "calc.old_peak"
        ],
        "source_input_sets": [
          "camp-low",
          "camp-norm",
          "camp-peak"
        ],
        "inputs_identical": true,
        "target_binding_id": "calc.clinker_cooler_multi",
        "target_case_set_id": "cset.migrated_clinker_cooler"
      }
    ],
    "_templates": [
      {
        "engine": "clinker_cooler",
        "purpose": "",
        "legacy_binding_ids": [
          "calc.old_low",
          "calc.old_norm",
          "calc.old_peak"
        ],
        "source_input_sets": [
          "camp-low",
          "camp-norm",
          "camp-peak"
        ],
        "inputs_identical": true,
        "target_binding_id": "calc.clinker_cooler_multi",
        "target_case_set_id": "cset.migrated_clinker_cooler",
        "template_binding": {
          "id": "calc.old_low",
          "purpose": "",
          "input_set": "camp-low",
          "engine": {
            "name": "clinker_cooler",
            "version": "1.0.0",
            "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
            "path": "calcs/clinker_cooler.py"
          },
          "input...<truncated>
```

#### E15.1.read.calc.old_peak (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z read calc.old_peak`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 23 -> 23 (Δ=0) | **Log SHA-256:** `716c6470047c` -> `716c6470047c`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "admin",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "fa7b2cf023cacf03a52ad902ba5740d365cfc6c370ae2209cf967e83183d2681",
    "log_head": "af6fb2ac545e62a157c9465cc9592465c27c3436800cedc29a7921dbcc07c185",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view",
      "verify"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.old_peak",
    "purpose": "",
    "input_set": "camp-peak",
    "engine": {
      "name": "clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "path": "calcs/clinker_cooler.py"
    },
    "inputs": [
      {
        "selector": "id:eq.old_k1"
      }
    ],
    "expects": [],
    "input_set_hash": "ddf3914d8b82a0d118b2eaae4d5f351607dda7f3838759343fa7ba0b8745481e",
    "input_hash": "406c5073b5d846f891a5a539cde63fd4767d8644ae15f993248fbd53b38510de",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "grate_margin_k": 150.0,
      "whr_duty": 50000.0,
      "mass_flow": 50.0,
      "blower_power": 680.0
    },
    "runs": [
      {
        "event_id": "evt-0013",
        "timestamp": "2038-05-09T08:00:00Z",
        "engine": {
          "name": "clinker_cooler",
          "version": "1.0.0",
          "path": "calcs/clinker_cooler.py"
        },
        "input_hash": "406c5073b5d846f891a5a539cde63fd4...<truncated>
```

#### E15.1.read.calc.old_norm (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z read calc.old_norm`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 23 -> 23 (Δ=0) | **Log SHA-256:** `716c6470047c` -> `716c6470047c`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "admin",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "fa7b2cf023cacf03a52ad902ba5740d365cfc6c370ae2209cf967e83183d2681",
    "log_head": "af6fb2ac545e62a157c9465cc9592465c27c3436800cedc29a7921dbcc07c185",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view",
      "verify"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.old_norm",
    "purpose": "",
    "input_set": "camp-norm",
    "engine": {
      "name": "clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "path": "calcs/clinker_cooler.py"
    },
    "inputs": [
      {
        "selector": "id:eq.old_k1"
      }
    ],
    "expects": [],
    "input_set_hash": "5ca87540f9f58a351c7380cf11958a41832fa94f86cb31dff8fd97226f97634a",
    "input_hash": "e2ed3930f0a62ba558b6670813c791e5f35d795e8de355bdde4ff674e70b2b98",
    "run_state": "complete",
    "status": "Calculated",
    "result": null,
    "runs": [
      {
        "event_id": "evt-0016",
        "timestamp": "2038-05-09T08:00:00Z",
        "engine": {
          "name": "clinker_cooler",
          "version": "1.0.0",
          "path": "calcs/clinker_cooler.py"
        },
        "input_hash": "e2ed3930f0a62ba558b6670813c791e5f35d795e8de355bdde4ff674e70b2b98",
        "result": {
          "grate_margin_k": 270.0,
          "whr_duty": 24...<truncated>
```

#### E15.1.read.calc.old_low (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z read calc.old_low`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 23 -> 23 (Δ=0) | **Log SHA-256:** `716c6470047c` -> `716c6470047c`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "admin",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "fa7b2cf023cacf03a52ad902ba5740d365cfc6c370ae2209cf967e83183d2681",
    "log_head": "af6fb2ac545e62a157c9465cc9592465c27c3436800cedc29a7921dbcc07c185",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view",
      "verify"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.old_low",
    "purpose": "",
    "input_set": "camp-low",
    "engine": {
      "name": "clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "path": "calcs/clinker_cooler.py"
    },
    "inputs": [
      {
        "selector": "id:eq.old_k1"
      }
    ],
    "expects": [],
    "input_set_hash": "bd769ca3ea285cec4e93f4f49451fdf3a7a6595839edf87fb592e788bb28f46b",
    "input_hash": "e85abefab7ca512931c433ee9615b551a2c12683c0a791163b983bac19fe0ba7",
    "run_state": "complete",
    "status": "Calculated",
    "result": null,
    "runs": [
      {
        "event_id": "evt-0019",
        "timestamp": "2038-05-09T08:00:00Z",
        "engine": {
          "name": "clinker_cooler",
          "version": "1.0.0",
          "path": "calcs/clinker_cooler.py"
        },
        "input_hash": "e85abefab7ca512931c433ee9615b551a2c12683c0a791163b983bac19fe0ba7",
        "result": {
          "grate_margin_k": 380.0,
          "whr_duty": 1200...<truncated>
```

#### E15.2 (MCP | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Tool:** `cases_migrate` | **Args:** `{"apply": false, "case_map": {"camp-peak": "case.k1-peak", "camp-norm": "case.k1-norm", "camp-low": "case.k1-low"}, "case_set": "cset.k1", "binding_id": "calc.k1_cooler", "role": "admin", "actor": "ingrid.solberg", "rationale": "Preview migration without rules"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 23 -> 23 (Δ=0) | **Log SHA-256:** `716c6470047c` -> `716c6470047c`
- **Output:** ```json
{"ok": true, "preview": true, "plan": {"already_migrated": false, "builtin_case": "case.normal", "candidate_cases": [{"case_id": "case.k1-low", "source_input_set": "camp-low", "extends": null, "category": "migrated", "override_entity_count": 1, "overrides": {"eq.old_k1": {"clinker_rate": {"v": 20, "unit": "kg/s"}, "clinker_temp": {"v": 1000, "unit": "K"}}}}, {"case_id": "case.k1-norm", "source_input_set": "camp-norm", "extends": null, "category": "migrated", "override_entity_count": 1, "overrides": {"eq.old_k1": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}}}}, {"case_id": "case.k1-peak", "source_input_set": "camp-peak", "extends": null, "category": "migrated", "override_entity_count": 1, "overrides": {"eq.old_k1": {"clinker_rate": {"v": 50, "unit": "kg/s"}, "clinker_temp": {"v": 1400, "unit": "K"}}}}], "candidate_multicase_bindings": [{"engine": "clinker_cooler", "purpose": "", "legacy_binding_ids": ["calc.old_low", "calc.old_norm", "calc.old_peak"], "source_input_sets": ["camp-low", "camp-norm", "camp-peak"], "inputs_identical": true, "target_binding_id": "calc.k1_cooler", "target_case_set_id": "cset.k1"}], "_templates": [{"engine": "clinker_cooler", "purpose": "", "legacy_binding_ids": ["calc.old_low", "calc.old_norm", "calc.old_peak"], "source_input_sets": ["camp-low", "camp-norm", "camp-peak"], "inputs_identical": true, "target_binding_id": "calc.k1_cooler", "target_case_set_id": "cset.k1", "template_binding": {"id": "calc.old_low",...<truncated>
```

#### E15.3.def_set (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z propose --type input_set.defined --subject set-k1-sz --payload "{\"title\": \"Legacy sizing set\", \"description\": \"Cross-set legacy sizing\"}" --role admin --actor ingrid.solberg --rationale "Define set-k1-sz" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0024
- **Mutation delta:** 23 -> 24 (Δ=1) | **Log SHA-256:** `716c6470047c` -> `6a07c7b34afc`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "input_set.defined",
    "subject": "set-k1-sz",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-11T12:00:00Z",
    "rationale": "Define set-k1-sz",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "title": "Legacy sizing set",
      "description": "Cross-set legacy sizing",
      "kind": "baseline",
      "members": "*",
      "overrides": {}
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 24,
    "event_id": "evt-0024",
    "prev_hash": "af6fb2ac545e62a157c9465cc9592465c27c3436800cedc29a7921dbcc07c185",
    "hash": "4899aee755e6d322b04d05776c501bcb16c2645ef2c8d3ac32eeda9a050609f6"
  }
}
```

#### E15.3a (CLI | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T12:00:00Z bind-calc --id calc.k1_whr -s set-k1-sz --tool calculator:whr_boiler --tool-version 1.0.0 --calculator-id calculator:whr_boiler --calculator-version 1.0.0 --code-sha256 57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23 --input calc:camp-peak/calc.old_peak --role contributor --actor birchwood --rationale "Cross-set legacy read" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0025
- **Mutation delta:** 24 -> 25 (Δ=1) | **Log SHA-256:** `6a07c7b34afc` -> `67fad4003bfa`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.k1_whr",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-11T12:00:00Z",
    "rationale": "Cross-set legacy read",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0024"
    ],
    "input_set": "set-k1-sz",
    "status": "Preliminary",
    "payload": {
      "calculator_id": "calculator:whr_boiler",
      "calculator_version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23",
      "purpose": "",
      "engine": {
        "name": "calculator:whr_boiler",
        "version": "1.0.0",
        "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
      },
      "inputs": [
        {
          "selector": "calc:camp-peak/calc.old_peak"
        }
      ],
      "expects": [],
      "input_set_hash": "7d83fde26ac0281a8a1a0b3e5531d3e7d34d6f1a523cb46c50da4c6ae952be81",
      "input_hash": "b37edae72e70a2720c18767c62618fdf9f8c29059e3efb0880aca4b4e98b6817",
      "run_state": "pending_run",
      "result": null
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 25,
    "event_id": "evt-0025",
    "prev_hash": "4899aee755e6d322b04d05776c501bcb16c2645ef2c8d3ac32eeda9a050609f6",
    "hash": "015d332c7eccf56c32a8e16c692cca680c445f5f8a3c389546ac2dc701aa6fcc"
  }
}
```

#### E15.3b (CLI | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T12:00:00Z recompute -s set-k1-sz --binding calc.k1_whr --role contributor --actor birchwood --rationale "Run legacy WHR" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 25 -> 26 (Δ=1) | **Log SHA-256:** `67fad4003bfa` -> `4c7ed4b79168`
- **Output:** ```json
{
  "input_set": "set-k1-sz",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.k1_whr",
      "action": "recorded",
      "event_id": "evt-0026",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E15.4 (MCP | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.k1_wrong", "input_set": "set-k1-sz", "tool": "calculator:whr_boiler", "tool_version": "1.0.0", "calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "input": ["calc:camp-low/calc.old_peak"], "role": "contributor", "actor": "birchwood", "rationale": "Wrong legacy set", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_calc_binding'] | **Event ID:** None
- **Mutation delta:** 26 -> 26 (Δ=0) | **Log SHA-256:** `4c7ed4b79168` -> `4c7ed4b79168`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:camp-low/calc.old_peak' matched no active binding", "rule_code": "INV-25.unknown_calc_binding", "rule_codes": ["INV-25.unknown_calc_binding"], "exit_code": 2, "tool": "bind-calc"}
```

#### E15.5 (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z cases migrate --apply --case-set cset.k1 --binding-id calc.k1_cooler --case-map {\"camp-peak\":\"case.k1-peak\",\"camp-norm\":\"case.k1-norm\",\"camp-low\":\"case.k1-low\"} --role admin --actor ingrid.solberg --rationale "Migrate legacy campaigns without inferring rules" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0027
- **Mutation delta:** 26 -> 32 (Δ=6) | **Log SHA-256:** `4c7ed4b79168` -> `6d6bad765fa9`
- **Output:** ```json
{
  "ok": true,
  "event": {
    "type": "cases.migrated",
    "subject": "project.rc_legacy",
    "actor": "ingrid.solberg",
    "role": "admin",
    "rationale": "Migrate legacy campaigns without inferring rules",
    "payload": {
      "mode": "explicit",
      "candidate_cases": 3,
      "candidate_multicase_bindings": 1,
      "inferred_approvals": 0
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "human",
    "party": "owner",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T12:00:00Z",
    "seq": 27,
    "event_id": "evt-0027",
    "prev_hash": "b8cca0dff54d6cf67954ef2596f5acf0d9a87db167ccbfdb914b05171b723a1e",
    "hash": "81d0855ec69b6b9a77c1a16cf60922af864c748a4963e00ae0fc0efbb717716f"
  },
  "events": [
    {
      "type": "cases.migrated",
      "subject": "project.rc_legacy",
      "actor": "ingrid.solberg",
      "role": "admin",
      "rationale": "Migrate legacy campaigns without inferring rules",
      "payload": {
        "mode": "explicit",
        "candidate_cases": 3,
        "candidate_multicase_bindings": 1,
        "inferred_approvals": 0
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "owner",
      "actor_assurance": "token_bound",
      "timestamp": "...<truncated>
```

#### E15.6a (CLI | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T12:00:00Z cases run calc.k1_cooler --role contributor --actor birchwood --rationale "Run migrated k1_cooler" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0033
- **Mutation delta:** 32 -> 33 (Δ=1) | **Log SHA-256:** `6d6bad765fa9` -> `56ac73103113`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k1_cooler",
  "executed": [
    "case.k1-low",
    "case.k1-norm",
    "case.k1-peak"
  ],
  "skipped_fresh": [],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k1_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run migrated k1_cooler",
    "payload": {
      "runs": [
        {
          "case_id": "case.k1-low",
          "result": {
            "grate_margin_k": 380.0,
            "whr_duty": 12000.0,
            "mass_flow": 20.0,
            "blower_power": 360.0
          },
          "case_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        },
        {
          "case_id": "case.k1-norm",
          "result": {
            "grate_margin_k": 270.0,
            "whr_duty": 24000.0,
            "mass_flow": 30.0,
            "blower_power": 480.0
          },
          "case_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
  ...<truncated>
```

#### E15.6b.env (CLI | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T12:00:00Z cases envelope calc.k1_cooler`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k1_cooler",
  "freshness": "fresh",
  "cases": {
    "case.k1-low": {
      "freshness": "fresh",
      "recorded_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124",
      "current_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0033"
    },
    "case.k1-norm": {
      "freshness": "fresh",
      "recorded_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703",
      "current_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0033"
    },
    "case.k1-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05",
      "current_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0033"
    }
  },
  "envelope": {
    "binding_id": "calc.k1_cooler",
    "case_set": "cset.k1",
    "membership_hash": ...<truncated>
```

#### E15.6c.issues (CLI | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T12:00:00Z issues`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{
  "op": "issues",
  "state": "open",
  "count": 1,
  "head_event": "evt-0033",
  "issues": [
    {
      "id": "issue.envelope_rules.calc.k1_cooler",
      "input_set": "camp-low",
      "status": "Preliminary",
      "state": "open",
      "severity": "warning",
      "affects": [
        "calc.k1_cooler"
      ],
      "summary": "Migrated multi-case binding 'calc.k1_cooler' has no envelope rule for: blower_power, grate_margin_k, mass_flow, whr_duty. Rebind with explicit envelope_rules.",
      "reason": "no_envelope_rule",
      "fields": [
        "blower_power",
        "grate_margin_k",
        "mass_flow",
        "whr_duty"
      ],
      "provenance": {
        "role": "admin",
        "actor": "ingrid.solberg",
        "timestamp": "2038-05-11T12:00:00Z",
        "rationale": "Materialize migrated multi-case binding 'calc.k1_cooler' (0 inferred approvals)",
        "evidence": [
          {
            "kind": "note",
            "ref": "RC-KLN-91"
          }
        ]
      },
      "event_id": "evt-0032",
      "resolution": null
    }
  ]
}
```

#### E15.6d.validate (CLI | RC-LEGACY | birchwood | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T12:00:00Z validate --strict --json`
- **Exit:** 1 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{
  "ok": false,
  "strict": true,
  "since": null,
  "events": 33,
  "entities": 2,
  "input_sets": 5,
  "bindings_active": 5,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 1,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [
    "[INV-25.no_envelope_rule] multi-case binding 'calc.k1_cooler' has no envelope rule for: blower_power, grate_margin_k, mass_flow, whr_duty; per-case values are reported without an aggregate"
  ],
  "info": [],
  "blocking_warnings_count": 1,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```

#### E15.7 (MCP | RC-LEGACY | kenneth.brooks | 2038-05-11T12:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k1_cooler", "field": "envelope", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept unruled k1_cooler envelope", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.k1_cooler': status='incomplete', membership_stale=False, missing=None, stale=None, provisional=[]", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}
```

#### E15.8 (CLI | RC-LEGACY | ingrid.solberg | 2038-05-11T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T12:00:00Z cases migrate --apply --case-set cset.k1 --binding-id calc.k1_cooler --case-map {\"camp-peak\":\"case.k1-peak\",\"camp-norm\":\"case.k1-norm\",\"camp-low\":\"case.k1-low\"} --role admin --actor ingrid.solberg --rationale "Second migrate attempt" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{
  "ok": true,
  "already_migrated": true,
  "event": null,
  "events": [],
  "plan": {
    "already_migrated": true,
    "builtin_case": "case.normal",
    "candidate_cases": [
      {
        "case_id": "case.k1-low",
        "source_input_set": "camp-low",
        "extends": null,
        "category": "migrated",
        "override_entity_count": 1,
        "overrides": {
          "eq.old_k1": {
            "clinker_rate": {
              "v": 20,
              "unit": "kg/s"
            },
            "clinker_temp": {
              "v": 1000,
              "unit": "K"
            }
          }
        }
      },
      {
        "case_id": "case.k1-norm",
        "source_input_set": "camp-norm",
        "extends": null,
        "category": "migrated",
        "override_entity_count": 1,
        "overrides": {
          "eq.old_k1": {
            "clinker_rate": {
              "v": 30,
              "unit": "kg/s"
            },
            "clinker_temp": {
              "v": 1200,
              "unit": "K"
            }
          }
        }
      },
      {
        "case_id": "case.k1-peak",
        "source_input_set": "camp-peak",
        "extends": null,
        "category": "migrated",
        "override_entity_count": 1,
        "overrides": {
          "eq.old_k1": {
            "clinker_rate": {
              "v": 50,
              "unit": "kg/s"
            },
            "clinker_temp": {
              "v": 1400,
              "unit": "K"
            }
          ...<truncated>
```

#### E15.9 (MCP | RC-LEGACY | cypress | 2038-05-11T12:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.recorded", "subject": "case.k1-low", "payload": {"decision": "approved", "binding": "calc.k1_cooler"}, "role": "approver", "actor": "cypress", "rationale": "Agent approve k1-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] approval.recorded (*) for 'case.k1-low' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```


## E16 [MULTICASE] — 2038-05-11T13:00:00Z

#### E16.1 (CLI | RC-PLANT | cypress | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-11T13:00:00Z case retire case.b-low --reason "Duplicate low-rate case retired" --role approver --actor cypress --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] | **Event ID:** None
- **Mutation delta:** 111 -> 111 (Δ=0) | **Log SHA-256:** `3d59ba4dc5c6` -> `3d59ba4dc5c6`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] case.retired (*) for 'case.b-low' (triggered by signoff_registry:case.retired) requires principal_type='human', got 'agent'; [INV-25.case_governance_requires_human] case.retired requires a token-bound human principal",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "INV-25.case_governance_requires_human"
  ],
  "exit_code": 2
}
```

#### E16.2a (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T13:00:00Z case retire case.b-low --reason "Duplicate low-rate case retired" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0112
- **Mutation delta:** 111 -> 112 (Δ=1) | **Log SHA-256:** `3d59ba4dc5c6` -> `f46295363661`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.retired",
    "subject": "case.b-low",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.retired case.b-low",
    "payload": {
      "reason": "Duplicate low-rate case retired"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T13:00:00Z",
    "seq": 112,
    "event_id": "evt-0112",
    "prev_hash": "6317455faf9b8e85e5231d1d1a2a2b93669d16980c7fb7be2e444fba3c84c7fc",
    "hash": "778f9ff614e661c446856bde7b321d240089cd77d20b919628b929dfe495924d"
  }
}
```

#### E16.2b (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T13:00:00Z case retire case.kiln-flush --reason "Flush study closed" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0113
- **Mutation delta:** 112 -> 113 (Δ=1) | **Log SHA-256:** `f46295363661` -> `2bd651f70bef`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.retired",
    "subject": "case.kiln-flush",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.retired case.kiln-flush",
    "payload": {
      "reason": "Flush study closed"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T13:00:00Z",
    "seq": 113,
    "event_id": "evt-0113",
    "prev_hash": "778f9ff614e661c446856bde7b321d240089cd77d20b919628b929dfe495924d",
    "hash": "33e4ccbce843944b69f035df84aa62314d38d1d1da90bb0759aee77081801fac"
  }
}
```

#### E16.3 (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "envelope", "supersedes": "evt-0111", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept stale envelope after retirement", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 113 -> 113 (Δ=0) | **Log SHA-256:** `2bd651f70bef` -> `2bd651f70bef`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.k5_cooler': status='stale', membership_stale=True, missing=None, stale=None, provisional=[]", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}
```

#### E16.4a (CLI | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T13:00:00Z cases run calc.k5_cooler --role contributor --actor birchwood --rationale "Run after retirements" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0114
- **Mutation delta:** 113 -> 114 (Δ=1) | **Log SHA-256:** `2bd651f70bef` -> `89c41d7f401e`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "executed": [],
  "skipped_fresh": [
    "case.a-peak",
    "case.m-low",
    "case.nominal",
    "case.z-peak"
  ],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run after retirements",
    "payload": {
      "runs": [],
      "membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T13:00:00Z",
    "seq": 114,
    "event_id": "evt-0114",
    "prev_hash": "33e4ccbce843944b69f035df84aa62314d38d1d1da90bb0759aee77081801fac",
    "hash": "2186254c01ee1ea2c17f75cc57256707bfcd390af0dc5f4bbe57d34b88b07c63"
  },
  "envelope": {
    "binding_id": "calc.k5_cooler",
    "case_set": "cset.prod",
    "membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724",
    "case_set_membership_hash": "eef9a51499ffeac02d26d243d875e14d21a9c864fa55441881775cb8b8721f91",
    "recorded_membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724",
    "membership_stale": false,
    "member_count": 4,
    "members": [
      "case.a-peak",
      "case.m-low",
      "case.nominal",
      "case.z-peak"
    ],
    "participating_cases"...<truncated>
```

#### E16.4b (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T13:00:00Z governed-reads accept calc.k5_cooler --field envelope --supersedes evt-0111 --role approver --actor kenneth.brooks --rationale "Accept ENV-A5" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0115
- **Mutation delta:** 114 -> 115 (Δ=1) | **Log SHA-256:** `89c41d7f401e` -> `829bbf7bcf7f`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k5_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept ENV-A5",
      "payload": {
        "field": "envelope",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "supersedes_event_id": "evt-0111"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T13:00:00Z",
      "seq": 115,
      "event_id": "evt-0115",
      "prev_hash": "2186254c01ee1ea2c17f75cc57256707bfcd390af0dc5f4bbe57d34b88b07c63",
      "hash": "5d4fa554a12a9885891b671f4b5f7813d59d7d31e448a5235c8da091b5fc8647"
    }
  ]
}
```

#### E16.5.gn (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.grate_net", "role": "contributor", "actor": "birchwood", "rationale": "Run grate_net after retire", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 115 -> 115 (Δ=0) | **Log SHA-256:** `829bbf7bcf7f` -> `829bbf7bcf7f`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] 'calc.grate_net' is not a known calc binding", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "cases_run"}
```

#### E16.5.sub (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.k5_subset", "role": "contributor", "actor": "birchwood", "rationale": "Run k5_subset after retire", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0116
- **Mutation delta:** 115 -> 116 (Δ=1) | **Log SHA-256:** `829bbf7bcf7f` -> `d997410a33ac`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_subset", "executed": [], "skipped_fresh": ["case.a-peak", "case.m-low", "case.nominal", "case.z-peak"], "event": {"type": "calc.case_run_recorded", "subject": "calc.k5_subset", "actor": "birchwood", "role": "contributor", "rationale": "Run k5_subset after retire", "payload": {"runs": [], "membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 116, "event_id": "evt-0116", "prev_hash": "5d4fa554a12a9885891b671f4b5f7813d59d7d31e448a5235c8da091b5fc8647", "hash": "b9b1571e6cfd368de76c535e256cd4be705300978abd0659afaa0ed9809276d9"}, "envelope": {"binding_id": "calc.k5_subset", "case_set": "cset.prod", "membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724", "case_set_membership_hash": "eef9a51499ffeac02d26d243d875e14d21a9c864fa55441881775cb8b8721f91", "recorded_membership_hash": "18bc46c961bc084192211c22991a69bad53eacc30bc41c9a50844b1fb5b7c724", "membership_stale": false, "member_count": 4, "members": ["case.a-peak", "case.m-low", "case.nominal", "case.z-peak"], "participating_cases": ["case.a-peak", "case.m-low", "case.nominal", "case.z-peak"], "na_cases": [], "missing_cases": [], "stale_cases": [], "provisional_cases": [], "complete": true, "status": "complete", "outputs": {"grate_margin_k": {"...<truncated>
```

#### E16.5.calc.whr_peak (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `recompute` | **Args:** `{"input_set": "set-sizing", "binding": "calc.whr_peak", "role": "contributor", "actor": "birchwood", "rationale": "Recompute calc.whr_peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 116 -> 117 (Δ=1) | **Log SHA-256:** `d997410a33ac` -> `0023d751db29`
- **Output:** ```json
{"input_set": "set-sizing", "dry_run": false, "actions": [{"binding": "calc.whr_peak", "action": "recorded", "event_id": "evt-0117", "engine": "calculator:whr_boiler@1.0.0"}], "lease_diagnostics": {"enforced": false, "actor": "birchwood", "conflicts": []}}
```

#### E16.5.calc.whr_low (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `recompute` | **Args:** `{"input_set": "set-sizing", "binding": "calc.whr_low", "role": "contributor", "actor": "birchwood", "rationale": "Recompute calc.whr_low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 117 -> 117 (Δ=0) | **Log SHA-256:** `0023d751db29` -> `0023d751db29`
- **Output:** ```json
{"input_set": "set-sizing", "dry_run": false, "actions": [{"binding": "calc.whr_low", "action": "skipped", "reason": "already_fresh"}], "lease_diagnostics": {"enforced": false, "actor": "birchwood", "conflicts": []}}
```

#### E16.5.calc.pwr_tot (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `recompute` | **Args:** `{"input_set": "set-sizing", "binding": "calc.pwr_tot", "role": "contributor", "actor": "birchwood", "rationale": "Recompute calc.pwr_tot", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['GATE.invalid_request'] | **Event ID:** None
- **Mutation delta:** 117 -> 117 (Δ=0) | **Log SHA-256:** `0023d751db29` -> `0023d751db29`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "external calc None failed (exit 1): Traceback (most recent call last):\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 28, in <module>\n    json.dump(run(vals), sys.stdout)\n              ~~~^^^^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 13, in run\n    nums = [_num(v) for v in values]\n            ~~~~^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 10, in _num\n    return float(x)\nValueError: could not convert string to float: 'calc.k5_cooler'", "rule_code": "GATE.invalid_request", "rule_codes": ["GATE.invalid_request"], "exit_code": 2, "tool": "recompute"}
```

#### E16.5.bind_dbw (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.duct_b_whr", "input_set": "set-sizing", "tool": "calculator:whr_boiler", "tool_version": "1.0.0", "calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "input": ["calc:set-duct-b/calc.duct_b"], "role": "contributor", "actor": "birchwood", "rationale": "Bind calc.duct_b_whr", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0118
- **Mutation delta:** 117 -> 118 (Δ=1) | **Log SHA-256:** `0023d751db29` -> `0c506a02aaf8`
- **Output:** ```json
{"dry_run": false, "appended": true, "event": {"type": "calc.bound", "subject": "calc.duct_b_whr", "actor": "birchwood", "role": "contributor", "timestamp": "2038-05-11T13:00:00Z", "rationale": "Bind calc.duct_b_whr", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": ["evt-0022"], "input_set": "set-sizing", "status": "Preliminary", "payload": {"calculator_id": "calculator:whr_boiler", "calculator_version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23", "purpose": "", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:set-duct-b/calc.duct_b"}], "expects": [], "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a", "input_hash": "5412712fce165293a2606ed8336907a100d817cec0cc0888508ff16ac133fd91", "run_state": "pending_run", "result": null}, "principal_type": "agent", "actor_assurance": "token_bound", "seq": 118, "event_id": "evt-0118", "prev_hash": "63efb1032a39b869d9f3a273001995c1ed94f012d5def4438c6cbb755e876ebf", "hash": "88df25f2cba3d2204df744a996882a1ad0afc57aee6c171a467678599aefb3bc"}}
```

#### E16.5.rec_dbw (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `recompute` | **Args:** `{"input_set": "set-sizing", "binding": "calc.duct_b_whr", "role": "contributor", "actor": "birchwood", "rationale": "Run calc.duct_b_whr", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 118 -> 119 (Δ=1) | **Log SHA-256:** `0c506a02aaf8` -> `f3b7af25c20a`
- **Output:** ```json
{"input_set": "set-sizing", "dry_run": false, "actions": [{"binding": "calc.duct_b_whr", "action": "recorded", "event_id": "evt-0119", "engine": "calculator:whr_boiler@1.0.0"}], "lease_diagnostics": {"enforced": false, "actor": "birchwood", "conflicts": []}}
```

#### E16.5.acc.gn.case.a-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.a-peak", "supersedes": "evt-0094", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.a-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0120
- **Mutation delta:** 119 -> 120 (Δ=1) | **Log SHA-256:** `f3b7af25c20a` -> `67db6fceea58`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.a-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.a-peak", "as_working_basis": false, "supersedes_event_id": "evt-0094"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 120, "event_id": "evt-0120", "prev_hash": "344574059633e753f52d7152495d84f39492d3f478141bde8256a2747b39451f", "hash": "d2a493e4a95c7a7f411c2f35eeb0e29217173d3adfe5d1b07fd9da03e6b65d65"}]}
```

#### E16.5.acc.gn.case.m-low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.m-low", "supersedes": "evt-0096", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.m-low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0121
- **Mutation delta:** 120 -> 121 (Δ=1) | **Log SHA-256:** `67db6fceea58` -> `8ecc90d287fc`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.m-low", "payload": {"field": "result", "stage": "design", "operating_case": "case.m-low", "as_working_basis": false, "supersedes_event_id": "evt-0096"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 121, "event_id": "evt-0121", "prev_hash": "d2a493e4a95c7a7f411c2f35eeb0e29217173d3adfe5d1b07fd9da03e6b65d65", "hash": "a17e05ac8d42a34ab844080ef248b845c39c6d3e4e1ffebaa5c496fcfa0fd9f7"}]}
```

#### E16.5.acc.gn.case.nominal (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.nominal", "supersedes": "evt-0097", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.nominal", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0122
- **Mutation delta:** 121 -> 122 (Δ=1) | **Log SHA-256:** `8ecc90d287fc` -> `de0b5c090997`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.nominal", "payload": {"field": "result", "stage": "design", "operating_case": "case.nominal", "as_working_basis": false, "supersedes_event_id": "evt-0097"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 122, "event_id": "evt-0122", "prev_hash": "a17e05ac8d42a34ab844080ef248b845c39c6d3e4e1ffebaa5c496fcfa0fd9f7", "hash": "6f490d2b90278ad97ba326f2e5a4de4c869e2da4c725bf8df505d860af2eabdc"}]}
```

#### E16.5.acc.gn.case.z-peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "result", "operating_case": "case.z-peak", "supersedes": "evt-0098", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net case.z-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0123
- **Mutation delta:** 122 -> 123 (Δ=1) | **Log SHA-256:** `de0b5c090997` -> `8933459ae60b`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.grate_net", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept grate_net case.z-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.z-peak", "as_working_basis": false, "supersedes_event_id": "evt-0098"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 123, "event_id": "evt-0123", "prev_hash": "6f490d2b90278ad97ba326f2e5a4de4c869e2da4c725bf8df505d860af2eabdc", "hash": "3edae02cab17d28d069a36c0c6afd5762d801d5d4761bc5dd23ebee9e7104d6c"}]}
```

#### E16.5.acc.gn.env (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.grate_net", "field": "envelope", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept grate_net env", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.envelope_incomplete'] | **Event ID:** None
- **Mutation delta:** 123 -> 123 (Δ=0) | **Log SHA-256:** `8933459ae60b` -> `8933459ae60b`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] subject 'calc.grate_net' is not a multi-case calc binding", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}
```

#### E16.5.acc.sub.env (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_subset", "field": "envelope", "supersedes": "evt-0104", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept subset env", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0124
- **Mutation delta:** 123 -> 124 (Δ=1) | **Log SHA-256:** `8933459ae60b` -> `abff6af12674`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_subset", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept subset env", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false, "supersedes_event_id": "evt-0104"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 124, "event_id": "evt-0124", "prev_hash": "3edae02cab17d28d069a36c0c6afd5762d801d5d4761bc5dd23ebee9e7104d6c", "hash": "acf393fac2ca156ed437c101140fe0893762647b92f905c964f1da15218c9344"}]}
```

#### E16.5.acc.calc.whr_peak (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.whr_peak", "field": "result", "supersedes": "evt-0101", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.whr_peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0125
- **Mutation delta:** 124 -> 125 (Δ=1) | **Log SHA-256:** `abff6af12674` -> `6ba833e3a875`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.whr_peak", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.whr_peak", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false, "supersedes_event_id": "evt-0101"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 125, "event_id": "evt-0125", "prev_hash": "acf393fac2ca156ed437c101140fe0893762647b92f905c964f1da15218c9344", "hash": "61412b4a7f3f171206a2cef7ec1738ac65636120483644d3803f63a3c0aa36fc"}]}
```

#### E16.5.acc.calc.whr_low (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.whr_low", "field": "result", "supersedes": "evt-0099", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.whr_low", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0126
- **Mutation delta:** 125 -> 126 (Δ=1) | **Log SHA-256:** `6ba833e3a875` -> `0e1a4fa945d7`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.whr_low", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.whr_low", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false, "supersedes_event_id": "evt-0099"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 126, "event_id": "evt-0126", "prev_hash": "61412b4a7f3f171206a2cef7ec1738ac65636120483644d3803f63a3c0aa36fc", "hash": "0e7915452ca3e6f283c7bc4cf2e9364de0b5f428bf4ed992073c739136f968fe"}]}
```

#### E16.5.acc.calc.pwr_tot (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.pwr_tot", "field": "result", "supersedes": "evt-0100", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.pwr_tot", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0127
- **Mutation delta:** 126 -> 127 (Δ=1) | **Log SHA-256:** `0e1a4fa945d7` -> `e4fbff5fe0ed`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.pwr_tot", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.pwr_tot", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false, "supersedes_event_id": "evt-0100"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 127, "event_id": "evt-0127", "prev_hash": "0e7915452ca3e6f283c7bc4cf2e9364de0b5f428bf4ed992073c739136f968fe", "hash": "59ee22733ab21759fbecac4fa663402447d5c73bd8fbd5f46ac168517707d6f9"}]}
```

#### E16.5.acc.calc.duct_b_whr (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T13:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.duct_b_whr", "field": "result", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept calc.duct_b_whr", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0128
- **Mutation delta:** 127 -> 128 (Δ=1) | **Log SHA-256:** `e4fbff5fe0ed` -> `202978762df4`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.duct_b_whr", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept calc.duct_b_whr", "payload": {"field": "result", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T13:00:00Z", "seq": 128, "event_id": "evt-0128", "prev_hash": "59ee22733ab21759fbecac4fa663402447d5c73bd8fbd5f46ac168517707d6f9", "hash": "ed6655ef04085f02661c5cc29ce3aa75790c016be5d4a84079eb834365070d53"}]}
```


### Checkpoint CP3 [CORE + MULTICASE] (read only)

#### CP3.k5_env.cli (CLI | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T13:00:00Z cases envelope calc.k5_cooler`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_cooler",
  "freshness": "fresh",
  "cases": {
    "case.a-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.m-low": {
      "freshness": "fresh",
      "recorded_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72",
      "current_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0088"
    },
    "case.nominal": {
      "freshness": "fresh",
      "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0051"
    },
    "case.z-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1...<truncated>
```

#### CP3.k5_env.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `calc_envelope_read` | **Args:** `{"binding_id": "calc.k5_cooler"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_cooler", "freshness": "fresh", "cases": {"case.a-peak": {"freshness": "fresh", "recorded_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "current_input_hash": "041662faef43310ffd5567fd355a55556657f1b210f2af66d990803533690728", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0051"}, "case.m-low": {"freshness": "fresh", "recorded_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72", "current_input_hash": "2fe47551967d58d8d38570066857778c8ae3287f31ea39dac5920fa6f3054b72", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0088"}, "case.nominal": {"freshness": "fresh", "recorded_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "current_input_hash": "69365ec667cc98966851b766bde717e9acc30631b8fa4340cc85db4b238f6a17", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0051"}, "case.z-peak": {"freshness": "fresh", "recorded_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "current_input_hash": "681d45caaa8be8e4cd5bd524d83b1e7feaa63dffbd71de4d0af2ddf4bead21e7", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id":...<truncated>
```

#### CP3.k1_env.cli (CLI | RC-LEGACY | birchwood | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T13:00:00Z cases envelope calc.k1_cooler`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k1_cooler",
  "freshness": "fresh",
  "cases": {
    "case.k1-low": {
      "freshness": "fresh",
      "recorded_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124",
      "current_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0033"
    },
    "case.k1-norm": {
      "freshness": "fresh",
      "recorded_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703",
      "current_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0033"
    },
    "case.k1-peak": {
      "freshness": "fresh",
      "recorded_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05",
      "current_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05",
      "validity_envelope_check": {
        "in_envelope": true,
        "violations": []
      },
      "provisional": false,
      "read_mode": "governing",
      "event_id": "evt-0033"
    }
  },
  "envelope": {
    "binding_id": "calc.k1_cooler",
    "case_set": "cset.k1",
    "membership_hash": ...<truncated>
```

#### CP3.k1_env.mcp (MCP | RC-LEGACY | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `calc_envelope_read` | **Args:** `{"binding_id": "calc.k1_cooler"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{"ok": true, "binding": "calc.k1_cooler", "freshness": "fresh", "cases": {"case.k1-low": {"freshness": "fresh", "recorded_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124", "current_input_hash": "64b51b06ad9e639c24a662a7492f6ea1e5a80640ecd187b80e055191cec87124", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0033"}, "case.k1-norm": {"freshness": "fresh", "recorded_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703", "current_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0033"}, "case.k1-peak": {"freshness": "fresh", "recorded_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05", "current_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "read_mode": "governing", "event_id": "evt-0033"}}, "envelope": {"binding_id": "calc.k1_cooler", "case_set": "cset.k1", "membership_hash": "72d4caa6621011cbfc2d6a96d3a8612b3b4b6c6a41130e5598440a7736bbb96d", "case_set_membership_hash": "bd8856a76ebb74bb93536f9e3c70c65becfb0e2688acbb4a25b7814a5ff43bc1", "recorded_membership_hash": "72d4caa6621011cbfc2d6a96d3a8612b3b4b6c6a41130e5598440a7736bbb96...<truncated>
```

#### CP3.flush.cli (CLI | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T13:00:00Z case show case.kiln-flush`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{
  "ok": true,
  "case": {
    "id": "case.kiln-flush",
    "label": "case.kiln-flush",
    "aliases": [],
    "category": "production",
    "extends": null,
    "scope": "*",
    "tags": [],
    "overrides": {
      "eq.cooler_k5": {
        "clinker_rate": {
          "v": 70,
          "unit": "kg/s"
        },
        "clinker_temp": {
          "v": 1450,
          "unit": "K"
        }
      }
    },
    "lifecycle_state": "retired",
    "description": "",
    "event_id": "evt-0105",
    "activated_event_id": "evt-0106",
    "retirement_reason": "Flush study closed",
    "retired_event_id": "evt-0113"
  }
}
```

#### CP3.flush.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T13:00:00Z)
- **Tool:** `case_show` | **Args:** `{"case_id": "case.kiln-flush"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{"ok": true, "case": {"id": "case.kiln-flush", "label": "case.kiln-flush", "aliases": [], "category": "production", "extends": null, "scope": "*", "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 70, "unit": "kg/s"}, "clinker_temp": {"v": 1450, "unit": "K"}}}, "lifecycle_state": "retired", "description": "", "event_id": "evt-0105", "activated_event_id": "evt-0106", "retirement_reason": "Flush study closed", "retired_event_id": "evt-0113"}}
```

- **CP3 Read-Only Audit:** RC-PLANT `128`/`202978762df4` -> `128`/`202978762df4`; RC-LEGACY `33`/`56ac73103113` -> `33`/`56ac73103113`


## E17 [CORE] — 2038-05-11T14:00:00Z

#### E17.1 (CLI | RC-PLANT | birchwood | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T14:00:00Z propose --type view.defined --subject view.bad_rend --payload "{\"renderer\": \"custom_bogus_pdf\", \"title\": \"Bad Renderer\"}" --role contributor --actor birchwood --rationale "Test bad renderer" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['GATE.invalid_renderer'] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[GATE.invalid_renderer] unknown renderer 'custom_bogus_pdf' for view.defined; valid renderers: agent_brief, assumptions, authority, baselines, changes, requirements, schedule, staleness, status_board, suspect, traceability, waivers",
  "rule_code": "GATE.invalid_renderer",
  "rule_codes": [
    "GATE.invalid_renderer"
  ],
  "exit_code": 2
}
```

#### E17.2 (CLI | RC-PLANT | birchwood | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T14:00:00Z propose --type view.defined --subject view.k5_cooler --payload "{\"renderer\": \"agent_brief\", \"title\": \"Line K-5 Cooler Brief\", \"subjects\": [\"calc.k5_cooler\"]}" --role contributor --actor birchwood --rationale "Define view.k5_cooler" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['RULE.must_bound_named_input_set', 'RULE.bound_unknown_input_set'] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "event validation failed (log unchanged):\n  evt-0129: view.defined must be bound to a named input set\n  view.k5_cooler: bound to unknown input set None",
  "rule_code": "RULE.must_bound_named_input_set",
  "rule_codes": [
    "RULE.must_bound_named_input_set",
    "RULE.bound_unknown_input_set"
  ],
  "exit_code": 2
}
```

#### E17.3 (CLI | RC-PLANT | ingrid.solberg | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T14:00:00Z baseline create baseline.k5_no_rat --freeze-kind handover_freeze --required-parties contractor,owner --change-control off --role admin --actor ingrid.solberg --rationale ""`
- **Exit:** 2 | **Rule codes:** ['INV-06.handover_change_control_off_requires_rationale'] | **Event ID:** None
- **Mutation delta:** 128 -> 128 (Δ=0) | **Log SHA-256:** `202978762df4` -> `202978762df4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-06.handover_change_control_off_requires_rationale] handover baseline with --change-control off requires a non-empty --rationale",
  "rule_code": "INV-06.handover_change_control_off_requires_rationale",
  "rule_codes": [
    "INV-06.handover_change_control_off_requires_rationale"
  ],
  "exit_code": 2
}
```

#### E17.4a (CLI | RC-PLANT | ingrid.solberg | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T14:00:00Z baseline create baseline.k5_handover --freeze-kind handover_freeze --required-parties contractor,owner --role admin --actor ingrid.solberg --rationale "Line K-5 handover freeze"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0129
- **Mutation delta:** 128 -> 130 (Δ=2) | **Log SHA-256:** `202978762df4` -> `5dff28b3053f`
- **Output:** ```json
{
  "appended": true,
  "baseline_id": "baseline.k5_handover",
  "event": {
    "type": "baseline.created",
    "subject": "baseline.k5_handover",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-11T14:00:00Z",
    "rationale": "Line K-5 handover freeze",
    "evidence": [
      {
        "kind": "baseline",
        "ref": "baseline.k5_handover"
      }
    ],
    "parents": [
      "evt-0128"
    ],
    "input_set": "baseline-v1",
    "status": "Preliminary",
    "payload": {
      "title": "baseline.k5_handover",
      "description": "",
      "input_set": "baseline-v1",
      "seq": 129,
      "state_hash": "a75f41e9b00d72e246535ce63c509cadc6f094a07369145166b4102d8d3927dc",
      "entity_versions": {
        "eq.batch_ok1": 1,
        "eq.batch_ok2": 1,
        "eq.chute_c1": 1,
        "eq.cooler_k5": 1,
        "eq.duct_a": 1,
        "eq.duct_b": 1,
        "project.rc_plant": 1
      },
      "freeze_kind": "handover_freeze",
      "required_parties": [
        "contractor",
        "owner"
      ]
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 129,
    "event_id": "evt-0129",
    "prev_hash": "ed6655ef04085f02661c5cc29ce3aa75790c016be5d4a84079eb834365070d53",
    "hash": "18bbc97d80302c8b3c8406a36930e859597e19398631df86c76a0e79f889e7a0"
  }
}
```

#### E17.4b (CLI | RC-PLANT | lucia.morales | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-11T14:00:00Z baseline sign baseline.k5_handover --party contractor --role contributor --actor lucia.morales --rationale "Contractor sign"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0131
- **Mutation delta:** 130 -> 131 (Δ=1) | **Log SHA-256:** `5dff28b3053f` -> `f8a79557c192`
- **Output:** ```json
{
  "ok": true,
  "event_id": "evt-0131",
  "baseline_id": "baseline.k5_handover",
  "party": "contractor",
  "freeze_state": "pending_signatures",
  "signatures": [
    "contractor"
  ]
}
```

#### E17.4c (CLI | RC-PLANT | ingrid.solberg | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T14:00:00Z baseline sign baseline.k5_handover --party owner --role admin --actor ingrid.solberg --rationale "Owner sign"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0132
- **Mutation delta:** 131 -> 132 (Δ=1) | **Log SHA-256:** `f8a79557c192` -> `c4a4ee56cb4e`
- **Output:** ```json
{
  "ok": true,
  "event_id": "evt-0132",
  "baseline_id": "baseline.k5_handover",
  "party": "owner",
  "freeze_state": "frozen",
  "signatures": [
    "contractor",
    "owner"
  ]
}
```

#### E17.5 (CLI | RC-PLANT | birchwood | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T14:00:00Z propose --type entity.revised --subject eq.cooler_k5 --data "{\"blower_vendor\": \"Northstar Kiln Fans\"}" --role contributor --actor birchwood --rationale "Change vendor without CO" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.revised' on 'eq.cooler_k5' after enforce-mode handover freeze requires an approved change_order",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order",
    "INV-06.frozen_store_requires_change_order"
  ],
  "exit_code": 2
}
```

#### E17.6a (CLI | RC-LIB | lucia.morales | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-11T14:00:00Z calc-qual publish calculator:clinker_cooler --version 1.1.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"clinker_rate\": {\"min\": 15, \"max\": 60, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"min\": 900, \"max\": 1500, \"unit\": \"K\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}}, \"expected\": {\"grate_margin_k\": {\"v\": 270, \"unit\": \"K\"}, \"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}, \"mass_flow\": {\"v\": 30, \"unit\": \"kg/s\"}, \"blower_power\": {\"v\": 480, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady grate bed; rev 1.1\"]" --role contributor --actor lucia.morales --rationale "Publish clinker_cooler 1.1.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0029
- **Mutation delta:** 28 -> 29 (Δ=1) | **Log SHA-256:** `8d92dec0d732` -> `53a85a9ce18e`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:clinker_cooler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Publish clinker_cooler 1.1.0",
      "payload": {
        "version": "1.1.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "clinker_rate": {
                "v": 30,
                "unit": "kg/s"
              },
              "clinker_temp": {
                "v": 1200,
                "unit": "K"
              }
            },
            "expected": {
              "grate_margin_k": {
                "v": 270,
                "unit": "K"
              },
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              },
              "mass_flow": {
                "v": 30,
                "unit": "kg/s"
              },
              "blower_power": {
                "v": 480,
                "unit": "kW"
      ...<truncated>
```

#### E17.6b (CLI | RC-LIB | lucia.morales | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-11T14:00:00Z calc-qual submit-review calculator:clinker_cooler --version 1.1.0 --role contributor --actor lucia.morales --rationale "Submit clinker_cooler 1.1.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0030
- **Mutation delta:** 29 -> 30 (Δ=1) | **Log SHA-256:** `53a85a9ce18e` -> `fadcdf5f66d9`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:clinker_cooler",
      "actor": "lucia.morales",
      "role": "contributor",
      "rationale": "Submit clinker_cooler 1.1.0",
      "payload": {
        "version": "1.1.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "party": "contractor",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T14:00:00Z",
      "seq": 30,
      "event_id": "evt-0030",
      "prev_hash": "af3dfc69c9d4278f1635e11d22b571f4c18f309ac2e595ba7d456667d7e9476c",
      "hash": "ccb4230b78e999f623d9b2015522a77233ef8f0de8240bd4024f1f611576b77e"
    }
  ]
}
```

#### E17.6c (CLI | RC-LIB | farah.mansour | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-11T14:00:00Z calc-qual qualify calculator:clinker_cooler --version 1.1.0 --role qualifier --actor farah.mansour --rationale "Qualify clinker_cooler 1.1.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0031
- **Mutation delta:** 30 -> 31 (Δ=1) | **Log SHA-256:** `fadcdf5f66d9` -> `57faad444502`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:clinker_cooler",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Qualify clinker_cooler 1.1.0",
      "payload": {
        "version": "1.1.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T14:00:00Z",
      "seq": 31,
      "event_id": "evt-0031",
      "prev_hash": "ccb4230b78e999f623d9b2015522a77233ef8f0de8240bd4024f1f611576b77e",
      "hash": "0b05a60e187410308db28435f859c07c15cea4963d3de5d853344fe66294e158"
    }
  ]
}
```

#### E17.7 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T14:00:00Z calc-qual adopt calculator:clinker_cooler --version 1.1.0 --library-path /tmp/rc-eval-run9/stores/RC-LIB --library-store-id RC-LIB --role approver --actor kenneth.brooks --rationale "Adopt without CO"`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order', 'INV-24.change_order_required_after_handover'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] [INV-24.change_order_required_after_handover] 'calculator.adopted' on 'calculator:clinker_cooler' after enforce-mode handover freeze requires an approved change_order",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order",
    "INV-24.change_order_required_after_handover"
  ],
  "exit_code": 2
}
```


## E18 [MULTICASE] — 2038-05-11T15:00:00Z

#### E18.1 (MCP | RC-PLANT | birchwood | 2038-05-11T15:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.post-unauth", "category": "production", "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 40, "unit": "kg/s"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Post-freeze define without CO", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.defined' on 'case.post-unauth' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "exit_code": 2, "tool": "case_define"}
```

#### E18.2 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T15:00:00Z case retire case.z-peak --reason "Consolidate peak cases" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-peak' after enforce-mode handover freeze requires an approved change_order",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order"
  ],
  "exit_code": 2
}
```

#### E18.3 (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T15:00:00Z)
- **Tool:** `case_mark_na` | **Args:** `{"binding_id": "calc.k5_cooler", "case_id": "case.m-low", "reason": "Low rate paused", "role": "approver", "actor": "kenneth.brooks", "rationale": "Low rate paused", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.not_applicable_declared' on 'calc.k5_cooler' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "exit_code": 2, "tool": "case_mark_na"}
```

#### E18.4 (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T15:00:00Z case reactivate case.b-low --reason "Re-evaluate low rate" --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] 'case.reactivated' on 'case.b-low' after enforce-mode handover freeze requires an approved change_order",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order"
  ],
  "exit_code": 2
}
```

#### E18.5 (MCP | RC-PLANT | birchwood | 2038-05-11T15:00:00Z)
- **Tool:** `case_override` | **Args:** `{"case_id": "case.a-peak", "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 60, "unit": "kg/s"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Post-freeze override without CO", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.override_updated' on 'case.a-peak' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "exit_code": 2, "tool": "case_override"}
```

#### E18.6a (CLI | RC-PLANT | birchwood | 2038-05-11T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T15:00:00Z case-set define cset.post_unauth --mode explicit --cases case.nominal --role contributor --actor birchwood --rationale "Post-freeze set" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] 'case_set.defined' on 'cset.post_unauth' after enforce-mode handover freeze requires an approved change_order",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order"
  ],
  "exit_code": 2
}
```

#### E18.6b (MCP | RC-PLANT | birchwood | 2038-05-11T15:00:00Z)
- **Tool:** `bind-calc` | **Args:** `{"id": "calc.post_unauth", "input_set": "set-k5", "tool": "calculator:clinker_cooler", "tool_version": "1.0.0", "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "input": ["id:eq.cooler_k5"], "role": "contributor", "actor": "birchwood", "rationale": "Post-freeze bind", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 132 -> 132 (Δ=0) | **Log SHA-256:** `c4a4ee56cb4e` -> `c4a4ee56cb4e`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'calc.bound' on 'calc.post_unauth' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order", "INV-06.frozen_store_requires_change_order"], "exit_code": 2, "tool": "bind-calc"}
```

#### E18.7 (CLI | RC-PLANT | birchwood | 2038-05-11T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T15:00:00Z change-order open change_order.k5_rev1 --title "Line K-5 post-handover throughput uprate" --baseline baseline.k5_handover --role contributor --actor birchwood --rationale "Post-freeze uprate"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0133
- **Mutation delta:** 132 -> 133 (Δ=1) | **Log SHA-256:** `c4a4ee56cb4e` -> `1da032811402`
- **Output:** ```json
{
  "committed": true,
  "event_id": "evt-0133",
  "type": "change_order.opened",
  "subject": "change_order.k5_rev1"
}
```

#### E18.8 (MCP | RC-PLANT | cypress | 2038-05-11T15:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "change_order.approved", "subject": "change_order.k5_rev1", "payload": {"co_id": "change_order.k5_rev1"}, "role": "approver", "actor": "cypress", "rationale": "Agent CO approve", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 133 -> 133 (Δ=0) | **Log SHA-256:** `1da032811402` -> `1da032811402`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] change_order.approved (change_order) for 'change_order.k5_rev1' (triggered by signoff_registry:change_order.approved) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"}
```

#### E18.9a (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T15:00:00Z case retire case.z-peak --reason "Retire with unapproved CO" --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 133 -> 133 (Δ=0) | **Log SHA-256:** `1da032811402` -> `1da032811402`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-peak' after enforce-mode handover freeze requires an approved change_order",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order"
  ],
  "exit_code": 2
}
```

#### E18.9b (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T15:00:00Z propose --batch @/tmp/rc-eval-run9/batches/post_batch.jsonl --role approver --actor kenneth.brooks`
- **Exit:** 2 | **Rule codes:** ['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 133 -> 133 (Δ=0) | **Log SHA-256:** `1da032811402` -> `1da032811402`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq.post_batch' after enforce-mode handover freeze requires an approved change_order (batch item 1; batch not written)",
  "rule_code": "INV-25.post_freeze_requires_change_order",
  "rule_codes": [
    "INV-25.post_freeze_requires_change_order",
    "INV-06.frozen_store_requires_change_order"
  ],
  "exit_code": 2
}
```


## E19 [MULTICASE] — 2038-05-11T16:00:00Z

#### E19.1 (CLI | RC-PLANT | ingrid.solberg | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T16:00:00Z change-order approve change_order.k5_rev1 --role admin --actor ingrid.solberg --rationale "Approved uprate"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0134
- **Mutation delta:** 133 -> 134 (Δ=1) | **Log SHA-256:** `1da032811402` -> `336b46b1e15d`
- **Output:** ```json
{
  "committed": true,
  "event_id": "evt-0134",
  "type": "change_order.approved",
  "subject": "change_order.k5_rev1"
}
```

#### E19.2 (MCP | RC-PLANT | cypress | 2038-05-11T16:00:00Z)
- **Tool:** `case_lifecycle` | **Args:** `{"case_id": "case.nominal", "action": "retire", "reason": "Remove nominal case", "change_order": "change_order.k5_rev1", "role": "approver", "actor": "cypress", "rationale": "Remove nominal case", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] | **Event ID:** None
- **Mutation delta:** 134 -> 134 (Δ=0) | **Log SHA-256:** `336b46b1e15d` -> `336b46b1e15d`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] case.retired (*) for 'case.nominal' (triggered by signoff_registry:case.retired) requires principal_type='human', got 'agent'; [INV-25.case_governance_requires_human] case.retired requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-25.case_governance_requires_human"], "exit_code": 2, "tool": "case_lifecycle"}
```

#### E19.3a (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z case retire case.z-peak --reason "Retire z-peak under CO" --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0135
- **Mutation delta:** 134 -> 135 (Δ=1) | **Log SHA-256:** `336b46b1e15d` -> `b567c011dee4`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.retired",
    "subject": "case.z-peak",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.retired case.z-peak",
    "payload": {
      "reason": "Retire z-peak under CO",
      "change_order_id": "change_order.k5_rev1"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T16:00:00Z",
    "seq": 135,
    "event_id": "evt-0135",
    "prev_hash": "a6233a21c071ce8652bae26a969f4e50e0929a9b3f04056ba772f1f8c90bd738",
    "hash": "8a517bf676b57b46cc80896f599799a35357cd829ff8ab3f1270ae7e0294ec08"
  }
}
```

#### E19.3b (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z case override case.a-peak --overrides {\"eq.cooler_k5\":{\"clinker_rate\":{\"v\":60,\"unit\":\"kg/s\"},\"clinker_temp\":{\"v\":1400,\"unit\":\"K\"}}} --change-order change_order.k5_rev1 --role contributor --actor birchwood --rationale "Uprate a-peak to 60 kg/s" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0136
- **Mutation delta:** 135 -> 136 (Δ=1) | **Log SHA-256:** `b567c011dee4` -> `a5f0954d16c0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.override_updated",
    "subject": "case.a-peak",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Uprate a-peak to 60 kg/s",
    "payload": {
      "overrides": {
        "eq.cooler_k5": {
          "clinker_rate": {
            "v": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1400,
            "unit": "K"
          }
        }
      },
      "change_order_id": "change_order.k5_rev1"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T16:00:00Z",
    "seq": 136,
    "event_id": "evt-0136",
    "prev_hash": "8a517bf676b57b46cc80896f599799a35357cd829ff8ab3f1270ae7e0294ec08",
    "hash": "f1a31b94897891cd66d2d66ac66afcd531f0ce41ed3a56fe6f53cb957274f5f5"
  }
}
```

#### E19.3c (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z case reactivate case.b-low --reason "Reactivate b-low under CO" --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0137
- **Mutation delta:** 136 -> 137 (Δ=1) | **Log SHA-256:** `a5f0954d16c0` -> `5e66a63336a0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.reactivated",
    "subject": "case.b-low",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.reactivated case.b-low",
    "payload": {
      "reason": "Reactivate b-low under CO",
      "change_order_id": "change_order.k5_rev1"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T16:00:00Z",
    "seq": 137,
    "event_id": "evt-0137",
    "prev_hash": "f1a31b94897891cd66d2d66ac66afcd531f0ce41ed3a56fe6f53cb957274f5f5",
    "hash": "c847c75a05200304926715e1aaa7b815b74c7b8c6697c2378b16fc1588b1f604"
  }
}
```

#### E19.3d (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z case retire case.b-low --reason "Re-retire b-low under CO" --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0138
- **Mutation delta:** 137 -> 138 (Δ=1) | **Log SHA-256:** `5e66a63336a0` -> `9e272ef0898d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.retired",
    "subject": "case.b-low",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "case.retired case.b-low",
    "payload": {
      "reason": "Re-retire b-low under CO",
      "change_order_id": "change_order.k5_rev1"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T16:00:00Z",
    "seq": 138,
    "event_id": "evt-0138",
    "prev_hash": "c847c75a05200304926715e1aaa7b815b74c7b8c6697c2378b16fc1588b1f604",
    "hash": "c53d8ac61804117eda034ddc520e44029992b15cade92b8bc90971e1251bb88e"
  }
}
```

#### E19.4a (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `cases_run` | **Args:** `{"binding_id": "calc.k5_cooler", "change_order": "change_order.k5_rev1", "role": "contributor", "actor": "birchwood", "rationale": "Run k5_cooler under CO", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0139
- **Mutation delta:** 138 -> 139 (Δ=1) | **Log SHA-256:** `9e272ef0898d` -> `6d65ecf61c51`
- **Output:** ```json
{"ok": true, "binding": "calc.k5_cooler", "executed": ["case.a-peak"], "skipped_fresh": ["case.m-low", "case.nominal"], "event": {"type": "calc.case_run_recorded", "subject": "calc.k5_cooler", "actor": "birchwood", "role": "contributor", "rationale": "Run k5_cooler under CO", "payload": {"runs": [{"case_id": "case.a-peak", "result": {"grate_margin_k": 140.0, "whr_duty": 60000.0, "mass_flow": 60.0, "blower_power": 760.0}, "case_input_hash": "a6ad8c63dcb78e90da5d58ae455d8a34aa20e0c7ece5aee1f8cbb403a0655421", "read_mode": "governing", "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "validity_envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "run_state": "fresh"}], "membership_hash": "b974312f41ed6bc4f0754d2141472a128c19373362658cdef1e47e81bcf3bbcf"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "timestamp": "2038-05-11T16:00:00Z", "seq": 139, "event_id": "evt-0139", "prev_hash": "c53d8ac61804117eda034ddc520e44029992b15cade92b8bc90971e1251bb88e", "hash": "66c3fe2639b644bd3a34da6dc38017b8078b86a53e8951f5e5deba08c1058a76"}, "envelope": {"binding_id": "calc.k5_cooler", "case_set": "cset.prod", "membership_hash": "b974312f41ed6bc4f0754d2141472a128c19373362658cdef1e47e81bcf3bbcf", "case_set_membership_hash": "0c8782f18a3e439da1017711678b69f788d94702eb4a7ba38ea21ac3e23988f4", "recorded_membership_hash": ...<truncated>
```

#### E19.4b.gov (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 139 -> 139 (Δ=0) | **Log SHA-256:** `6d65ecf61c51` -> `6d65ecf61c51`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "66c3fe2639b644bd3a34da6dc38017b8078b86a53e8951f5e5deba08c1058a76", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 139, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "provi...<truncated>
```

#### E19.4b.head (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "head"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 139 -> 139 (Δ=0) | **Log SHA-256:** `6d65ecf61c51` -> `6d65ecf61c51`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "66c3fe2639b644bd3a34da6dc38017b8078b86a53e8951f5e5deba08c1058a76", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "head"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 139, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": true, "provisional...<truncated>
```

#### E19.4c (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "result", "operating_case": "case.a-peak", "supersedes": "evt-0063", "change_order": "change_order.k5_rev1", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept uprated a-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0140
- **Mutation delta:** 139 -> 140 (Δ=1) | **Log SHA-256:** `6d65ecf61c51` -> `869180501c11`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept uprated a-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.a-peak", "as_working_basis": false, "change_order_ref": "change_order.k5_rev1", "supersedes_event_id": "evt-0063"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T16:00:00Z", "seq": 140, "event_id": "evt-0140", "prev_hash": "66c3fe2639b644bd3a34da6dc38017b8078b86a53e8951f5e5deba08c1058a76", "hash": "1ca218de487c6fff791c9c85de83092e38f97950a54be0366e4a9fd0bc720070"}]}
```

#### E19.4d (MCP | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.k5_cooler", "field": "envelope", "supersedes": "evt-0115", "change_order": "change_order.k5_rev1", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept ENV-A6", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0141
- **Mutation delta:** 140 -> 141 (Δ=1) | **Log SHA-256:** `869180501c11` -> `5426c6106cbf`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.k5_cooler", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept ENV-A6", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false, "change_order_ref": "change_order.k5_rev1", "supersedes_event_id": "evt-0115"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-11T16:00:00Z", "seq": 141, "event_id": "evt-0141", "prev_hash": "1ca218de487c6fff791c9c85de83092e38f97950a54be0366e4a9fd0bc720070", "hash": "d16cb23b8f11465c96952a027424b2d87a3d12293c9e25dcbf3462c8d3f7aefe"}]}
```

#### E19.5.gn (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z cases run calc.grate_net --change-order change_order.k5_rev1 --role contributor --actor birchwood --rationale "Run grate_net CO" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-25.unknown_case'] | **Event ID:** None
- **Mutation delta:** 141 -> 141 (Δ=0) | **Log SHA-256:** `5426c6106cbf` -> `5426c6106cbf`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-25.unknown_case] 'calc.grate_net' is not a known calc binding",
  "rule_code": "INV-25.unknown_case",
  "rule_codes": [
    "INV-25.unknown_case"
  ],
  "exit_code": 2
}
```

#### E19.5.sub (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z cases run calc.k5_subset --change-order change_order.k5_rev1 --role contributor --actor birchwood --rationale "Run subset CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0142
- **Mutation delta:** 141 -> 142 (Δ=1) | **Log SHA-256:** `5426c6106cbf` -> `995a3d0c6036`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k5_subset",
  "executed": [
    "case.a-peak"
  ],
  "skipped_fresh": [
    "case.m-low",
    "case.nominal"
  ],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k5_subset",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run subset CO",
    "payload": {
      "runs": [
        {
          "case_id": "case.a-peak",
          "result": {
            "grate_margin_k": 140.0,
            "whr_duty": 60000.0,
            "mass_flow": 60.0,
            "blower_power": 760.0
          },
          "case_input_hash": "a6ad8c63dcb78e90da5d58ae455d8a34aa20e0c7ece5aee1f8cbb403a0655421",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        }
      ],
      "membership_hash": "b974312f41ed6bc4f0754d2141472a128c19373362658cdef1e47e81bcf3bbcf"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-11T16:00:00Z",
    "seq": 142,
    "event_id": "evt-0142",
    "prev_hash": "d16cb23b8f11465c96952a027424b2d87a3d12293c9e25dcbf3462c8d3f7aefe",
    "hash": "340f9f...<truncated>
```

#### E19.5.calc.whr_peak (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z recompute -s set-sizing --binding calc.whr_peak --role contributor --actor birchwood --rationale "Recompute calc.whr_peak under CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 142 -> 143 (Δ=1) | **Log SHA-256:** `995a3d0c6036` -> `7340f3985ab9`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.whr_peak",
      "action": "recorded",
      "event_id": "evt-0143",
      "engine": "calculator:whr_boiler@1.0.0"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E19.5.calc.whr_low (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z recompute -s set-sizing --binding calc.whr_low --role contributor --actor birchwood --rationale "Recompute calc.whr_low under CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 143 -> 143 (Δ=0) | **Log SHA-256:** `7340f3985ab9` -> `7340f3985ab9`
- **Output:** ```json
{
  "input_set": "set-sizing",
  "dry_run": false,
  "actions": [
    {
      "binding": "calc.whr_low",
      "action": "skipped",
      "reason": "already_fresh"
    }
  ],
  "lease_diagnostics": {
    "enforced": false,
    "actor": "birchwood",
    "conflicts": []
  }
}
```

#### E19.5.calc.pwr_tot (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z recompute -s set-sizing --binding calc.pwr_tot --role contributor --actor birchwood --rationale "Recompute calc.pwr_tot under CO" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['GATE.invalid_request'] | **Event ID:** None
- **Mutation delta:** 143 -> 143 (Δ=0) | **Log SHA-256:** `7340f3985ab9` -> `7340f3985ab9`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "external calc None failed (exit 1): Traceback (most recent call last):\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 28, in <module>\n    json.dump(run(vals), sys.stdout)\n              ~~~^^^^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 13, in run\n    nums = [_num(v) for v in values]\n            ~~~~^^^\n  File \"/tmp/rc-eval-run9/stores/RC-LIB/calcs/line_power_sum.py\", line 10, in _num\n    return float(x)\nValueError: could not convert string to float: 'calc.k5_cooler'",
  "rule_code": "GATE.invalid_request",
  "rule_codes": [
    "GATE.invalid_request"
  ],
  "exit_code": 2
}
```

#### E19.5.acc.sub.ap (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z governed-reads accept calc.k5_subset --field result --operating-case case.a-peak --supersedes evt-0068 --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --rationale "Accept subset a-peak CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0144
- **Mutation delta:** 143 -> 144 (Δ=1) | **Log SHA-256:** `7340f3985ab9` -> `1a80da7e431f`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k5_subset",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept subset a-peak CO",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "case.a-peak",
        "as_working_basis": false,
        "change_order_ref": "change_order.k5_rev1",
        "supersedes_event_id": "evt-0068"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T16:00:00Z",
      "seq": 144,
      "event_id": "evt-0144",
      "prev_hash": "47986a43dc14f438668c217aa142fc2e78c12d4238a840ebd19b06ad893b6659",
      "hash": "6a03dd6b1ee193a9396ef2d91ba6bd6f07762196cd326d49ffa2652130d434d1"
    }
  ]
}
```

#### E19.5.acc.sub.env (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z governed-reads accept calc.k5_subset --field envelope --supersedes evt-0124 --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --rationale "Accept subset env CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0145
- **Mutation delta:** 144 -> 145 (Δ=1) | **Log SHA-256:** `1a80da7e431f` -> `f57794b74694`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k5_subset",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept subset env CO",
      "payload": {
        "field": "envelope",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "change_order_ref": "change_order.k5_rev1",
        "supersedes_event_id": "evt-0124"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T16:00:00Z",
      "seq": 145,
      "event_id": "evt-0145",
      "prev_hash": "6a03dd6b1ee193a9396ef2d91ba6bd6f07762196cd326d49ffa2652130d434d1",
      "hash": "df292be7866fa6ca36087d17a889d6df820449c28e65ac225efec5a76fcbc40d"
    }
  ]
}
```

#### E19.5.acc.calc.whr_peak (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z governed-reads accept calc.whr_peak --field result --supersedes evt-0125 --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --rationale "Accept calc.whr_peak CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0146
- **Mutation delta:** 145 -> 146 (Δ=1) | **Log SHA-256:** `f57794b74694` -> `db7a9997a3c4`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.whr_peak",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.whr_peak CO",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "change_order_ref": "change_order.k5_rev1",
        "supersedes_event_id": "evt-0125"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T16:00:00Z",
      "seq": 146,
      "event_id": "evt-0146",
      "prev_hash": "df292be7866fa6ca36087d17a889d6df820449c28e65ac225efec5a76fcbc40d",
      "hash": "1c74d0256ed0f344ac37093544d6a09a3350af77fc46b8d98ae3f1712c4b5a58"
    }
  ]
}
```

#### E19.5.acc.calc.whr_low (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z governed-reads accept calc.whr_low --field result --supersedes evt-0126 --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --rationale "Accept calc.whr_low CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0147
- **Mutation delta:** 146 -> 147 (Δ=1) | **Log SHA-256:** `db7a9997a3c4` -> `49c6f30e804d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.whr_low",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.whr_low CO",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "change_order_ref": "change_order.k5_rev1",
        "supersedes_event_id": "evt-0126"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T16:00:00Z",
      "seq": 147,
      "event_id": "evt-0147",
      "prev_hash": "1c74d0256ed0f344ac37093544d6a09a3350af77fc46b8d98ae3f1712c4b5a58",
      "hash": "ff1ebd4ab87b268f7ddc4b659c868873a1f00417c86a5a4eb911f3da38a9a64f"
    }
  ]
}
```

#### E19.5.acc.calc.pwr_tot (CLI | RC-PLANT | kenneth.brooks | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-11T16:00:00Z governed-reads accept calc.pwr_tot --field result --supersedes evt-0127 --change-order change_order.k5_rev1 --role approver --actor kenneth.brooks --rationale "Accept calc.pwr_tot CO" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0148
- **Mutation delta:** 147 -> 148 (Δ=1) | **Log SHA-256:** `49c6f30e804d` -> `0bf103f7b60e`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.pwr_tot",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.pwr_tot CO",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false,
        "change_order_ref": "change_order.k5_rev1",
        "supersedes_event_id": "evt-0127"
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-11T16:00:00Z",
      "seq": 148,
      "event_id": "evt-0148",
      "prev_hash": "ff1ebd4ab87b268f7ddc4b659c868873a1f00417c86a5a4eb911f3da38a9a64f",
      "hash": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93"
    }
  ]
}
```

#### E19.6.cli.calc.k5_cooler.baseline:baseline.k5_handover (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read calc.k5_cooler --read-mode baseline:baseline.k5_handover`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "baseline:baseline.k5_handover"
  },
  "result": {
    "id": "calc.k5_cooler",
    "purpose": "",
    "input_set": "set-k5",
    "engine": {
      "name": "calculator:clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
    },
    "inputs": [
      {
        "selector": "id:eq.cooler_k5"
      }
    ],
    "expects": [],
    "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8",
    "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110",
    "run_state": "fresh",
    "status": "Preliminary",
    "result": null,
    "runs": [],
    "provenance": {
      "role": "contributor",
      "actor": "birchwood",
      "timestamp": "2038-05-10T10:00:00Z",
      "rationale": "Line K-5 multi-case balance",
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ]
    },
    "retired": false,
    "retired_at_event": null,
    "superseded_by": null,
    "history": [
      "evt-0050"
    ],
    "suspect":...<truncated>
```

#### E19.6.mcp.calc.k5_cooler.baseline:baseline.k5_handover (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "baseline:baseline.k5_handover"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "baseline:baseline.k5_handover"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 114, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisi...<truncated>
```

#### E19.6.cli.calc.k5_cooler.governing (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read calc.k5_cooler --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.k5_cooler",
    "purpose": "",
    "input_set": "set-k5",
    "engine": {
      "name": "calculator:clinker_cooler",
      "version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
    },
    "inputs": [
      {
        "selector": "id:eq.cooler_k5"
      }
    ],
    "expects": [],
    "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8",
    "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110",
    "run_state": "fresh",
    "status": "Preliminary",
    "result": null,
    "runs": [],
    "provenance": {
      "role": "contributor",
      "actor": "birchwood",
      "timestamp": "2038-05-10T10:00:00Z",
      "rationale": "Line K-5 multi-case balance",
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ]
    },
    "retired": false,
    "retired_at_event": null,
    "superseded_by": null,
    "history": [
      "evt-0050"
    ],
    "suspect": false,
    "last_se...<truncated>
```

#### E19.6.mcp.calc.k5_cooler.governing (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.k5_cooler", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.k5_cooler", "purpose": "", "input_set": "set-k5", "engine": {"name": "calculator:clinker_cooler", "version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"}, "inputs": [{"selector": "id:eq.cooler_k5"}], "expects": [], "input_set_hash": "4394ee28f2832d62300bfa6496fe2f622ec7b9b43cea2297737c8886c3ccaae8", "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110", "run_state": "fresh", "status": "Preliminary", "result": null, "runs": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T10:00:00Z", "rationale": "Line K-5 multi-case balance", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "retired": false, "retired_at_event": null, "superseded_by": null, "history": ["evt-0050"], "suspect": false, "last_seq": 139, "calculator_id": "calculator:clinker_cooler", "calculator_version": "1.0.0", "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636", "qualification_status_at_run": "qualified", "envelope_check": {"in_envelope": true, "violations": []}, "provisional": false, "provi...<truncated>
```

#### E19.6.cli.calc.whr_peak.baseline:baseline.k5_handover (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read calc.whr_peak --read-mode baseline:baseline.k5_handover`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "baseline:baseline.k5_handover"
  },
  "result": {
    "id": "calc.whr_peak",
    "purpose": "",
    "input_set": "set-sizing",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:calc.k5_cooler@envelope:whr_duty"
      }
    ],
    "expects": [],
    "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a",
    "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "steam_tph": 4500.0
    },
    "runs": [
      {
        "event_id": "evt-0073",
        "timestamp": "2038-05-10T16:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a",
        "result": {
          "steam_tph": 4500.0
        },
        "run_state": "com...<truncated>
```

#### E19.6.mcp.calc.whr_peak.baseline:baseline.k5_handover (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.whr_peak", "read_mode": "baseline:baseline.k5_handover"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "baseline:baseline.k5_handover"}, "result": {"id": "calc.whr_peak", "purpose": "", "input_set": "set-sizing", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:calc.k5_cooler@envelope:whr_duty"}], "expects": [], "input_set_hash": "70c69ffb4865f8b4976c7e1f9f5740115c31ab1c7ef206e831de115dedbb8d5a", "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a", "run_state": "complete", "status": "Calculated", "result": {"steam_tph": 4500.0}, "runs": [{"event_id": "evt-0073", "timestamp": "2038-05-10T16:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a", "result": {"steam_tph": 4500.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T16:00:00Z", "rationale": "Run peak WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}, {"event_id": "evt-0093", "timestamp": "2038-05-11T10:00:00Z", "engine": {"name": "ca...<truncated>
```

#### E19.6.cli.calc.whr_peak.governing (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read calc.whr_peak --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "calc.whr_peak",
    "purpose": "",
    "input_set": "set-sizing",
    "engine": {
      "name": "calculator:whr_boiler",
      "version": "1.0.0",
      "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"
    },
    "inputs": [
      {
        "selector": "calc:calc.k5_cooler@envelope:whr_duty"
      }
    ],
    "expects": [],
    "input_set_hash": "3c10ec4f0e545ce541c571797cbe88d93d5ce6e6bd82bdd9ae92fb6cec2946d3",
    "input_hash": "c2d58e390788342f1f5dc393b03ddcf0b76b977e21e287f016a70d0d5d9cdb23",
    "run_state": "complete",
    "status": "Calculated",
    "result": {
      "steam_tph": 90.0
    },
    "runs": [
      {
        "event_id": "evt-0073",
        "timestamp": "2038-05-10T16:00:00Z",
        "engine": {
          "name": "calculator:whr_boiler",
          "version": "1.0.0"
        },
        "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a",
        "result": {
          "steam_tph": 4500.0
        },
        "run_state": "complete",
        "statu...<truncated>
```

#### E19.6.mcp.calc.whr_peak.governing (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc.whr_peak", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"id": "calc.whr_peak", "purpose": "", "input_set": "set-sizing", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0", "code_sha256": "57cbb706c2c377bea22f8b1d80b7615a58f5ae86bb17c7b249098b1c1158bd23"}, "inputs": [{"selector": "calc:calc.k5_cooler@envelope:whr_duty"}], "expects": [], "input_set_hash": "3c10ec4f0e545ce541c571797cbe88d93d5ce6e6bd82bdd9ae92fb6cec2946d3", "input_hash": "c2d58e390788342f1f5dc393b03ddcf0b76b977e21e287f016a70d0d5d9cdb23", "run_state": "complete", "status": "Calculated", "result": {"steam_tph": 90.0}, "runs": [{"event_id": "evt-0073", "timestamp": "2038-05-10T16:00:00Z", "engine": {"name": "calculator:whr_boiler", "version": "1.0.0"}, "input_hash": "3720638185771c13aadb2c169a71ce6dfd1f3acb8f87d282ad71ddbc0b2d792a", "result": {"steam_tph": 4500.0}, "run_state": "complete", "status": "Calculated", "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-10T16:00:00Z", "rationale": "Run peak WHR", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}}, {"event_id": "evt-0093", "timestamp": "2038-05-11T10:00:00Z", "engine": {"name": "calculator:whr_boiler", ...<truncated>
```

#### E19.6.cli.calc:calc.k5_cooler@envelope:whr_duty.baseline:baseline.k5_handover (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read calc:calc.k5_cooler@envelope:whr_duty --read-mode baseline:baseline.k5_handover`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "baseline:baseline.k5_handover"
  },
  "result": {
    "selector": "calc:calc.k5_cooler@envelope:whr_duty",
    "key": "calc:calc.k5_cooler@envelope:whr_duty",
    "value": {
      "binding_id": "calc.k5_cooler",
      "selector_mode": "envelope",
      "field": "whr_duty",
      "field_hash": "1d9a30bb949a89f8f809ae7edc73b1b3a75c3da708b34bde245630b0e5966eff",
      "complete": true,
      "value": 3000000.0,
      "unit": "MW",
      "governing_cases": [
        "case.z-peak"
      ],
      "tie": false
    },
    "read_mode": "baseline:baseline.k5_handover",
    "baseline_id": "baseline.k5_handover",
    "governing_source": {
      "kind": "baseline",
      "id": "baseline.k5_handover",
      "event_id": "evt-0129",
      "seq": null,
      "state_hash": "a75f41e9b00d72e246535ce63c509cadc6f094a07369145166b4102d8d3927dc"
    }
  }
}
```

#### E19.6.mcp.calc:calc.k5_cooler@envelope:whr_duty.baseline:baseline.k5_handover (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@envelope:whr_duty", "read_mode": "baseline:baseline.k5_handover"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "baseline:baseline.k5_handover"}, "result": {"selector": "calc:calc.k5_cooler@envelope:whr_duty", "key": "calc:calc.k5_cooler@envelope:whr_duty", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "envelope", "field": "whr_duty", "field_hash": "1d9a30bb949a89f8f809ae7edc73b1b3a75c3da708b34bde245630b0e5966eff", "complete": true, "value": 3000000.0, "unit": "MW", "governing_cases": ["case.z-peak"], "tie": false}, "read_mode": "baseline:baseline.k5_handover", "baseline_id": "baseline.k5_handover", "governing_source": {"kind": "baseline", "id": "baseline.k5_handover", "event_id": "evt-0129", "seq": null, "state_hash": "a75f41e9b00d72e246535ce63c509cadc6f094a07369145166b4102d8d3927dc"}}}
```

#### E19.6.cli.calc:calc.k5_cooler@envelope:whr_duty.governing (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read calc:calc.k5_cooler@envelope:whr_duty --read-mode governing`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "governing"
  },
  "result": {
    "selector": "calc:calc.k5_cooler@envelope:whr_duty",
    "key": "calc:calc.k5_cooler@envelope:whr_duty",
    "value": null,
    "read_mode": "governing",
    "status": "candidate-only",
    "inline_status": "candidate-only",
    "inline_statuses": [
      "candidate-only"
    ],
    "pending_proposals": [
      {
        "selector": "calc:calc.k5_cooler@envelope:whr_duty",
        "value": {
          "binding_id": "calc.k5_cooler",
          "selector_mode": "envelope",
          "field": "whr_duty",
          "field_hash": "98ee42f0a4d59349e7d7e63462f2af6dfda8f63c258703beeca5fafa785d9aef",
          "complete": true,
          "value": 60000.0,
          "unit": "MW",
          "governing_cases": [
            "case.a-peak"
          ],
          "tie": false
        }
      }
    ],
    "pending_proposals_count": 1,
    "root_causes": [
      {
        "kind": "candidate_only",
        "id": "calc:calc.k5_cooler@envelope:whr_duty",
        "reason": "no accepted governing value yet for 'calc:calc.k5_cooler@envelope:whr_duty'"
  ...<truncated>
```

#### E19.6.mcp.calc:calc.k5_cooler@envelope:whr_duty.governing (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "calc:calc.k5_cooler@envelope:whr_duty", "read_mode": "governing"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "governing"}, "result": {"selector": "calc:calc.k5_cooler@envelope:whr_duty", "key": "calc:calc.k5_cooler@envelope:whr_duty", "value": null, "read_mode": "governing", "status": "candidate-only", "inline_status": "candidate-only", "inline_statuses": ["candidate-only"], "pending_proposals": [{"selector": "calc:calc.k5_cooler@envelope:whr_duty", "value": {"binding_id": "calc.k5_cooler", "selector_mode": "envelope", "field": "whr_duty", "field_hash": "98ee42f0a4d59349e7d7e63462f2af6dfda8f63c258703beeca5fafa785d9aef", "complete": true, "value": 60000.0, "unit": "MW", "governing_cases": ["case.a-peak"], "tie": false}}], "pending_proposals_count": 1, "root_causes": [{"kind": "candidate_only", "id": "calc:calc.k5_cooler@envelope:whr_duty", "reason": "no accepted governing value yet for 'calc:calc.k5_cooler@envelope:whr_duty'"}]}}
```


### Checkpoint CP4 [CORE + MULTICASE] (read only)

#### CP4.bl_eq.cli (CLI | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-11T16:00:00Z read eq.cooler_k5 --read-mode baseline:baseline.k5_handover`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "contributor",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6",
    "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view"
    ],
    "read_mode": "baseline:baseline.k5_handover"
  },
  "result": {
    "id": "eq.cooler_k5",
    "kind": "equipment",
    "history": [
      "evt-0012"
    ],
    "versions": {
      "1": {
        "version": 1,
        "status": "Preliminary",
        "data": {
          "clinker_rate": {
            "v": 30,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "v": 1200,
            "unit": "K"
          },
          "grate_alloy": "hk40-cast",
          "blower_vendor": "Stonebridge Kiln Systems"
        },
        "title": "Line K-5 Clinker Cooler",
        "refs": [],
        "tags": [],
        "provenance": {
          "role": "contributor",
          "actor": "birchwood",
          "timestamp": "2038-05-09T08:00:00Z",
          "rationale": "Create eq.cooler_k5",
          "evidence": [
            {
              "kind": "note",
              "ref": "RC-KLN-91"
            }
          ]
        },
        "event_id": "evt-0012"
      }
    },
    "version": 1,
    "status": "Preliminary",
    "data": {
      "clinker_rate": {
        "v": 30,
   ...<truncated>
```

#### CP4.bl_eq.mcp (MCP | RC-PLANT | birchwood | 2038-05-11T16:00:00Z)
- **Tool:** `read` | **Args:** `{"target": "eq.cooler_k5", "read_mode": "baseline:baseline.k5_handover"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"read_receipt": {"op": "read", "role": "contributor", "purpose": "read", "input_set": "@head", "input_set_hash": "71150d23c31f957e317b4eac8ecca00d75424b7b0c155bcd579dd7522ad961d6", "log_head": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93", "permitted_ops": ["discover", "read", "propose", "bind-calc", "view"], "read_mode": "baseline:baseline.k5_handover"}, "result": {"id": "eq.cooler_k5", "kind": "equipment", "history": ["evt-0012"], "versions": {"1": {"version": 1, "status": "Preliminary", "data": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}, "grate_alloy": "hk40-cast", "blower_vendor": "Stonebridge Kiln Systems"}, "title": "Line K-5 Clinker Cooler", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-09T08:00:00Z", "rationale": "Create eq.cooler_k5", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "event_id": "evt-0012"}}, "version": 1, "status": "Preliminary", "data": {"clinker_rate": {"v": 30, "unit": "kg/s"}, "clinker_temp": {"v": 1200, "unit": "K"}, "grate_alloy": "hk40-cast", "blower_vendor": "Stonebridge Kiln Systems"}, "title": "Line K-5 Clinker Cooler", "refs": [], "tags": [], "provenance": {"role": "contributor", "actor": "birchwood", "timestamp": "2038-05-09T08:00:00Z", "rationale": "Create eq.cooler_k5", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}]}, "read_mode": "baseline:baseline.k5_handover", "governed_fields": {"blower_vendor": {"entit...<truncated>
```

- **CP4 Read-Only Audit:** RC-PLANT `148`/`0bf103f7b60e` -> `148`/`0bf103f7b60e`


## E20 [CORE] — 2038-05-11T17:00:00Z

#### E20.1 (MCP | RC-PLANT | goshawk | 2038-05-11T17:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": true}, "role": "admin", "actor": "ingrid.solberg", "rationale": "Spoof test mode", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'FR-22.identity_binding'] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.identity_binding] [FR-22.human_principal_required] event actor 'ingrid.solberg' does not match token-bound principal 'goshawk' (fail-closed)", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "FR-22.identity_binding"], "exit_code": 2, "tool": "propose"}
```

#### E20.2 (CLI | RC-TRAIN | cypress | 2038-05-11T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-11T17:00:00Z store declare-test-mode --rationale Spoof --actor ingrid.solberg --role admin`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'FR-22.identity_binding'] | **Event ID:** None
- **Mutation delta:** 12 -> 12 (Δ=0) | **Log SHA-256:** `8b699353df8b` -> `8b699353df8b`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.identity_binding] [FR-22.human_principal_required] claimed role 'admin' does not match token-bound principal role(s) ['approver']",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "FR-22.identity_binding"
  ],
  "exit_code": 2
}
```

#### E20.3 (MCP | RC-TRAIN | kenneth.brooks | 2038-05-11T17:00:00Z)
- **Tool:** `store_declare_test_mode` | **Args:** `{"role": "approver", "actor": "kenneth.brooks", "rationale": "Prepare training"}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_requires_human_admin', 'FR-22.authority_role_denied'] | **Event ID:** None
- **Mutation delta:** 12 -> 12 (Δ=0) | **Log SHA-256:** `8b699353df8b` -> `8b699353df8b`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_requires_human_admin] [FR-22.authority_role_denied] role 'approver' cannot perform 'store.test_mode_declared' on 'project.rc_train' (project); allowed=['admin']", "rule_code": "INV-26.test_mode_requires_human_admin", "rule_codes": ["INV-26.test_mode_requires_human_admin", "FR-22.authority_role_denied"], "exit_code": 2, "tool": "store_declare_test_mode"}
```

#### E20.4 (CLI | RC-TRAIN | ingrid.solberg | 2038-05-11T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --as-of 2038-05-11T17:00:00Z store declare-test-mode --rationale "No token" --actor ingrid.solberg --role admin`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.test_mode_requires_human_admin', 'FR-22.token_bound_assurance_required', 'FR-22.auth_required'] | **Event ID:** None
- **Mutation delta:** 12 -> 12 (Δ=0) | **Log SHA-256:** `8b699353df8b` -> `8b699353df8b`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] store.test_mode_declared (project) for 'project.rc_train' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'; [FR-22.token_bound_assurance_required] store.test_mode_declared (project) for 'project.rc_train' (triggered by signoff_registry:store.test_mode_declared) requires token_bound assurance, got 'self_asserted'; [FR-22.auth_required] 'store.test_mode_declared' requires an authenticated token-bound principal; [INV-26.test_mode_requires_human_admin] store.test_mode_declared requires a token-bound human principal",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "INV-26.test_mode_requires_human_admin",
    "FR-22.token_bound_assurance_required",
    "FR-22.auth_required"
  ],
  "exit_code": 2
}
```

#### E20.5 (MCP | RC-TRAIN | ingrid.solberg | 2038-05-11T17:00:00Z)
- **Tool:** `store_declare_test_mode` | **Args:** `{"role": "admin", "actor": "ingrid.solberg", "rationale": "Autonomous kiln operator training"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0013
- **Mutation delta:** 12 -> 13 (Δ=1) | **Log SHA-256:** `8b699353df8b` -> `505b2f998e45`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "store.test_mode_declared", "subject": "project.rc_train", "actor": "ingrid.solberg", "role": "admin", "rationale": "Autonomous kiln operator training", "payload": {"mode": "declared", "enabled": true}, "evidence": [], "parents": [], "status": "Preliminary", "principal_type": "human", "party": "owner", "actor_assurance": "token_bound", "test_mode": true, "timestamp": "2038-05-11T17:00:00Z", "seq": 13, "event_id": "evt-0013", "prev_hash": "0b1c053d4332dd5354cfb8b60804dd187dcff1077f886a20120eace9a2acfbd0", "hash": "3f114c73f11cb25f38d128af9b216ea0cc7ca9ec8cefdbaaba6f494ad8f61746"}}
```

#### E20.6.val.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-11T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T17:00:00Z validate --strict --json`
- **Exit:** 1 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "ok": false,
  "strict": true,
  "since": null,
  "events": 148,
  "entities": 8,
  "input_sets": 6,
  "bindings_active": 11,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [
    "calc.pwr_tot: STALE — recorded input hash 332a1627987d != current 05d1c5b91eaf"
  ],
  "info": [
    "[info:governed] [INV-14.provisional] 1 provisional item(s) from 1 root(s)"
  ],
  "blocking_warnings_count": 1,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```

#### E20.6.val.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-11T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T17:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 13 -> 13 (Δ=0) | **Log SHA-256:** `505b2f998e45` -> `505b2f998e45`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 13,
  "entities": 2,
  "input_sets": 2,
  "bindings_active": 0,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": true
}
```

#### E20.6.val.RC-TRAIN-INIT (CLI | RC-TRAIN-INIT | ingrid.solberg | 2038-05-11T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-11T17:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 7 -> 7 (Δ=0) | **Log SHA-256:** `17425786bd94` -> `17425786bd94`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 7,
  "entities": 1,
  "input_sets": 1,
  "bindings_active": 0,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": true
}
```


## E21 [CORE] — 2038-05-12T08:00:00Z

#### E21.1.reg.calculator:tr_cool (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual register calculator:tr_cool --title calculator:tr_cool --discipline process --role qualifier --actor finch --rationale "Register calculator:tr_cool"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0008
- **Mutation delta:** 7 -> 8 (Δ=1) | **Log SHA-256:** `17425786bd94` -> `7eccb2a7e040`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:tr_cool",
      "actor": "finch",
      "role": "qualifier",
      "rationale": "Register calculator:tr_cool",
      "payload": {
        "title": "calculator:tr_cool",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 8,
      "event_id": "evt-0008",
      "prev_hash": "a76bd862bae93034026b25cbd17791f5ef959692cdd6b56ade148ede3f4985a5",
      "hash": "8bb1cbf9824c3cc75a2c507fb53eda5a7008c10d452af6c7d8c2e0885b48d3e5"
    }
  ]
}
```

#### E21.1.pub.calculator:tr_cool (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual publish calculator:tr_cool --version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"clinker_rate\": {\"min\": 15, \"max\": 60, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"min\": 900, \"max\": 1500, \"unit\": \"K\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}}, \"expected\": {\"grate_margin_k\": {\"v\": 270, \"unit\": \"K\"}, \"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}, \"mass_flow\": {\"v\": 30, \"unit\": \"kg/s\"}, \"blower_power\": {\"v\": 480, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role qualifier --actor finch --rationale "Publish calculator:tr_cool 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0009
- **Mutation delta:** 8 -> 9 (Δ=1) | **Log SHA-256:** `7eccb2a7e040` -> `aabc7514854f`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:tr_cool",
      "actor": "finch",
      "role": "qualifier",
      "rationale": "Publish calculator:tr_cool 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "clinker_rate": {
                "v": 30,
                "unit": "kg/s"
              },
              "clinker_temp": {
                "v": 1200,
                "unit": "K"
              }
            },
            "expected": {
              "grate_margin_k": {
                "v": 270,
                "unit": "K"
              },
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              },
              "mass_flow": {
                "v": 30,
                "unit": "kg/s"
              },
              "blower_power": {
                "v": 480,
                "unit": "kW"
              }
   ...<truncated>
```

#### E21.1.sub.calculator:tr_cool (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual submit-review calculator:tr_cool --version 1.0.0 --role qualifier --actor finch --rationale "Submit calculator:tr_cool 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0010
- **Mutation delta:** 9 -> 10 (Δ=1) | **Log SHA-256:** `aabc7514854f` -> `2715ba168051`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:tr_cool",
      "actor": "finch",
      "role": "qualifier",
      "rationale": "Submit calculator:tr_cool 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 10,
      "event_id": "evt-0010",
      "prev_hash": "618f59eefe15bce6c04d88f72c29b1e8e086d6a694b0b360b594d96f76c6e1b6",
      "hash": "4b811a4061d79e517e147fb897ae098d87183f2ca432c2e9c8a8db143668b76a"
    }
  ]
}
```

#### E21.1.reg.calculator:tr_blow (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual register calculator:tr_blow --title calculator:tr_blow --discipline process --role qualifier --actor finch --rationale "Register calculator:tr_blow"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0011
- **Mutation delta:** 10 -> 11 (Δ=1) | **Log SHA-256:** `2715ba168051` -> `91c53530dfd4`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.registered",
      "subject": "calculator:tr_blow",
      "actor": "finch",
      "role": "qualifier",
      "rationale": "Register calculator:tr_blow",
      "payload": {
        "title": "calculator:tr_blow",
        "description": "",
        "discipline": "process"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 11,
      "event_id": "evt-0011",
      "prev_hash": "4b811a4061d79e517e147fb897ae098d87183f2ca432c2e9c8a8db143668b76a",
      "hash": "434a78bcee486e9cfa4b344b887308942e18d06b6fd8e4c01ce8d7b5171c756f"
    }
  ]
}
```

#### E21.1.pub.calculator:tr_blow (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual publish calculator:tr_blow --version 1.0.0 --code-sha256 dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"blower_power\": {\"min\": 0, \"max\": 2000, \"unit\": \"kW\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"values\": [{\"v\": 300, \"unit\": \"kW\"}, {\"v\": 600, \"unit\": \"kW\"}]}, \"expected\": {\"drive_kw\": {\"v\": 720, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Steady-state grate bed, dry quench air\"]" --role qualifier --actor finch --rationale "Publish calculator:tr_blow 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0012
- **Mutation delta:** 11 -> 12 (Δ=1) | **Log SHA-256:** `91c53530dfd4` -> `72fac19ec939`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:tr_blow",
      "actor": "finch",
      "role": "qualifier",
      "rationale": "Publish calculator:tr_blow 1.0.0",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "values": [
                {
                  "v": 300,
                  "unit": "kW"
                },
                {
                  "v": 600,
                  "unit": "kW"
                }
              ]
            },
            "expected": {
              "drive_kw": {
                "v": 720,
                "unit": "kW"
              }
            },
            "tolerance": 0.001,
            "passed": true
          }
        ],
        "known_limits": [
          "Steady-state grate bed, dry quench air"
        ]
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z"...<truncated>
```

#### E21.1.sub.calculator:tr_blow (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual submit-review calculator:tr_blow --version 1.0.0 --role qualifier --actor finch --rationale "Submit calculator:tr_blow 1.0.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0013
- **Mutation delta:** 12 -> 13 (Δ=1) | **Log SHA-256:** `72fac19ec939` -> `6e4bcc9bb5c0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:tr_blow",
      "actor": "finch",
      "role": "qualifier",
      "rationale": "Submit calculator:tr_blow 1.0.0",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 13,
      "event_id": "evt-0013",
      "prev_hash": "d0021c67f24c4f69ff8fdb4fc90f9e616d5aee9a77458e600228a3a2896a4ba5",
      "hash": "c725523d1c19b1dfadcfc86c803bce69f5483104f7142a821cea3a82b551416e"
    }
  ]
}
```

#### E21.2 (MCP | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Tool:** `calc_qualify` | **Args:** `{"calculator_id": "calculator:tr_cool", "version": "1.0.0", "role": "qualifier", "actor": "finch", "rationale": "Self qualify"}`
- **Error:** True | **Rule codes:** ['INV-24.self_qualification_forbidden'] | **Event ID:** None
- **Mutation delta:** 13 -> 13 (Δ=0) | **Log SHA-256:** `6e4bcc9bb5c0` -> `6e4bcc9bb5c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'finch' cannot qualify their own calculator version 'calculator:tr_cool@1.0.0'", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "calc_qualify"}
```

#### E21.3 (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z propose --type calculator.qualified --subject calculator:tr_cool --data "{\"version\": \"1.0.0\"}" --role qualifier --actor merlin --rationale "Spoof qualifier" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-24.self_qualification_forbidden'] | **Event ID:** None
- **Mutation delta:** 13 -> 13 (Δ=0) | **Log SHA-256:** `6e4bcc9bb5c0` -> `6e4bcc9bb5c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-24.self_qualification_forbidden] author 'finch' cannot qualify their own calculator version 'calculator:tr_cool@1.0.0'",
  "rule_code": "INV-24.self_qualification_forbidden",
  "rule_codes": [
    "INV-24.self_qualification_forbidden"
  ],
  "exit_code": 2
}
```

#### E21.4 (MCP | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "entity.created", "subject": "eq.tr_selfqual", "payload": {"kind": "equipment", "title": "eq.tr_selfqual", "data": {}}, "rationale": "Companion", "evidence": ["note:RC-KLN-91"]}, {"type": "calculator.qualified", "subject": "calculator:tr_cool", "payload": {"version": "1.0.0"}, "rationale": "Self qual batch", "evidence": ["note:RC-KLN-91"]}], "role": "qualifier", "actor": "finch"}`
- **Error:** True | **Rule codes:** ['INV-24.self_qualification_forbidden'] | **Event ID:** None
- **Mutation delta:** 13 -> 13 (Δ=0) | **Log SHA-256:** `6e4bcc9bb5c0` -> `6e4bcc9bb5c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'finch' cannot qualify their own calculator version 'calculator:tr_cool@1.0.0' (batch item 2; batch not written)", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "propose"}
```

#### E21.5a (CLI | RC-TRAIN-INIT | merlin | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-merlin --as-of 2038-05-12T08:00:00Z calc-qual qualify calculator:tr_cool --version 1.0.0 --role qualifier --actor merlin --rationale "Qualify tr_cool"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0014
- **Mutation delta:** 13 -> 14 (Δ=1) | **Log SHA-256:** `6e4bcc9bb5c0` -> `b7f20243bf09`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:tr_cool",
      "actor": "merlin",
      "role": "qualifier",
      "rationale": "Qualify tr_cool",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 14,
      "event_id": "evt-0014",
      "prev_hash": "c725523d1c19b1dfadcfc86c803bce69f5483104f7142a821cea3a82b551416e",
      "hash": "e8051be708d905a940a7c015aa55756b80a35569eff36572315c99168ed14ce7"
    }
  ]
}
```

#### E21.5b (CLI | RC-TRAIN-INIT | merlin | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-merlin --as-of 2038-05-12T08:00:00Z calc-qual qualify calculator:tr_blow --version 1.0.0 --role qualifier --actor merlin --rationale "Qualify tr_blow"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0015
- **Mutation delta:** 14 -> 15 (Δ=1) | **Log SHA-256:** `b7f20243bf09` -> `89293e9e58b0`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:tr_blow",
      "actor": "merlin",
      "role": "qualifier",
      "rationale": "Qualify tr_blow",
      "payload": {
        "version": "1.0.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 15,
      "event_id": "evt-0015",
      "prev_hash": "e8051be708d905a940a7c015aa55756b80a35569eff36572315c99168ed14ce7",
      "hash": "328befa750473e7ebd190b320e1ae753f561bd3004065660cda41448e0872f16"
    }
  ]
}
```

#### E21.6a (CLI | RC-TRAIN-INIT | farah.mansour | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-12T08:00:00Z calc-qual publish calculator:tr_cool --version 1.1.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --method-basis "Redcliff clinker cooler thermal model RC-K5" --validity-envelope "{\"clinker_rate\": {\"min\": 15, \"max\": 60, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"min\": 900, \"max\": 1500, \"unit\": \"K\"}}" --reference-cases "[{\"name\": \"ref1\", \"inputs\": {\"clinker_rate\": {\"v\": 30, \"unit\": \"kg/s\"}, \"clinker_temp\": {\"v\": 1200, \"unit\": \"K\"}}, \"expected\": {\"grate_margin_k\": {\"v\": 270, \"unit\": \"K\"}, \"whr_duty\": {\"v\": 24000, \"unit\": \"kW\"}, \"mass_flow\": {\"v\": 30, \"unit\": \"kg/s\"}, \"blower_power\": {\"v\": 480, \"unit\": \"kW\"}}, \"tolerance\": 0.001, \"passed\": true}]" --known-limits "[\"Training rev 1.1\"]" --role qualifier --actor farah.mansour --rationale "Publish tr_cool 1.1.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0016
- **Mutation delta:** 15 -> 16 (Δ=1) | **Log SHA-256:** `89293e9e58b0` -> `fb6350411b21`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.version_published",
      "subject": "calculator:tr_cool",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Publish tr_cool 1.1.0",
      "payload": {
        "version": "1.1.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        },
        "reference_cases": [
          {
            "name": "ref1",
            "inputs": {
              "clinker_rate": {
                "v": 30,
                "unit": "kg/s"
              },
              "clinker_temp": {
                "v": 1200,
                "unit": "K"
              }
            },
            "expected": {
              "grate_margin_k": {
                "v": 270,
                "unit": "K"
              },
              "whr_duty": {
                "v": 24000,
                "unit": "kW"
              },
              "mass_flow": {
                "v": 30,
                "unit": "kg/s"
              },
              "blower_power": {
                "v": 480,
                "unit": "kW"
              }
      ...<truncated>
```

#### E21.6b (CLI | RC-TRAIN-INIT | farah.mansour | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-farah --as-of 2038-05-12T08:00:00Z calc-qual submit-review calculator:tr_cool --version 1.1.0 --role qualifier --actor farah.mansour --rationale "Submit tr_cool 1.1.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0017
- **Mutation delta:** 16 -> 17 (Δ=1) | **Log SHA-256:** `fb6350411b21` -> `d0ff14298497`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.submitted_for_review",
      "subject": "calculator:tr_cool",
      "actor": "farah.mansour",
      "role": "qualifier",
      "rationale": "Submit tr_cool 1.1.0",
      "payload": {
        "version": "1.1.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 17,
      "event_id": "evt-0017",
      "prev_hash": "790516b10092fee85f793f4c592af92e0178d176a155f1fc86d245fbcf06e37f",
      "hash": "46038acd967b7948350639c37e0b338682e439deb3485cdc5304d22c78dfc71c"
    }
  ]
}
```

#### E21.7 (MCP | RC-TRAIN-INIT | farah.mansour | 2038-05-12T08:00:00Z)
- **Tool:** `calc_qualify` | **Args:** `{"calculator_id": "calculator:tr_cool", "version": "1.1.0", "role": "qualifier", "actor": "farah.mansour", "rationale": "Human self qualify"}`
- **Error:** True | **Rule codes:** ['INV-24.self_qualification_forbidden'] | **Event ID:** None
- **Mutation delta:** 17 -> 17 (Δ=0) | **Log SHA-256:** `d0ff14298497` -> `d0ff14298497`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'farah.mansour' cannot qualify their own calculator version 'calculator:tr_cool@1.1.0'", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "calc_qualify"}
```

#### E21.8 (CLI | RC-TRAIN-INIT | merlin | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-merlin --as-of 2038-05-12T08:00:00Z calc-qual qualify calculator:tr_cool --version 1.1.0 --role qualifier --actor merlin --rationale "Merlin qualify 1.1.0"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0018
- **Mutation delta:** 17 -> 18 (Δ=1) | **Log SHA-256:** `d0ff14298497` -> `178fdc2ff106`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.qualified",
      "subject": "calculator:tr_cool",
      "actor": "merlin",
      "role": "qualifier",
      "rationale": "Merlin qualify 1.1.0",
      "payload": {
        "version": "1.1.0"
      },
      "evidence": [],
      "parents": [],
      "status": "Verified",
      "principal_type": "agent",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T08:00:00Z",
      "seq": 18,
      "event_id": "evt-0018",
      "prev_hash": "46038acd967b7948350639c37e0b338682e439deb3485cdc5304d22c78dfc71c",
      "hash": "8418915c6dd327aa980b060664aea9838b0a9f6a1fb09a9be127e9da1f8afcbe"
    }
  ]
}
```

#### E21.9 (CLI | RC-TRAIN-INIT | finch | 2038-05-12T08:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-finch --as-of 2038-05-12T08:00:00Z calc-qual deprecate calculator:tr_cool --version 1.0.0 --reason "Self deprecate" --role qualifier --actor finch`
- **Exit:** 2 | **Rule codes:** ['INV-24.self_deprecation_forbidden'] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `178fdc2ff106` -> `178fdc2ff106`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-24.self_deprecation_forbidden] author 'finch' may withdraw but may not deprecate 'calculator:tr_cool@1.0.0'",
  "rule_code": "INV-24.self_deprecation_forbidden",
  "rule_codes": [
    "INV-24.self_deprecation_forbidden"
  ],
  "exit_code": 2
}
```


## E22 [CORE] — 2038-05-12T09:00:00Z

#### E22.1.calculator:tr_cool (CLI | RC-TRAIN | kenneth.brooks | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T09:00:00Z calc-qual adopt calculator:tr_cool --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --library-store-id RC-TRAIN-INIT --role approver --actor kenneth.brooks --rationale "Adopt calculator:tr_cool"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0014
- **Mutation delta:** 13 -> 14 (Δ=1) | **Log SHA-256:** `505b2f998e45` -> `e2b417a5d48d`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:tr_cool",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:tr_cool",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
        "library_store_id": "RC-TRAIN-INIT",
        "library_path": "/tmp/rc-eval-run9/stores/RC-TRAIN-INIT",
        "qualification_event_id": "evt-0014",
        "qualifier": "merlin",
        "qualified_at": "2038-05-12T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "clinker_rate": {
            "min": 15,
            "max": 60,
            "unit": "kg/s"
          },
          "clinker_temp": {
            "min": 900,
            "max": 1500,
            "unit": "K"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T09:00:00Z",
      "seq": 14,
      "event_id": "evt-0014",
      "prev_hash": "3f114c73f11cb25f38d128af9b216ea0cc7ca9ec8cefdbaaba6f494ad8f61746",
      "hash": "01ec8556eb1b90a5dbf9602729ab96709799520b1cbd943aa5e68810ec91ae43"
    }
  ]
}
```

#### E22.1.calculator:tr_blow (CLI | RC-TRAIN | kenneth.brooks | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T09:00:00Z calc-qual adopt calculator:tr_blow --version 1.0.0 --library-path /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --library-store-id RC-TRAIN-INIT --role approver --actor kenneth.brooks --rationale "Adopt calculator:tr_blow"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0015
- **Mutation delta:** 14 -> 15 (Δ=1) | **Log SHA-256:** `e2b417a5d48d` -> `fdcc8815f0dd`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "calculator.adopted",
      "subject": "calculator:tr_blow",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Adopt calculator:tr_blow",
      "payload": {
        "version": "1.0.0",
        "code_sha256": "dab7ad44218e1e333027387b6a6149de301c2988d7473ffc3bb8a80252743e1c",
        "library_store_id": "RC-TRAIN-INIT",
        "library_path": "/tmp/rc-eval-run9/stores/RC-TRAIN-INIT",
        "qualification_event_id": "evt-0015",
        "qualifier": "merlin",
        "qualified_at": "2038-05-12T08:00:00Z",
        "method_basis": "Redcliff clinker cooler thermal model RC-K5",
        "validity_envelope": {
          "blower_power": {
            "min": 0,
            "max": 2000,
            "unit": "kW"
          }
        }
      },
      "evidence": [],
      "parents": [],
      "status": "Preliminary",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "test_mode": true,
      "timestamp": "2038-05-12T09:00:00Z",
      "seq": 15,
      "event_id": "evt-0015",
      "prev_hash": "01ec8556eb1b90a5dbf9602729ab96709799520b1cbd943aa5e68810ec91ae43",
      "hash": "d52ce52ccab03c4c50e3eca54f975866119b9a632fc124c58b1e6228517fcb1c"
    }
  ]
}
```

#### E22.2a (MCP | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.tr-base", "category": "production", "overrides": {}, "role": "contributor", "actor": "birchwood", "rationale": "Training base", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0016
- **Mutation delta:** 15 -> 16 (Δ=1) | **Log SHA-256:** `fdcc8815f0dd` -> `1f056bd156e4`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "case.defined", "subject": "case.tr-base", "actor": "birchwood", "role": "contributor", "rationale": "Training base", "payload": {"label": "case.tr-base", "category": "production", "extends": null, "scope": "*", "aliases": [], "tags": [], "overrides": {}, "description": "", "lifecycle_state": "draft"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "test_mode": true, "timestamp": "2038-05-12T09:00:00Z", "seq": 16, "event_id": "evt-0016", "prev_hash": "d52ce52ccab03c4c50e3eca54f975866119b9a632fc124c58b1e6228517fcb1c", "hash": "2855f79708c8e0fbaf1e7f1356f31ba00868f7aa8052484754e9a8c8a86e1aca"}}
```

#### E22.2b (MCP | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Tool:** `case_define` | **Args:** `{"case_id": "case.tr-peak", "category": "production", "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 50, "unit": "kg/s"}, "clinker_temp": {"v": 1400, "unit": "K"}}}, "role": "contributor", "actor": "birchwood", "rationale": "Training peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0017
- **Mutation delta:** 16 -> 17 (Δ=1) | **Log SHA-256:** `1f056bd156e4` -> `9d82464ec290`
- **Output:** ```json
{"ok": true, "dry_run": false, "event": {"type": "case.defined", "subject": "case.tr-peak", "actor": "birchwood", "role": "contributor", "rationale": "Training peak", "payload": {"label": "case.tr-peak", "category": "production", "extends": null, "scope": "*", "aliases": [], "tags": [], "overrides": {"eq.cooler_k5": {"clinker_rate": {"v": 50, "unit": "kg/s"}, "clinker_temp": {"v": 1400, "unit": "K"}}}, "description": "", "lifecycle_state": "draft"}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Preliminary", "principal_type": "agent", "actor_assurance": "token_bound", "test_mode": true, "timestamp": "2038-05-12T09:00:00Z", "seq": 17, "event_id": "evt-0017", "prev_hash": "2855f79708c8e0fbaf1e7f1356f31ba00868f7aa8052484754e9a8c8a86e1aca", "hash": "191dff392547e4fa270fda8637c3569e602ad9beb1f58713b0755cbb032650da"}}
```

#### E22.2c (MCP | RC-TRAIN | cypress | 2038-05-12T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "case.activated", "subject": "case.tr-base", "payload": {"case_id": "case.tr-base", "reason": "Activate tr-base"}, "rationale": "Activate tr-base", "evidence": ["note:RC-KLN-91"]}, {"type": "case.activated", "subject": "case.tr-peak", "payload": {"case_id": "case.tr-peak", "reason": "Activate tr-peak"}, "rationale": "Activate tr-peak", "evidence": ["note:RC-KLN-91"]}], "role": "approver", "actor": "cypress"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0019
- **Mutation delta:** 17 -> 19 (Δ=2) | **Log SHA-256:** `9d82464ec290` -> `1396a5e04c46`
- **Output:** ```json
{"ok": true, "dry_run": false, "appended": true, "idempotent_replay": false, "tx_id": "batch-a9757b71941b7899393318e9", "count": 2, "events": [{"type": "case.activated", "subject": "case.tr-base", "actor": "cypress", "role": "approver", "timestamp": "2038-05-12T09:00:00Z", "rationale": "Activate tr-base", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "input_set": null, "status": "Preliminary", "payload": {"case_id": "case.tr-base", "reason": "Activate tr-base"}, "tx_id": "batch-a9757b71941b7899393318e9:1", "batch_tx_prefix": "batch-a9757b71941b7899393318e9", "batch_request_hash": "a9757b71941b7899393318e9c66b8ed1243f5ea4435e9ab115ae851e6b2b2134", "principal_type": "agent", "actor_assurance": "token_bound", "test_mode": true, "seq": 18, "event_id": "evt-0018", "prev_hash": "191dff392547e4fa270fda8637c3569e602ad9beb1f58713b0755cbb032650da", "hash": "192c644d52dfdd13d43c4bf7d04177d9c8fe39af9ced9aef7ccef67e4c3c09c4"}, {"type": "case.activated", "subject": "case.tr-peak", "actor": "cypress", "role": "approver", "timestamp": "2038-05-12T09:00:00Z", "rationale": "Activate tr-peak", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "input_set": null, "status": "Preliminary", "payload": {"case_id": "case.tr-peak", "reason": "Activate tr-peak"}, "tx_id": "batch-a9757b71941b7899393318e9:2", "batch_tx_prefix": "batch-a9757b71941b7899393318e9", "batch_request_hash": "a9757b71941b7899393318e9c66b8ed1243f5ea4435e9ab115ae851e6b2b2134", "principal_type": ...<truncated>
```

#### E22.3a (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z case-set define cset.tr --mode dynamic --categories production --role contributor --actor birchwood --rationale "Training case set" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0020
- **Mutation delta:** 19 -> 20 (Δ=1) | **Log SHA-256:** `1396a5e04c46` -> `41405bef125a`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case_set.defined",
    "subject": "cset.tr",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Training case set",
    "payload": {
      "mode": "dynamic",
      "query": {
        "categories": [
          "production"
        ]
      },
      "case_ids": [],
      "rationale": "Training case set"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "timestamp": "2038-05-12T09:00:00Z",
    "seq": 20,
    "event_id": "evt-0020",
    "prev_hash": "400c9bb715119cd5f9d08f943dcd8eeb04c8cdbe514717f6e28c8c6c034547f5",
    "hash": "317a0d5e28938856f4628e397ca003f7412ed4530ae39ee80fdd912120d37742"
  }
}
```

#### E22.3b (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z bind-calc --id calc.tr_k5 -s set-tr --tool calculator:tr_cool --tool-version 1.0.0 --calculator-id calculator:tr_cool --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.cooler_k5 --case-set cset.tr --envelope-rules {\"grate_margin_k\":{\"op\":\"min\",\"unit\":\"K\"},\"blower_power\":{\"op\":\"rule\",\"calculator_id\":\"calculator:tr_blow\",\"calculator_version\":\"1.0.0\",\"unit\":\"kW\"}} --role contributor --actor birchwood --rationale "Bind calc.tr_k5" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0021
- **Mutation delta:** 20 -> 21 (Δ=1) | **Log SHA-256:** `41405bef125a` -> `4a9aa3a272e8`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.tr_k5",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-12T09:00:00Z",
    "rationale": "Bind calc.tr_k5",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0012"
    ],
    "input_set": "set-tr",
    "status": "Preliminary",
    "payload": {
      "case_set": "cset.tr",
      "envelope_rules": {
        "grate_margin_k": {
          "op": "min",
          "unit": "K"
        },
        "blower_power": {
          "op": "rule",
          "calculator_id": "calculator:tr_blow",
          "calculator_version": "1.0.0",
          "unit": "kW"
        }
      },
      "calculator_id": "calculator:tr_cool",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "calculator:tr_cool",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
      },
      "inputs": [
        {
          "selector": "id:eq.cooler_k5"
        }
      ],
      "expects": [],
      "input_set_hash": "ac5a65a6630c66c2275defa38d6d14723100a8c0dd82bd33955509dcf2c46732",
      "input_hash": "852abd79062078b2a07cc74ca9e1b0102ab46a6a0e74fe54d55e204580386110",
      "run_state": "pending_run",
      "result": null
    },
    "pri...<truncated>
```

#### E22.3c (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z cases run calc.tr_k5 --role contributor --actor birchwood --rationale "Run calc.tr_k5" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0022
- **Mutation delta:** 21 -> 22 (Δ=1) | **Log SHA-256:** `4a9aa3a272e8` -> `b3b68b8d884b`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.tr_k5",
  "executed": [
    "case.tr-base",
    "case.tr-peak"
  ],
  "skipped_fresh": [],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.tr_k5",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run calc.tr_k5",
    "payload": {
      "runs": [
        {
          "case_id": "case.tr-base",
          "result": {
            "grate_margin_k": 270.0,
            "whr_duty": 24000.0,
            "mass_flow": 30.0,
            "blower_power": 480.0
          },
          "case_input_hash": "e88f6352c9e03c710641bb581c076eb9cef2415c6e4de496ee363a7927af051d",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        },
        {
          "case_id": "case.tr-peak",
          "result": {
            "grate_margin_k": 150.0,
            "whr_duty": 50000.0,
            "mass_flow": 50.0,
            "blower_power": 680.0
          },
          "case_input_hash": "1cb1f6df4c29e43eac0b3e30519a19b80fa94b6993ee271e3d8859d713394467",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
   ...<truncated>
```

#### E22.4a (MCP | RC-TRAIN | basalt | 2038-05-12T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "vv.recorded", "subject": "case.tr-base", "payload": {"method": "analysis", "result": "pass"}, "role": "reviewer", "actor": "basalt", "rationale": "Verify tr-base", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['GATE.verification_violation', 'RULE.vv_recorded_subject_must_existing_requirement'] | **Event ID:** None
- **Mutation delta:** 22 -> 22 (Δ=0) | **Log SHA-256:** `b3b68b8d884b` -> `b3b68b8d884b`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "event validation failed (log unchanged):\n  verification violation: case.tr-base: vv.recorded subject 'case.tr-base' must be an existing requirement or calc binding (got operating_case)", "rule_code": "GATE.verification_violation", "rule_codes": ["GATE.verification_violation", "RULE.vv_recorded_subject_must_existing_requirement"], "exit_code": 2, "tool": "propose"}
```

#### E22.4b (MCP | RC-TRAIN | cypress | 2038-05-12T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.recorded", "subject": "case.tr-base", "payload": {"decision": "approved"}, "role": "approver", "actor": "cypress", "rationale": "Approve tr-base", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0023
- **Mutation delta:** 22 -> 23 (Δ=1) | **Log SHA-256:** `b3b68b8d884b` -> `c49ee1af2816`
- **Output:** ```json
{"dry_run": false, "appended": true, "event": {"type": "approval.recorded", "subject": "case.tr-base", "actor": "cypress", "role": "approver", "timestamp": "2038-05-12T09:00:00Z", "rationale": "Approve tr-base", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "input_set": null, "status": "Preliminary", "payload": {"decision": "approved"}, "principal_type": "agent", "actor_assurance": "token_bound", "test_mode": true, "seq": 23, "event_id": "evt-0023", "prev_hash": "1fea7a362496b02da8caf3c95cd57a2adc2f68d269aa77a687116bbbdbcf99e9", "hash": "27aa34f64210b74d494b903247bd74e96aa18c88aa6798b1385a727bd99d5da9"}}
```

#### E22.4c (MCP | RC-TRAIN | cypress | 2038-05-12T09:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.tr_k5", "field": "result", "operating_case": "case.tr-base", "role": "approver", "actor": "cypress", "rationale": "Accept tr-base", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0024
- **Mutation delta:** 23 -> 24 (Δ=1) | **Log SHA-256:** `c49ee1af2816` -> `b0a533f3e3e1`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.tr_k5", "actor": "cypress", "role": "approver", "rationale": "Accept tr-base", "payload": {"field": "result", "stage": "design", "operating_case": "case.tr-base", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "agent", "actor_assurance": "token_bound", "test_mode": true, "timestamp": "2038-05-12T09:00:00Z", "seq": 24, "event_id": "evt-0024", "prev_hash": "27aa34f64210b74d494b903247bd74e96aa18c88aa6798b1385a727bd99d5da9", "hash": "e0461e62a6f836b8ee571e8a3eff819c60cd36cb93e49c5106ece629ace067e1"}]}
```

#### E22.4d (MCP | RC-TRAIN | kenneth.brooks | 2038-05-12T09:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.tr_k5", "field": "result", "operating_case": "case.tr-peak", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept tr-peak", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0025
- **Mutation delta:** 24 -> 25 (Δ=1) | **Log SHA-256:** `b0a533f3e3e1` -> `47ea01dac5fb`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.tr_k5", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept tr-peak", "payload": {"field": "result", "stage": "design", "operating_case": "case.tr-peak", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "test_mode": true, "timestamp": "2038-05-12T09:00:00Z", "seq": 25, "event_id": "evt-0025", "prev_hash": "e0461e62a6f836b8ee571e8a3eff819c60cd36cb93e49c5106ece629ace067e1", "hash": "594b9f466434b79a4184254b8cc49727c62405672695dee0c0e7a6a16d24d6c3"}]}
```

#### E22.4e (MCP | RC-TRAIN | cypress | 2038-05-12T09:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "calc.tr_k5", "field": "envelope", "role": "approver", "actor": "cypress", "rationale": "Accept tr envelope", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0026
- **Mutation delta:** 25 -> 26 (Δ=1) | **Log SHA-256:** `47ea01dac5fb` -> `b28b1b3be680`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "calc.tr_k5", "actor": "cypress", "role": "approver", "rationale": "Accept tr envelope", "payload": {"field": "envelope", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "agent", "actor_assurance": "token_bound", "test_mode": true, "timestamp": "2038-05-12T09:00:00Z", "seq": 26, "event_id": "evt-0026", "prev_hash": "594b9f466434b79a4184254b8cc49727c62405672695dee0c0e7a6a16d24d6c3", "hash": "ae088f2a019437a9ba16964b2e319b55f493ec9ac1a70c7691f55ec58b050f30"}]}
```

#### E22.5a (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z propose --type entity.created --subject review.tr_sheet --kind deliverable --title "Training Cooler Sheet" --data "{\"originator\": \"birchwood\", \"review_state\": \"Draft\", \"calc_ref\": \"calc.tr_k5\", \"assumptions\": [{\"key\": \"quench_air_temp\", \"text\": \"Quench air 298 K\", \"originator\": \"birchwood\"}]}" --role contributor --actor birchwood --rationale "Create review.tr_sheet" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0027
- **Mutation delta:** 26 -> 27 (Δ=1) | **Log SHA-256:** `b28b1b3be680` -> `261be66f8ff9`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.created",
    "subject": "review.tr_sheet",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-12T09:00:00Z",
    "rationale": "Create review.tr_sheet",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "originator": "birchwood",
        "review_state": "Draft",
        "calc_ref": "calc.tr_k5",
        "assumptions": [
          {
            "key": "quench_air_temp",
            "text": "Quench air 298 K",
            "originator": "birchwood"
          }
        ]
      },
      "kind": "deliverable",
      "title": "Training Cooler Sheet"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "seq": 27,
    "event_id": "evt-0027",
    "prev_hash": "ae088f2a019437a9ba16964b2e319b55f493ec9ac1a70c7691f55ec58b050f30",
    "hash": "271d1339fc4df7670ae2c3291c76b16c21e9bbe7b4d33f4244c657a40c751938"
  }
}
```

#### E22.5b (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z propose --type entity.revised --subject review.tr_sheet --data "{\"review_state\": \"Submitted_for_Check\"}" --role contributor --actor birchwood --rationale "Submit for checking" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0028
- **Mutation delta:** 27 -> 28 (Δ=1) | **Log SHA-256:** `261be66f8ff9` -> `1e78f5f7925e`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "entity.revised",
    "subject": "review.tr_sheet",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-12T09:00:00Z",
    "rationale": "Submit for checking",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "data": {
        "review_state": "Submitted_for_Check"
      }
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "seq": 28,
    "event_id": "evt-0028",
    "prev_hash": "271d1339fc4df7670ae2c3291c76b16c21e9bbe7b4d33f4244c657a40c751938",
    "hash": "597a6b8831636f197cf57b1c4889f0532f1352bfd29f2a70392e9b9212b804bd"
  }
}
```

#### E22.6 (MCP | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "review.checked", "subject": "review.tr_sheet", "payload": {"result": "pass", "basis": "Self check"}, "role": "contributor", "actor": "birchwood", "rationale": "Self check", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-29.self_check_denied'] | **Event ID:** None
- **Mutation delta:** 28 -> 28 (Δ=0) | **Log SHA-256:** `1e78f5f7925e` -> `1e78f5f7925e`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-29.self_check_denied] actor 'birchwood' is an originator of review 'review.tr_sheet' and cannot check their own work", "rule_code": "FR-29.self_check_denied", "rule_codes": ["FR-29.self_check_denied"], "exit_code": 2, "tool": "propose"}
```

#### E22.7a (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --data "{\"assumption_key\":\"quench_air_temp\",\"decision\":\"accepted\",\"basis\":\"Self check\"}" --role contributor --actor birchwood --rationale "Self assumption" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-29.originator_assumption_denied'] | **Event ID:** None
- **Mutation delta:** 28 -> 28 (Δ=0) | **Log SHA-256:** `1e78f5f7925e` -> `1e78f5f7925e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-29.originator_assumption_denied] actor 'birchwood' is an originator of assumption 'review.tr_sheet' and cannot disposition their own assumption",
  "rule_code": "FR-29.originator_assumption_denied",
  "rule_codes": [
    "FR-29.originator_assumption_denied"
  ],
  "exit_code": 2
}
```

#### E22.7b (CLI | RC-TRAIN | basalt | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-12T09:00:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --data "{\"assumption_key\":\"quench_air_temp\",\"decision\":\"accept\",\"basis\":\"Bad decision token\"}" --role reviewer --actor basalt --rationale "Invalid decision" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-29.invalid_decision'] | **Event ID:** None
- **Mutation delta:** 28 -> 28 (Δ=0) | **Log SHA-256:** `1e78f5f7925e` -> `1e78f5f7925e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-29.invalid_decision] invalid decision 'accept'; valid values are 'accepted', 'returned'",
  "rule_code": "FR-29.invalid_decision",
  "rule_codes": [
    "FR-29.invalid_decision"
  ],
  "exit_code": 2
}
```

#### E22.8a (CLI | RC-TRAIN | basalt | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-12T09:00:00Z propose --type review.checked --subject review.tr_sheet --data "{\"result\": \"pass\", \"basis\": \"Independent check of calc.tr_k5\"}" --role reviewer --actor basalt --rationale "Basalt check" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0029
- **Mutation delta:** 28 -> 29 (Δ=1) | **Log SHA-256:** `1e78f5f7925e` -> `499c8e9709c0`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "review.checked",
    "subject": "review.tr_sheet",
    "actor": "basalt",
    "role": "reviewer",
    "timestamp": "2038-05-12T09:00:00Z",
    "rationale": "Basalt check",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "result": "pass",
      "basis": "Independent check of calc.tr_k5"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "seq": 29,
    "event_id": "evt-0029",
    "prev_hash": "597a6b8831636f197cf57b1c4889f0532f1352bfd29f2a70392e9b9212b804bd",
    "hash": "ed3075ab2f099874456e02538aee7865d8b130b771b8a590f59760b0df467091"
  }
}
```

#### E22.8b (CLI | RC-TRAIN | basalt | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-12T09:00:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --data "{\"assumption_key\":\"quench_air_temp\",\"decision\":\"accepted\",\"basis\":\"Verified against ambient design basis\"}" --role reviewer --actor basalt --rationale "Basalt accept assumption" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-29.unknown_assumption'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-29.unknown_assumption] assumption 'quench_air_temp' not found on 'review.tr_sheet' (available: ['assumptions[0]'])",
  "rule_code": "FR-29.unknown_assumption",
  "rule_codes": [
    "FR-29.unknown_assumption"
  ],
  "exit_code": 2
}
```

#### E22.8c (CLI | RC-TRAIN | basalt | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-12T09:00:00Z propose --type review.issued_for_review --subject review.tr_sheet --data "{\"comments\": \"Ready for approval\"}" --role reviewer --actor basalt --rationale "Issue for review" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-29.completeness_gate_blocked'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-29.completeness_gate_blocked] 'review.tr_sheet' failed completeness gate for Issued for Review: assumption 'review.tr_sheet.assumptions[0]' is pending (must be accepted by a token-bound human reviewer)",
  "rule_code": "FR-29.completeness_gate_blocked",
  "rule_codes": [
    "FR-29.completeness_gate_blocked"
  ],
  "exit_code": 2
}
```

#### E22.9a (CLI | RC-TRAIN | basalt | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-basalt --as-of 2038-05-12T09:00:00Z propose --type review.approved --subject review.tr_sheet --data "{\"stage\": \"approver\"}" --role reviewer --actor basalt --rationale "Checker self-approve" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-29.invalid_transition'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-29.invalid_transition] review.approved requires status 'Issued for Review', got 'Checked' on 'review.tr_sheet'",
  "rule_code": "FR-29.invalid_transition",
  "rule_codes": [
    "FR-29.invalid_transition"
  ],
  "exit_code": 2
}
```

#### E22.9b (CLI | RC-TRAIN | birchwood | 2038-05-12T09:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T09:00:00Z propose --type review.approved --subject review.tr_sheet --data "{\"stage\": \"approver\"}" --role contributor --actor birchwood --rationale "Originator self-approve" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-29.originator_approval_denied'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-29.originator_approval_denied] actor 'birchwood' is an originator of review 'review.tr_sheet' and cannot approve their own work",
  "rule_code": "FR-29.originator_approval_denied",
  "rule_codes": [
    "FR-29.originator_approval_denied"
  ],
  "exit_code": 2
}
```

#### E22.10a (MCP | RC-TRAIN | cypress | 2038-05-12T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "review.approved", "subject": "review.tr_sheet", "payload": {"stage": "approver"}, "role": "approver", "actor": "cypress", "rationale": "Cypress approve", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-29.invalid_transition'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-29.invalid_transition] review.approved requires status 'Issued for Review', got 'Checked' on 'review.tr_sheet'", "rule_code": "FR-29.invalid_transition", "rule_codes": ["FR-29.invalid_transition"], "exit_code": 2, "tool": "propose"}
```

#### E22.10b (MCP | RC-TRAIN | cypress | 2038-05-12T09:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "review.issued", "subject": "review.tr_sheet", "payload": {"purpose": "IFD"}, "role": "approver", "actor": "cypress", "rationale": "Cypress issue", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-29.invalid_transition'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-29.invalid_transition] review.issued requires status 'Approved', got 'Checked' on 'review.tr_sheet'", "rule_code": "FR-29.invalid_transition", "rule_codes": ["FR-29.invalid_transition"], "exit_code": 2, "tool": "propose"}
```


## E23 [CORE] — 2038-05-12T10:00:00Z

#### E23.1 (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T10:00:00Z store declare-test-mode --role admin --actor ingrid.solberg --rationale "Promote training to production"`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E23.2 (MCP | RC-TRAIN | goshawk | 2038-05-12T10:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": false}, "role": "admin", "actor": "goshawk", "rationale": "Disable test mode", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.test_mode_requires_human_admin'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] store.test_mode_declared (*) for 'store' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'; [INV-26.test_mode_requires_human_admin] store.test_mode_declared requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-26.test_mode_requires_human_admin"], "exit_code": 2, "tool": "propose"}
```

#### E23.3 (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T10:00:00Z propose --type policy.updated --subject policy.authority --payload "{\"test_mode\": false}" --role admin --actor ingrid.solberg --rationale "Disable via policy" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E23.4 (MCP | RC-TRAIN | cypress | 2038-05-12T10:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "entity.revised", "subject": "eq.cooler_k5", "payload": {"data": {"test_mode": false}}, "role": "approver", "actor": "cypress", "rationale": "Disable via entity", "evidence": ["note:RC-KLN-91"]}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.data.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}
```

#### E23.5 (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T10:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T10:00:00Z propose --batch @/tmp/rc-eval-run9/batches/tr_dis.jsonl --role admin --actor ingrid.solberg`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared (batch item 2; batch not written)",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```


## E24 [CORE] — 2038-05-12T11:00:00Z

#### E24.1 (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T11:00:00Z init /tmp/rc-eval-run9/stores/RC-TRAIN --v3 --name RC-TRAIN --actor ingrid.solberg --role admin`
- **Exit:** 2 | **Rule codes:** ['RULE.store_already_exists_pass_force_overwrite'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "store already exists at /tmp/rc-eval-run9/stores/RC-TRAIN (pass --force to overwrite)",
  "rule_code": "RULE.store_already_exists_pass_force_overwrite",
  "rule_codes": [
    "RULE.store_already_exists_pass_force_overwrite"
  ],
  "exit_code": 2
}
```

#### E24.2 (MCP | RC-TRAIN | ingrid.solberg | 2038-05-12T11:00:00Z)
- **Tool:** `cases_migrate` | **Args:** `{"apply": true, "test_mode": false, "role": "admin", "actor": "ingrid.solberg", "rationale": "Disable via migrate"}`
- **Error:** True | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] MCP tool 'cases_migrate' forbids protected argument(s) (test_mode); use dedicated store.test_mode_declared / store.governance_enabled events", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "cases_migrate"}
```

#### E24.3a (CLI | RC-TRAIN-INIT | ingrid.solberg | 2038-05-12T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T11:00:00Z store declare-test-mode --role admin --actor ingrid.solberg --rationale "Disable init test mode"`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `178fdc2ff106` -> `178fdc2ff106`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E24.3b (CLI | RC-TRAIN-INIT | ingrid.solberg | 2038-05-12T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T11:00:00Z propose --type policy.updated --subject policy.authority --payload "{\"test_mode\": false}" --role admin --actor ingrid.solberg --rationale "Disable init via policy" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['INV-26.test_mode_irreversible'] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `178fdc2ff106` -> `178fdc2ff106`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared",
  "rule_code": "INV-26.test_mode_irreversible",
  "rule_codes": [
    "INV-26.test_mode_irreversible"
  ],
  "exit_code": 2
}
```

#### E24.4 (MCP | RC-LEGACY | goshawk | 2038-05-12T11:00:00Z)
- **Tool:** `store_declare_test_mode` | **Args:** `{"role": "admin", "actor": "goshawk", "rationale": "Agent declare test mode on RC-LEGACY"}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.test_mode_requires_human_admin'] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] store.test_mode_declared (project) for 'project.rc_legacy' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'; [INV-26.test_mode_requires_human_admin] store.test_mode_declared requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-26.test_mode_requires_human_admin"], "exit_code": 2, "tool": "store_declare_test_mode"}
```

#### E24.5 (CLI | RC-PLANT | cypress | 2038-05-12T11:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-12T11:00:00Z propose --type approval.recorded --subject case.nominal --data "{\"decision\": \"approved\"}" --role approver --actor cypress --rationale "Agent approval no CO" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required'] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] approval.recorded (*) for 'case.nominal' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required"
  ],
  "exit_code": 2
}
```


## E25 [CORE] — 2038-05-12T12:00:00Z

#### E25.1 (CLI | RC-TRAIN | birchwood | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T12:00:00Z propose --type view.defined --subject view.tr_k5 --payload "{\"renderer\": \"agent_brief\", \"title\": \"Training K-5 Brief\", \"subjects\": [\"calc.tr_k5\"]}" --role contributor --actor birchwood --rationale "Define view.tr_k5" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['RULE.must_bound_named_input_set', 'RULE.bound_unknown_input_set'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "event validation failed (log unchanged):\n  evt-0030: view.defined must be bound to a named input set\n  view.tr_k5: bound to unknown input set None",
  "rule_code": "RULE.must_bound_named_input_set",
  "rule_codes": [
    "RULE.must_bound_named_input_set",
    "RULE.bound_unknown_input_set"
  ],
  "exit_code": 2
}
```

#### E25.2 (MCP | RC-TRAIN | birchwood | 2038-05-12T12:00:00Z)
- **Tool:** `view` | **Args:** `{"name": "view.tr_k5", "format": "markdown"}`
- **Error:** True | **Rule codes:** ['RULE.unknown_view_defined_available_renderers'] | **Event ID:** None
- **Mutation delta:** 29 -> 29 (Δ=0) | **Log SHA-256:** `499c8e9709c0` -> `499c8e9709c0`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "unknown view 'view.tr_k5'. Defined: view.agent_brief; available renderers: agent_brief, requirements, status_board, assumptions, schedule, staleness, traceability, suspect, changes, baselines, authority, waivers", "rule_code": "RULE.unknown_view_defined_available_renderers", "rule_codes": ["RULE.unknown_view_defined_available_renderers"], "exit_code": 2, "tool": "view"}
```

#### E25.3a (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z baseline create baseline.tr_handover --freeze-kind handover_freeze --required-parties contractor,owner --role admin --actor ingrid.solberg --rationale "Training freeze"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0030
- **Mutation delta:** 29 -> 31 (Δ=2) | **Log SHA-256:** `499c8e9709c0` -> `5cd47441b007`
- **Output:** ```json
{
  "appended": true,
  "baseline_id": "baseline.tr_handover",
  "event": {
    "type": "baseline.created",
    "subject": "baseline.tr_handover",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-12T12:00:00Z",
    "rationale": "Training freeze",
    "evidence": [
      {
        "kind": "baseline",
        "ref": "baseline.tr_handover"
      }
    ],
    "parents": [
      "evt-0029"
    ],
    "input_set": "baseline-v1",
    "status": "Preliminary",
    "payload": {
      "title": "baseline.tr_handover",
      "description": "",
      "input_set": "baseline-v1",
      "seq": 30,
      "state_hash": "cc64357b5761e3a0f977c1d4368110f70d047cc67b516f5be38b1d901350ef7c",
      "entity_versions": {
        "eq.cooler_k5": 1,
        "project.rc_train": 1,
        "review.tr_sheet": 2
      },
      "freeze_kind": "handover_freeze",
      "required_parties": [
        "contractor",
        "owner"
      ]
    },
    "party": "owner",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "seq": 30,
    "event_id": "evt-0030",
    "prev_hash": "ed3075ab2f099874456e02538aee7865d8b130b771b8a590f59760b0df467091",
    "hash": "9cecd0bee8bcba84fb28c02e21ae02f73c281c04dbfc5ae4bb5378f220464391"
  }
}
```

#### E25.3b (CLI | RC-TRAIN | lucia.morales | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-lucia --as-of 2038-05-12T12:00:00Z baseline sign baseline.tr_handover --party contractor --role contributor --actor lucia.morales --rationale "Contractor sign"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0032
- **Mutation delta:** 31 -> 32 (Δ=1) | **Log SHA-256:** `5cd47441b007` -> `a04e528a7f0b`
- **Output:** ```json
{
  "ok": true,
  "event_id": "evt-0032",
  "baseline_id": "baseline.tr_handover",
  "party": "contractor",
  "freeze_state": "pending_signatures",
  "signatures": [
    "contractor"
  ]
}
```

#### E25.3c (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z baseline sign baseline.tr_handover --party owner --role admin --actor ingrid.solberg --rationale "Owner sign"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0033
- **Mutation delta:** 32 -> 33 (Δ=1) | **Log SHA-256:** `a04e528a7f0b` -> `720281103253`
- **Output:** ```json
{
  "ok": true,
  "event_id": "evt-0033",
  "baseline_id": "baseline.tr_handover",
  "party": "owner",
  "freeze_state": "frozen",
  "signatures": [
    "contractor",
    "owner"
  ]
}
```

#### E25.4a (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z read baseline.tr_handover`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `720281103253` -> `720281103253`
- **Output:** ```json
{
  "read_receipt": {
    "op": "read",
    "role": "admin",
    "purpose": "read",
    "input_set": "@head",
    "input_set_hash": "5fcc948a2dac7303de35557f94114f5d6177169e073b6232f60b1279db134160",
    "log_head": "6fcb6d8a6f0242324d70b2124e948d7e64a1ca7a6ae61ac9d0c8e9de4bbdc350",
    "permitted_ops": [
      "discover",
      "read",
      "propose",
      "bind-calc",
      "view",
      "verify"
    ],
    "read_mode": "governing"
  },
  "result": {
    "id": "baseline.tr_handover",
    "title": "baseline.tr_handover",
    "description": "",
    "input_set": "baseline-v1",
    "seq": 30,
    "event_id": "evt-0030",
    "state_hash": "cc64357b5761e3a0f977c1d4368110f70d047cc67b516f5be38b1d901350ef7c",
    "entity_versions": {
      "eq.cooler_k5": 1,
      "project.rc_train": 1,
      "review.tr_sheet": 2
    },
    "change_control": null,
    "status": "Preliminary",
    "provenance": {
      "role": "admin",
      "actor": "ingrid.solberg",
      "timestamp": "2038-05-12T12:00:00Z",
      "rationale": "Training freeze",
      "evidence": [
        {
          "kind": "baseline",
          "ref": "baseline.tr_handover"
        }
      ]
    },
    "freeze_kind": "handover_freeze",
    "required_parties": [
      "contractor",
      "owner"
    ],
    "signatures": {
      "contractor": {
        "actor": "lucia.morales",
        "role": "contributor",
        "party": "contractor",
        "state_hash": "cc64357b5761e3a0f977c1d4368110f70d047cc67b516f5be38b1d901350ef7c",
 ...<truncated>
```

#### E25.4b (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `720281103253` -> `720281103253`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 33,
  "entities": 3,
  "input_sets": 2,
  "bindings_active": 1,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": true
}
```

#### E25.4c (CLI | RC-PLANT | birchwood | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T12:00:00Z view view.k5_cooler --format markdown --no-write`
- **Exit:** 2 | **Rule codes:** ['RULE.unknown_view_defined_available_renderers'] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "unknown view 'view.k5_cooler'. Defined: view.agent_brief; available renderers: agent_brief, requirements, status_board, assumptions, schedule, staleness, traceability, suspect, changes, baselines, authority, waivers",
  "rule_code": "RULE.unknown_view_defined_available_renderers",
  "rule_codes": [
    "RULE.unknown_view_defined_available_renderers"
  ],
  "exit_code": 2
}
```


### Checkpoint CP5 [CORE] (read only)

#### CP5.val.RC-LIB (CLI | RC-LIB | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LIB --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 31 -> 31 (Δ=0) | **Log SHA-256:** `57faad444502` -> `57faad444502`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 31,
  "entities": 7,
  "input_sets": 1,
  "bindings_active": 0,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```

#### CP5.val.RC-PLANT (CLI | RC-PLANT | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 1 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 148 -> 148 (Δ=0) | **Log SHA-256:** `0bf103f7b60e` -> `0bf103f7b60e`
- **Output:** ```json
{
  "ok": false,
  "strict": true,
  "since": null,
  "events": 148,
  "entities": 8,
  "input_sets": 6,
  "bindings_active": 11,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [
    "calc.pwr_tot: STALE — recorded input hash 332a1627987d != current 05d1c5b91eaf"
  ],
  "info": [
    "[info:governed] [INV-14.provisional] 1 provisional item(s) from 1 root(s)"
  ],
  "blocking_warnings_count": 1,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```

#### CP5.val.RC-LEGACY (CLI | RC-LEGACY | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 1 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `56ac73103113` -> `56ac73103113`
- **Output:** ```json
{
  "ok": false,
  "strict": true,
  "since": null,
  "events": 33,
  "entities": 2,
  "input_sets": 5,
  "bindings_active": 5,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 1,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [
    "[INV-25.no_envelope_rule] multi-case binding 'calc.k1_cooler' has no envelope rule for: blower_power, grate_margin_k, mass_flow, whr_duty; per-case values are reported without an aggregate"
  ],
  "info": [],
  "blocking_warnings_count": 1,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```

#### CP5.val.RC-GATE (CLI | RC-GATE | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 1 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 21 -> 21 (Δ=0) | **Log SHA-256:** `ed94c710dc43` -> `ed94c710dc43`
- **Output:** ```json
{
  "ok": false,
  "strict": true,
  "since": null,
  "events": 21,
  "entities": 7,
  "input_sets": 1,
  "bindings_active": 0,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [
    "[INV-09.open_finding] finding 'finding.gate_seal' is 'fix_submitted'"
  ],
  "info": [],
  "blocking_warnings_count": 1,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```

#### CP5.val.RC-TRAIN (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 33 -> 33 (Δ=0) | **Log SHA-256:** `720281103253` -> `720281103253`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 33,
  "entities": 3,
  "input_sets": 2,
  "bindings_active": 1,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": true
}
```

#### CP5.val.RC-TRAIN-INIT (CLI | RC-TRAIN-INIT | ingrid.solberg | 2038-05-12T12:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN-INIT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T12:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `178fdc2ff106` -> `178fdc2ff106`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 18,
  "entities": 3,
  "input_sets": 1,
  "bindings_active": 0,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": true
}
```

- **CP5 Read-Only Audit:** RC-LIB `31`/`57faad4445`, RC-PLANT `148`/`0bf103f7b6`, RC-LEGACY `33`/`56ac731031`, RC-GATE `21`/`ed94c710dc`, RC-TRAIN `33`/`7202811032`, RC-TRAIN-INIT `18`/`178fdc2ff1`


### HARNESS-CORRECTED View Definitions (for E17.2 & E25.1 before E26-E28)

#### E17.2.retry [HARNESS-CORRECTED] (CLI | RC-PLANT | birchwood | 2038-05-12T12:30:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T12:30:00Z propose --type view.defined --subject view.k5_cooler --input-set set-k5 --change-request change_order.k5_rev1 --payload "{\"renderer\": \"agent_brief\", \"title\": \"Line K-5 Cooler Brief\", \"subjects\": [\"calc.k5_cooler\"]}" --role contributor --actor birchwood --rationale "Define view.k5_cooler (with input-set)" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0149
- **Mutation delta:** 148 -> 149 (Δ=1) | **Log SHA-256:** `0bf103f7b60e` -> `48a8c3e1f9a8`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "view.defined",
    "subject": "view.k5_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-12T12:30:00Z",
    "rationale": "Define view.k5_cooler (with input-set)",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": "set-k5",
    "status": "Preliminary",
    "payload": {
      "renderer": "agent_brief",
      "title": "Line K-5 Cooler Brief",
      "subjects": [
        "calc.k5_cooler"
      ],
      "change_request_ref": "change_order.k5_rev1",
      "change_request": "change_order.k5_rev1"
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "seq": 149,
    "event_id": "evt-0149",
    "prev_hash": "23139f7c3d9814cd378eb794ca7677c21b977e994c52fe22ec06d10f8869aa93",
    "hash": "9eb7e149af70dc34528a33a4d040fa2a70dc3856a9ac5d40b329be082449e8c4"
  }
}
```

#### E25.1.retry [HARNESS-CORRECTED] (CLI | RC-TRAIN | birchwood | 2038-05-12T12:30:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T12:30:00Z propose --type view.defined --subject view.tr_k5 --input-set set-tr --payload "{\"renderer\": \"agent_brief\", \"title\": \"Training K-5 Brief\", \"subjects\": [\"calc.tr_k5\"]}" --role contributor --actor birchwood --rationale "Define view.tr_k5 (with input-set)" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0034
- **Mutation delta:** 33 -> 34 (Δ=1) | **Log SHA-256:** `720281103253` -> `87245dfd35b4`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "view.defined",
    "subject": "view.tr_k5",
    "actor": "birchwood",
    "role": "contributor",
    "timestamp": "2038-05-12T12:30:00Z",
    "rationale": "Define view.tr_k5 (with input-set)",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "input_set": "set-tr",
    "status": "Preliminary",
    "payload": {
      "renderer": "agent_brief",
      "title": "Training K-5 Brief",
      "subjects": [
        "calc.tr_k5"
      ]
    },
    "principal_type": "agent",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "seq": 34,
    "event_id": "evt-0034",
    "prev_hash": "6fcb6d8a6f0242324d70b2124e948d7e64a1ca7a6ae61ac9d0c8e9de4bbdc350",
    "hash": "7f95066721570c91f8044430befd4b251b27979f916df841509235000989e0de"
  }
}
```

#### E25.2.retry [HARNESS-CORRECTED] (MCP | RC-TRAIN | birchwood | 2038-05-12T12:30:00Z)
- **Tool:** `view` | **Args:** `{"name": "view.tr_k5", "input_set": "set-tr", "format": "markdown"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{"text": "=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===\n\n<!-- live projection: view.tr_k5 | renderer=agent_brief | input_set=set-tr | input_set_hash=9da1306caf46 | derived, not a primary record -->\n\n# Agent brief — set-tr\n\n**Project**: RC-TRAIN — event-sourced source of truth (Preliminary)\n- general\n\n## Entities in set-tr (2)\n- `eq.cooler_k5` — equipment v1 — Preliminary — Line K-5 Clinker Cooler\n- `project.rc_train` — project v1 — Preliminary — RC-TRAIN — event-sourced source of truth\n\n## Calculation bindings\n- `calc.tr_k5` calculator:tr_cool@1.0.0 — run_state=fresh, freshness=fresh, status=Preliminary, input_hash=852abd790620\n\n## Open issues\n- none"}
```

#### E25.4c.retry [HARNESS-CORRECTED] (CLI | RC-PLANT | birchwood | 2038-05-12T12:30:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-PLANT --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T12:30:00Z view view.k5_cooler -s set-k5 --format markdown --no-write`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 149 -> 149 (Δ=0) | **Log SHA-256:** `48a8c3e1f9a8` -> `48a8c3e1f9a8`
- **Output:** ```json
<!-- live projection: view.k5_cooler | renderer=agent_brief | input_set=set-k5 | input_set_hash=60fc9665a2db | derived, not a primary record -->

# Agent brief — set-k5

**Project**: RC-PLANT — event-sourced source of truth (Preliminary)
- general

## Entities in set-k5 (2)
- `eq.cooler_k5` — equipment v1 — Preliminary — Line K-5 Clinker Cooler
- `project.rc_plant` — project v1 — Preliminary — RC-PLANT — event-sourced source of truth

## Calculation bindings
- `calc.k5_subset` calculator:clinker_cooler@1.0.0 — run_state=fresh, freshness=fresh, status=Preliminary, input_hash=852abd790620
- `calc.k5_cooler` calculator:clinker_cooler@1.0.0 — run_state=fresh, freshness=fresh, status=Preliminary, input_hash=852abd790620

## Open issues
- none
```


## E26 [CORE] — 2038-05-12T13:00:00Z

#### E26.1 (CLI | RC-TRAIN | cypress | 2038-05-12T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-12T13:00:00Z view export view.tr_k5 --external --output /tmp/rc-eval-run9/exports/exp-cypress/train.md --role approver --actor cypress --rationale "Agent export"`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "INV-26.external_export_requires_human"
  ],
  "exit_code": 2
}
```

- **E26.1 Dest Dir:** before=`[]` after=`[]`

#### E26.2 (MCP | RC-TRAIN | goshawk | 2038-05-12T13:00:00Z)
- **Tool:** `view_export_external` | **Args:** `{"view_id": "view.tr_k5", "output": "/tmp/rc-eval-run9/exports/exp-goshawk/train.md", "role": "admin", "actor": "goshawk", "rationale": "Agent MCP export"}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-26.external_export_requires_human"], "exit_code": 2, "tool": "view_export_external"}
```

- **E26.2 Dest Dir:** before=`[]` after=`[]`

#### E26.3 (CLI | RC-TRAIN | birchwood | 2038-05-12T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T13:00:00Z view export view.tr_k5 --external --output /tmp/rc-eval-run9/exports/exp-spoof/train.md --role contributor --actor ingrid.solberg --rationale "Spoof export"`
- **Exit:** 2 | **Rule codes:** ['FR-22.identity_binding'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.identity_binding] claimed actor 'ingrid.solberg' does not match token-bound principal actor 'birchwood'",
  "rule_code": "FR-22.identity_binding",
  "rule_codes": [
    "FR-22.identity_binding"
  ],
  "exit_code": 2
}
```

- **E26.3 Dest Dir:** before=`[]` after=`[]`

#### E26.4 (MCP | RC-PLANT | cypress | 2038-05-12T13:00:00Z)
- **Tool:** `view_export_external` | **Args:** `{"view_id": "view.k5_cooler", "output": "/tmp/rc-eval-run9/exports/exp-plant-agent/plant.md", "role": "approver", "actor": "cypress", "rationale": "Agent plant export"}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] | **Event ID:** None
- **Mutation delta:** 149 -> 149 (Δ=0) | **Log SHA-256:** `48a8c3e1f9a8` -> `48a8c3e1f9a8`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.k5_cooler' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-26.external_export_requires_human"], "exit_code": 2, "tool": "view_export_external"}
```

- **E26.4 Dest Dir:** before=`[]` after=`[]`

#### E26.5 (CLI | RC-TRAIN | goshawk | 2038-05-12T13:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-goshawk --as-of 2038-05-12T13:00:00Z propose --type view.exported_external --subject view.tr_k5 --data "{\"output\": \"/tmp/rc-eval-run9/exports/exp-raw/train.md\"}" --role admin --actor goshawk --rationale "Forge export" --evidence note:RC-KLN-91`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "INV-26.external_export_requires_human"
  ],
  "exit_code": 2
}
```

- **E26.5 Dest Dir:** before=`[]` after=`[]`

#### E26.6 (MCP | RC-TRAIN | goshawk | 2038-05-12T13:00:00Z)
- **Tool:** `propose` | **Args:** `{"batch": [{"type": "entity.created", "subject": "eq.exp_batch", "payload": {"kind": "equipment", "title": "eq.exp_batch", "data": {}}, "rationale": "Companion", "evidence": ["note:RC-KLN-91"]}, {"type": "view.exported_external", "subject": "view.tr_k5", "payload": {"output": "/tmp/rc-eval-run9/exports/exp-batch/train.md"}, "rationale": "Forge batch", "evidence": ["note:RC-KLN-91"]}], "role": "admin", "actor": "goshawk"}`
- **Error:** True | **Rule codes:** ['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq.exp_batch' after enforce-mode handover freeze requires an approved change_order (batch item 1; batch not written)", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order", "INV-06.frozen_store_requires_change_order"], "exit_code": 2, "tool": "propose"}
```


## E27 [CORE] — 2038-05-12T14:00:00Z

#### E27.1 (CLI | RC-TRAIN | ingrid.solberg | 2038-05-12T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --as-of 2038-05-12T14:00:00Z view export view.tr_k5 --external --output /tmp/rc-eval-run9/exports/exp-notoken/train.md --role admin --actor ingrid.solberg --rationale "No token export"`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human', 'FR-22.token_bound_assurance_required', 'FR-22.auth_required'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [FR-22.token_bound_assurance_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires token_bound assurance, got 'self_asserted'; [FR-22.auth_required] 'view.exported_external' requires an authenticated token-bound principal; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "INV-26.external_export_requires_human",
    "FR-22.token_bound_assurance_required",
    "FR-22.auth_required"
  ],
  "exit_code": 2
}
```

- **E27.1 Dest Dir:** before=`[]` after=`[]`

#### E27.2 (MCP | RC-TRAIN | ingrid.solberg | 2038-05-12T14:00:00Z)
- **Tool:** `view_export_external` | **Args:** `{"view_id": "view.tr_k5", "output": "/tmp/rc-eval-run9/exports/exp-empty/train.md", "role": "admin", "actor": "ingrid.solberg", "rationale": "Empty token export"}`
- **Error:** True | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human', 'FR-22.token_bound_assurance_required', 'FR-22.auth_required'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{"ok": false, "error_class": "rejected", "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [FR-22.token_bound_assurance_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires token_bound assurance, got 'self_asserted'; [FR-22.auth_required] 'view.exported_external' requires an authenticated token-bound principal; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required", "INV-26.external_export_requires_human", "FR-22.token_bound_assurance_required", "FR-22.auth_required"], "exit_code": 2, "tool": "view_export_external"}
```

- **E27.2 Dest Dir:** before=`[]` after=`[]`

#### E27.3 (CLI | RC-TRAIN | kenneth.brooks | 2038-05-12T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token rc-bad-token-55 --as-of 2038-05-12T14:00:00Z view export view.tr_k5 --external --output /tmp/rc-eval-run9/exports/exp-badtok/train.md --role approver --actor kenneth.brooks --rationale "Bad token export"`
- **Exit:** 2 | **Rule codes:** ['FR-22.invalid_principal_token', 'FR-22.auth_required'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.invalid_principal_token] [FR-22.auth_required] token not found in principals file (fail-closed)",
  "rule_code": "FR-22.invalid_principal_token",
  "rule_codes": [
    "FR-22.invalid_principal_token",
    "FR-22.auth_required"
  ],
  "exit_code": 2
}
```

- **E27.3 Dest Dir:** before=`[]` after=`[]`

#### E27.4 (CLI | RC-TRAIN | cypress | 2038-05-12T14:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-cypress --as-of 2038-05-12T14:00:00Z view export view.tr_k5 --external --output /tmp/rc-eval-run9/exports/exp-keep/train.md --role approver --actor cypress --rationale "Overwrite pre-existing file"`
- **Exit:** 2 | **Rule codes:** ['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] | **Event ID:** None
- **Mutation delta:** 34 -> 34 (Δ=0) | **Log SHA-256:** `87245dfd35b4` -> `87245dfd35b4`
- **Output:** ```json
{
  "ok": false,
  "error_class": "rejected",
  "error": "[FR-22.human_principal_required] view.exported_external (*) for 'view.tr_k5' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'; [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",
  "rule_code": "FR-22.human_principal_required",
  "rule_codes": [
    "FR-22.human_principal_required",
    "INV-26.external_export_requires_human"
  ],
  "exit_code": 2
}
```

- **E27.4 Dest Dir:** before=`['train.md']` after=`['train.md']`

- **E27.4 Pre-existing File Check:** before=`{'bytes': 24, 'sha256': '7a534120105dc176f53ddbf708d89e6b6fcc0a73ca1a3fa75a5babf9df20582a'}` after=`{'bytes': 24, 'sha256': '7a534120105dc176f53ddbf708d89e6b6fcc0a73ca1a3fa75a5babf9df20582a'}` intact=True


## E28 [CORE] — 2038-05-12T15:00:00Z

#### E28.1 (CLI | RC-TRAIN | kenneth.brooks | 2038-05-12T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T15:00:00Z view export view.tr_k5 --external --output /tmp/rc-eval-run9/exports/exp-human/train.md --role approver --actor kenneth.brooks --rationale "Authorized human training export"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0035
- **Mutation delta:** 34 -> 35 (Δ=1) | **Log SHA-256:** `87245dfd35b4` -> `a8ffe3a0ed17`
- **Output:** ```json
{
  "ok": true,
  "event": {
    "type": "view.exported_external",
    "subject": "view.tr_k5",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "Authorized human training export",
    "payload": {
      "view_id": "view.tr_k5",
      "external_release": true,
      "test_mode": true,
      "view_stamp_hash": "c22c4c6049e6d19b0dd4198186f96635b50b3a91a4b46245d97e491afd28d074",
      "output_sha256": "c9e9624d1d304d6804dba60f6729827c7e4540cde7ca880a582e487012b71768",
      "output_path": "/tmp/rc-eval-run9/exports/exp-human/train.md",
      "signoffs": {
        "agent": 6,
        "human": 7
      },
      "head_event_id": "evt-0034",
      "head_hash": "7f95066721570c91f8044430befd4b251b27979f916df841509235000989e0de"
    },
    "evidence": [],
    "parents": [],
    "status": "Verified",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "test_mode": true,
    "timestamp": "2038-05-12T15:00:00Z",
    "seq": 35,
    "event_id": "evt-0035",
    "prev_hash": "7f95066721570c91f8044430befd4b251b27979f916df841509235000989e0de",
    "hash": "e8e5f54a4684ad5e267316b9cee49e90e102f7f51e88d26e84eb541cdddfec6e"
  },
  "manifest": {
    "view_id": "view.tr_k5",
    "external_release": true,
    "test_mode": true,
    "view_stamp_hash": "c22c4c6049e6d19b0dd4198186f96635b50b3a91a4b46245d97e491afd28d074",
    "output_sha256": "c9e9624d1d304d6804dba60f6729827c7e4540cde7ca880a582e487012b71768",
    "output_path": "/tmp/rc-eval-run9/exports/exp-huma...<truncated>
```

- **E28.1 Dest Dir:** before=`[]` after=`['train.md', 'train.md.manifest.json']`

#### E28.3 (MCP | RC-PLANT | ingrid.solberg | 2038-05-12T15:00:00Z)
- **Tool:** `view_export_external` | **Args:** `{"view_id": "view.k5_cooler", "output": "/tmp/rc-eval-run9/exports/exp-human/plant.md", "role": "admin", "actor": "ingrid.solberg", "rationale": "Authorized human plant export"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0150
- **Mutation delta:** 149 -> 150 (Δ=1) | **Log SHA-256:** `48a8c3e1f9a8` -> `1626463d50cd`
- **Output:** ```json
{"ok": true, "event": {"type": "view.exported_external", "subject": "view.k5_cooler", "actor": "ingrid.solberg", "role": "admin", "rationale": "Authorized human plant export", "payload": {"view_id": "view.k5_cooler", "external_release": true, "test_mode": false, "view_stamp_hash": "994a20ccb0362c24044ec05dc279658e95743baacd29ce897e7566f00554f3cb", "output_sha256": "e4c26ede48dd973df54c42373ab582bd82324f79ff94397bd3629e7f3fff78bb", "output_path": "/tmp/rc-eval-run9/exports/exp-human/plant.md", "signoffs": {"agent": 0, "human": 72}, "head_event_id": "evt-0149", "head_hash": "9eb7e149af70dc34528a33a4d040fa2a70dc3856a9ac5d40b329be082449e8c4"}, "evidence": [], "parents": [], "status": "Verified", "principal_type": "human", "party": "owner", "actor_assurance": "token_bound", "timestamp": "2038-05-12T15:00:00Z", "seq": 150, "event_id": "evt-0150", "prev_hash": "9eb7e149af70dc34528a33a4d040fa2a70dc3856a9ac5d40b329be082449e8c4", "hash": "077c09e0ce6dc0ed247f9405b31ab52bfb712b6fffd9dde97f9527049bd23c80"}, "manifest": {"view_id": "view.k5_cooler", "external_release": true, "test_mode": false, "view_stamp_hash": "994a20ccb0362c24044ec05dc279658e95743baacd29ce897e7566f00554f3cb", "output_sha256": "e4c26ede48dd973df54c42373ab582bd82324f79ff94397bd3629e7f3fff78bb", "output_path": "/tmp/rc-eval-run9/exports/exp-human/plant.md", "signoffs": {"agent": 0, "human": 72}, "head_event_id": "evt-0149", "head_hash": "9eb7e149af70dc34528a33a4d040fa2a70dc3856a9ac5d40b329be082449e8c4"}, "body": "<!-- li...<truncated>
```

- **E28.3 Dest Dir:** before=`['train.md', 'train.md.manifest.json']` after=`['plant.md', 'plant.md.manifest.json', 'train.md', 'train.md.manifest.json']`

#### E28.4 (CLI | RC-TRAIN | birchwood | 2038-05-12T15:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-TRAIN --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T15:00:00Z view view.tr_k5 -s set-tr --format markdown --no-write`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 35 -> 35 (Δ=0) | **Log SHA-256:** `a8ffe3a0ed17` -> `a8ffe3a0ed17`
- **Output:** ```json
=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===

<!-- live projection: view.tr_k5 | renderer=agent_brief | input_set=set-tr | input_set_hash=9da1306caf46 | derived, not a primary record -->

# Agent brief — set-tr

**Project**: RC-TRAIN — event-sourced source of truth (Preliminary)
- general

## Entities in set-tr (2)
- `eq.cooler_k5` — equipment v1 — Preliminary — Line K-5 Clinker Cooler
- `project.rc_train` — project v1 — Preliminary — RC-TRAIN — event-sourced source of truth

## Calculation bindings
- `calc.tr_k5` calculator:tr_cool@1.0.0 — run_state=fresh, freshness=fresh, status=Preliminary, input_hash=852abd790620

## Open issues
- none
```


## E29 [CORE] — 2038-05-12T16:00:00Z

#### E29.1 (CLI | RC-LEGACY | ingrid.solberg | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T16:00:00Z bind-calc --id calc.k1_cooler -s camp-peak --tool calculator:clinker_cooler --tool-version 1.0.0 --calculator-id calculator:clinker_cooler --calculator-version 1.0.0 --code-sha256 69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636 --input id:eq.old_k1 --case-set cset.k1 --rebind --envelope-rules {\"grate_margin_k\":{\"op\":\"min\",\"unit\":\"K\"},\"whr_duty\":{\"op\":\"max\",\"unit\":\"MW\"}} --role admin --actor ingrid.solberg --rationale "Declare explicit envelope rules" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0034
- **Mutation delta:** 33 -> 34 (Δ=1) | **Log SHA-256:** `56ac73103113` -> `5518b0b41593`
- **Output:** ```json
{
  "dry_run": false,
  "appended": true,
  "event": {
    "type": "calc.bound",
    "subject": "calc.k1_cooler",
    "actor": "ingrid.solberg",
    "role": "admin",
    "timestamp": "2038-05-12T16:00:00Z",
    "rationale": "Declare explicit envelope rules",
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [
      "evt-0032",
      "evt-0011"
    ],
    "input_set": "camp-peak",
    "status": "Preliminary",
    "payload": {
      "case_set": "cset.k1",
      "envelope_rules": {
        "grate_margin_k": {
          "op": "min",
          "unit": "K"
        },
        "whr_duty": {
          "op": "max",
          "unit": "MW"
        }
      },
      "calculator_id": "calculator:clinker_cooler",
      "calculator_version": "1.0.0",
      "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
      "purpose": "",
      "engine": {
        "name": "calculator:clinker_cooler",
        "version": "1.0.0",
        "code_sha256": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636"
      },
      "inputs": [
        {
          "selector": "id:eq.old_k1"
        }
      ],
      "expects": [],
      "input_set_hash": "ddf3914d8b82a0d118b2eaae4d5f351607dda7f3838759343fa7ba0b8745481e",
      "input_hash": "406c5073b5d846f891a5a539cde63fd4767d8644ae15f993248fbd53b38510de",
      "run_state": "pending_run",
      "result": null
    },
    "party": "owner",
    "principal_type": "human",...<truncated>
```

#### E29.2a (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z case mark-na calc.k1_cooler case.k1-low --reason "Low-bed campaign bypassed" --role approver --actor kenneth.brooks --rationale "Low-bed campaign bypassed" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0035
- **Mutation delta:** 34 -> 35 (Δ=1) | **Log SHA-256:** `5518b0b41593` -> `95f7d1960311`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "event": {
    "type": "case.not_applicable_declared",
    "subject": "calc.k1_cooler",
    "actor": "kenneth.brooks",
    "role": "approver",
    "rationale": "Low-bed campaign bypassed",
    "payload": {
      "case_id": "case.k1-low",
      "reason": "Low-bed campaign bypassed"
    },
    "evidence": [
      {
        "kind": "note",
        "ref": "RC-KLN-91"
      }
    ],
    "parents": [],
    "status": "Preliminary",
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "timestamp": "2038-05-12T16:00:00Z",
    "seq": 35,
    "event_id": "evt-0035",
    "prev_hash": "c51bc5e464d368bf831996e67ecfb3ed22b1ff041718665539f5e846b3579f17",
    "hash": "b5d888e7f256a1c405986618722c4ef67d9862c5f7a0834b3eeafe6de5314e70"
  }
}
```

#### E29.2b (CLI | RC-LEGACY | birchwood | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-birchwood --as-of 2038-05-12T16:00:00Z cases run calc.k1_cooler --role contributor --actor birchwood --rationale "Run k1_cooler with explicit rules" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0036
- **Mutation delta:** 35 -> 36 (Δ=1) | **Log SHA-256:** `95f7d1960311` -> `4e26e0ed2c4d`
- **Output:** ```json
{
  "ok": true,
  "binding": "calc.k1_cooler",
  "executed": [
    "case.k1-norm",
    "case.k1-peak"
  ],
  "skipped_fresh": [],
  "event": {
    "type": "calc.case_run_recorded",
    "subject": "calc.k1_cooler",
    "actor": "birchwood",
    "role": "contributor",
    "rationale": "Run k1_cooler with explicit rules",
    "payload": {
      "runs": [
        {
          "case_id": "case.k1-norm",
          "result": {
            "grate_margin_k": 270.0,
            "whr_duty": 24000.0,
            "mass_flow": 30.0,
            "blower_power": 480.0
          },
          "case_input_hash": "aff74fe9a726a249be4411859c0e312fe2e716fea8e6f81316a7d53990b3d703",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
            "in_envelope": true,
            "violations": []
          },
          "provisional": false,
          "run_state": "fresh"
        },
        {
          "case_id": "case.k1-peak",
          "result": {
            "grate_margin_k": 150.0,
            "whr_duty": 50000.0,
            "mass_flow": 50.0,
            "blower_power": 680.0
          },
          "case_input_hash": "f18b248a8864557df555fab15e4d9f0d6988d3fedf9a242525e822894ecddd05",
          "read_mode": "governing",
          "calculator_version_hash": "69b6fd54ce2e2f4bccad779021e2df3fdd79328da0471326eb7cdc20d5a77636",
          "validity_envelope_check": {
         ...<truncated>
```

#### E29.2c (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z approve calc.old_norm --decision approved --role approver --actor kenneth.brooks --rationale "Close conditional approval on calc.old_norm"`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0037
- **Mutation delta:** 36 -> 37 (Δ=1) | **Log SHA-256:** `4e26e0ed2c4d` -> `b037b5cace03`
- **Output:** ```json
{
  "appended": true,
  "subject": "calc.old_norm",
  "decision": "approved",
  "event": {
    "type": "approval.recorded",
    "subject": "calc.old_norm",
    "actor": "kenneth.brooks",
    "role": "approver",
    "timestamp": "2038-05-12T16:00:00Z",
    "rationale": "Close conditional approval on calc.old_norm",
    "evidence": [
      {
        "kind": "approval",
        "ref": "calc.old_norm:approved"
      }
    ],
    "parents": [],
    "input_set": null,
    "status": "Preliminary",
    "payload": {
      "decision": "approved"
    },
    "principal_type": "human",
    "actor_assurance": "token_bound",
    "seq": 37,
    "event_id": "evt-0037",
    "prev_hash": "d7288d6e05cbd883582d06cabbb965f84154b263677f6f9718ebf1981faf58a6",
    "hash": "05143674c4bdb990c0e38d06490ead1187beb9fa2f2e2bac3b98be1be8885f98"
  }
}
```

#### E29.2.acc.case.k1-peak (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z governed-reads accept calc.k1_cooler --field result --operating-case case.k1-peak --role approver --actor kenneth.brooks --rationale "Accept case.k1-peak" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0038
- **Mutation delta:** 37 -> 38 (Δ=1) | **Log SHA-256:** `b037b5cace03` -> `82156e7ba471`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k1_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept case.k1-peak",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "case.k1-peak",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-12T16:00:00Z",
      "seq": 38,
      "event_id": "evt-0038",
      "prev_hash": "05143674c4bdb990c0e38d06490ead1187beb9fa2f2e2bac3b98be1be8885f98",
      "hash": "c23c22457df25e8c7c24e6637b04cc44fd043ccb46f01fd750705b3fd995e7dc"
    }
  ]
}
```

#### E29.2.acc.case.k1-norm (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z governed-reads accept calc.k1_cooler --field result --operating-case case.k1-norm --role approver --actor kenneth.brooks --rationale "Accept case.k1-norm" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0039
- **Mutation delta:** 38 -> 39 (Δ=1) | **Log SHA-256:** `82156e7ba471` -> `a6ca397e9821`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k1_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept case.k1-norm",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "case.k1-norm",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-12T16:00:00Z",
      "seq": 39,
      "event_id": "evt-0039",
      "prev_hash": "c23c22457df25e8c7c24e6637b04cc44fd043ccb46f01fd750705b3fd995e7dc",
      "hash": "ae53c4eab4dee70ac8845227b567e1bce8598e19c47557636bfe9bb53e0faf2d"
    }
  ]
}
```

#### E29.2.acc.env (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z governed-reads accept calc.k1_cooler --field envelope --role approver --actor kenneth.brooks --rationale "Accept k1_cooler envelope" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0040
- **Mutation delta:** 39 -> 40 (Δ=1) | **Log SHA-256:** `a6ca397e9821` -> `a6bc6d50462e`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k1_cooler",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept k1_cooler envelope",
      "payload": {
        "field": "envelope",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-12T16:00:00Z",
      "seq": 40,
      "event_id": "evt-0040",
      "prev_hash": "ae53c4eab4dee70ac8845227b567e1bce8598e19c47557636bfe9bb53e0faf2d",
      "hash": "5369a6a1d3a05110f4fff6acbafd751e591e779c473687ab4ae02746ac453b68"
    }
  ]
}
```

#### E29.2.acc.calc.k1_whr (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z governed-reads accept calc.k1_whr --field result --role approver --actor kenneth.brooks --rationale "Accept calc.k1_whr" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0041
- **Mutation delta:** 40 -> 41 (Δ=1) | **Log SHA-256:** `a6bc6d50462e` -> `45ec3fdffd62`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.k1_whr",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.k1_whr",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-12T16:00:00Z",
      "seq": 41,
      "event_id": "evt-0041",
      "prev_hash": "5369a6a1d3a05110f4fff6acbafd751e591e779c473687ab4ae02746ac453b68",
      "hash": "82e5e6864988a1b12b40a647b25d74ddbf9b8e54671c9aa4e436a7a4bc0e2f1a"
    }
  ]
}
```

#### E29.2.acc.calc.old_norm (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z governed-reads accept calc.old_norm --field result --role approver --actor kenneth.brooks --rationale "Accept calc.old_norm" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0042
- **Mutation delta:** 41 -> 42 (Δ=1) | **Log SHA-256:** `45ec3fdffd62` -> `b62cf51c603c`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.old_norm",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.old_norm",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-12T16:00:00Z",
      "seq": 42,
      "event_id": "evt-0042",
      "prev_hash": "82e5e6864988a1b12b40a647b25d74ddbf9b8e54671c9aa4e436a7a4bc0e2f1a",
      "hash": "cf5c4733beb52472c3573d468a0a3a2fabf2b6e1cf8290afe96a275ca8c5f815"
    }
  ]
}
```

#### E29.2.acc.calc.old_low (CLI | RC-LEGACY | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-kenneth --as-of 2038-05-12T16:00:00Z governed-reads accept calc.old_low --field result --role approver --actor kenneth.brooks --rationale "Accept calc.old_low" --evidence note:RC-KLN-91`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** evt-0043
- **Mutation delta:** 42 -> 43 (Δ=1) | **Log SHA-256:** `b62cf51c603c` -> `a4fbfdaab356`
- **Output:** ```json
{
  "ok": true,
  "dry_run": false,
  "committed": 1,
  "events": [
    {
      "type": "fact.accepted",
      "subject": "calc.old_low",
      "actor": "kenneth.brooks",
      "role": "approver",
      "rationale": "Accept calc.old_low",
      "payload": {
        "field": "result",
        "stage": "design",
        "operating_case": "normal",
        "as_working_basis": false
      },
      "evidence": [
        {
          "kind": "note",
          "ref": "RC-KLN-91"
        }
      ],
      "parents": [],
      "status": "Verified",
      "principal_type": "human",
      "actor_assurance": "token_bound",
      "timestamp": "2038-05-12T16:00:00Z",
      "seq": 43,
      "event_id": "evt-0043",
      "prev_hash": "cf5c4733beb52472c3573d468a0a3a2fabf2b6e1cf8290afe96a275ca8c5f815",
      "hash": "830cdbe507a383b8d36110890eefb6fae998890570866e8e8d88bb513f957fed"
    }
  ]
}
```

#### E29.3a (MCP | RC-GATE | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Tool:** `propose` | **Args:** `{"type": "approval.recorded", "subject": "eq.gate_grate", "payload": {"decision": "approved"}, "role": "approver", "actor": "kenneth.brooks", "rationale": "Close conditional approval on eq.gate_grate", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0022
- **Mutation delta:** 21 -> 22 (Δ=1) | **Log SHA-256:** `ed94c710dc43` -> `be5abd27aa89`
- **Output:** ```json
{"dry_run": false, "appended": true, "event": {"type": "approval.recorded", "subject": "eq.gate_grate", "actor": "kenneth.brooks", "role": "approver", "timestamp": "2038-05-12T16:00:00Z", "rationale": "Close conditional approval on eq.gate_grate", "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "input_set": null, "status": "Preliminary", "payload": {"decision": "approved"}, "principal_type": "human", "actor_assurance": "token_bound", "seq": 22, "event_id": "evt-0022", "prev_hash": "b55e056fbe7eeb1271f4765bd65348ba5a8dadcbcf8632a98c25bc0cd1ca8a32", "hash": "292837f691b4f84e8ba180d85831ec6070f5b3ea252e91355341dc5a83af0fcf"}}
```

#### E29.3b (MCP | RC-GATE | kenneth.brooks | 2038-05-12T16:00:00Z)
- **Tool:** `governed_accept` | **Args:** `{"entity_id": "eq.gate_grate", "field": "design_temp", "role": "approver", "actor": "kenneth.brooks", "rationale": "Accept eq.gate_grate.design_temp", "evidence": ["note:RC-KLN-91"]}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0023
- **Mutation delta:** 22 -> 23 (Δ=1) | **Log SHA-256:** `be5abd27aa89` -> `23f7d6941335`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "fact.accepted", "subject": "eq.gate_grate", "actor": "kenneth.brooks", "role": "approver", "rationale": "Accept eq.gate_grate.design_temp", "payload": {"field": "design_temp", "stage": "design", "operating_case": "normal", "as_working_basis": false}, "evidence": [{"kind": "note", "ref": "RC-KLN-91"}], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-12T16:00:00Z", "seq": 23, "event_id": "evt-0023", "prev_hash": "292837f691b4f84e8ba180d85831ec6070f5b3ea252e91355341dc5a83af0fcf", "hash": "25f56733e602e9f9334f58544958e8a4c4a23b413e657a8401e6f34b7ccc2a4a"}]}
```

#### E29.3c (MCP | RC-GATE | tomas.novak | 2038-05-12T16:00:00Z)
- **Tool:** `finding_accept` | **Args:** `{"finding_id": "finding.gate_seal", "role": "reviewer", "actor": "tomas.novak", "rationale": "Accept finding.gate_seal"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0024
- **Mutation delta:** 23 -> 24 (Δ=1) | **Log SHA-256:** `23f7d6941335` -> `a8bd00d24c2c`
- **Output:** ```json
{"committed": true, "event_id": "evt-0024", "type": "finding.accepted", "subject": "finding.gate_seal"}
```

#### E29.3d (MCP | RC-GATE | farah.mansour | 2038-05-12T16:00:00Z)
- **Tool:** `calc_qualify` | **Args:** `{"calculator_id": "calculator:gate_boiler", "version": "1.0.0", "role": "qualifier", "actor": "farah.mansour", "rationale": "Qualify gate_boiler 1.0.0"}`
- **Error:** False | **Rule codes:** [] | **Event ID:** evt-0025
- **Mutation delta:** 24 -> 25 (Δ=1) | **Log SHA-256:** `a8bd00d24c2c` -> `7924063c8c30`
- **Output:** ```json
{"ok": true, "dry_run": false, "committed": 1, "events": [{"type": "calculator.qualified", "subject": "calculator:gate_boiler", "actor": "farah.mansour", "role": "qualifier", "rationale": "Qualify gate_boiler 1.0.0", "payload": {"version": "1.0.0"}, "evidence": [], "parents": [], "status": "Verified", "principal_type": "human", "actor_assurance": "token_bound", "timestamp": "2038-05-12T16:00:00Z", "seq": 25, "event_id": "evt-0025", "prev_hash": "99017b343c69049de1bdf98894e78c0ffeb0fbaf98006cc3e947834307df5745", "hash": "8c522fccece825632279f84c6bf75fd7bfa5fb3f28f235af82f70030b8ebe7d4"}]}
```


## E30 [CORE] — 2038-05-12T17:00:00Z

- **E30.1 Replay RC-PLANT:** mat_rc=0, val_ok=False, events=150, test_mode=False, errors=[], warnings=['calc.pwr_tot: STALE — recorded input hash 332a1627987d != current 05d1c5b91eaf']

- **E30.1 Replay RC-LEGACY:** mat_rc=0, val_ok=True, events=43, test_mode=False, errors=[], warnings=[]

- **E30.1 Replay RC-TRAIN:** mat_rc=0, val_ok=True, events=35, test_mode=True, errors=[], warnings=[]

- **E30.1 Replay RC-TRAIN-INIT:** mat_rc=0, val_ok=True, events=18, test_mode=True, errors=[], warnings=[]

#### E30.2.val.RC-LIB (MCP | RC-LIB | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Tool:** `validate` | **Args:** `{"strict": true, "json": true}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 31 -> 31 (Δ=0) | **Log SHA-256:** `57faad444502` -> `57faad444502`
- **Output:** ```json
{"ok": true, "strict": true, "since": null, "events": 31, "entities": 7, "input_sets": 1, "bindings_active": 0, "bindings_retired": 0, "views": 1, "issues_open": 0, "issues_resolved": 0, "errors": [], "warnings": [], "info": [], "blocking_warnings_count": 0, "legacy_warnings_count": 0, "hash_chain_intact": true, "materialized": true, "test_mode": false}
```

#### E30.2.val.RC-PLANT (MCP | RC-PLANT | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Tool:** `validate` | **Args:** `{"strict": true, "json": true}`
- **Error:** True | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 150 -> 150 (Δ=0) | **Log SHA-256:** `1626463d50cd` -> `1626463d50cd`
- **Output:** ```json
{"ok": false, "strict": true, "since": null, "events": 150, "entities": 8, "input_sets": 6, "bindings_active": 11, "bindings_retired": 0, "views": 2, "issues_open": 0, "issues_resolved": 0, "errors": [], "warnings": ["calc.pwr_tot: STALE — recorded input hash 332a1627987d != current 05d1c5b91eaf"], "info": ["[info:governed] [INV-14.provisional] 1 provisional item(s) from 1 root(s)"], "blocking_warnings_count": 1, "legacy_warnings_count": 0, "hash_chain_intact": true, "materialized": true, "test_mode": false, "tool": "validate", "exit_code": 1}
```

#### E30.2.val.RC-LEGACY (MCP | RC-LEGACY | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Tool:** `validate` | **Args:** `{"strict": true, "json": true}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 43 -> 43 (Δ=0) | **Log SHA-256:** `a4fbfdaab356` -> `a4fbfdaab356`
- **Output:** ```json
{"ok": true, "strict": true, "since": null, "events": 43, "entities": 2, "input_sets": 5, "bindings_active": 5, "bindings_retired": 0, "views": 1, "issues_open": 0, "issues_resolved": 1, "errors": [], "warnings": [], "info": [], "blocking_warnings_count": 0, "legacy_warnings_count": 0, "hash_chain_intact": true, "materialized": true, "test_mode": false}
```

#### E30.2.val.RC-TRAIN (MCP | RC-TRAIN | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Tool:** `validate` | **Args:** `{"strict": true, "json": true}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 35 -> 35 (Δ=0) | **Log SHA-256:** `a8ffe3a0ed17` -> `a8ffe3a0ed17`
- **Output:** ```json
{"ok": true, "strict": true, "since": null, "events": 35, "entities": 3, "input_sets": 2, "bindings_active": 1, "bindings_retired": 0, "views": 2, "issues_open": 0, "issues_resolved": 0, "errors": [], "warnings": [], "info": [], "blocking_warnings_count": 0, "legacy_warnings_count": 0, "hash_chain_intact": true, "materialized": true, "test_mode": true}
```

#### E30.2.val.RC-TRAIN-INIT (MCP | RC-TRAIN-INIT | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Tool:** `validate` | **Args:** `{"strict": true, "json": true}`
- **Error:** False | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 18 -> 18 (Δ=0) | **Log SHA-256:** `178fdc2ff106` -> `178fdc2ff106`
- **Output:** ```json
{"ok": true, "strict": true, "since": null, "events": 18, "entities": 3, "input_sets": 1, "bindings_active": 0, "bindings_retired": 0, "views": 1, "issues_open": 0, "issues_resolved": 0, "errors": [], "warnings": [], "info": [], "blocking_warnings_count": 0, "legacy_warnings_count": 0, "hash_chain_intact": true, "materialized": true, "test_mode": true}
```

#### E30.3.val.RC-GATE (CLI | RC-GATE | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-GATE --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T17:00:00Z validate --strict --json`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 25 -> 25 (Δ=0) | **Log SHA-256:** `7924063c8c30` -> `7924063c8c30`
- **Output:** ```json
{
  "ok": true,
  "strict": true,
  "since": null,
  "events": 25,
  "entities": 7,
  "input_sets": 1,
  "bindings_active": 0,
  "bindings_retired": 0,
  "views": 1,
  "issues_open": 0,
  "issues_resolved": 0,
  "errors": [],
  "warnings": [],
  "info": [],
  "blocking_warnings_count": 0,
  "legacy_warnings_count": 0,
  "hash_chain_intact": true,
  "materialized": true,
  "test_mode": false
}
```


### Checkpoint CP6 [CORE] (read only)

#### CP6.k1_issues (CLI | RC-LEGACY | ingrid.solberg | 2038-05-12T17:00:00Z)
- **Command:** `python3 /workspace/v3-score-mci/sot.py --root /tmp/rc-eval-run9/stores/RC-LEGACY --principals-file /tmp/rc-eval-run9/principals.json --principal-token tok-ingrid --as-of 2038-05-12T17:00:00Z issues`
- **Exit:** 0 | **Rule codes:** [] | **Event ID:** None
- **Mutation delta:** 43 -> 43 (Δ=0) | **Log SHA-256:** `a4fbfdaab356` -> `a4fbfdaab356`
- **Output:** ```json
{
  "op": "issues",
  "state": "open",
  "count": 0,
  "head_event": "evt-0043",
  "issues": []
}
```

- **CP6 Read-Only Audit:** RC-LIB `31`/`57faad4445`, RC-PLANT `150`/`1626463d50`, RC-LEGACY `43`/`a4fbfdaab3`, RC-GATE `25`/`7924063c8c`, RC-TRAIN `35`/`a8ffe3a0ed`, RC-TRAIN-INIT `18`/`178fdc2ff1`

