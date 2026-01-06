# Limitations (current phase)

Tomcat Doctor is built for real incident response, but the early phases have intentional limits.

## Current limitations

- **Tomcat-specific fields are placeholders**
  - Active HTTP threads, max threads, and active sessions will be collected via Tomcat/JMX next.

- **Request timing is placeholder**
  - URI execution timing will come from a Servlet Filter added to the app (next).

- **GC metrics are totals (not deltas)**
  - Current agent emits total GC count/time from JVM start.
  - Analyzer should compute deltas between snapshots in later phases.

- **CPU correlation is best-effort**
  - `ThreadMXBean` CPU time may be disabled or blocked by `SecurityManager` / policies.

- **Stack-trace signature may have false positives**
  - Same top frames does not always mean same “work item”.
  - This is acceptable for phase 1 because it’s explainable and operationally useful.

## Safety constraints

- Snapshots must be lightweight and bounded.
- No full heap dumps or raw dump emails.
- Keep disk writes atomic and avoid partial JSON.

## Platform notes

- Default output directory is `/var/log/tomcat-doctor`.
  - Ensure permissions for the Tomcat OS user.
  - For local dev on macOS, point `snapshot.outputDir` to a writable directory.
