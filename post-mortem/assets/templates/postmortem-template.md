---
id: PM-YYYY-NNNN
title: "Brief incident title"
date: YYYY-MM-DD
severity: P0
status: draft
components:
  - component-1
  - component-2
tags:
  - tag1
  - tag2
root_cause_category: code-bug
related_incidents: []
authors:
  - name: Your Name
    role: Incident Commander
---

## Executive Summary

<!-- 2-3 paragraphs summarizing what happened, the impact, and key learnings -->

On [DATE], [BRIEF DESCRIPTION OF WHAT HAPPENED]. The incident lasted approximately [DURATION] and affected [SCOPE OF IMPACT].

The root cause was [BRIEF ROOT CAUSE]. We have identified [N] corrective actions to prevent recurrence.

Key learnings include [1-2 KEY TAKEAWAYS].

## Timeline

<!-- All times in UTC -->

| Time (UTC) | Event |
|------------|-------|
| HH:MM | First indication of issue (alert/customer report/etc.) |
| HH:MM | On-call engineer acknowledged |
| HH:MM | Initial investigation began |
| HH:MM | Root cause identified |
| HH:MM | Mitigation applied |
| HH:MM | Service fully recovered |
| HH:MM | Incident declared resolved |

## Impact Assessment

### User Impact

<!-- Quantify the impact on users -->

- **Affected Users**: [NUMBER or PERCENTAGE]
- **Error Rate**: [X%] increase during incident
- **Affected Functionality**: [LIST FEATURES/SERVICES]
- **Duration of Impact**: [MINUTES/HOURS]

### Business Impact

<!-- Quantify business impact where possible -->

- **SLA Impact**: [Yes/No - details]
- **Revenue Impact**: [ESTIMATE if applicable]
- **Customer Complaints**: [NUMBER]

### Technical Impact

<!-- Describe technical implications -->

- **Systems Affected**: [LIST]
- **Data Impact**: [None/Delayed/Lost/Corrupted]
- **Cascading Effects**: [DESCRIBE if any]

## Detection

<!-- How was the incident discovered? -->

The incident was detected via [ALERT NAME/CUSTOMER REPORT/MONITORING] at [TIME].

**Time to Detect (TTD)**: [MINUTES] from first customer impact to detection

### Detection Gaps

<!-- What could have helped detect sooner? -->

- [GAP 1]
- [GAP 2]

## Root Cause Analysis

### Description

<!-- Detailed technical explanation of what went wrong -->

[DETAILED EXPLANATION OF THE ROOT CAUSE]

### Five Whys

1. **Why** [SYMPTOM]?
   → [ANSWER 1]

2. **Why** [ANSWER 1]?
   → [ANSWER 2]

3. **Why** [ANSWER 2]?
   → [ANSWER 3]

4. **Why** [ANSWER 3]?
   → [ANSWER 4]

5. **Why** [ANSWER 4]?
   → [ROOT CAUSE]

### Contributing Factors

<!-- Additional factors that contributed to the incident or its severity -->

- [FACTOR 1]
- [FACTOR 2]
- [FACTOR 3]

## Response

<!-- How was the incident handled? -->

### What Went Well

- [POSITIVE 1]
- [POSITIVE 2]

### What Could Be Improved

- [IMPROVEMENT 1]
- [IMPROVEMENT 2]

## Lessons Learned

<!-- Use <lesson> tags for each lesson to enable parsing -->

<lesson category="detection">
[LESSON ABOUT IMPROVING DETECTION]
</lesson>

<lesson category="prevention">
[LESSON ABOUT PREVENTING RECURRENCE]
</lesson>

<lesson category="response">
[LESSON ABOUT IMPROVING INCIDENT RESPONSE]
</lesson>

<lesson category="process">
[LESSON ABOUT PROCESS IMPROVEMENTS]
</lesson>

## Corrective Actions

<!-- Track all action items with owners and due dates -->

| ID | Action | Owner | Priority | Due Date | Status |
|----|--------|-------|----------|----------|--------|
| 1 | [IMMEDIATE FIX] | @owner | P0 | YYYY-MM-DD | Done |
| 2 | [SHORT-TERM IMPROVEMENT] | @owner | P1 | YYYY-MM-DD | In Progress |
| 3 | [LONG-TERM IMPROVEMENT] | @owner | P2 | YYYY-MM-DD | Not Started |

## Supporting Evidence

<!-- Links to dashboards, logs, graphs, etc. -->

- [Dashboard Link]()
- [Relevant Logs]()
- [Graphs/Charts]()

## Appendix

<!-- Additional technical details, debugging notes, etc. -->
