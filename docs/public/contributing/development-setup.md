---
title: Development setup
source_edit: https://github.com/gomnium/docs/edit/main/docs/public/contributing/development-setup.md
---

# Development setup

Use this guide to change Gomnium code, run tests, or develop a plugin. To try the application, install Git and a container engine and follow [Run Skeleton with Docker](https://www.gomnium.dev/skeleton/getting-started/). The Compose build supplies Go, Node.js and PostgreSQL for that path.

## Install the development tools

| Tool | When you need it | Download |
| --- | --- | --- |
| Git | All contributors. Use a current release that supports SHA-256 repositories. | [Git](https://git-scm.com/downloads) |
| Go | Go modules require 1.27 or newer. Install the latest stable patch. Go 1.27.4 is the toolchain used by Skeleton and Gomlin CI at the time of writing. | [Go downloads](https://go.dev/dl/) |
| Node.js and npm | Vue, Skeleton frontend, and the Monitor Vue adapter. Use the latest Node **22.x** patch to match frontend CI (minimum 22.12). npm comes with Node. | [Node.js downloads](https://nodejs.org/en/download) |
| Bash, Make and a C compiler | Native Go builds and verification. Gomnium scripts require Bash 4.4+. Gomlin's SQLite build and Go race tests need CGO. | Platform instructions below |
| Docker-compatible engine and Compose v2 | Running Skeleton and running container-backed integration tests. Rancher Desktop is free and open source. Select **dockerd (moby)** for the Docker CLI. Kubernetes can stay disabled. | [Rancher Desktop](https://rancherdesktop.io/) · [Installation](https://docs.rancherdesktop.io/getting-started/installation/) |
| Visual Studio Code | Recommended free editor for Go, Vue and TypeScript. | [VS Code](https://code.visualstudio.com/download) |
| GitHub CLI (optional) | Authenticate to GitHub over HTTPS, open pull requests, and inspect Actions runs. | [GitHub CLI](https://cli.github.com/) |
| Python 3.11+ (Docs only) | Build and preview the shared site locally. Its dependencies live in a virtual environment. | [Python downloads](https://www.python.org/downloads/) |

### macOS

Check whether Apple’s command-line tools already supply Clang and Make. If the check fails, the second command opens the installer. Wait for it to finish before continuing.

```sh
xcode-select -p || xcode-select --install
```

With [Homebrew](https://brew.sh/) available in your login shell, install the development tools. You can keep Apple Git if it supports SHA-256 repositories.

```sh
brew install bash go node@22 gh
```

Add the following line once to `~/.zprofile` (zsh), after Homebrew’s shell setup. Putting the Node 22 directory first also selects the matching npm when another Homebrew Node version is installed.

```sh
export PATH="$(brew --prefix node@22)/bin:$(brew --prefix)/bin:$PATH"
```

Open a new Terminal window and check which binaries the build scripts will use. The framework needs Bash 4.4 or newer. macOS can still select `/bin/bash` 3.2 even on Apple Silicon. You can keep zsh as your login shell.

```sh
command -v bash node npm
bash --version
node --version
npm --version
```

For container-backed tests, start Rancher Desktop, select **dockerd (moby)**, and check `docker info` and `docker compose version`. With Rancher Desktop’s manual PATH management, add `export PATH="$HOME/.rd/bin:$PATH"` to `~/.zprofile` and reopen Terminal. If you already have a working Docker-compatible engine and Compose, use those.

### Windows

Use VS Code and Rancher Desktop on Windows and build inside **WSL 2 Ubuntu**. Open an administrator PowerShell and run:

```powershell
wsl --install -d Ubuntu
```

Restart if requested, open Ubuntu, and create its Linux user. Enable the Ubuntu distribution in Rancher Desktop's WSL integration and select **dockerd (moby)**. Install VS Code's WSL extension on Windows. Follow the Linux toolchain steps below **in Ubuntu**. Clone into your Linux home directory so Go builds, npm installs, permissions, and file watchers use the Linux filesystem. Open the project with `code .` from Ubuntu. [WSL installation](https://learn.microsoft.com/windows/wsl/install) · [VS Code with WSL](https://learn.microsoft.com/windows/wsl/tutorials/wsl-vscode)

### Linux (including Ubuntu under WSL)

On Ubuntu or Debian:

```sh
sudo apt update
sudo apt install git bash build-essential ca-certificates curl
```

Install current Go using the [official Linux instructions](https://go.dev/doc/install) and Node 22.x using the [Node.js installer or version-manager instructions](https://nodejs.org/en/download). On Fedora or another distribution, install the equivalent Git, Bash, GCC and Make packages. On native Linux, use Rancher Desktop or [Docker Engine](https://docs.docker.com/engine/install/) with the [Compose plugin](https://docs.docker.com/compose/install/linux/). On WSL, use the engine supplied through the Windows integration.

### Verify your terminal

Run these in the same terminal you will use for builds:

```sh
git --version
go version
bash --version
make --version
cc --version
node --version
npm --version
docker version
docker compose version
```

`docker version` should report both a client and a server. If only the client responds, start your container engine; on WSL check the Ubuntu integration.

## Workspace layout

Keep each repository as its own Git checkout under `~/Developer/gomnium/`. This works on macOS, Linux and inside WSL. Lowercase directory names matter on case-sensitive filesystems. Skeleton uses `../gomnium` for its Go framework and `../vue` for frontend development.

| Directory under the workspace | Contents |
| --- | --- |
| `gomnium/` | Go framework |
| `gomlin/` | Agent workflow server and terminal client |
| `skeleton/` | Reference application |
| `skeleton/extensions/monitor/` | Monitor revision pinned by Skeleton's submodule |
| `vue/` | Shared Vue component library |
| `plugin-monitor/` | Independent checkout for developing Monitor |
| `docs/` | Site build, landing pages and this guide |
| `skills/` | Organization skills repository |

For a fresh workspace, run:

```sh
mkdir -p ~/Developer/gomnium
cd ~/Developer/gomnium
git clone https://github.com/gomnium/Gomnium.git gomnium
git clone https://github.com/gomnium/Gomlin.git gomlin
git clone --recurse-submodules https://github.com/gomnium/Skeleton.git skeleton
git clone https://github.com/gomnium/Vue.git vue
git clone https://github.com/gomnium/plugin-monitor.git plugin-monitor
git clone https://github.com/gomnium/Docs.git docs
git clone https://github.com/gomnium/Skills.git skills
```

Check the identity Git will use with `git -C gomnium var GIT_AUTHOR_IDENT`. If the name and email are already right for public commits, continue to GitHub authentication. To use a different identity only for this workspace, enter your name and verified GitHub email or noreply address below:

```sh
git config --file ~/.gitconfig-gomnium user.name "Your name or handle"
git config --file ~/.gitconfig-gomnium user.email "your-commit-email@example.com"
git config --global 'includeIf.gitdir:~/Developer/gomnium/.path' '~/.gitconfig-gomnium'
git -C gomnium var GIT_AUTHOR_IDENT
```

With GitHub CLI, use `gh auth login --hostname github.com --git-protocol https --web`, then `gh auth setup-git`. Verify the active account with `gh api user --jq '.login'`. Public clones work before sign-in. Organization write access is needed to push directly to an organization branch.

## Set up VS Code

| Extension | Use |
| --- | --- |
| [Go · golang.go](https://marketplace.visualstudio.com/items?itemName=golang.Go) | Go navigation, tests, formatting and debugging. Use **Go: Install/Update Tools** for gopls and Delve. |
| [Vue - Official · Vue.volar](https://marketplace.visualstudio.com/items?itemName=Vue.volar) | Vue single-file components and TypeScript support. |
| [WSL · ms-vscode-remote.remote-wsl](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-wsl) | Windows only. Open the checkout in a WSL window and install Go and Vue extensions into that window when prompted. |

From a terminal with `code` on your PATH, install the recommended extensions with `code --install-extension golang.Go` and `code --install-extension Vue.volar`. On macOS, if the `code` command is missing, you can also invoke `"/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"` directly.

Open the repository you are changing, or use **File → Add Folder to Workspace** for related repos. On macOS, use **Shell Command: Install 'code' command in PATH** from the Command Palette if you want to open folders from Terminal.

## Develop and verify

- **Gomnium:** run `make verify` and `make coverage` from `gomnium/`.
- **Gomlin:** run `make verify build` from `gomlin/`. This tests the code and builds `dist/gomlin` and `dist/gomlin-server`. The ordinary test suite uses fixtures and can run without an AI account.
- **Vue:** from `vue/`, run `npm ci`, `npm test`, and `npm run build`.
- **Monitor:** from `plugin-monitor/`, run `go test -race ./...`. From `frontend/vue/` in that checkout, run `npm test` and `npm pack --dry-run`.
- **Skeleton:** from `skeleton/`, run `make deps`, `make verify`, and `make frontend`. `make integration` uses disposable PostgreSQL containers.

### Skeleton hot reload with Air and Vite

On macOS, `./Start-Gomnium.command --dev` starts the local database, Go API and Vue dev server. It uses Homebrew to install any missing launcher dependencies, including PostgreSQL 18. Open the address printed by the launcher (normally http://127.0.0.1:5173).

For a manual setup on Linux or WSL, follow Skeleton's [database, environment and seed instructions](https://github.com/gomnium/Skeleton/blob/main/README.md) first, then run `make frontend` once. In separate terminals in `skeleton/`, run `make dev-api` and `make dev-ui`. The API target installs the project's pinned Air executable into `tmp/bin/air` on first use. Vite reloads the frontend. A global Air installation is optional. [Air project](https://github.com/air-verse/air)

### Gomlin with a live Codex agent

Install these **on the machine and under the account that runs gomlin-server** when using its OpenAI profile. A workstation used only for the TUI or code editing does not require the adapter. The Codex CLI handles login; the ACP adapter provides the `codex-acp` command used by Gomlin.

```sh
npm install --global @openai/codex @zed-industries/codex-acp
codex --version
command -v codex-acp
codex login
codex login status
```

Use a user-owned npm installation so the server user can find both commands on its PATH. Configure the profile with `"provider": "openai"` and `"command": ["codex-acp"]`. Adapt the server example's paths, GitHub forge account, skills and token files to your installation. Validate your configuration with `./dist/gomlin-server --check-config --config /path/to/server.json`. Live Codex usage requires an eligible account or API billing; it is optional for contributing. [Codex CLI](https://developers.openai.com/codex/cli/) · [Codex ACP adapter](https://github.com/zed-industries/codex-acp) · [Gomlin configuration](https://www.gomnium.dev/gomlin/reference/configuration/)

## Preview documentation changes

From `~/Developer/gomnium/docs/`, follow the [Docs build instructions](https://github.com/gomnium/Docs#build-locally). Pass `--sources ..` to preview edits in sibling projects alongside edits to the landing pages.
