# Private Studio and external activation gates

## Operator access
On the authorized Linux host, open http://127.0.0.1:8765/studio. The private bearer token is stored in the local runtime configuration (mode 0600); retrieve it only on the host through an authorized local session. Never paste it into chat, GitHub or a public form. For a remote operator, use an already authorized private access mechanism, not a public bind or an unauthenticated tunnel. Approved text may be copied manually; the current posting interlock remains in force.

## Official LinkedIn
Use https://www.linkedin.com/developers/apps to select or create the owner-authorized application. Request Share on LinkedIn, then the member OAuth consent for w_member_social. Organization publishing additionally requires the correct product, permission and page role; do not infer these from a personal account. Register the exact authorized redirect URI, validate one-time state, use HTTPS as applicable and retain secrets in the host secret store. Reference: https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin and https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow. A connector must prove account/author binding, approved draft digest, idempotency, audit and ambiguous-failure reconciliation before enabling a real publish operation. No real post is required for this stage.

## Other residuals
Do not install stealth scraping or unsolicited bulk outreach; qualify complementary skills on a case-by-case basis using permitted interfaces and no new subscription. Keep private content outside public GitHub. A local restore test does not establish disaster recovery; provision an authorized independent encrypted backup destination before claiming that gate. Test actual reboot, monitor service failures, and assess the Starlette test-client deprecation without changing locked dependencies blindly.
