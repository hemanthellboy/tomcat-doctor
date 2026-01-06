TOMCAT: catalog-service
HOST: prod-app-02

ROOT CAUSE:
Memory pressure causing GC stalls

EVIDENCE:
- 7 long-running threads
- GC time 7.2s in last snapshot window

RECOMMENDED ACTIONS:
- Inspect heap usage trend and allocation churn
- Check for memory leak indicators (heap keeps rising)
- Consider tuning GC or reducing allocation pressure
- If service is wedged: restart after capturing evidence (thread dumps + snapshot)

