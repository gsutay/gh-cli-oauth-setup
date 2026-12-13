# Rerun, repair and rollback

The installer is not an atomic transaction. Package installations and completed configuration changes remain after a later failure. Rerunning is the normal recovery path.

## Restore previous preferences and helper settings

Before configuration changes, the package writes a timestamped JSON snapshot under `backups/`, separate from logs. It includes only the relevant Git helper settings and effective CLI preferences. Helper definitions may contain sensitive text: do not share these backups. Tokens and `hosts.yml` are not deliberately copied.

Choose the snapshot from **before the change you want to undo**. Repeated runs create new snapshots; the most recent snapshot may already represent the new configuration. Close concurrent Git/CLI configuration tools before restoring.

From this package folder:

```bash
python3 ./lib/setup.py --mode restore --backup ./backups/TIMESTAMP-RANDOM.json
```

Review the warning and type `y` or `yes`. The restore operation replaces the two GitHub/Gist host-helper settings and restores effective `github.com` CLI preferences. Defaults may become explicit host settings rather than returning to an identical file layout. It does not modify unrelated Git settings. Restore can re-enable old credential helpers and non-expiring defaults; use it only as an intentional rollback.

## What restoration does not undo

| Item | Handling |
|---|---|
| Installed/upgraded CLI, Git or Python | Remain installed; use your package manager/IT process for uninstall or downgrade |
| New OAuth login | Remains; no automatic logout or revocation |
| Replaced old local credential | Not backed up or restored; intentionally reauthenticate if needed |
| Existing server-side PATs | Remain until revoked or blocked by org policy |
| Organization PAT policy | Never changed by this package |
| Existing SSH remotes | Never changed |
| Linux package-source files | Remain; remove the package-owned files below only if retiring this source |

On Linux the package owns `/etc/apt/sources.list.d/gh-workstation.list` and `/etc/apt/keyrings/gh-workstation.gpg`, or `/etc/yum.repos.d/gh-workstation.repo` and `/etc/pki/rpm-gpg/gh-workstation.asc`. It does not modify other source files. Removing these files affects future CLI updates; coordinate with IT. Duplicate existing official CLI sources can produce package-manager warnings; resolve duplicate sources through IT rather than deleting unrelated files automatically.

If a restore fails, retain its log and the original snapshot. Do not repeatedly apply a partial restore without checking the failure reason.
