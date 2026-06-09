# Security Architecture Overview

## System Context

CONTROLBRIDGE-AI is deployed as a containerized Python workload with a FastAPI API surface and a Streamlit reporting interface. The platform processes engineering artifacts and produces compliance evidence mappings for security and audit stakeholders.

## Logging and Monitoring Design

- Application telemetry is emitted as structured logs with correlation identifiers.
- Azure App Service diagnostic settings route HTTP and application logs to Log Analytics.
- Application Insights provides request tracing and availability telemetry.
- Log retention is configured for 30 days in the demo workspace.
- Operational review responsibilities are owned by the Security Platform team, with escalations to the incident response lead.

## Identity and Access

- System-assigned managed identity is preferred for service-to-service authentication.
- Interactive administrator access requires role-based access assignments and multifactor authentication.
- Secret material is expected to reside in a managed secret store rather than local files.

## AI Governance and Traceability

- Prompt templates, policy statements, and control mappings are version-controlled.
- Compliance reports must retain source-path traceability to the underlying engineering evidence.
- Material AI capability changes require documented review by the Responsible AI Council and Security Engineering.
