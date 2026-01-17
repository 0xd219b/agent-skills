---
name: post-mortem
description: Software development quality retrospective system for creating, managing, and searching post-mortem reports. Helps teams learn from incidents, detect conflicts between reports, and integrate lessons learned into code reviews.
---

# Post-Mortem Skill

A comprehensive system for managing software development post-mortem reports, enabling teams to learn from incidents and prevent recurring issues.

## Core Capabilities

1. **Create Post-Mortem Reports** - Generate structured incident reports following best practices
2. **Search & Retrieve** - Find relevant historical incidents for context
3. **Conflict Detection** - Identify overlapping or contradictory lessons
4. **Knowledge Aggregation** - Synthesize patterns across multiple incidents
5. **Code Review Integration** - Apply historical lessons during PR reviews

## Workflows

### Creating a New Post-Mortem Report

When the user wants to create a new post-mortem report:

1. **Gather incident information** by asking:
   - What happened? (Brief incident description)
   - When did it occur? (Date and timeline)
   - What was the severity/impact? (P0-P4)
   - Which components were affected?
   - What was the root cause?

2. **Generate the next available ID**:
   ```bash
   python $SKILL_DIR/scripts/validate_postmortem.py --check-id <postmortems_directory>
   ```

3. **Create the report** using the template at `$SKILL_DIR/assets/templates/postmortem-template.md`

4. **Validate the report**:
   ```bash
   python $SKILL_DIR/scripts/validate_postmortem.py <report_path>
   ```

5. **Check for conflicts** with existing reports:
   ```bash
   python $SKILL_DIR/scripts/detect_conflicts.py <postmortems_directory> --new <report_path>
   ```

### Searching Post-Mortem Reports

When the user needs to find relevant incidents:

```bash
# Search by tags
python $SKILL_DIR/scripts/search_postmortems.py <directory> --tags database,timeout

# Search by component
python $SKILL_DIR/scripts/search_postmortems.py <directory> --components auth-service

# Search by root cause category
python $SKILL_DIR/scripts/search_postmortems.py <directory> --category code-bug

# Search by severity
python $SKILL_DIR/scripts/search_postmortems.py <directory> --severity P0,P1

# Full-text search
python $SKILL_DIR/scripts/search_postmortems.py <directory> --text "memory leak"

# Combine filters
python $SKILL_DIR/scripts/search_postmortems.py <directory> --components api-gateway --severity P0,P1 --format table
```

### Code Review Integration

When reviewing a PR that touches specific components:

1. **Search for related incidents**:
   ```bash
   python $SKILL_DIR/scripts/search_postmortems.py <postmortems_dir> --components <affected_components> --format brief
   ```

2. **Review the code-review-guide** at `$SKILL_DIR/references/code-review-guide.md`

3. **Apply the checklist** from relevant lessons learned

4. **Document risk assessment** if the changes touch areas with historical incidents

### Aggregating Lessons Learned

To generate knowledge reports:

```bash
# Aggregate by root cause category
python $SKILL_DIR/scripts/aggregate_lessons.py <directory> --by category

# Aggregate by component
python $SKILL_DIR/scripts/aggregate_lessons.py <directory> --by component

# Generate trend analysis
python $SKILL_DIR/scripts/aggregate_lessons.py <directory> --trends --period quarterly
```

### Detecting Conflicts

To find conflicts between post-mortem reports:

```bash
# Full conflict analysis
python $SKILL_DIR/scripts/detect_conflicts.py <directory>

# Check specific report against existing
python $SKILL_DIR/scripts/detect_conflicts.py <directory> --new <new_report_path>

# Output as JSON for integration
python $SKILL_DIR/scripts/detect_conflicts.py <directory> --format json
```

## Reference Documents

- **Format Specification**: `$SKILL_DIR/references/format-spec.md` - Complete document format and field definitions
- **Root Cause Taxonomy**: `$SKILL_DIR/references/root-cause-taxonomy.md` - Classification system for root causes
- **Code Review Guide**: `$SKILL_DIR/references/code-review-guide.md` - Integration with code review workflows

## Root Cause Categories

The following categories are used for classifying root causes (see `references/root-cause-taxonomy.md` for details):

| Category | Description |
|----------|-------------|
| `code-bug` | Logic errors, off-by-one, null pointer, etc. |
| `process-change` | Deployment, rollout, or process failures |
| `scaling-issue` | Capacity, load, or resource exhaustion |
| `architectural-misalignment` | Design limitations or technical debt |
| `dependency-failure` | External service or library issues |
| `observability-gap` | Monitoring, alerting, or logging failures |
| `configuration-error` | Misconfigurations in settings or infrastructure |
| `human-error-systemic` | Process gaps leading to human mistakes |

## Severity Levels

| Level | Criteria |
|-------|----------|
| P0 | Critical - Major outage, data loss, security breach |
| P1 | High - Significant degradation, many users affected |
| P2 | Medium - Partial outage, workaround available |
| P3 | Low - Minor issue, limited impact |
| P4 | Minimal - No user impact, internal only |

## Best Practices

1. **Blameless Culture**: Focus on systemic improvements, not individual blame
2. **Timely Documentation**: Complete post-mortems within 5 business days
3. **Actionable Items**: Every lesson should have concrete corrective actions
4. **Cross-Reference**: Link related incidents to build knowledge graphs
5. **Regular Review**: Periodically review aggregate reports for patterns
