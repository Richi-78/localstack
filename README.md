# 🦆 LocalStack

Disclaimer: This app is born out of my frustration for managing web projects in developement locally. 
Main idea was developped and scaffolded with Qwen3.6-35B-A3B locally, refined and fixed with Opus 5 

A **XAMPP-like local web development environment manager** for Fedora and Arch-family Linux.

> Finally, an easy way to set up Apache + PHP + MySQL locally on Linux!

## Features

- **📦 Auto-detect** — Checks if Apache, PHP (CLI + FPM), MySQL, SQLite are installed
- **🔧 Easy Install** — Installs missing packages with one click (dnf on Fedora, pacman on Arch)
- **➕ Project Wizard** — Create projects with a simple form
- **🌐 Virtual Hosts** — Automatically creates Apache virtual host configs
- **🐘 Database Support** — Choose MySQL or SQLite per project
- **🔧 Service Manager** — Start/stop/restart Apache, MySQL, PHP-FPM, plus
  "Start all" / "Stop all" for the whole stack
- **▶ Stack session** — Services start when LocalStack launches and can be
  stopped when it quits; a one-time polkit rule makes start/stop/restart
  password-free, so no daemon runs unless you need it
- **📁 Project Dashboard** — List, open, and manage all your projects
- **🎨 Light & dark theme** — Card-based interface with a sidebar, status
  badges and notifications; the choice is remembered between runs

## Installation

### Prerequisites

```bash
# Fedora
sudo dnf install python3 python3-tkinter polkit

# Arch / CachyOS
sudo pacman -S python tk polkit
```

### Run

```bash
cd localstack
./localstack
```

### Add it to your application launcher (optional)

```bash
./install.sh            # per-user install: launcher entry + icon, no root needed
./install.sh --uninstall
```

The installer copies the app to `~/.local/share/localstack/app`, generates
the icon into `~/.local/share/icons/hicolor/` and writes
`~/.local/share/applications/localstack.desktop`. Your projects and settings
are untouched. Re-run `./install.sh` after changing the code to update the
installed copy.

