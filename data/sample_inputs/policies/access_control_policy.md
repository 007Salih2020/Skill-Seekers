# Access Control Policy

Document Owner: Security Engineering
Review Cadence: Annual or on material change
Approved By: CISO Office

## Purpose

This policy defines how workforce identities, service principals, and administrative access are governed for the CONTROLBRIDGE-AI platform and supporting Azure resources.

## Policy Statements

1. Privileged access to production subscriptions must be granted through approved role-based access assignments and reviewed quarterly.
2. Service-to-service authentication should use managed identities wherever supported.
3. Secrets must be stored in approved secret management systems and must not be committed to source control.
4. Administrative access to the application and supporting infrastructure requires strong authentication, including multifactor authentication for interactive access.
5. Access exceptions must be time-bound, documented, and approved by Security Engineering.

## Evidence Expectations

- Azure role assignment review records
- Managed identity configuration in infrastructure-as-code
- CI/CD validation to prevent plain-text secrets from being introduced
