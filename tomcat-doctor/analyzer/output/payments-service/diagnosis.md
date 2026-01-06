TOMCAT: payments-service
HOST: prod-app-01

ROOT CAUSE:
Thread pool exhaustion

EVIDENCE:
- 84% threads BLOCKED
- Avg request time 2.1s

RECOMMENDED ACTIONS:
- Check DB pool usage and timeouts (connection starvation often shows as BLOCKED/WAITING)
- Look for synchronized hotspots or lock contention in top stack traces
- Increase pool sizes only with understanding of downstream capacity
- If immediate relief required: restart Tomcat (last resort)

