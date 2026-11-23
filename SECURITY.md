# Preventing accidental credential exposure

Local environment files and common private-key files are ignored. Never place real
credentials in example files or browser JavaScript. Git ignores do not protect
files already tracked, or files added with `git add -f`.

Enable the staged-file check on every clone (Python and Git must be installed):

```powershell
git config core.hooksPath .githooks
python scripts/check_secrets.py --all
```

The commit hook scans staged content and prints only filenames, line numbers,
and credential categories. GitHub Actions also runs this check and Gitleaks
against Git history after pushes and on pull requests. CI runs after upload;
the local hook is the protection before upload. Hooks can be bypassed and no
scanner can recognize every secret.

In GitHub repository Settings, enable secret scanning and push protection under
the security settings. Make the Secret scan check required in branch protection
if using pull requests. These repository settings are separate from these files.

If a credential is ever published, revoke or rotate it immediately. Removing it
from the current file does not remove it from Git history or existing copies.
