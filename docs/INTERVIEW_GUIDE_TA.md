# இன்டர்வியூ கையேடு (தமிழ்)

இந்த repo-வை வைத்து இன்டர்வியூவில் எப்படிப் பேசுவது என்பதற்கான குறிப்புகள். ஒவ்வொரு பதிலும் repo-வில் உள்ள ஒரு குறிப்பிட்ட file-ஐச் சுட்டிக்காட்டுகிறது. இன்டர்வியூவர் "காட்டுங்கள்" என்று கேட்டால் உடனே திறந்து காட்டலாம்.

## 2 நிமிட project pitch

> "இது ஒரு 3-tier e-commerce system. இதை EKS-ல் production-style-ல் கட்டியிருக்கிறேன். Infrastructure முழுவதும் Terraform மூலம் உருவாக்கப்படுகிறது, state S3-லும் lock DynamoDB-லும் இருக்கிறது. GitHub Actions OIDC மூலம் AWS-ஐ அணுகுகிறது, அதனால் static keys எதுவும் இல்லை. CI-ல் test, Trivy scan, SBOM உருவாக்கம் நடக்கும். அதன் பிறகு image tag-ஐ மட்டும் Git-ல் commit செய்யும். ArgoCD அந்த மாற்றத்தை sync செய்யும். Argo Rollouts canary deploy செய்து, Prometheus error rate 5%-ஐத் தாண்டினால் தானாக rollback செய்யும். Node scaling-ஐ Karpenter spot instances மூலம் கையாளுகிறது. DB secrets Secrets Manager-லிருந்து External Secrets மூலம் வருகின்றன."

## அடிக்கடி கேட்கப்படும் கேள்விகள்

**1. GitHub Actions-லிருந்து AWS-க்கு எப்படி authenticate செய்கிறீர்கள்?**
OIDC மூலம். GitHub ஒரு JWT token தருகிறது. IAM role-ன் trust policy-ல் `sub` claim-ஐ `repo:owner/repo:ref:refs/heads/main` என்று கட்டுப்படுத்தியிருக்கிறேன். அதனால் main branch மட்டுமே ECR-க்கு push செய்ய முடியும். PR-களுக்கு read-only plan role மட்டும். File: `terraform/bootstrap/main.tf`.

**2. Terraform state lock ஏன் தேவை? Lock மாட்டிக்கொண்டால் என்ன செய்வீர்கள்?**
இரண்டு apply ஒரே நேரத்தில் ஓடினால் state கெட்டுவிடும். அதைத் தடுக்கவே DynamoDB lock. Pipeline crash ஆகி lock அப்படியே நின்றுவிட்டால், யாரும் apply செய்யவில்லை என்று உறுதிசெய்த பிறகு `terraform force-unlock <id>` பயன்படுத்துவேன். கூடுதலாக workflow-ல் `concurrency: terraform-dev` வைத்திருக்கிறேன்.

**3. Deployment-ஐ ஏன் CI-ல் `kubectl apply` மூலம் செய்யவில்லை?**
GitOps காரணமாக. CI-க்கு cluster credentials தேவையில்லை, அதனால் அது pull model ஆகிறது. Git-ல் audit trail கிடைக்கிறது. Rollback என்பது வெறும் `git revert`. யாராவது cluster-ல் கையால் மாற்றம் செய்தால் ArgoCD self-heal அதை மீண்டும் பழைய நிலைக்குக் கொண்டுவரும். File: `gitops/argocd/`.

**4. Canary rollback எப்படி வேலை செய்கிறது?**
Steps இப்படி: 25% → 1 நிமிடம் காத்திருப்பு → 50% → 100%. இதன் நடுவே AnalysisTemplate ஒவ்வொரு 30 விநாடிக்கும் Prometheus-ல் 5xx ratio-வைச் சரிபார்க்கும். அது 5%-ஐத் தாண்டினால் rollout abort ஆகும். File: `helm/microservice/templates/analysistemplate.yaml`. Demo செய்முறை: `docs/demo-canary.md`.

