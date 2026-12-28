# Run the bot every week on GitHub

1. **Allow it to open pull requests.** Go to **Settings > Actions > General >
   Workflow permissions** and tick *Allow GitHub Actions to create and approve pull
   requests*.
2. **Add an API key (optional).** Go to **Settings > Secrets and variables > Actions >
   New repository secret**. Name it `ANTHROPIC_API_KEY`. Without it you get a linked
   reading list instead of an article.
3. **Test it.** Open the **Actions** tab, choose *Weekly LatAm Recap* and select
   **Run workflow**. A pull request with the draft should appear within a few minutes.
4. **Review and post.** Check the draft, copy it to LinkedIn, then merge the pull
   request to archive it. Merging does not publish anything.

## Schedule

It runs at 21:00 UTC on Sunday. In Melbourne that is 7am Monday in winter (AEST) and
8am Monday in summer (AEDT).

## If something looks wrong

Run `python scripts/validate_sources.py`. It lists feeds that are dead or stale.
Google News sometimes limits requests, so try again later before removing a source.
