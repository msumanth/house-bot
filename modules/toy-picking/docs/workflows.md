# Workflows and evidence diagrams

All diagrams are Graphviz sources in [diagrams/](../diagrams/); `./build.sh` re-renders them, and also rebuilds the observed state graph from a fresh simulation batch.

## Where the module sits in the robot

![System context](../diagrams/system_context.png)

## Cleanup run

The 9-step pick cycle from the v1 design, as implemented in `cycle.py`. The two notes at the top apply in every state.

![Cleanup workflow](../diagrams/pick_cycle_workflow.png)

## Choosing the mode

![Mode selection](../diagrams/mode_selection.png)

## State machine, as exercised

This graph is generated from 200 simulated cleanup runs, not drawn by hand. Each edge shows the event and how often it fired, so it doubles as evidence of which paths the simulation covers. E-stop isn't injected by the simulator; unit tests cover it (`test_estop_from_any_state`).

![Observed state machine](../diagrams/state_machine_observed.png)

## Electrical

![Head electrical](../diagrams/head_electrical.png)

## Safety layers

![Safety layers](../diagrams/safety_layers.png)

## One pick, message by message

See the sequence diagram in [software.md](software.md#head-protocol-hb-head-protocol-v0).
