import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Detects threads that appear "long-running" by persistence of the *same stack trace signature*.
 *
 * Definition (per requirements):
 * - A thread is long-running if the same stack trace persists beyond a configurable threshold.
 */
public final class LongRunningThreadTracker {

    private final Duration threshold;

    /** key: threadId */
    private final Map<Long, Observation> last = new ConcurrentHashMap<>();

    public LongRunningThreadTracker(long thresholdSeconds) {
        this.threshold = Duration.ofSeconds(thresholdSeconds);
    }

    public Result observe(long threadId, String stackSignature, Instant now) {
        Observation prev = last.get(threadId);
        if (prev == null) {
            Observation obs = new Observation(stackSignature, now, now);
            last.put(threadId, obs);
            return new Result(false, 0);
        }

        if (prev.stackSignature.equals(stackSignature)) {
            prev.lastSeen = now;
            long seconds = Duration.between(prev.firstSeen, now).getSeconds();
            boolean longRunning = Duration.between(prev.firstSeen, now).compareTo(threshold) >= 0;
            return new Result(longRunning, seconds);
        }

        // Stack changed -> reset window
        Observation obs = new Observation(stackSignature, now, now);
        last.put(threadId, obs);
        return new Result(false, 0);
    }

    private static final class Observation {
        final String stackSignature;
        final Instant firstSeen;
        volatile Instant lastSeen;

        Observation(String stackSignature, Instant firstSeen, Instant lastSeen) {
            this.stackSignature = stackSignature;
            this.firstSeen = firstSeen;
            this.lastSeen = lastSeen;
        }
    }

    public static final class Result {
        public final boolean longRunning;
        public final long sameStackSeconds;

        public Result(boolean longRunning, long sameStackSeconds) {
            this.longRunning = longRunning;
            this.sameStackSeconds = sameStackSeconds;
        }
    }
}
