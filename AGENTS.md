<!-- project-layout:begin -->
## Project layout v2 · plymouth-touch

Keep source, tests, small fixtures, migrations, public configuration defaults, flake.nix and lockfiles in Git. A clean checkout must be replaceable without losing user data. Keep secrets, live databases, uploads, private datasets and backups outside the checkout and Nix store.

Resolve absolute paths at runtime. Use `APP_DATA_DIR` as the complete instance path. Otherwise append the project ID to the first nonempty root among `PROJECT_DATA_HOME`, `XDG_DATA_HOME` and `$HOME/.local/share`. Keep personal paths in the user environment. No Home Manager setup is required.

| Variable | Default | Contents |
| --- | --- | --- |
| `APP_DATA_DIR` | `${PROJECT_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}}/plymouth-touch` | Durable databases, uploads, datasets and valuable exports |
| `APP_CONFIG_DIR` | `${XDG_CONFIG_HOME:-$HOME/.config}/plymouth-touch` | User-specific settings |
| `APP_STATE_DIR` | `${XDG_STATE_HOME:-$HOME/.local/state}/plymouth-touch` | History, logs and resumable sessions |
| `APP_CACHE_DIR` | `${XDG_CACHE_HOME:-$HOME/.cache}/plymouth-touch` | Only reproducible downloads and outputs |
| `APP_RUNTIME_DIR` | `$XDG_RUNTIME_DIR/plymouth-touch` when available | Sockets and locks valid for this session |

Create private directories on demand. Treat user-created state as durable. Use isolated temporary roots for tests and concurrent instances. Keep generated build products ignored. Use `~/worktrees/plymouth-touch/` for additional checkouts, `~/archive/` for retained inactive work and `~/scratch/` for disposable experiments. Keep editable personal documents with their assets. For system deployments prefer systemd-managed `/var/lib/plymouth-touch` or explicit `/srv/plymouth-touch` container mounts.

Declare all build, runtime, test and development dependencies in the locked flake. Keep `nix develop`, `nix build`, `nix flake check`, `nix run .` and applicable named apps working from a fresh checkout. Document unavoidable host requirements, backup paths, consistent database export and restore steps. Keep project-specific instructions outside this managed block. Upgrade `.project-layout.json` through project-refactor.
<!-- project-layout:end -->

## Plymouth Touch

Keep patches in application order against the commit pinned in flake.nix. Run
`nix build .#source` for Meson tests and `nix run .#test` for the encrypted
QEMU boot. Test the locally packed build before publishing by temporarily using
`unpack archive` instead of `unpack download`. Compare runtime references,
update the release hash, then rerun the download path. Never log prompt data.
The VM owns a temporary disk and the module has no durable user data. Restore
source from Git and boot a previous system generation for rollback.