**5. Karpenter-க்கும் Cluster Autoscaler-க்கும் என்ன வித்தியாசம்?**
Cluster Autoscaler, ஏற்கனவே உள்ள node group-களின் அளவை மட்டுமே கூட்டும் அல்லது குறைக்கும். Karpenter, pending pod-களுக்கு ஏற்ற instance type-ஐ நேரடியாகத் தேர்ந்தெடுத்து உருவாக்கும். அது spot, on-demand இரண்டையும் பயன்படுத்தும். Consolidation மூலம் பயன்படாத node-களை நீக்கி cost-ஐக் குறைக்கும். File: `gitops/manifests/karpenter/nodepool.yaml`.

**6. Spot instance interrupt ஆனால் என்ன ஆகும்?**
Interruption எச்சரிக்கை SQS queue-க்கு வரும். Terraform-ல் `module.karpenter` அதை உருவாக்குகிறது. அந்த எச்சரிக்கையைப் பார்த்ததும் Karpenter node-ஐ cordon செய்து drain செய்யும். PDB (`minAvailable: 1`), ஒன்றுக்கு மேற்பட்ட replicas, zone topology spread ஆகியவை இருப்பதால் downtime இருக்காது.

**7. Secrets-ஐ எப்படி நிர்வகிக்கிறீர்கள்?**
Terraform random password உருவாக்கி Secrets Manager-ல் சேமிக்கிறது. External Secrets Operator, Pod Identity மூலம் அதைப் படித்து Kubernetes Secret-ஆக sync செய்கிறது. Git-லோ, CI logs-லோ password எங்கும் தெரியாது. அடுத்த கட்ட மேம்பாடு: rotation.

**8. SLO, error budget என்றால் என்ன?**
இந்த repo-வில் SLO = 99% requests வெற்றி. அதாவது error budget 1%. Error budget-ஐ சாதாரண வேகத்தை விட 14.4 மடங்கு வேகமாகச் செலவழித்தால் உடனே critical alert வரும். File: `gitops/manifests/monitoring/slo-alerts.yaml`.

**9. Container security-க்கு என்ன செய்திருக்கிறீர்கள்?**
- Non-root user (10001), read-only root filesystem, எல்லா capabilities-ம் drop, seccomp RuntimeDefault.
- Trivy scan, fixable HIGH/CRITICAL இருந்தால் build fail ஆகும்.
- SBOM, immutable ECR tags.

**10. Cost-ஐ எப்படிக் கட்டுப்படுத்துவீர்கள்?**
Dev-ல் single NAT, Karpenter spot-first + consolidation, ECR lifecycle policy, single-AZ RDS. மேலும், demo முடிந்ததும் `destroy` workflow ஓட்டிவிடுவேன்.

## "Production-ல் என்ன மாற்றுவீர்கள்?" (நிச்சயம் கேட்பார்கள்)

- Apply role-க்கு AdministratorAccess பதிலாக least-privilege policy அல்லது permission boundary.
- ஒவ்வொரு AZ-க்கும் தனி NAT gateway, Multi-AZ RDS, deletion protection.
- EKS API endpoint-ஐ private ஆக்குவது.
- Cosign image signing, Kyverno admission policies.
- dev → staging → prod promotion PR மூலம். Prod-க்கு manual approval.
- Secrets rotation, KMS CMK.

## Troubleshooting கதைகள் (STAR முறையில் சொல்லுங்கள்)

1. **ExternalSecret sync ஆகவில்லை.** காரணம்: Pod Identity association வேறு namespace-ல் இருந்தது. எப்படிக் கண்டுபிடித்தேன்: `kubectl describe externalsecret`-ல் AccessDenied error. தீர்வு: Terraform-ல் namespace-ஐத் திருத்தினேன்.
2. **Karpenter node உருவாக்கவில்லை.** காரணம்: subnet-ல் `karpenter.sh/discovery` tag இல்லை. Karpenter logs-ல் "no subnets found" என்று காட்டியது.
3. **Terraform destroy மாட்டிக்கொண்டது.** காரணம்: ArgoCD உருவாக்கிய ALB, VPC delete ஆவதைத் தடுத்தது. தீர்வு: முதலில் ingress-ஐ நீக்கும்படி destroy workflow-ஐ மாற்றினேன்.

இவற்றை நீங்களே deploy செய்யும்போது உண்மையில் சந்தித்தவற்றை வைத்து மாற்றி எழுதுங்கள். சொந்த அனுபவத்திலிருந்து சொல்லும் கதைதான் இன்டர்வியூவில் நம்பகமாக இருக்கும்.
