# GitOps real experiment (apne laptop par)

Chahiye: 8 GB RAM, internet, GitHub account. Commands Windows PowerShell ke hain.

## 1. Software install
    winget install Docker.DockerDesktop
    winget install Kubernetes.kind
    winget install Kubernetes.kubectl
    winget install Git.Git
    winget install Python.Python.3.12
Restart karein, Docker Desktop kholein, phir naya PowerShell kholein.

## 2. GitHub repo
1. GitHub par public repo `gitops-test` banayein (README ke saath, branch `main`).
2. Clone karein: `git clone https://github.com/YOUR-USERNAME/gitops-test.git`
3. Is folder ki sari files us folder mein copy karein.
4. `argocd-app.yaml` mein YOUR-USERNAME badlein.
5. `git add .` , `git commit -m "start"` , `git push`

## 3. Cluster aur Argo CD (repo folder ke andar)
    kind create cluster --name gitops
    kubectl create namespace argocd
    kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
    kubectl wait --for=condition=Ready pod --all -n argocd --timeout=600s
    kubectl patch configmap argocd-cm -n argocd --patch-file polling.yaml
    kubectl rollout restart statefulset argocd-application-controller -n argocd
    kubectl rollout restart deployment argocd-repo-server -n argocd
    kubectl apply -f argocd-app.yaml
    kubectl get application -n argocd     (Synced aur Healthy aana chahiye)

## 4. Experiment
    python experiment.py refresh     webhook jaisa (turant refresh)
    python experiment.py poll        180 s polling (lagbhag 1 ghanta)
    python experiment.py drift       manual change theek hone ka time
    python experiment.py rollback    git revert se recovery
Har result `results.csv` mein save hota hai. Laptop ko sleep mein na jaane dein.

## 5. Likhne se pehle note karein
    kubectl version
    kubectl get deployment argocd-server -n argocd -o jsonpath="{.spec.template.spec.containers[0].image}"
Laptop ka CPU aur RAM bhi likhein.

## Imandari wali baatein
- `refresh` asli webhook nahi hai. Paper mein "manual refresh trigger" likhein.
- Ye single local cluster hai, production nahi.
- Jo number aaye wahi likhein, chahe simulation se alag ho.
