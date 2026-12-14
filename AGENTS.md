# Expres Polish repository instructions

## CTA standard

Preserve the existing CTA components and their copy. Reuse the established `.btn--primary` style and the page's current CTA layout; do not redesign CTA elements during unrelated work.

## Blog card test badges

When an article contains an interactive quiz, the shared blog card generator must display `Тест 🔥` in both Ukrainian and Russian. Determine this badge from the quiz markup in the article fragment, not from a per-article badge value. Never use `Інтерактивний тест` or `Интерактивный тест` as a blog card badge. Preserve existing non-test topical badges.

## Internal URL Contract

- All new internal links must use canonical URLs from the centralized route registry.
- Do not invent URLs from article titles or use legacy HTML addresses in new content.
- HTML, Markdown, and AI resources must use the shared URL normalization in `scripts/url_routes.py`.
- Known legacy addresses are normalized automatically; unknown internal routes must stop generation with a clear source-file error.
- Do not normalize historical addresses intentionally retained in the redirect registry.
- Do not bypass route checks by creating placeholder pages or redirects.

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
