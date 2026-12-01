# IT Software Deployment Assistant

Portable Windows tool for selecting and deploying approved software.

**Status: Phase 1 preview.** Catalogue, search, selection, profiles and review
work with mock data. **Nothing is downloaded or installed.**

## Run (macOS / Linux)

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements-dev.txt
    .venv/bin/python -m app.main

## Run (Windows PowerShell)

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements-dev.txt
    .venv\Scripts\python -m app.main

## Test

    .venv/bin/python -m pytest          # Windows: .venv\Scripts\python -m pytest

## Phase 1 review checklist

- [ ] The window opens and shows the version, system line and mock-data notice.
- [ ] Search and the category filter narrow both the Grid and Details views.
- [ ] Switching between Grid and Details keeps the selection.
- [ ] Hovering an app in the grid shows publisher, method and licence notes.
- [ ] Ticking rows updates the selected count and status.
- [ ] A category checkbox selects only the rows shown.
- [ ] Select Profile lists the applications and does nothing if you answer No.
- [ ] Review Selection shows method, package ID, licence notes and warnings.
- [ ] Install Selected states that deployment is not available yet.
- [ ] Clear Selection resets the count.
- [ ] Break an entry in `config/software_catalogue.json`, press Refresh
      Catalogue, and check the entry is reported and removed. Then restore it.
- [ ] Repeat on Windows 10/11.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for structure, risks and roadmap.
