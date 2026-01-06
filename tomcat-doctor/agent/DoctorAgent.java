import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import collectors.ThreadDumpCollector;
import collectors.ThreadDumpCollector.ThreadDump;
import collectors.LongRunningThreadTracker;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.lang.instrument.Instrumentation;
import java.lang.management.GarbageCollectorMXBean;
import java.lang.management.ManagementFactory;
import java.lang.management.MemoryMXBean;
import java.lang.management.MemoryUsage;
import java.net.InetAddress;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardAtomicMoveNotSupportedException;
import java.nio.file.StandardCopyOption;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * Tomcat Doctor Java Agent (per-JVM).
 *
 * Attach using: -javaagent:/path/to/tomcat-doctor-agent.jar=/path/to/doctor.properties
 *
 * Constraints:
 * - Java 17
 * - No external deps except Jackson (JSON)
 * - Output is file-based JSON snapshots.
 */
public final class DoctorAgent {

    private static final ObjectMapper MAPPER = new ObjectMapper()
            .enable(SerializationFeature.INDENT_OUTPUT);

    public static void premain(String agentArgs, Instrumentation inst) {
        AgentConfig cfg = AgentConfig.load(agentArgs);

        // Identify this agent instance.
        final String hostName = safeHostName();
        final long pid = ProcessHandle.current().pid();

        // Prepare output directory: /var/log/tomcat-doctor/<tomcat.name>/
        final Path outDir = Path.of(cfg.outputDir, cfg.tomcatName);
        try {
            Files.createDirectories(outDir);
        } catch (IOException e) {
            System.err.println("[tomcat-doctor] Failed to create output dir " + outDir + ": " + e);
            return;
        }

        final LongRunningThreadTracker tracker = new LongRunningThreadTracker(cfg.longRunningSeconds);
        final ThreadDumpCollector threadDumpCollector = new ThreadDumpCollector(tracker);

        final ScheduledExecutorService scheduler = Executors.newSingleThreadScheduledExecutor(r -> {
            Thread t = new Thread(r, "tomcat-doctor-scheduler");
            t.setDaemon(true);
            return t;
        });

        scheduler.scheduleAtFixedRate(() -> {
            try {
                Snapshot snapshot = collectSnapshot(cfg, hostName, pid, threadDumpCollector);
                writeSnapshotAtomic(outDir, snapshot);
            } catch (Throwable t) {
                System.err.println("[tomcat-doctor] Snapshot collection failed: " + t);
            }
        }, 2, cfg.intervalSeconds, TimeUnit.SECONDS);

        System.out.println("[tomcat-doctor] Agent started. tomcat.name=" + cfg.tomcatName +
                ", pid=" + pid + ", host=" + hostName +
                ", intervalSeconds=" + cfg.intervalSeconds +
                ", outputDir=" + outDir);
    }

    private static Snapshot collectSnapshot(AgentConfig cfg, String hostName, long pid, ThreadDumpCollector threadDumpCollector) {
        Snapshot s = new Snapshot();
        s.schemaVersion = "1";
        s.timestamp = Instant.now().toString();

        s.agent = new LinkedHashMap<>();
        s.agent.put("tomcat.name", cfg.tomcatName);
        s.agent.put("jvm.pid", pid);
        s.agent.put("host.name", hostName);
        s.agent.put("intervalSeconds", cfg.intervalSeconds);
        s.agent.put("longRunningSeconds", cfg.longRunningSeconds);

        s.jvm = collectJvmStats();

        // Tomcat-specific placeholders for now.
        s.tomcat = new LinkedHashMap<>();
        s.tomcat.put("httpThreads", Map.of(
                "active", null,
                "max", null
        ));
        s.tomcat.put("sessions", Map.of(
                "active", null
        ));

        // Request-timing placeholders (filled later via Servlet Filter).
        s.requests = List.of();

        ThreadDump dump = threadDumpCollector.collect();
        s.threads = dump.threads;
        s.threadSummary = dump.summary;

        return s;
    }

