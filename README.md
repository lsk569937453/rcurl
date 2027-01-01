# rcurl

`rcurl` is a command-line tool for transferring data with URLs, inspired by cURL, implemented in
[Blood](https://github.com/anomalyco/blood) (v0.0.30). The repository is a Blood workspace rooted at
`workspace.blood`.

## Layout

| Path | Contents |
|---|---|
| `workspace.blood` | Workspace root (`rcurl` package plus cross-package grants) |
| `package.blood` | The `rcurl` package manifest (`entry: rcurl.main`, deps and FFI/caps) |
| `package.lock` | Pins the first-party Blood packages used (`http`, `git`, `walk`, `tui`, `diff`, `tls`, …) at v0.0.30 |
| `src/` | Source code (namespace `rcurl.*`), grouped by module (see the tree below) |
| `tests/` | Unit tests (`*_tests.blood`, namespace `rcurl.tests`), kept out of `src/` |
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
│  ├─ core/                 # shared helpers: formatting, paths, TCP connect/IO, TLS stream, proxy
│  ├─ history/              # history storage and command reconstruction
│  ├─ http/                 # HTTP/HTTPS flow, native fallback client, TLS/cert info
│  ├─ network/              # ping, dns, whois, port, telnet, ftp, echo server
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

The workspace needs Blood 0.0.30 and Clang 16+ (for example the SDK installs under
`D:\sdk\blood` and `D:\sdk\llvm-23.1.7`). From the repository root:

```powershell
$env:PATH = "D:\sdk\llvm-23.1.7\bin;D:\sdk\blood\bin;$env:PATH"
blood pkg fetch   # first run only: fetch locked packages into Blood's package cache
blood check
blood test .
blood lint .
blood build rcurl.main -o dist/rcurl.exe
```

or run `scripts/build-blood.ps1` which does the same and also adds the SDK toolchain to `PATH`.

The binary is written to `dist/rcurl.exe`. Example smoke run:

```powershell
./dist/rcurl.exe echo 8791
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
  Uses the Blood `http` package client (`http.Client.Reactor` with HTTP and private addresses
  enabled and a shared keep-alive connection pool). TLS verification uses the system trust store
  through `std.sys.TlsRoots`.
  Paths the package client does not expose (custom CA file `-c`, non-standard HTTP methods,
  HTTP(S) proxy environment variables) run through the native fallback in
  `src/http/external.blood`, which builds HTTP/1.1 requests over `rcurl.tlsnet` (plain TCP or
  TLS 1.3 via the vendored `tls` package) instead of shelling out to `curl`.
- **Structured logging** – `std.Log` drives both console output and logging: the rcurl
  `Console` sink prints `Info`+ events to stdout/stderr (so user-facing output is one
  `std.Log.info/warn/error` call), and `-L/--log` stacks the `log` package's `log.File` sink
  around it to also append JSONL records (structured fields, `Debug`+ events) to
  `logs/rcurl-YYYYMMDD.log` and create the `logs/` directory on demand.
- **History** – `~/.rcurl/rcurl.req` (pretty JSON), deduplicated newest-first, with the same
  canonical command reconstruction (including quote escaping and default-value elision).
- **Interactive mode** – full-screen history picker built with the Blood `tui` package
  (title/search/list/footer, multi-term case-insensitive filtering, j/k/arrows/Home/End, `/`
  search, Ctrl+U clear, Enter confirm, q/Esc exit, Ctrl+C cancel). When standard input is not a
  terminal it falls back to a numbered list. On Windows the confirmed command is injected into
  the console input buffer as key events so the shell (PowerShell/PSReadLine or cmd) echoes it
  at the prompt for editing/execution; elsewhere (or if injection fails) it is printed instead.
- **ping / disk / count / clean / whois / ns / port / lt / git / pull / telnet / ftp / echo** –
  all quick commands and aliases (`p`, `d`, `c`, `g`, `t`, `w`, `l`, `cl`, `pl`).
- **`echo`** – starts an HTTP echo server on `0.0.0.0` (`rcurl echo [port]`, default
  8791, port 0 picks a free port; `RCURL_ECHO_BIND` overrides the bind address, e.g.
  `127.0.0.1` for loopback only). It is implemented in Blood as an `http.App` served by the
  package's event-driven `http.serve_on` reactor (`std.sys.Net`/`std.sys.Poll`), without spawning
  any external server process. Connections are HTTP/1.1 keep-alive (persistent, closing only on
  `Connection: close`/HTTP/1.0/error) and many concurrent sockets share one reactor loop. It
  mirrors `tools/echo_server.py`: `/hello`, `/redirect`, `/status/404`, `/binary`, `/download`
  and `/upload` have fixed responses, and any other path returns a JSON document with `method`,
  `path`, `headers` and `body` (UTF-8 text or lowercase hex when the body is binary). Request
  bodies support `Content-Length`, chunked transfer coding and `Expect: 100-continue`.
- **`lt`** – request-count and duration modes, concurrent workers (one task per worker via
  `scope`/`fork`), per-request timeout (client phase timeouts) over the shared keep-alive pool,
  latency min/max/avg and P50/P90/P95/P99, status-code and deduplicated error tables. Responses
  are read as a stream so each request also reports TTFB (request start to response head) and
  download time (response head to body completion), each with its own min/avg/max and
  P50/P90/P95/P99. Before the timed run, three fresh-connection probes measure DNS lookup, TCP
  connect and TLS handshake (HTTPS only), and the report includes the reactor's dial/reuse
  counts for the load window. Probe samples never enter request latency percentiles: TTFB
  includes connection setup only for requests that open a new connection and is server wait
  time for reused keep-alive connections. Failed requests are counted in `Total Requests` and
  in the percentage denominators, with a separate `Success Rate` line and an error summary
  including each failure's share.
- **`pull`** – scans for `.git` roots with the vendored `walk` package (ignores + skip list),
  parses remotes/HEAD/upstream from `.git/config` and `.git/HEAD`, prefers the tracked upstream,
  supports `--dry-run`, `-j N` (parallel `git pull --no-edit` with captured output via
  `for_n_unordered` bounded to N concurrent workers; each repository is printed as soon as its
  pull finishes, `GIT_TERMINAL_PROMPT=0`) and serial `-j 1` with inherited stdio, classifies
  common git failures, and prints the same summary/failure/skip/manual-command blocks.
- **`git`** – collects repository data with the vendored pure-Blood `git` package
  (object store, commit/tree/tag parsing, rev walk and tree/blob diffs; no `git` subprocess),
  reproduces the statistics model (`git_base_info`, commit histograms, author totals and monthly
  / yearly champions, file extension stats, cumulative LOC series per day and directory, tag
  stats) and embeds it in the same HTML template with ECharts. Report fields and chart data
  shapes match the original JSON model.
- **`ftp`** – a native FTP/FTPS client (EPSV with PASV fallback, USER/PASS, CWD, TYPE I,
  LIST/STOR, SITE quote, `-u` credentials, `-T` upload, `-o`, byte range slicing over the
  listing output) implemented directly on TCP sockets; `ftps://` uses explicit TLS
  (`AUTH TLS`, `PBSZ 0`, `PROT P` with TLS on both control and data channels) through
  `rcurl.tlsnet`. `sftp://` is reported as unsupported.
- **`telnet`** – connects, prints the banner, relays typed lines (CRLF terminated) and server
  output, answers DO/WILL with WONT/DONT and consumes subnegotiations.
- **`port`** – on Linux parses `/proc/net/tcp{,6}` and `/proc/net/udp{,6}` directly, maps
  socket inodes to PIDs via `/proc/<pid>/fd`, reads `/proc/<pid>/cmdline`, and kills with
  `std.sys.Process.kill`; on Windows it reports that listing is unavailable in the pure-Blood
  build (no `netstat`/`powershell`/`tasklist`/`taskkill`).
- **`whois`** – TCP port 43 against the same TLD -> server table as the Rust version.
- **`ns`** – system DNS A lookup with the dig-like text format.
- **`ping`** – probes the host with four TCP connects to port 80 (refused/reset counts as a
  reply since the host answered) and prints the rcurl statistics block; no `ping` utility.
- **`disk`** – per-entry recursive sizes for directories, formatted table, elapsed time.
- **`count`** – `.gitignore`-aware walk (vendored `walk`), extension aggregation, binary and
  UTF-8 validation, byte-for-byte line counting semantics.
- **`clean`** – collects the same build/cache directory names and prefixes, protects nested
  `rcurl` checkouts, prompts `Delete them? [y/N]` on stdin (or `-y`), reports protected/skipped
  entries, removes directories and summarizes freed bytes.

## Deliberate differences and limitations

With one exception (`rcurl pull`, which still runs `git`), rcurl does not spawn any external
command (`curl`, `openssl`, `ping`, `netstat`/`ss`, `powershell`/`tasklist`, shell helpers):
network transports, TLS, git analysis and port inspection are implemented in Blood using the
vendored packages and `std.sys`. Remaining differences:

- **`--http2` / `--http2-prior-knowledge`** are accepted, but requests currently fall back to
  HTTP/1.1 with a warning: `http.Client.Reactor` talks HTTP/1.1.
- **`-k` (insecure TLS)** is rejected on `https://` and `ftps://` with a clear error: the
  vendored `tls` package exposes no switch to disable certificate verification (the fallback
  client and FTPS use `tls.ClientConfig` with verified trust roots).
- **`-c` (custom CA file), proxy environment variables and non-standard HTTP methods** are
  handled by the native fallback client (`src/http/external.blood`): HTTP/1.1 over plain TCP
  or TLS 1.3 (including `CONNECT` tunnels for HTTPS proxies and absolute-form requests for
  plain HTTP proxies), with chunked, `Content-Length` and read-to-EOF response bodies.
- **`ftps://`** is implemented with explicit TLS (`AUTH TLS`, `PBSZ 0`, `PROT P`, TLS on the
  data connection); **`sftp://`** reports that it is unsupported (no SSH implementation).
- **`--tls-info`, `--cert-info`, `--tls-info-json`, `--cert-info-json`** complete a real
  TLS 1.3 handshake with the vendored `tls` package and report the negotiated version, cipher
  suite, chain length and certificate `not_after`. Subject, issuer, serial, SANs, key size and
  signature fields are not exposed by `tls.PeerInfo`, so the text output only shows
  "Number of Certificates" and "Valid To", and the JSON fields are empty strings / `null`
  (plus `chain_length`).
- **`git`** stats are computed in Blood from the repository's object database (no `git`
  subprocess). Line totals match the original numstat model (binary detection on the first
  8000 bytes; text lines count `\n` plus a final unterminated line), with two small
  differences: a pure rename counts as delete + add per file, and commit ordering ties use the
  author name deterministically. Committer time and author name match the Rust model.
- **`telnet`** is a simpler line-oriented client (not a full telnet option state machine).
- **FTP** requires a password (from `-u user:pass` or the URL), matching the Rust flow; pass
  `-u anonymous:` for anonymous servers.
- **`ping`** is a TCP connect probe on port 80 rather than ICMP echo (no raw sockets); the
  output keeps the rcurl statistics layout.
- **`port`** is only available on Linux (read from `/proc`); on Windows it prints an error
  explaining that listing is unavailable in the pure-Blood build. The `--kill` path uses
  `std.sys.Process.kill`.
- On Windows the interactive picker injects the chosen command into the console input buffer
  (`WriteConsoleInputW`) instead of spawning or executing anything; it falls back to printing
  when injection is unavailable.
- `blood lint .` is clean (0 findings).

`blood check`, `blood test .` (21 tests), `blood lint .` and the optimized
`blood build rcurl.main -o dist/rcurl.exe` all succeed on Windows with Blood 0.0.30.
