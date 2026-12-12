# SimCheck

Proponents:
Luis Armann G. Barba
Abram Angelo S. Maglalang
Truman Jasper D. Manalili

## Purpose

SimCheck is a web-based tool for checking and evaluating similarity between Python source code file submissions. It aims to give users a fast and consistent way to compare those files, review the results, and judge how closely they match.

## Setup

Requires Python 3.12 and Git. Run from the repository root in PowerShell:

```powershell
git clone https://github.com/<owner>/simcheck.git
cd simcheck
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -e .
```

If activation is blocked, run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` once.

## Run

(fill later)

## Test

```powershell
.\scripts\check.ps1
```

The last line must be `CHECK PASSED`. This runs `ruff check`, `ruff format --check` and `pytest`.

## Contributing

### Rules

| Topic | Rule |
|---|---|
| Main branch | `main` always passes `scripts\check.ps1`. No direct pushes. |
| Work branches | `feat/<module>-<short>`, `fix/...`, `test/...`, `docs/...`, `data/...`, `chore/...`. Branch from an up-to-date `main`. |
| Size | One step of the guide per pull request where possible; aim for under about 300 changed lines. |
| Review | One reviewer who is not the author. Frontend files need Maglalang, `src/simcheck` core needs Barba, tests need Manalili. |
| Merge | Squash and merge, then delete the branch. |
| Increment tags | After the integration checklist of an increment passes: `git tag inc1`, `inc2`, `inc3`; after Phase 7, `eval-final`. |
| Never commit | Datasets, student files, `.venv`, `.sqlite3`, `.env`, results larger than a summary table. |

### Commit format

Conventional Commits: `type(scope): subject`, subject in the imperative, at most 72 characters.

- Types: `feat`, `fix`, `test`, `docs`, `data`, `build`, `chore`, `refactor`, `perf`
- Scopes: `tokens`, `ngrams`, `idf`, `winnow`, `score`, `calibrate`, `web`, `eval`, `repo`, `deps`

Examples:
feat(tokens): collapse f-string tokens into one STR
test(winnow): add rightmost-minimum tie case
fix(idf): count repeated hashes once per file

### Daily flow

```powershell
git switch main; git pull
git switch -c feat/tokens-normalizer
# edit, then run scripts\check.ps1
git add src\simcheck\tokens.py tests\unit\test_tokens.py
git commit -m "feat(tokens): add keyword-preserving normalizer"
git push -u origin feat/tokens-normalizer
```

### Edge cases

- Two people edit the same file: pull `main` often; the section owner resolves the conflict.
- A wrong commit was already pushed to a branch: add a fixing commit. Never rewrite `main`.

### Common mistakes

- Working directly on `main`
- Vague messages such as "update"
- One giant pull request at the end of an increment
