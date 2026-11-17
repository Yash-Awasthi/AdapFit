## Description

<!-- Brief description of changes -->

## Type of Change

- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing

- [ ] Tests pass (`python -m pytest tests/ -v`)
- [ ] New tests added (if applicable)
- [ ] Manual testing completed

## Checklist

- [ ] Code follows project style guidelines
- [ ] Type hints on all public functions
- [ ] Docstrings updated (if applicable)
- [ ] No database calls in service functions
- [ ] README updated (if applicable)

## State

- [ ] Does this write user data? Where does it live after a restart?
      (Answer one of: durable via `per_user`/`shared` — name the namespace;
      process-local on purpose — record the reason in
      `backend/scripts/state_audit_decisions.json`; no user data.)
- [ ] `uv run python -m scripts.audit_service_state --check` passes, and
      `docs/STATE-AUDIT.md` is regenerated if a stateful attribute changed

## Screenshots (if applicable)

<!-- Add screenshots for UI changes -->
