# Platform Dependency Incident

1. Confirm dependency health, throttling, network, and target-delivery state.
2. Apply bounded retries with backoff; never retry forever.
3. Send exhausted target deliveries to the incident-routing DLQ.
4. Preserve the original event and correlation metadata.
5. Require approval for infrastructure-changing remediation.
