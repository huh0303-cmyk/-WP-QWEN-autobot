# JobKorea365 read-only robots snippet inventory review

Why: public https://jobkorea365.com/robots.txt returned HTTP 200 with the five known junk-search Disallow lines but no user-agent group or Sitemap. Public https://jobkorea365.com/sitemap_index.xml was HTTP 200 valid XML. The active source and owner-level access must be verified before contemplating any live change. The unauthenticated Code Snippets collection returned 401.

Scope: one hard-coded HTTPS GET of JobKorea365's Code Snippets collection filtered by exact known name. Uses existing JOBKOREA365COM repository secret only inside the inventory step, with the already-used WP_USER. Redirects disabled. Does not print credentials, arbitrary raw response or code, and does not write to WP or GSC. The result exposes the exact matched snippet ID, active boolean, normalized repo-code equality and SHA-256, or a failure/ambiguity. No broad deployment or credential extraction.

Workflow is manual-only, with GitHub contents:read and no checkout persistence. Ten synthetic tests cover exact/missing/multiple/inactive/mismatched/wrong-shaped results. There are no production source modifications, no scheduled or push trigger, and no actual auth probe until manual dispatch is separately possible. A successful inventory is evidence for later review, not automatic permission to edit. Do not rerun on auth failures.

GitHub workflow_dispatch requires workflow definition on default branch per https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch ; repo default branch main and new path absent. Review branch alone cannot dispatch. Do not merge or dispatch without explicit direction. No AdSense review or sitemap submission in this workflow.
