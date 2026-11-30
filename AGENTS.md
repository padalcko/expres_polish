# Expres Polish repository instructions

## CTA standard

Preserve the existing CTA components and their copy. Reuse the established `.btn--primary` style and the page's current CTA layout; do not redesign CTA elements during unrelated work.

## Mandatory Pre-Commit Quality Gate

- Always use existing article templates and validated structured data.
- Never invent Schema.org properties or unsupported author information.
- Before completing any task, run `sh scripts/preflight.sh`.
- All mandatory GitHub Actions checks must pass locally before committing.
- Never commit changes when any mandatory check fails.
- Never bypass Git hooks or disable validation.
- Fix the root cause instead of suppressing errors.
- Report actual validation results, not assumed results.
- Preserve the existing URL routing architecture.
- Do not restore removed redirect rules.
- Do not run unrelated audits or expensive browser tests.

Activate the versioned hook in each clone with `git config --local core.hooksPath .githooks`.
