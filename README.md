<<<<<<< HEAD
# AgroAdvise
=======
# AgroAdvise v4 (Four-Engine GitHub Layout)

- `engine-1-data-integrity/agroadvise_database.sql` — Schema, keys, constraints, and seed data.
- `engine-2-logic-and-rule/advisory_engine.py` — Hand-built binary min-heap (`AdvisoryPriorityQueue`) and crop advisory rule logic.
- `engine-3-interface-and-access/routes_and_views.py` — Role views, request handling, ownership checks, and server-side re-validation.
- `engine-4-testing-and-validation/test_agroadvise_integration.py` — Integration tests.
- `engine-4-testing-and-validation/sdlc_validation_report.md` — Test table, defect log, root cause notes, and release summary.

## Push Commands
```bash
git init
git add .
git commit -m "feat(agroadvise-v4): split project into four independent engines"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
git tag v4.0.0
git push origin v4.0.0
```
>>>>>>> 3a22562 (feat(agroadvise-v4): organize project into four independent engines)
