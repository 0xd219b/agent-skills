# Code Review Integration Guide

This guide describes how to integrate post-mortem lessons into code review workflows to prevent recurring incidents.

## Pre-Review Search

Before reviewing a PR that modifies critical components, search for related incidents:

```bash
# Find incidents related to components being modified
python scripts/search_postmortems.py <postmortems_dir> \
  --components api-gateway,auth-service \
  --format brief

# Find high-severity incidents in the same area
python scripts/search_postmortems.py <postmortems_dir> \
  --components api-gateway \
  --severity P0,P1 \
  --format table
```

## Review Checklist

When reviewing code that touches components with historical incidents, apply this checklist:

### General Checks

- [ ] Have I searched for related post-mortems?
- [ ] Am I aware of past incidents in these components?
- [ ] Does this change address any open corrective actions?
- [ ] Could this change reintroduce a past issue?

### By Root Cause Category

#### For components with `code-bug` history:

- [ ] Edge cases handled (null, empty, boundary values)
- [ ] Error handling is comprehensive
- [ ] Race conditions considered
- [ ] Memory management reviewed (if applicable)
- [ ] Input validation present

#### For components with `scaling-issue` history:

- [ ] Connection/resource pooling appropriate
- [ ] Pagination implemented for large datasets
- [ ] Caching strategy considered
- [ ] Rate limiting in place
- [ ] Circuit breakers for dependencies

#### For components with `configuration-error` history:

- [ ] Configuration changes documented
- [ ] Defaults are safe
- [ ] Validation for config values
- [ ] Environment-specific configs separated
- [ ] Secrets properly managed

#### For components with `observability-gap` history:

- [ ] Appropriate logging added
- [ ] Metrics exposed for new functionality
- [ ] Error cases logged with context
- [ ] Distributed tracing propagated
- [ ] Alerts considered for new failure modes

#### For components with `dependency-failure` history:

- [ ] Timeouts configured for external calls
- [ ] Retry logic with backoff
- [ ] Fallback behavior defined
- [ ] Circuit breaker patterns used
- [ ] Dependency health checks

#### For components with `process-change` history:

- [ ] Migration is reversible
- [ ] Feature flags for gradual rollout
- [ ] Backward compatibility maintained
- [ ] Deployment can be rolled back

## Risk Assessment Template

For changes to components with significant incident history, include a risk assessment in the PR:

```markdown
## Risk Assessment

### Related Incidents
- PM-2024-0015: Authentication timeout during peak load
- PM-2024-0023: Token validation race condition

### Lessons Applied
- Added connection pool monitoring (from PM-2024-0015)
- Implemented mutex for token cache updates (from PM-2024-0023)

### Risk Mitigation
- [ ] Unit tests cover edge cases from PM-2024-0023
- [ ] Load test planned before production deployment
- [ ] Monitoring dashboard updated with new metrics

### Rollback Plan
1. Revert commit via CI/CD
2. No data migration required
3. Feature flag available for gradual rollout
```

## Integration Examples

### GitHub Actions Workflow

```yaml
name: Post-Mortem Check

on:
  pull_request:
    types: [opened, synchronize]

jobs:
  check-postmortems:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Get changed files
        id: changed
        run: |
          echo "files=$(git diff --name-only origin/main...HEAD | tr '\n' ',')" >> $GITHUB_OUTPUT

      - name: Extract components
        id: components
        run: |
          # Map file paths to components
          # Customize this mapping for your project
          components=""
          for file in $(echo "${{ steps.changed.outputs.files }}" | tr ',' '\n'); do
            if [[ $file == src/api/* ]]; then
              components="$components,api-gateway"
            elif [[ $file == src/auth/* ]]; then
              components="$components,auth-service"
            fi
          done
          echo "components=${components#,}" >> $GITHUB_OUTPUT

      - name: Search related incidents
        if: steps.components.outputs.components != ''
        run: |
          python scripts/search_postmortems.py postmortems/ \
            --components ${{ steps.components.outputs.components }} \
            --severity P0,P1,P2 \
            --format table > incident_report.md

          if [ -s incident_report.md ]; then
            echo "## Related Post-Mortems" >> $GITHUB_STEP_SUMMARY
            cat incident_report.md >> $GITHUB_STEP_SUMMARY
          fi
```

### Pre-commit Hook

```bash
#!/bin/bash
# .git/hooks/pre-commit

# Get staged files
staged_files=$(git diff --cached --name-only)

# Map to components (customize for your project)
components=""
for file in $staged_files; do
  case $file in
    src/api/*) components="$components,api-gateway" ;;
    src/auth/*) components="$components,auth-service" ;;
    src/db/*) components="$components,database" ;;
  esac
done

# Remove leading comma and deduplicate
components=$(echo "${components#,}" | tr ',' '\n' | sort -u | tr '\n' ',' | sed 's/,$//')

if [ -n "$components" ]; then
  echo "Checking for related post-mortems..."

  # Search for high-severity incidents
  results=$(python scripts/search_postmortems.py postmortems/ \
    --components "$components" \
    --severity P0,P1 \
    --format brief 2>/dev/null)

  if [ -n "$results" ]; then
    echo ""
    echo "=== RELATED INCIDENTS ==="
    echo "$results"
    echo ""
    echo "Review these incidents before proceeding."
    echo "Press Enter to continue or Ctrl+C to abort..."
    read -r
  fi
fi
```

### VS Code Task

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Search Related Incidents",
      "type": "shell",
      "command": "python",
      "args": [
        "scripts/search_postmortems.py",
        "postmortems/",
        "--components",
        "${input:components}",
        "--format",
        "table"
      ],
      "problemMatcher": []
    }
  ],
  "inputs": [
    {
      "id": "components",
      "type": "promptString",
      "description": "Components to search (comma-separated)"
    }
  ]
}
```

## Review Comments

When reviewing code and you notice potential issues related to past incidents, use comments like:

```
This pattern is similar to what caused PM-2024-0015. Consider:
- Adding a timeout for this external call
- Implementing a circuit breaker
- Adding metrics to track latency
```

```
Based on lessons from PM-2024-0023, this concurrent access
to the cache should be protected with a mutex to prevent
race conditions.
```

## Tracking Coverage

Periodically review whether post-mortem lessons are being applied:

```bash
# Find incidents with open corrective actions
python scripts/search_postmortems.py postmortems/ \
  --text "Status: Not Started" \
  --format table

# Aggregate lessons by component to identify hotspots
python scripts/aggregate_lessons.py postmortems/ \
  --by component
```