    private static Map<String, Object> collectJvmStats() {
        Map<String, Object> jvm = new LinkedHashMap<>();

        MemoryMXBean mem = ManagementFactory.getMemoryMXBean();
        MemoryUsage heap = mem.getHeapMemoryUsage();
        MemoryUsage nonHeap = mem.getNonHeapMemoryUsage();

        jvm.put("heap", Map.of(
                "usedBytes", heap.getUsed(),
                "committedBytes", heap.getCommitted(),
                "maxBytes", heap.getMax()
        ));
        jvm.put("nonHeap", Map.of(
                "usedBytes", nonHeap.getUsed(),
                "committedBytes", nonHeap.getCommitted(),
                "maxBytes", nonHeap.getMax()
        ));

        long gcCount = 0;
        long gcTimeMs = 0;
        for (GarbageCollectorMXBean gc : ManagementFactory.getGarbageCollectorMXBeans()) {
            long c = gc.getCollectionCount();
            long t = gc.getCollectionTime();
            if (c > 0) gcCount += c;
            if (t > 0) gcTimeMs += t;
        }
        jvm.put("gc", Map.of(
                "collectionCount", gcCount,
                "collectionTimeMs", gcTimeMs
        ));

        jvm.put("process", Map.of(
                "availableProcessors", Runtime.getRuntime().availableProcessors()
        ));

        return jvm;
    }

    private static void writeSnapshotAtomic(Path outDir, Snapshot snapshot) throws IOException {
        String tsSafe = snapshot.timestamp.replace(":", "-");
        Path finalPath = outDir.resolve("snapshot-" + tsSafe + ".json");
        Path tmpPath = outDir.resolve(".snapshot-" + tsSafe + ".json.tmp");

        byte[] json = MAPPER.writeValueAsBytes(snapshot);
        Files.write(tmpPath, json);

        try {
            Files.move(tmpPath, finalPath, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } catch (StandardAtomicMoveNotSupportedException e) {
            Files.move(tmpPath, finalPath, StandardCopyOption.REPLACE_EXISTING);
        }
    }

    private static String safeHostName() {
        try {
            return InetAddress.getLocalHost().getHostName();
        } catch (Exception e) {
            return "unknown";
        }
    }

    /** Minimal config loader with safe defaults.
     *  agentArgs is expected to be path to properties file.
     */
    static final class AgentConfig {
        final String tomcatName;
        final long intervalSeconds;
        final String outputDir;
        final long longRunningSeconds;

        private AgentConfig(String tomcatName, long intervalSeconds, String outputDir, long longRunningSeconds) {
            this.tomcatName = tomcatName;
            this.intervalSeconds = intervalSeconds;
            this.outputDir = outputDir;
            this.longRunningSeconds = longRunningSeconds;
        }

        static AgentConfig load(String agentArgs) {
            Properties p = new Properties();
            if (agentArgs != null && !agentArgs.isBlank()) {
                File f = new File(agentArgs.trim());
                if (f.exists() && f.isFile()) {
                    try (FileInputStream in = new FileInputStream(f)) {
                        p.load(in);
                    } catch (IOException e) {
                        System.err.println("[tomcat-doctor] Failed to read config " + f + ": " + e);
                    }
                } else {
                    System.err.println("[tomcat-doctor] Config file not found: " + agentArgs);
                }
            }

            String tomcatName = p.getProperty("tomcat.name", "tomcat-unknown").trim();
            long intervalSeconds = parseLong(p.getProperty("snapshot.intervalSeconds", "10"), 10);
            String outputDir = p.getProperty("snapshot.outputDir", "/var/log/tomcat-doctor").trim();
            long longRunningSeconds = parseLong(p.getProperty("thread.longRunningSeconds", "180"), 180);

            if (intervalSeconds < 2) intervalSeconds = 2;
            if (longRunningSeconds < 5) longRunningSeconds = 5;

            return new AgentConfig(tomcatName, intervalSeconds, outputDir, longRunningSeconds);
        }

        private static long parseLong(String v, long def) {
            try {
                return Long.parseLong(v.trim());
            } catch (Exception e) {
                return def;
            }
        }
    }

    /**
     * Snapshot schema v1.
     * Kept as simple POJO for Jackson.
     */
    public static final class Snapshot {
        public String schemaVersion;
        public String timestamp;

        public Map<String, Object> agent;
        public Map<String, Object> jvm;
        public Map<String, Object> tomcat;

        public List<Map<String, Object>> requests;

        public Map<String, Object> threadSummary;
        public List<Map<String, Object>> threads;
    }
}
