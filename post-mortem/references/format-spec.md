# Post-Mortem Document Format Specification

This document defines the structure and requirements for post-mortem reports.

## File Format

Post-mortem reports are Markdown files with YAML frontmatter. Files should be named using the pattern: `PM-YYYY-NNNN.md` (e.g., `PM-2024-0001.md`).

## YAML Frontmatter

### Required Fields

```yaml
---
id: PM-2024-0001                    # Unique identifier (PM-YYYY-NNNN format)
title: "Brief incident title"        # Short descriptive title (max 100 chars)
date: 2024-01-15                     # Incident date (ISO 8601)
severity: P1                         # P0 | P1 | P2 | P3 | P4
status: final                        # draft | review | final
components:                          # List of affected components
  - api-gateway
  - auth-service
tags:                                # Searchable tags
  - authentication
  - timeout
  - database
root_cause_category: code-bug        # Category from taxonomy
---
```

### Field Specifications

#### id
- Format: `PM-YYYY-NNNN`
- `YYYY`: Four-digit year of the incident
- `NNNN`: Four-digit sequential number, zero-padded
- Must be unique across all reports
- Example: `PM-2024-0042`

#### title
- Maximum 100 characters
- Should be descriptive but concise
- Avoid generic titles like "Production Issue"

#### date
- ISO 8601 format: `YYYY-MM-DD`
- Date when the incident occurred (not when the report was written)

#### severity
Valid values:
| Value | Description |
|-------|-------------|
| P0 | Critical - Major outage, data loss, security breach |
| P1 | High - Significant degradation, many users affected |
| P2 | Medium - Partial outage, workaround available |
| P3 | Low - Minor issue, limited impact |
| P4 | Minimal - No user impact, internal only |

#### status
| Value | Description |
|-------|-------------|
| draft | Initial creation, incomplete |
| review | Under team review |
| final | Approved and finalized |

#### components
- List of affected system components
- Use consistent naming across reports
- Examples: `api-gateway`, `auth-service`, `database-primary`, `cdn`

#### tags
- Lowercase, hyphen-separated
- Used for search and categorization
- Include: technology names, failure modes, affected features

#### root_cause_category
Must be one of:
- `code-bug`
- `process-change`
- `scaling-issue`
- `architectural-misalignment`
- `dependency-failure`
- `observability-gap`
- `configuration-error`
- `human-error-systemic`

### Optional Fields

```yaml
content_hash: abc123def456           # Auto-generated hash of lessons/actions
related_incidents:                    # References to related post-mortems
  - PM-2023-0089
  - PM-2024-0012
supersedes: PM-2023-0045             # This report supersedes an older one
superseded_by: PM-2024-0099          # This report was superseded
authors:                              # Report authors
  - name: Jane Doe
    role: Incident Commander
  - name: John Smith
    role: Technical Lead
reviewers:                            # Report reviewers
  - Alice Johnson
  - Bob Williams
resolution_date: 2024-01-16          # When the incident was resolved
detection_time_minutes: 15           # Time to detect
resolution_time_minutes: 120         # Time to resolve
customer_impact:                      # Detailed impact metrics
  affected_users: 50000
  error_rate_increase: 45%
  revenue_impact_usd: 10000
```

## Markdown Body Structure

### Required Sections

The following sections must be present in the document body:

#### 1. Executive Summary

```markdown
## Executive Summary

A 2-3 paragraph overview of the incident including:
- What happened
- Impact on users/systems
- Key learnings
```

#### 2. Timeline

```markdown
## Timeline

| Time (UTC) | Event |
|------------|-------|
| 14:00 | First alert triggered |
| 14:05 | On-call engineer acknowledged |
| 14:15 | Root cause identified |
| 14:45 | Fix deployed |
| 15:00 | Service fully recovered |
```

#### 3. Impact Assessment

```markdown
## Impact Assessment

### User Impact
- Number of affected users
- Error rates
- Degraded functionality

### Business Impact
- Revenue impact
- SLA violations
- Customer complaints

### Technical Impact
- Systems affected
- Data implications
```

#### 4. Root Cause Analysis

```markdown
## Root Cause Analysis

### Description
Detailed explanation of the root cause.

### Five Whys

1. **Why** did the service fail?
   → Database connection pool exhausted

2. **Why** was the connection pool exhausted?
   → Slow queries holding connections too long

3. **Why** were queries slow?
   → Missing index on frequently queried column

4. **Why** was the index missing?
   → Not included in the migration script

5. **Why** wasn't this caught in review?
   → No automated query performance testing

### Contributing Factors
- List additional factors that contributed to the incident
```

#### 5. Lessons Learned

Use the `<lesson>` tag for each lesson to enable parsing:

```markdown
## Lessons Learned

<lesson category="detection">
We need automated query performance monitoring to catch slow queries before they impact production.
</lesson>

<lesson category="prevention">
Database migrations should include automated performance testing against production-like data volumes.
</lesson>

<lesson category="response">
The runbook for database issues should include connection pool metrics as a first check.
</lesson>
```

Lesson categories:
- `detection` - Improving incident detection
- `prevention` - Preventing recurrence
- `response` - Improving incident response
- `process` - Process improvements

#### 6. Corrective Actions

```markdown
## Corrective Actions

| ID | Action | Owner | Priority | Due Date | Status |
|----|--------|-------|----------|----------|--------|
| 1 | Add missing database index | @john | P0 | 2024-01-17 | Done |
| 2 | Implement query performance monitoring | @jane | P1 | 2024-02-01 | In Progress |
| 3 | Update migration review checklist | @team | P2 | 2024-02-15 | Not Started |
```

Action status values:
- `Not Started`
- `In Progress`
- `Done`
- `Cancelled`

### Optional Sections

#### Detection
How the incident was detected (alerts, customer reports, etc.)

#### Response
Detailed response timeline and decisions made

#### What Went Well
Positive aspects of incident handling

#### Supporting Evidence
Links to dashboards, logs, or other evidence

## Validation Rules

1. **ID Format**: Must match `^PM-\d{4}-\d{4}$`
2. **Required Fields**: All required frontmatter fields must be present
3. **Enum Validation**: severity, status, and root_cause_category must use valid values
4. **Date Format**: Must be valid ISO 8601 date
5. **Section Presence**: All required sections must exist
6. **Lesson Tags**: At least one `<lesson>` tag must be present
7. **Action Table**: Corrective Actions table must have at least one row

## Content Hash Calculation

The `content_hash` field is calculated from:
1. All `<lesson>` tag contents
2. All corrective action descriptions

Algorithm: SHA-256 of concatenated content, first 12 hex characters

This hash is used for conflict detection to identify duplicate or similar lessons.
