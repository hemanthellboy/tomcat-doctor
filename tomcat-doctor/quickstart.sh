#!/usr/bin/env bash
set -euo pipefail

# Tomcat Doctor quickstart
# - Builds the Java agent JAR
# - Shows the -javaagent JVM flag you need

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_DIR="$ROOT_DIR/agent"

echo "==> Building agent (Maven)"
( cd "$AGENT_DIR" && mvn -q -DskipTests package )

JAR_PATH=$(ls -1 "$AGENT_DIR"/target/tomcat-doctor-agent-*.jar | head -n 1)
CFG_PATH="$AGENT_DIR/config/doctor.properties.example"

cat <<EOF

Built agent jar:
  $JAR_PATH

Example config:
  $CFG_PATH

Attach to Tomcat by adding (example):
  -javaagent:$JAR_PATH=$CFG_PATH

Snapshots will be written to:
  <snapshot.outputDir>/<tomcat.name>/snapshot-<timestamp>.json

NOTE:
- On macOS you might not have /var/log permission; set snapshot.outputDir to a writable dir.
- Next steps are: add request timing filter, add Tomcat JMX collectors, and implement Python analyzer + rule engine.
EOF