**Run it as your normal user — never with `sudo`.** LocalStack refuses to start
as root, on purpose. See [Privileges](#privileges) below.

On Arch/CachyOS, LocalStack enables Apache's PHP-FPM modules and vhost include
when it writes the first virtual host. For optional MariaDB, initialize its data
directory once after installation, then start `mariadb.service` from Services:

```bash
sudo mariadb-install-db --user=mysql --basedir=/usr --datadir=/var/lib/mysql
```

## How It Works

### 1. Dashboard
Checks your system for required packages:
- Apache (`httpd` on Fedora, `apache` on Arch)
- PHP CLI + PHP-FPM
- MariaDB/MySQL (optional)
- Various PHP extensions (gd, curl, xml, etc.)

Click **"Install Missing Packages"** to install everything you need.

### 2. New Project
1. Enter a project name (e.g., `mywebsite`)
2. Pick a project folder with your desktop's native file chooser
3. Choose your database: None / SQLite / MySQL
4. Click **"Create Project"**

LocalStack will:
- Create the project folder with default files
- Set up an Apache virtual host at `http://mywebsite.local`
- Create a MySQL database (if selected)
- Add the hostname to `/etc/hosts`
- Reload Apache

All of that happens through a single privileged call, so polkit asks for your
password once per operation.

### 3. Projects
- See all your projects in one place
- Open any project in your browser
- Open the project folder in your file manager
- **Edit** a project: change its folder, URL or database. Saving reapplies the
  virtual host, the `/etc/hosts` entry and reloads Apache. The project name is
  fixed because it is also the vhost filename and database prefix.
- Delete projects (keeps your files; asks whether to also drop the project's
  MySQL database and user)

### 4. Services
- Start/stop/restart Apache, MySQL, PHP-FPM — individually or with
  **Start all** / **Stop all**
- Enable services to start on boot
- See current status of each service
- **Stack session**: with the default preferences, LocalStack starts any
  stopped stack service when it launches and asks whether to stop them again
  when it quits (both toggles live on the Services page)

On the first auto-start, LocalStack offers to install a small polkit rule
(`/etc/polkit-1/rules.d/50-localstack-services.rules`) that lets your user run
`start`/`stop`/`restart`/`reload` on the LocalStack units only — no password
prompt, ever again. If you decline, service control still works through the
usual one-prompt-per-action helper. Enabling a service on boot always goes
through the helper.

## Project Structure

```
localstack/
├── main.py              # Entry point
├── requirements.txt     # Python dependencies
├── README.md            # This file
└── src/
    ├── __init__.py
    ├── detector.py      # Package detection
    ├── installer.py     # Package installation
    ├── vhost_manager.py # Apache virtual host management
    ├── project_manager.py # Project creation & management
    ├── db_manager.py    # Database management
    ├── services.py      # Stack session: start/stop, polkit rule, preferences
    ├── settings.py      # User settings (~/.local/share/localstack/settings.json)
    ├── privileged.py    # Escalates to the helper via pkexec
    ├── helper.py        # The ONLY code that runs as root
    ├── theme.py         # Palettes, fonts and ttk widget styles
    └── ui.py            # Main GUI application
```

## Privileges

LocalStack never runs as root. The GUI runs as you; the small number of
operations that genuinely need root are delegated to `src/helper.py`, which is
re-invoked through **pkexec** (polkit) and prompts graphically.

Project create, edit and delete send every privileged step to the helper as a
single JSON batch (`apply-projects`): permissions, the vhost, `/etc/hosts`, the
MySQL database and the Apache reload happen under one authentication prompt.

Only these are privileged:

| Operation | Why root |
|---|---|
| Write/delete Apache virtual host configs | root-owned directory |
| Add/remove `/etc/hosts` entries | root-owned file |
| Grant Apache traversal/write ACLs on project paths | other user's project directories |
| `semanage fcontext` / `restorecon` / `setsebool` | SELinux policy |
| `systemctl enable` on Apache, PHP-FPM, MariaDB/MySQL | system services |
| `dnf` / `pacman` install | package management |
| Reading `/var/log/httpd/*` | root-readable only |

Starting, stopping, restarting and reloading the stack services does **not**
need root once the one-time polkit rule is installed: `systemctl` runs
directly as your user and polkit authorizes exactly those units and verbs.
Until then (or for `enable`), the helper is used as before.

The helper validates every argument it receives — hostnames and project names
against strict patterns, systemd units against an allowlist — because it is
called by an unprivileged process. It also runs `httpd -t` after writing a
vhost and rolls the file back if the config is invalid, so a bad project can
never take Apache down.

When preparing a virtual host, LocalStack grants Apache search-only access to
project path components outside the user's home, then applies ACL write access
only to existing runtime-data folders (`database`, `storage`, `uploads`,
`public/uploads`, `cache`, `tmp`, `logs`, `var`, and `backups`). It does not
make the project code or document root writable. SQLite databases should live
inside one of these writable folders, since SQLite also writes temporary files
beside the database. On Arch-family systems Apache runs as `http`; Fedora uses
`apache`. The `acl` package (`setfacl`) is required, and the project filesystem
must support ACLs. If it does not, LocalStack reports the permission problem
rather than making the whole project writable.

### Why not run the GUI as root?

Two concrete failures, both of which this project hit:

- Template files (`index.html`, `info.php`) get written into your project as
  **root-owned**, where they can shadow a real front controller.
- `projects.json` lands in `/root/.local/share/`, so your project list appears
  empty the next time you start normally.

## Configuration

Projects are stored in `~/.local/share/localstack/projects.json` (mode `0600` —
it holds generated database passwords). User preferences (theme, auto-start
and auto-stop of services) live in `~/.local/share/localstack/settings.json`.
A store left behind at
`/var/lib/localstack/` or in `/root` by an older version is migrated on first run.

Virtual host configs are created under `/etc/httpd/conf.d/` on Fedora and
`/etc/httpd/conf/extra/` on Arch-family systems.

PHP upload limits are set globally by LocalStack (`100M` per file, `100M` per
request, `100` files per upload) in an ini snippet inside PHP's scan dir
(`/etc/php/conf.d/localstack-uploads.ini` on Arch, `/etc/php.d/` on Fedora).
Per-project overrides still work via `.user.ini`.

## Troubleshooting

### HTTP 500 on a project that works elsewhere

Check your `.htaccess` for `php_value` / `php_flag`. Those are **mod_php**
directives, and Fedora serves PHP through **PHP-FPM**, where Apache does not
recognise them — an unknown directive in `.htaccess` is a hard 500.

```apache
<IfModule mod_php.c>
    php_value upload_max_filesize 256M
</IfModule>
```

…and put the real setting in a `.user.ini` next to your front controller, which
PHP-FPM reads:

```ini
upload_max_filesize = 256M
```

LocalStack scans for this when creating a vhost and warns you.

### Upload too large / "The posted data was too large"

LocalStack already raises the global limits to `100M` per file and `100` files
per upload (`upload_max_filesize`, `post_max_size`, `max_file_uploads`).
Remember that `post_max_size` caps the **whole request body**: uploading many
large files in a single form needs it raised further, e.g. in
`/etc/php/conf.d/localstack-uploads.ini` (Arch) or `/etc/php.d/` (Fedora),
then `systemctl reload php-fpm`. A single project can override it with a
`.user.ini` (`upload_max_filesize = 256M`).

### HTTP 403 "Server unable to read htaccess file"

SELinux. Everything under `/home` is labelled `user_home_t`, which Apache may
not read. LocalStack fixes this with `semanage fcontext` + `restorecon` (which
survives a relabel, unlike `chcon`) and sets `httpd_enable_homedirs`. If it
still fails, check:

```bash
ls -Zd /path/to/docroot          # want httpd_sys_content_t
getsebool httpd_enable_homedirs  # want on
sudo ausearch -m avc -ts recent  # see what was actually denied
```

### Virtual host not working
1. Check Apache is running: `systemctl status httpd`
2. Check the config: `sudo httpd -t`
3. Reload Apache: `systemctl reload httpd`
4. Confirm the hostname resolves: `getent hosts myproject.local`

### MySQL connection fails
1. Make sure MariaDB/MySQL is running (`mariadb` on Arch, `mysqld` on Fedora).
2. Check credentials in the project folder's `db-test.php`

> **Note:** `db-test.php` contains the project's database password in clear
> text. Never commit it to a repository — add it to your project's
> `.gitignore`.

### Authentication dialog never appears
You need a polkit agent running. On a bare WM, install one
(`polkit-gnome`, `lxpolkit`, …) or start LocalStack from a terminal, where it
falls back to `sudo`.

## Future Enhancements

- [ ] SSL/HTTPS support with Let's Encrypt
- [ ] Import/Export project configurations
- [ ] PHP version selection
- [ ] Database import/export (SQL)
- [ ] Project templates (WordPress, Laravel, etc.)
- [x] Log viewer (per-project Apache error log)
- [x] Dark theme
- [ ] System tray icon
- [ ] Flatpak packaging

## License

MIT License - feel free to use and modify!

## Contributing

Pull requests welcome! This is a project born from the frustration of "why is there no XAMPP for Linux?"

---

_Built with ❤️ for the Linux community_
