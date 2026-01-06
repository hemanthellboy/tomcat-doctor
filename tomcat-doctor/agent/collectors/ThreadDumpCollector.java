import java.lang.management.ManagementFactory;
import java.lang.management.ThreadInfo;
import java.lang.management.ThreadMXBean;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

// Local companion class (same source set)
import LongRunningThreadTracker;

/**
 * Collects thread dump data + per-thread CPU / blocked / waited times.
 *
 * Note:
 * - CPU time requires ThreadMXBean CPU time enabled.
 * - blocked/waited time is best-effort from ThreadInfo; may be -1 depending on JVM.
 */
public final class ThreadDumpCollector {

    private final ThreadMXBean threads;
    private final LongRunningThreadTracker tracker;

    public ThreadDumpCollector(LongRunningThreadTracker tracker) {
        this.threads = ManagementFactory.getThreadMXBean();
        this.tracker = tracker;

        if (threads.isThreadCpuTimeSupported() && !threads.isThreadCpuTimeEnabled()) {
            try {
                threads.setThreadCpuTimeEnabled(true);
            } catch (SecurityException ignored) {
                // best-effort
            }
        }
    }

    public ThreadDump collect() {
        Instant now = Instant.now();

        long[] ids = threads.getAllThreadIds();
        ThreadInfo[] infos = threads.getThreadInfo(ids, Integer.MAX_VALUE);

        int runnable = 0, blocked = 0, waiting = 0, timedWaiting = 0, newState = 0, terminated = 0;
        int longRunningCount = 0;

        List<Map<String, Object>> out = new ArrayList<>(infos.length);

        for (int i = 0; i < infos.length; i++) {
            ThreadInfo ti = infos[i];
            if (ti == null) continue;

            long tid = ti.getThreadId();
            String name = ti.getThreadName();
            Thread.State st = ti.getThreadState();

            switch (st) {
                case RUNNABLE -> runnable++;
                case BLOCKED -> blocked++;
                case WAITING -> waiting++;
                case TIMED_WAITING -> timedWaiting++;
                case NEW -> newState++;
                case TERMINATED -> terminated++;
            }

            long cpuNs = -1;
            if (threads.isThreadCpuTimeSupported() && threads.isThreadCpuTimeEnabled()) {
                cpuNs = threads.getThreadCpuTime(tid);
            }

            // Build stack and signature
            StackTraceElement[] stack = ti.getStackTrace();
            List<String> frames = new ArrayList<>(stack.length);
            String signature = buildSignature(stack);
            for (StackTraceElement el : stack) {
                frames.add(el.toString());
            }

            LongRunningThreadTracker.Result lr = tracker.observe(tid, signature, now);
            if (lr.longRunning) longRunningCount++;

            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", tid);
            m.put("name", name);
            m.put("state", st.name());
            m.put("daemon", ti.isDaemon());
            m.put("priority", ti.getPriority());

            m.put("cpuTimeNs", cpuNs);
            m.put("blockedTimeMs", ti.getBlockedTime());
            m.put("waitedTimeMs", ti.getWaitedTime());

            m.put("lockName", ti.getLockName());
            m.put("lockOwnerName", ti.getLockOwnerName());
            m.put("lockOwnerId", ti.getLockOwnerId());

            m.put("sameStackSeconds", lr.sameStackSeconds);
            m.put("isLongRunning", lr.longRunning);

            m.put("stack", frames);

            out.add(m);
        }

        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("counts", Map.of(
                "total", out.size(),
                "runnable", runnable,
                "blocked", blocked,
                "waiting", waiting,
                "timedWaiting", timedWaiting,
                "new", newState,
                "terminated", terminated,
                "longRunning", longRunningCount
        ));

        ThreadDump dump = new ThreadDump();
        dump.threads = out;
        dump.summary = summary;
        return dump;
    }

    private static String buildSignature(StackTraceElement[] stack) {
        // Keep signature stable but short: top 12 frames of "class#method:line".
        StringBuilder sb = new StringBuilder(512);
        int max = Math.min(stack.length, 12);
        for (int i = 0; i < max; i++) {
            StackTraceElement el = stack[i];
            sb.append(el.getClassName()).append('#').append(el.getMethodName()).append(':').append(el.getLineNumber());
            sb.append('|');
        }
        return sb.toString();
    }

    public static final class ThreadDump {
        public List<Map<String, Object>> threads;
        public Map<String, Object> summary;
    }
}
