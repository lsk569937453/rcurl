# Rcurl

![Crates.io Version](https://img.shields.io/crates/v/rcurl.svg)![License](https://img.shields.io/crates/l/rcurl.svg)

`rcurl` is a simple, powerful command-line tool for transferring data with URLs, inspired by cURL, and built in Rust.

> **Blood rewrite (`blood-rewrite` branch).** This branch also contains a complete re-implementation of rcurl's logic in the [Blood language](https://github.com/anomalyco/blood) (v0.0.26), living beside the Rust sources. See [blood/README.md](blood/README.md) for the layout, build/test commands (`scripts/build-blood.ps1`), what was ported, and the small set of deliberate differences and limitations (e.g. HTTP/2 fallback, `curl`/`openssl` delegation for TLS-bypass/proxy/TLS-info, native FTP/telnet clients). Quick start:
>
> ```powershell
> ./scripts/build-blood.ps1              # check + test + lint + build
> ./blood/dist/rcurl.exe http://example.com
> ```

## Features

- Support for HTTP/1.1, HTTP/2, and HTTP/2 with prior knowledge
- Customizable HTTP methods (GET, POST, etc.)
- Sending custom request body and form data
- Custom headers, user-agent, cookies, and referrer
- User authentication
- Support for PEM certificates and insecure connections
- File downloads and uploads
- Byte range support
- Verbose mode for debugging (-v, -vv)
- Request timing breakdown (--time)
- Proxy support (HTTP_PROXY, HTTPS_PROXY, ALL_PROXY, NO_PROXY)
- Quick commands: ping, disk, count, git statistics, parallel git pull, telnet, DNS lookup, WHOIS, port query, load testing, clean build artifacts
- Interactive mode with searchable request history

## rcurl vs curl

rcurl is a modern reimagining of curl, built with Rust for enhanced safety, better developer experience, and extended functionality.

| Feature | rcurl | curl |
| :--- | :--- | :--- |
| **Language** | Rust (Memory-safe, modern) | C (Legacy, manual memory management) |
| **Core Functionality** | Full curl-compatible HTTP/S/FTP/SFTP | Full protocol support |
| **Interactive Mode** | Searchable request history & replay | Not available |
| **Timing Analysis** | Multi-phase breakdown (DNS, TCP, TLS, etc.) | Basic time_total only |
| **Network Diagnostics** | Built-in ping, DNS, whois, telnet | Requires external tools |
| **Developer Experience** | Colored output, progress bars, cleaner CLI | Traditional Unix style |
| **Quick Commands** | Shorthand aliases (p, d, t, w, ns, l) | Not available |
| **HTTP/2 Support** | Native support | Native support |
| **Distribution** | Single static binary (cargo/release) | System package / build from source |

**Why choose rcurl?**

- **Modern & Safe**: Built with Rust for memory safety and reliability, eliminating entire classes of security vulnerabilities
- **Better DX**: Interactive mode with request history, colored output, and intuitive shortcuts for daily workflows
- **Enhanced Insights**: Detailed timing breakdown (DNS lookup, TCP handshake, TLS negotiation, transfer) for performance debugging
- **All-in-One**: Network diagnostics (ping, DNS, whois, telnet) integrated—no need to switch tools
- **Drop-in Replacement**: Compatible with curl's most-used options while adding powerful new features

## Installation on Linux (Quick Start)

For Linux users, the quickest way to get started is by downloading the pre-compiled binary directly from GitHub Releases. This method does not require you to have the Rust toolchain installed.

### Download the Latest Release

```
curl -L -o rcurl https://github.com/lsk569937453/rcurl/releases/download/v0.0.27/rcurl-x86_64-unknown-linux-gnu
chmod +x ./rcurl
```

## Installation

### Install via Cargo

If you have Rust and Cargo installed, you can install `rcurl` directly from crates.io:

```bash
cargo install cargo-rcurl
```

### Build from Source

Alternatively, you can install `rcurl` by cloning this repository and building it with Cargo:

```bash
git clone https://github.com/lsk569937453/rcurl.git
cd rcurl
cargo install --path .
```

## Usage

### Examples

#### HTTP/HTTPS Requests

**Make a simple GET request:**

```bash
rcurl http://www.google.com
```

**Download a webpage to a file:**

```bash
rcurl -o google.html http://www.google.com
```

**Send POST form data:**

```bash
rcurl -X POST -d "param1=value1&param2=value2" http://httpbin.org/post
```

**Send JSON data with a custom header:**

```bash
rcurl -X POST -d '{"name":"John Doe"}' -H "Content-Type: application/json" http://httpbin.org/post
```

**View only the response headers (HEAD request):**

```bash
rcurl -I http://www.google.com
```

**Use a custom user-agent:**

```bash
rcurl -A "MyCoolBrowser/1.0" http://httpbin.org/user-agent
```

**Download a specific byte range:**

```bash
rcurl -r 0-1023 http://example.com/file.zip -o partial_file.zip
```

**Show request timing breakdown:**

```bash
rcurl https://example.com --time
```

**Verbose mode for debugging:**

```bash
rcurl -v http://example.com          # Debug level
rcurl -vv https://example.com        # Trace level
```

#### FTP/FTPS/SFTP

**FTP request:**

```bash
rcurl ftp://ftp.example.com
```

**FTPS (FTP over TLS):**

```bash
rcurl ftps://ftp.example.com
```

**SFTP with authentication:**

```bash
rcurl -u user:pass ftp://ftp.example.com
```

#### Quick Commands

**Ping a host:**

```bash
rcurl ping google.com
rcurl p 8.8.8.8          # Shorthand
```

**DNS lookup (like dig):**

```bash
rcurl ns google.com
```

**WHOIS lookup for domain information:**

```bash
rcurl whois google.com
rcurl w example.com      # Shorthand
rcurl whois 8.8.8.8       # IP lookup
```

**Check disk size:**

```bash
rcurl disk .             # Current directory
rcurl d /home            # Specific path (shorthand)
```

**Git statistics report (self-contained HTML):**

```bash
rcurl git .              # Analyze current repository
rcurl g /path/to/repo    # Specific path (shorthand)
rcurl g . -o report.html # Save to a specific file
```

**Pull every matching git repository:**

```bash
rcurl pull lsk569937453 .              # Scan current directory and pull matching repos
rcurl pull lsk569937453 /path/to/code  # Scan a specific directory
rcurl pull lsk569937453 . --dry-run    # Only list the repositories that would be pulled
rcurl pull lsk569937453 . -j 8         # Pull up to 8 repositories at a time
rcurl pull lsk569937453 . -j 1         # Serial pull (allows interactive credential prompts)
rcurl pl lsk569937453 .                # Shorthand
```

Recursively finds git repositories whose remote URL contains the keyword (case-insensitive) and runs `git pull` in each one. Up to 4 repositories are pulled concurrently by default; use `-j N` to change the worker count, or `-j 1` for a serial pull. Repositories whose current branch tracks a different upstream are pulled from the matching remote explicitly, and detached HEADs are skipped. Build and dependency caches (`target`, `node_modules`, ...) are not crawled.

Parallel pulls are non-interactive: git's standard input is closed and terminal prompts are disabled, so repositories that need interactive credentials, SSH passphrases, or GPG input should be pulled with `-j 1`. Each repository's output is captured during the pull and printed as one block when it finishes.

Every run ends with a summary (scanned / matched / pulled / failed / skipped / elapsed). Each failed repository is then listed with its remote, branch, exit status, a classified cause (authentication, local changes, conflicts, diverged branches, missing remote branch, network), a hint, and the last lines of git's output. The failing pulls are repeated at the end as ready-to-copy `git -C "<path>" pull --no-edit ...` commands, so they can be retried by hand.

**Clean build artifacts:**

```bash
rcurl clean .              # Find and remove build artifacts with confirmation
rcurl cl /path/to/project  # Specific path (shorthand)
rcurl clean . -y           # Delete without confirmation
```

Recursively finds and removes regenerable build directories (target, node_modules, dist, build, out, venv, __pycache__, .next, .gradle, cmake-build-*, ...). Version control internals (.git) are never touched. Directories named `rcurl` are protected: a nested rcurl checkout keeps its build output, so a clean run never forces a recompile of the tool. Cleaning inside the rcurl repository itself (`rcurl clean .` run there) still works, and the protected directories are reported in the listing.

**HTTP load testing (stress test):**

```bash
rcurl lt http://example.com -c 100 -d 30s   # 100 concurrency for 30 seconds
rcurl lt http://example.com -r 1000         # Fixed 1000 requests
rcurl lt http://example.com -H 'Authorization: Bearer token' -b '{"key":"value"}' # Custom headers and body
rcurl lt http://example.com -r 1000 --timeout 2s  # Custom per-request timeout (default 500ms)
```

Reports latency percentiles (P50/P90/P95/P99), RPS, status code distribution, and errors.

**Telnet to a host:port:**

```bash
rcurl telnet example.com 80
rcurl t 192.168.1.1 23   # Shorthand
```

**Port query - list all listening ports:**

```bash
rcurl port                # List all listening ports
rcurl l                   # Shorthand
```

**Port query - find process by port:**

```bash
rcurl port 8080           # Find process using port 8080
```

**Port query - kill process by port:**

```bash
rcurl port 3000 --kill    # Kill process using port 3000
```

### Options

Below is a complete list of available command-line options:

| Short | Long                        | Argument          | Description                                |
| :---- | :-------------------------- | :---------------- | :----------------------------------------- |
|       |                             | `url`             | The request URL.                           |
| `-X`  | `--request`                 | `<method>`        | Specify request method to use.             |
| `-d`  | `--data`                    | `<data>`          | HTTP POST data.                            |
| `-F`  | `--form`                    | `<name=content>`  | Specify multipart MIME data.               |
| `-H`  | `--header`                  | `<header/@file>`  | The http headers.                          |
| `-c`  | `--certificate-path-option` | `<path>`          | The pem path.                              |
| `-u`  | `--user`                    | `<user:password>` | Server user and password.                  |
| `-A`  | `--user-agent`              | `<name>`          | Send User-Agent <name> to server.          |
| `-b`  | `--cookie`                  | `<data            | filename>`                                 |
| `-e`  | `--referer`                 | `<URL>`           | Referrer URL.                              |
| `-o`  | `--output`                  | `<file>`          | Write to file instead of stdout.           |
| `-T`  | `--upload-file`             | `<file>`          | Transfer local FILE to destination.        |
| `-Q`  | `--quote`                   | `<command>`       | Send command(s) to server before transfer. |
| `-k`  | `--insecure`                |                   | Allow insecure server connections.         |
| `-I`  | `--head`                    |                   | Show document info only.                   |
| `-r`  | `--range`                   | `<range>`         | Retrieve only the bytes within RANGE.      |
| `-v`  | `--verbose`                 |                   | Verbose mode (-v for debug, -vv for trace).|
|       | `--http2`                   |                   | Use HTTP/2.                                |
|       | `--http2-prior-knowledge`   |                   | Use HTTP/2 with prior knowledge.           |
|       | `--noproxy`                 |                   | Disable use of proxy.                      |
|       | `--time`                    |                   | Show timing information for request phases.|
| `-h`  | `--help`                    |                   | Print help information.                    |
| `-V`  | `--version`                 |                   | Print version information.                 |

#### Quick Commands

| Command | Shorthand | Argument | Description                      |
| :------ | :-------- | :------- | :------------------------------- |
| `ping`  | `p`       | `<target>` | Ping a host to check connectivity.|
| `disk`  | `d`       | `<path>`  | Check disk size for a path.      |
| `telnet`| `t`       | `<host> <port>` | Telnet to a host and port.  |
| `ns`    |           | `<domain>`| DNS lookup (like dig).          |
| `whois` | `w`       | `<target>` | WHOIS lookup for domain/IP info. |
| `port`  | `l`       | `[port] [--kill]` | List/listening ports or find/kill process by port. |
| `lt`    |           | `<url> [flags]` | HTTP load testing (stress test) with latency percentiles. |
| `clean` | `cl`      | `<path> [-y]` | Remove build artifacts and dependency caches (target, node_modules, ...) with confirmation. |
| `pull`  | `pl`      | `<keyword> <path> [--dry-run] [-j N]` | Recursively pull git repositories whose remote URL contains the keyword. |

### Proxy Support

Set environment variables to use proxy:

```bash
# Unix/Linux/MacOS
export ALL_PROXY=http://127.0.0.1:7890
export HTTPS_PROXY=http://127.0.0.1:7890
export HTTP_PROXY=http://127.0.0.1:7890
export NO_PROXY=example.com,localhost

# Windows CMD
set ALL_PROXY=http://127.0.0.1:7890

# Windows PowerShell
$env:ALL_PROXY='http://127.0.0.1:7890'
```

Disable proxy for a single request:

```bash
rcurl https://example.com --noproxy
```

### Interactive Mode

When no URL or command is provided, `rcurl` enters interactive mode, allowing you to search, select and execute previous requests from history:

```bash
rcurl
```

| Key | Action |
| --- | --- |
| `↑` / `k`, `↓` / `j` | Move the selection |
| `Home` / `End` | Jump to the first / last entry |
| `/` | Enter search mode and filter the history as you type |
| `Backspace` / `Ctrl+U` | Delete the last character / clear the search |
| `Esc` (while searching) | Clear the search and return to the list |
| `Enter` | Run the selected request |
| `q` / `Esc` (in the list) | Quit without running anything |
| `Ctrl+C` | Quit without running anything |

The search is case-insensitive and matches the full recorded command (method, URL, headers, body, ...). Whitespace-separated keywords must all match, so `post example` finds a `POST` request to `example.com`. While searching, every character - including `q`, `j` and `k` - is typed into the search box; use `↑`/`↓` to move through the matches.

## Contributing

Contributions are welcome! Feel free to fork the repository, make your changes, and submit a pull request.

## License

This project is licensed under the [Apache License](LICENSE).
