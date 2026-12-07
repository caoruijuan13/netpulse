# NetPulse

NetPulse is a learning project focused on local network performance prediction. It aims to collect time-series data from repeatable network experiments, establish simple prediction baselines, and train small neural models to assess whether short-term performance changes can be predicted.

The project combines network performance testing with hands-on small-model development. Its focus includes data collection, time-window construction, regression training, evaluation across independent experiment sessions, and inference cost measurement. Model choices will be guided by experimental results.

## Current status

The historical Windows/iperf2 M0-v1 setup and the two-MacBook formal v2 experiment are separate, frozen protocols. Formal v2 collection is complete for D1–D4: D1–D2 are training data, D3 is validation, and D4 was used once as the held-out evaluation. The first baseline/Ridge evaluation is documented in [the formal v2 model evaluation](docs/formal-v2-model-evaluation.md). It is an initial small-sample result, not evidence that the model generalizes: D4 has only two independent sessions per scenario, and Ridge did not beat the P95-history baseline overall. The D4 set has already been inspected and must not be reused to select new models or features.

The historical Windows M0-v1 target uses the previous 60 seconds to predict successful-reply RTT P95 over the next 60 seconds. For the current two-MacBook study, the frozen protocol is [formal v2](docs/mac-mac-iperf3-fixed-formal-v2.md); older v1 specifications and pilot records are retained as historical context and are not pooled with v2.

A separate [two-MacBook iperf3 pilot](docs/mac-mac-iperf3-pilot-v1.md) established the current collection setup: the development MacBook collects on Wi-Fi and the older MacBook responds/serves on Ethernet. Idle, upload, download, and burst trial sessions have been reviewed. The Wi-Fi-path idle RTT tail persisted across repeats and is a documented property of this setup, not a reason to relabel those observations. Previously associated 571 and 882 Mbit/s figures are not throughput from idle runs; their source remains unverified. The historical Windows/iperf2 M0-v1 and the opposite-link two-Mac draft remain intact.

The [formal collection wrapper](scripts/mac_mac_iperf3_formal.sh) uses the frozen configuration and requires a preassigned slot ID. The pilot [calibration and loaded-trial helper](scripts/mac_mac_iperf3_trial.sh) remains available for exploratory runs. Formal v2 targets remain frozen at 360 Mbps upload, 300 Mbps download, and 460 Mbps burst; do not recalibrate or change them within this completed campaign. Historical throughput figures are not target rates.

## Planned workflow

1. **Define and collect:** The formal v2 target and collection are complete; see the frozen [protocol](docs/mac-mac-iperf3-fixed-formal-v2.md) and its [evaluation report](docs/formal-v2-model-evaluation.md).
2. **Preserve the split:** D1–D2 train, D3 validates, and the already-inspected D4 remains closed to further model selection.
3. **Establish baselines:** The first formal v2 comparison is complete; finish the remaining baseline checks and assess error by session. See the [results and next steps](docs/formal-v2-model-evaluation.md).
4. **Train a small model:** Before evaluating a newly selected model, collect a new independent held-out set; D4 is no longer available for model selection. Then compare an MLP with the baselines on the same session-level split.
5. **Validate inference:** Replay collected data first, then run live prediction experiments as needed. Measure error, latency, and resource use.

Training, validation, and test sets will be split by complete experiment session so that adjacent time windows do not appear in different sets. Models will be compared with baselines on the same held-out sessions, with results examined separately for each network scenario.

## Experiment setup

- **Newer MacBook on Wi-Fi:** Development machine for data collection, traffic generation, training, and offline inference in the current pilot.
- **2015 Intel MacBook on Ethernet:** ICMP responder and iperf3 server in the current pilot; the older Windows PC remains the historical M0 pilot endpoint.
- **Local router or access point:** Connects the two machines for network experiments.

Offline training and data replay require only the MacBook. Live network experiments also require a controlled test endpoint. A dedicated GPU or continuously running server is not required at this stage.

## Project structure

```text
netpulse/
├── configs/          # Historical M0-v1, two-MacBook pilot, and frozen formal parameters
├── docs/             # M0 experiment, data, and pilot specifications
├── scripts/          # Two-MacBook pilot and formal collection helpers
├── src/netpulse/     # Pilot collector and iperf3 burst generator; later model code
├── tests/            # Pilot tool tests; later model tests
├── TODO.md           # Stages and tasks
└── pyproject.toml    # Python project metadata
```

See the [TODO](TODO.md) for the planned tasks and stages.
