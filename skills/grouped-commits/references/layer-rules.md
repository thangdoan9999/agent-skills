# Layer Rules Reference

These signals are generic defaults covering frontend, backend, mobile, CLI, and
infra code in any language. Before applying them, skim the repo's actual
top-level structure (`ls`, or the project's own CLAUDE.md/README) and adjust the
path patterns to match — a Rails app, a Go service, a JS monorepo, and a Terraform
repo each lay out "utilities" and "entry points" differently.

**Not every project has every layer.** A backend-only repo has no UI layer; a
frontend-only repo has no database layer. Skip layers that don't apply and
renumber the ones that do — the priority *order* matters more than the exact
numbers.

## Layer Priority Table

Commits are ordered by layer priority (lowest number = committed first).

| Priority | Layer | Path Signals | Examples |
|----------|-------|-------------|----------|
| 1 | Dependencies | `package.json`/lockfiles, `requirements.txt`, `Pipfile`/`poetry.lock`, `go.mod`/`go.sum`, `Cargo.toml`/`Cargo.lock`, `Gemfile`/`Gemfile.lock`, `pom.xml`, `build.gradle`, `*.csproj` | Adding/bumping a dependency |
| 2 | Infra & Config/Tooling | Root config: `tsconfig*.json`, `.eslintrc*`, `vite.config.*`, `webpack.config.*`, `jest.config.*`, `Dockerfile`, `docker-compose.yml`, `Makefile`, Terraform/`*.tf`, Kubernetes manifests (`k8s/`, `*.yaml` deployments), CI configs (`.github/workflows/`, `.gitlab-ci.yml`) | Linter rule change, CI pipeline tweak, infra provisioning |
| 3 | Database Schema & Migrations | `migrations/`, `db/migrate/`, `alembic/versions/`, `prisma/schema.prisma`, raw `*.sql` migration files | Adding a column, new migration file |
| 4 | Utilities, Shared & Domain Logic | Paths containing `utils/`, `lib/`, `shared/`, `helpers/`, `services/`, `models/`, `entities/`, `dto/`, `serializers/`, `context/`, `store/`, `hooks/` (non-UI) | Pure functions, API clients, ORM models, state/context providers, DTOs |
| 5 | UI / Components | Paths containing `components/`, `views/`, `widgets/`, `layout/` | Buttons, cards, layout wrappers, presentational components |
| 6 | API, Pages, Screens & Entry Points | Paths containing `pages/`, `screens/`, `app/` (router), `routes/`, `controllers/`, `handlers/`, `resolvers/` (GraphQL), `grpc/`, `cmd/`, `main.*` | Route/page files, controller/handler actions, resolvers, CLI entry points |
| 7 | Integration | Modified files that wire existing code to new code: barrel `index.ts`/`__init__.py` exports, registering a new route/handler/resolver, adding a navigation/menu entry, DI container registration | New export added to an existing barrel, new route registered in an existing router |
| 8 | Tests | `*.test.*`, `*.spec.*`, `__tests__/`, `test/`, `spec/`, `*_test.go`, `test_*.py` | Unit/integration tests for the above |
| 9 | Docs & Plans | `docs/`, `*.md` outside source directories, `README` | Implementation plans, design docs |

## Commit Type Detection

| Condition | Type |
|-----------|------|
| All files in group are new | `feat` |
| All files are modifications with no behavior change | `refactor` |
| Group contains only dependency manifest/lock files | `chore` |
| Group contains only infra/CI/build config | `chore` |
| Group contains only a new/altered DB migration, no behavior fix | `feat` |
| Group contains only `docs/` or `.md` files | `docs` |
| Group contains only test files (`*.test.*`, `*.spec.*`, `*_test.go`) | `test` |
| Mix of new + modified files wiring a feature together | `feat` |
| Bug fix (reverting behavior, fixing broken logic, correcting a migration) | `fix` |
| Styling-only changes (CSS, themes, formatting) | `style` |

## Scope Detection (Priority Order)

1. **Feature directory**: If all files share a common feature directory (e.g., `checkout/`, `user-profile/`) → use that directory name as scope
2. **Package/module name**: If files span a named package or library (e.g., a monorepo package, a Python module) → use that package's name
3. **App/service name**: If files are confined to one app or service in a multi-app repo → use that app's name
4. **Root config**: If files are root-level config/dependency changes → use `deps` or `config`
5. **Multiple areas**: If files span multiple unrelated areas → use the most prominent feature name

## Split / Merge Heuristics

### When to Split Within a Layer

- Files in the same layer but **different domains** (e.g., `checkout/` vs `notifications/`) → separate commits
- A layer has **more than 8-10 files** → look for natural domain boundaries to split

### When to Merge Across Layers

- A utility/helper/model file (layer 4) is **only imported by one component or handler** (layer 5/6) and both are new → merge into one commit
- A context/store provider (layer 4) and its wrapper component (layer 5) are **tightly coupled** (created together, same feature) → merge into one commit
- A migration (layer 3) and the single model it backs (layer 4) are **created together for one feature** → merge into one commit

### When NOT to Merge

- Dependency manifests (layer 1) should always be their own commit
- Docs should always be their own commit
- Integration wiring (layer 7) should stay separate to clearly show what connects new code to existing code
- A migration touching shared/existing tables should stay separate from feature code, even if created together
