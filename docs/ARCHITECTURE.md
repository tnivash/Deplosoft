# Architecture

Based on the Project Blueprint v1.0 (29 November 2026). Phase 1 is implemented.

## Layers

    app.ui  ──►  app.core  ◄──  app.adapters (Phase 4)
      │             ▲
      └────►  app.services (Windows integration, downloads, cleanup)

- `app.core` holds models and rules. It never imports Qt, so it is testable on any OS.
- `app.ui` renders state and forwards technician actions.
- Adapters (Phase 4) turn a catalogue entry into an explicit argument list. The
  orchestrator (Phase 5) runs them one at a time on a worker thread and reports
  progress to the UI through Qt signals.
- Catalogue and profiles are versioned JSON, bundled with each release.

## Folder structure

Files are created in the phase that needs them; there are no empty stubs.

| Path | Responsibility | Phase |
|---|---|---|
| `app/main.py` | Start-up | 1 |
| `app/bootstrap.py` | Resource paths (source and PyInstaller) | 1 |
| `app/core/package_models.py` | Typed catalogue records | 1 |
| `app/core/catalogue_service.py` | Load and reject bad entries | 1, strict in 2 |
| `app/core/selection.py` | Ticked applications | 1 |
| `app/ui/main_window.py` | Dashboard, profiles, refresh | 1 |
| `app/ui/app_grid.py` | Default pick-and-install grid | 1 |
| `app/ui/catalogue_view.py` | Details table of the same selection | 1 |
| `app/ui/selection_view.py` | Review screen | 1 |
| `app/ui/theme.py` | Colours, palette and style sheet | 1 |
| `app/services/windows_service.py` | System description; later elevation, reboot state | 1, 3 |
| `config/*.json` | Catalogue and profiles | 1, 2 |
| `app/core/installed_app_detector.py` | Already-installed check | 3 |
| `app/adapters/{base,winget,vendor_installer}_adapter.py` | Package adapters | 4 |
| `app/services/download_manager.py`, `signature_verifier.py` | Safe downloads | 4 |
| `app/core/deployment_orchestrator.py` | Sequential queue, cancellation | 5 |
| `app/ui/progress_view.py`, `results_view.py` | Progress and results | 5 |
| `app/reporting/logger.py`, `deployment_report.py` | Sanitised logs and summary | 5 |
| `app/services/cleanup_service.py` | Delete only the tool's own temp files | 6 |
| `app/services/update_service.py` | New-release check | 7 |

Changes from the blueprint's suggestion: added `core/selection.py` so selection
rules are testable without a window. `core/validation.py` is deferred to Phase 2.

## Rules already enforced

- A malformed entry is left out and reported. All copies of a duplicated ID are rejected.
- A profile naming an unknown or security-software ID is rejected.
- Applying a profile lists the applications and needs confirmation (default: No).
- A category checkbox affects only the rows currently visible.
- After a refresh, an application stays ticked only if its definition is unchanged.
- Catalogue text is displayed as plain text in dialogs.

## Mock catalogue

`"mock": true`. The winget package IDs have a matching manifest path in
`microsoft/winget-pkgs` (checked 1 December 2026). **That is not publisher or
installer verification.** `requires_admin` is `null` (unverified). Official
domains, install arguments, reboot behaviour and signature policy are left out
until Phase 2 defines them and they have been checked on Windows.

## Technical risks and limitations

1. **Building:** PyInstaller cannot cross-compile. The EXE needs a Windows
   machine or a CI Windows runner. An Apple Silicon Mac runs ARM Windows VMs,
   so x64 behaviour must be verified on real x64 Windows.
2. **SmartScreen and antivirus:** unsigned, self-extracting EXEs are often
   warned on or quarantined. Budget for a code-signing certificate. The tool
   must not work around these protections.
3. **Portable packaging:** a one-file EXE unpacks into the temp folder. For a
   tool that may run elevated, compare it with a zipped one-folder build.
4. **winget availability:** it can be missing or outdated (some LTSC and Server
   editions, fresh user profiles). Detect it and report a clear manual step.
5. **Elevation:** if UAC uses a different admin account, winget may not be set
   up for that account and per-user installs can land in the wrong profile.
   Test with a standard user early in Phase 3.
6. **Agreements:** winget's `--accept-package-agreements` accepts licence terms
   for the customer. Require technician confirmation before passing it.
7. **Progress and results:** winget text output is localised and not a stable
   interface. Rely on exit codes, show indeterminate progress, and re-detect
   after installing. MSI reboot codes (3010, 1641) differ from winget's codes.
8. **Detection:** read the 64-bit, WOW6432Node and per-user Uninstall registry
   keys, plus MSIX packages. Avoid `Win32_Product`, which can trigger repairs.
9. **Cancellation:** a running installer cannot safely be killed; cancel only
   stops the queue.
10. **Vendor-specific products:** Microsoft 365 needs the Office Deployment Tool
    and a configuration file; Trend Micro is a customer-specific manual step.
11. **Windows 10:** support ended on 14 October 2025. Decide whether to support
    it, and check the minimum Windows build for the chosen Qt version.
12. **Python:** development used Python 3.9.6, which is past end of life. Use a
    current Python for the Windows build and re-run the tests there.

## Roadmap

| Phase | Scope |
|---|---|
| 1 | App shell, mock catalogue, search, selection, review (**done, awaiting review**) |
| 2 | Strict catalogue schema and validation |
| 3 | OS and installed-application detection |
| 4 | winget adapter, then one reviewed vendor adapter |
| 5 | Orchestration, progress, cancellation, report, logs |
| 6 | Cleanup and PyInstaller build |
| 7 | Signature checks, allowlists, release |
