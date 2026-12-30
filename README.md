# rcurl

`rcurl` is a command-line tool for transferring data with URLs, inspired by cURL, implemented in
[Blood](https://github.com/anomalyco/blood) (v0.0.27). The repository is a Blood workspace rooted at
`workspace.blood`.

## Layout

| Path | Contents |
|---|---|
| `workspace.blood` | Workspace root: the `rcurl` app package plus vendored first-party packages |
| `package.blood` | The `rcurl` package manifest (`entry: rcurl.main`, deps and FFI/caps) |
| `src/` | Source code (namespace `rcurl.*`), grouped by module (see the tree below) |
| `tests/` | Unit tests (`*_tests.blood`, namespace `rcurl.tests`), kept out of `src/` |
| `vendor/` | Pinned copies of the Blood packages used (`http`, `git`, `walk`, `tui`, `diff`, `tls`, …) at v0.0.27 |
| `scripts/build-blood.ps1` | Check + test + lint + build helper |
| `tools/*_server.py` | Local HTTP / telnet / FTP servers used to verify the commands by hand |

### Source layout

```text
.
├─ package.blood            # package manifest (no `src` restriction so tests/ is discovered too)
├─ src/
│  ├─ main.blood            # entry point (rcurl.main)
│  ├─ app/                  # dispatch and interactive history picker
│  ├─ cli/                  # argument parsing, options, help text
│  ├─ core/                 # shared helpers: formatting, paths, TCP connect/IO, proxy
│  ├─ history/              # history storage and command reconstruction
│  ├─ http/                 # HTTP/HTTPS flow, curl fallback, TLS/cert info
│  ├─ network/              # ping, dns, whois, port, telnet, ftp
│  ├─ git/                  # git statistics (report + embedded HTML template), pull
│  ├─ fs/                   # disk, count, clean
│  └─ loadtest/             # lt load testing
└─ tests/                   # unit tests, separate from source
   ├─ cli_tests.blood
   ├─ history_tests.blood
   ├─ format_tests.blood
   └─ module_tests.blood
```

`src/` is organized by feature domain; Blood namespaces (`rcurl.*`) are independent of the
on-disk paths, so moving a file between folders does not change its API. Tests live under
`tests/` (`*_tests.blood`) and are skipped by `blood build`.

## Build, test and lint

The workspace needs Blood 0.0.27 and Clang 16+ (for example the SDK installs under
`D:\sdk\blood` and `D:\sdk\llvm-23.1.7`). From the repository root:

```powershell
$env:PATH = "D:\sdk\llvm-23.1.7\bin;D:\sdk\blood\bin;$env:PATH"
blood check
blood test .
blood lint .
blood build rcurl.main -o dist/rcurl.exe
```

or run `scripts/build-blood.ps1` which does the same and also adds the SDK toolchain to `PATH`.

The binary is written to `dist/rcurl.exe`. Example smoke run:

```powershell
./dist/rcurl.exe http://127.0.0.1:8791/hello
./dist/rcurl.exe -X POST -d 'a=1' http://127.0.0.1:8791/echo
./dist/rcurl.exe port
```

## Implemented commands and behaviour

The CLI surface, help text, history command reconstruction, HTTP request building and output
formats are ported from the Rust implementation:

- **HTTP/HTTPS requests** – GET/POST/PUT/DELETE/PATCH/HEAD/OPTIONS/CONNECT/TRACE/QUERY, custom
  headers, JSON/form data, multipart `-F name=@file` uploads, `-T` uploads, `-d` data, cookies,
  referer, range, Basic auth from `-u`, redirects (max 10, rebuilt from the CLI options each
  hop), `-v`/`-vv` request/response logging, `--time` timing block, `-I` response headers only,
  `-o` file output and UTF-8 body printing with the same binary-output warnings.
  Uses the Blood `http` package client (`http.ClientFetch` with HTTP and private addresses
  enabled). TLS verification uses the system trust store through `std.sys.TlsRoots`.
- **History** – `~/.rcurl/rcurl.req` (pretty JSON), deduplicated newest-first, with the same
  canonical command reconstruction (including quote escaping and default-value elision).
- **Interactive mode** – full-screen history picker built with the Blood `tui` package
  (title/search/list/footer, multi-term case-insensitive filtering, j/k/arrows/Home/End, `/`
  search, Ctrl+U clear, Enter confirm, q/Esc exit, Ctrl+C cancel). When standard input is not a
  terminal it falls back to a numbered list. The confirmed command is printed so it can be
  edited/run in the shell (the Rust version injects it into the Windows console input buffer).
- **ping / disk / count / clean / whois / ns / port / lt / git / pull / telnet / ftp** –
  all quick commands and aliases (`p`, `d`, `c`, `g`, `t`, `w`, `l`, `cl`, `pl`).
- **`lt`** – request-count and duration modes, concurrent workers (one task per worker via
  `scope`/`fork`), per-request timeout (ClientFetch phase timeouts), latency min/max/avg and
  P50/P90/P95/P99, status-code and deduplicated error tables.
- **`pull`** – scans for `.git` roots with the vendored `walk` package (ignores + skip list),
  parses remotes/HEAD/upstream from `.git/config` and `.git/HEAD`, prefers the tracked upstream,
  supports `--dry-run`, `-j N` (parallel `git pull --no-edit` with captured output via
  `par_map`, `GIT_TERMINAL_PROMPT=0`) and serial `-j 1` with inherited stdio, classifies common
  git failures, and prints the same summary/failure/skip/manual-command blocks.
- **`git`** – collects repository data with `git` (log/diff-tree/ls-tree/tag/cat-file`),
  reproduces the statistics model (`git_base_info`, commit histograms, author totals and monthly
  / yearly champions, file extension stats, cumulative LOC series per day and directory, tag
  stats) and embeds it in the same HTML template with ECharts. Report fields and chart data
  shapes match the original JSON model.
- **`ftp`** – a small native FTP client (EPSV with PASV fallback, USER/PASS, CWD, TYPE I,
  LIST/STOR, SITE quote, `-u` credentials, `-T` upload, `-o`, byte range slicing over the
  listing output) implemented directly on TCP sockets.
- **`telnet`** – connects, prints the banner, relays typed lines (CRLF terminated) and server
  output, answers DO/WILL with WONT/DONT and consumes subnegotiations.
- **`port`** – parses `netstat -ano` on Windows or `ss -H -lntup` on Linux; finds/kills the
  owning process (PowerShell CIM command line with a `tasklist` fallback, or `/proc/<pid>/cmdline`).
- **`whois`** – TCP port 43 against the same TLD -> server table as the Rust version.
- **`ns`** – system DNS A lookup with the dig-like text format.
- **`ping`** – sends four 32-byte echo requests through the system `ping` utility and prints the
  rcurl statistics block.
- **`disk`** – per-entry recursive sizes for directories, formatted table, elapsed time.
- **`count`** – `.gitignore`-aware walk (vendored `walk`), extension aggregation, binary and
  UTF-8 validation, byte-for-byte line counting semantics.
- **`clean`** – collects the same build/cache directory names and prefixes, protects nested
  `rcurl` checkouts, prompts `Delete them? [y/N]` on stdin (or `-y`), reports protected/skipped
  entries, removes directories and summarizes freed bytes.

## Deliberate differences and limitations

Blood 0.0.27's `http` package and the available system tools constrain a few corners:

- **`--http2` / `--http2-prior-knowledge`** are accepted, but requests currently fall back to
  HTTP/1.1 with a warning: `http.ClientFetch` talks HTTP/1.1 and the bundled Windows `curl` on
  the build machine has no HTTP/2 support.
- **`-k` (insecure), `-c` (custom CA file), proxy environment variables, and non-standard HTTP
  methods** are executed through the system `curl` (with equivalent options) because the Blood
  HTTP client has no switch for skipping certificate validation, custom trust roots, proxies or
  arbitrary method tokens. `--time`/`-v` output in that fallback is `curl`-shaped.
- **`ftps://` and `sftp://`** are delegated to `curl` as well (the original routed SFTP through
  the FTP code path anyway).
- **`--tls-info`, `--cert-info`, `--tls-info-json`, `--cert-info-json`** use the system `openssl
  s_client` / `openssl x509` to gather the session and certificate fields (the Blood `tls`
  package does not expose negotiated version/cipher or the peer chain).
- The **`git` collector shells out to `git`** but batches its work: all per-commit numstat
  data comes from a single `git log --numstat --no-renames --diff-merges=first-parent` call
  (merges diff against their first parent; the root commit is included), tag intervals come
  from a single `git log` graph fetch computed in memory (falling back to one `git log` per
  tag only if that batched call fails), and HEAD blob line counts are scanned with
  `std.bytes.count_byte`. Line totals are equivalent, while a pure rename is counted as a
  delete plus an add per file. Commit timestamps are the committer time (`%ct`) and authors
  come from the author name (`%an`), matching the Rust model; author tie ordering is made
  deterministic by name. Phase progress lines (`Collecting commits...`, `Analyzing HEAD
  tree...`, `Analyzing tags...`) are printed as the analysis advances.
- **`telnet`** is a simpler line-oriented client (not a full telnet option state machine).
- **FTP** requires a password (from `-u user:pass` or the URL), matching the Rust flow; pass
  `-u anonymous:` for anonymous servers.
- **`ping`** dispatches the system `ping` once per packet instead of raw ICMP sockets.
- On Windows the interactive picker prints the chosen command instead of injecting console input
  events.
- `blood lint .` reports style warnings/advice (mostly `needless_clone` on string literals and
  a few `silent_catch`), with zero errors.

`blood check`, `blood test .` (21 tests) and the optimized
`blood build rcurl.main -o dist/rcurl.exe` all succeed on Windows with Blood 0.0.27.
`blood lint .` reports 0 errors; style warnings/advice remain and make the lint command exit
non-zero, so `scripts/build-blood.ps1` continues to the build after reporting the lint exit code.
