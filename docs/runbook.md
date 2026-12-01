# Runbook

## High error rate
Alert: `HighErrorBudgetBurn` - 5xx ratio above 14.4% of the 1% error budget.

1. Which service? `kubectl get rollouts -A` - is a canary in progress?
   If yes: `kubectl argo rollouts abort <svc> -n <svc>` (usually already done by analysis).
2. Recent change? `git log -5 -- gitops/values/dev/` and ArgoCD history.
3. Pod health: `kubectl get pods -n <svc>`, `kubectl logs -n <svc> deploy/<svc> --tail=100`.
4. Dependency down? orders -> payments -> check payments first. orders `/readyz` returns 503 when RDS is unreachable.
5. Mitigate first (rollback / scale), investigate later. Write a postmortem for anything over 10 minutes.

## High latency
Alert: `HighLatencyP95` - p95 above 500ms for 5 minutes.

1. CPU throttling? `kubectl top pods -n <svc>`; check HPA: `kubectl get hpa -n <svc>`.
2. Pending pods? `kubectl get pods -A --field-selector=status.phase=Pending` -> Karpenter logs:
   `kubectl logs -n kube-system -l app.kubernetes.io/name=karpenter --tail=100`.
3. Database: RDS Performance Insights for orders.

## Pod stuck in CrashLoopBackOff
`kubectl describe pod`, `kubectl logs --previous`. Common causes here: missing `orders-db` secret
(check `kubectl get externalsecret -n orders`), wrong image tag, readiness probe failing.

## ArgoCD app OutOfSync / Degraded
`kubectl get applications -n argocd`, then `argocd app diff <app>`. Self-heal reverts manual
`kubectl edit` changes - make the change in Git instead.
