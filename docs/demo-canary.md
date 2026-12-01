# Demo: automatic canary rollback

Goal: prove that a bad release never reaches 100% of users.

1. Generate steady traffic:
   ```bash
   ./scripts/load.sh   # calls the frontend -> orders -> payments path in a loop
   ```
2. Open the Argo Rollouts dashboard:
   ```bash
   kubectl argo rollouts dashboard   # or: kubectl argo rollouts get rollout payments -n payments --watch
   ```
3. Ship a "bad" release - edit `gitops/values/dev/payments.yaml`:
   ```yaml
   env:
     FAILURE_RATE: "0.5"
   ```
   Commit and push to `main`. ArgoCD syncs, Argo Rollouts starts the canary at 25%.
4. The `payments-error-rate` AnalysisRun queries Prometheus every 30s.
   The 5xx ratio goes above 5%, the analysis fails and the rollout is **aborted** -
   traffic returns to the stable ReplicaSet automatically.
5. `HighErrorBudgetBurn` fires in Alertmanager with a link to the runbook.
6. Fix forward: set `FAILURE_RATE: "0"` and push again (or `git revert`).

What to say in the interview:
- Canary limits the blast radius to 25% of pods for about one minute.
- Rollback is decided by metrics, not by a human watching a dashboard.
- Git is the source of truth: the fix is also a commit, so there is an audit trail.
