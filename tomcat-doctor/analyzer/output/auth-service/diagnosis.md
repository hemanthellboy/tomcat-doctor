TOMCAT: auth-service
HOST: prod-app-03

ROOT CAUSE:
Stuck thread detected

EVIDENCE:
- Max same-stack duration 240s
- http-nio-8082-exec-7 stuck 240s at java.util.concurrent.CompletableFuture.get(CompletableFuture.java:2075)

RECOMMENDED ACTIONS:
- Identify dependency from stack trace (DB pool, HTTP client, locks)
- Mitigate the dependency (timeouts, pool sizing, downstream health)
- If immediate relief required: restart Tomcat (last resort)

