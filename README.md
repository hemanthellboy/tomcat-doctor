# Monitoring-App / tomcat-doctor

Production tooling for diagnosing, analyzing, and deploying Java-based Tomcat services at scale. The repository bundles three primary components:

1. **Tomcat Doctor Agent (`Code_Deployment/tomcat-doctor/`)** — a Java instrumentation agent that collects thread dumps and long running thread metrics from Tomcat workloads.
2. **Analyzer (`analyzer/`)** — a Python rules engine that correlates collected snapshots, produces root-cause reports, and triggers alerting through pluggable writers.
3. **Deployment Framework (`deploy/`)** — a production-safe bash-only rollout system for executing coordinated multi-VM deployments of service artifacts with strict locking, rollback, and validation guarantees.

## Repository layout

```
Monitoring-App/
├── Code_Deployment/tomcat-doctor/      # Java agent source, collectors, packaging
├── analyzer/                           # Python correlation & alerting engine
├── deploy/                             # Bash deployment framework (see IMPLEMENTATION.md)
├── docs/                               # Architecture and rule documentation
├── samples/                            # Example snapshots for smoke testing
└── README.md
```

## Highlights

- **Agent**: Attaches to Tomcat JVMs, harvesting thread data with configurable thresholds; packaged via Maven (`pom.xml` inside `Code_Deployment/tomcat-doctor/`).
- **Analyzer**: Applies rule-based heuristics to snapshots, generates markdown/JSON diagnoses per service, and supports email alerting plugins.
- **Deployment**: Implements parallel batched deployments across all VMs defined in inventory, enforces `/var/run` locks, checksum validation, xmllint-only XML edits, automatic rollback, and append-only audit logging.

## Getting started

### 1. Build the Tomcat Doctor agent

```bash
cd Code_Deployment/tomcat-doctor
mvn clean package
```

The compiled agent JAR will be under `target/`.

### 2. Run the analyzer (optional)

```bash
cd analyzer
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt  # if available
python smoke_run_samples.py
```

Outputs are written to `analyzer/output/<service>/`.

### 3. Use the deployment framework

Documentation lives in:

- `deploy/IMPLEMENTATION.md` — full implementation tour, security model, and step contract.
- `deploy/DRY_RUN.md` — instructions for running `./deploy/deploy.sh ... --dry-run` safely.

Typical flow:

```bash
# inspect or edit deploy/inventory/prod.env
# place application artifacts in deploy/artifacts/
./deploy/deploy.sh deploy/inventory/prod.env loan-service 1.2.5 --dry-run
./deploy/deploy.sh deploy/inventory/prod.env loan-service 1.2.5 --batch-size 2
```

The orchestrator runs strictly under bash, connects via SSH as `deploy-user`, then executes `sudo -u centos` on the target to perform all filesystem operations. Any failure triggers automatic rollback and logs to `deploy/state/deployments.log`.

## Documentation

- `docs/diagnosis-rules.md` — rules applied by the analyzer.
- `docs/multi-tomcat-architecture.md` — overview of supported topologies.
- `deploy/IMPLEMENTATION.md` & `deploy/DRY_RUN.md` — detailed deployment framework references.

## Contributing

1. Fork and branch.
2. Keep shell changes compatible with `bash -n` (and run `shellcheck` if available).
3. Preserve the required directory structure under `deploy/`.
4. Submit PRs with accompanying documentation updates where relevant.

## License

License to be confirmed. Add appropriate terms here if publishing publicly.

