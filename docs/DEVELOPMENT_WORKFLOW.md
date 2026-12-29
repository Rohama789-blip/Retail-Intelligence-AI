# Development and Release Workflow

BazaarPulse uses GitHub Actions for continuous integration and Vercel's Git integration for continuous deployment.

## Standard workflow

1. Start from an up-to-date `main` branch.
2. Create a descriptive feature branch.
3. Make and test your changes on that branch.
4. Push the branch to GitHub.
5. Open a pull request targeting `main`.
6. GitHub Actions runs the Python checks in `.github/workflows/ci.yml`.
7. Review the checks and any Vercel Preview Deployment.
8. Merge the pull request after the required checks pass.
9. Vercel automatically deploys the new `main` commit to Production.

## Local commands

```bash
git switch main
git pull origin main
git switch -c feature/short-description

# Make changes, then:
git add .
git commit -m "Describe the change"
git push -u origin feature/short-description
```

Open a pull request from the feature branch into `main`.

## CI checks

The GitHub Actions workflow installs the Python dependencies, compiles the application modules, and runs the FastAPI smoke tests. It runs for pushes to `main`, pull requests targeting `main`, and manual workflow dispatches.

## Branch protection

For merge gating, configure a GitHub ruleset or branch protection rule for `main` and require the **Python checks** status check. Also require pull requests and block direct pushes to `main` where supported. This repository setting must be enabled in GitHub Settings; adding a workflow file alone does not enforce it.

## Deployment behavior

Vercel's existing Git integration provides Preview Deployments for branches and Production Deployments for the configured production branch (`main`). The GitHub Actions workflow validates code; Vercel performs the deployments. Do not add Vercel tokens to source files. If custom GitHub Actions deployment is introduced later, store credentials only as protected GitHub Actions secrets.
