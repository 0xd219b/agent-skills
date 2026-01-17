# Root Cause Taxonomy

This document defines the classification system for post-mortem root causes. Consistent categorization enables trend analysis and pattern detection across incidents.

## Categories

### 1. code-bug

**Definition**: Errors in application logic or implementation.

**Examples**:
- Off-by-one errors
- Null pointer exceptions
- Race conditions
- Memory leaks
- Incorrect algorithm implementation
- Type mismatches
- Boundary condition failures

**Indicators**:
- Stack traces point to application code
- Issue reproducible with specific inputs
- Fix involves code changes

**Prevention Strategies**:
- Comprehensive unit testing
- Static analysis tools
- Code review focus on edge cases
- Property-based testing

---

### 2. process-change

**Definition**: Failures caused by deployment, release, or operational process issues.

**Examples**:
- Failed deployment rollback
- Incomplete migration execution
- Incorrect release ordering
- Missing deployment dependencies
- Feature flag misconfiguration during rollout
- Canary analysis failures

**Indicators**:
- Issue coincides with recent deployment
- Rollback resolves the issue
- Worked in previous version

**Prevention Strategies**:
- Automated deployment pipelines
- Canary deployments
- Deployment checklists
- Automated rollback triggers

---

### 3. scaling-issue

**Definition**: Failures due to capacity limits, load, or resource exhaustion.

**Examples**:
- Connection pool exhaustion
- Memory exhaustion (OOM)
- CPU saturation
- Disk space exhaustion
- Rate limit exceeded
- Queue backlog overflow
- Thread pool exhaustion

**Indicators**:
- Correlated with traffic/load spikes
- Resource metrics at limits
- Gradual degradation pattern

**Prevention Strategies**:
- Load testing
- Capacity planning
- Auto-scaling configuration
- Resource monitoring and alerting
- Circuit breakers

---

### 4. architectural-misalignment

**Definition**: Issues stemming from design decisions, technical debt, or system architecture limitations.

**Examples**:
- Single point of failure
- Tight coupling between services
- Synchronous dependencies causing cascading failures
- Schema design limitations
- Lack of proper isolation
- Missing retry/backoff mechanisms

**Indicators**:
- Issue is "working as designed" but design is flawed
- Fix requires architectural changes
- Multiple past incidents with same root pattern

**Prevention Strategies**:
- Architecture reviews
- Technical debt tracking
- Chaos engineering
- Design for failure principles

---

### 5. dependency-failure

**Definition**: Failures caused by external services, libraries, or infrastructure dependencies.

**Examples**:
- Third-party API outage
- Library bug in new version
- Cloud provider service disruption
- DNS resolution failures
- CDN issues
- Certificate expiration (external)

**Indicators**:
- Issue correlates with external service status
- Multiple services affected simultaneously
- No internal code changes coincide

**Prevention Strategies**:
- Vendor redundancy
- Fallback mechanisms
- Dependency health monitoring
- SLA tracking for dependencies
- Version pinning for libraries

---

### 6. observability-gap

**Definition**: Failures to detect, diagnose, or respond due to monitoring, logging, or alerting deficiencies.

**Examples**:
- Missing metrics for critical paths
- Alert fatigue causing ignored alerts
- Insufficient log detail for diagnosis
- Missing distributed tracing
- Incorrect alert thresholds
- Dashboard gaps

**Indicators**:
- Incident discovered by customers, not alerts
- Long time-to-detect (TTD)
- Difficult root cause identification
- "We didn't know X was happening"

**Prevention Strategies**:
- Observability audits
- SLO-based alerting
- Runbook maintenance
- Regular alert review
- Synthetic monitoring

---

### 7. configuration-error

**Definition**: Incorrect settings, parameters, or infrastructure configuration.

**Examples**:
- Wrong environment variables
- Incorrect resource limits
- Security group misconfiguration
- DNS record errors
- TLS/SSL certificate issues
- Feature flag errors
- Infrastructure-as-code mistakes

**Indicators**:
- Configuration change correlates with issue
- Works in one environment but not another
- Fix involves configuration change only

**Prevention Strategies**:
- Configuration validation
- Infrastructure-as-code review
- Configuration drift detection
- Environment parity checks
- Secrets management

---

### 8. human-error-systemic

**Definition**: Mistakes caused by process gaps, unclear procedures, or system design that doesn't prevent errors.

**Examples**:
- Running commands in wrong environment
- Skipping checklist steps
- Misunderstanding runbook instructions
- Incorrect manual data entry
- Miscommunication during handoff

**Indicators**:
- "Someone did X wrong" but system allowed it
- Procedure was unclear or missing
- Training gap identified
- System could have prevented the error

**Prevention Strategies**:
- Automation of error-prone tasks
- Clear runbooks and checklists
- Environment safeguards (production protection)
- Required confirmations for dangerous operations
- Training and documentation

**Note**: This category focuses on systemic improvements, not individual blame. The goal is to make the "right thing easy and the wrong thing hard."

---

## Category Selection Guidelines

When categorizing a root cause:

1. **Focus on the primary cause**: Choose the category that best describes the fundamental issue, not symptoms.

2. **Consider the fix**: What type of change prevents recurrence?
   - Code change → `code-bug`
   - Architecture change → `architectural-misalignment`
   - Process change → `process-change` or `human-error-systemic`
   - Configuration change → `configuration-error`

3. **Multiple causes**: If multiple factors contributed, choose the most impactful one for the primary category and document others as contributing factors.

4. **When in doubt**:
   - If it's about capacity/load → `scaling-issue`
   - If it's about external services → `dependency-failure`
   - If it's about monitoring → `observability-gap`
   - If it's about deployment → `process-change`

## Trend Analysis

Regular analysis by category can reveal systemic issues:

| Pattern | Possible Interpretation |
|---------|------------------------|
| High `code-bug` count | Need better testing/review |
| High `process-change` count | Deployment pipeline issues |
| High `configuration-error` count | Need better config management |
| High `observability-gap` count | Monitoring investment needed |
| High `human-error-systemic` count | Automation opportunities |
