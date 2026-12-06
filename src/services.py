"""
LocalStack service session management.

LocalStack treats Apache, PHP-FPM and the MySQL-compatible server as a stack
that exists while LocalStack is open:

  * "auto-start" brings the stack up when LocalStack launches; on quit the
    user is asked whether to take it down again;
  * once the one-time polkit rule is installed (helper: install-service-rule),
    start/stop/restart/reload of the stack units run directly as the user --
    no password prompt. Until then, service control falls back to the
    privileged helper, exactly like before.

The polkit rule is deliberately narrow: one user, four unit names, four verbs.
"""

import os
import subprocess

from src import privileged, settings
from src.platform_info import mysql_service

# Units LocalStack manages, and the verbs the polkit rule allows.
STACK_UNITS = ("httpd", "php-fpm", mysql_service())
DIRECT_VERBS = ("start", "stop", "restart", "reload")

POLKIT_RULE_PATH = "/etc/polkit-1/rules.d/50-localstack-services.rules"

_AUTO_START_KEY = "auto_start_services"
_AUTO_STOP_KEY = "auto_stop_services"


# ---------------------------------------------------------------- rule state

def rule_installed() -> bool:
    return os.path.exists(POLKIT_RULE_PATH)


def install_rule() -> tuple[bool, str]:
    """Install the passwordless-control polkit rule (one pkexec prompt)."""
    try:
        ok, out, err = privileged.run(["install-service-rule"])
    except privileged.PrivilegeError as exc:
        return False, str(exc)
    return ok, out if ok else (err or "Could not install the polkit rule")


def remove_rule() -> tuple[bool, str]:
    try:
        ok, out, err = privileged.run(["remove-service-rule"])
    except privileged.PrivilegeError as exc:
        return False, str(exc)
    return ok, out if ok else (err or "Could not remove the polkit rule")


# ---------------------------------------------------------------- unit state

def unit_installed(unit: str) -> bool:
    r = subprocess.run(
        ["systemctl", "list-unit-files", f"{unit}.service"],
        capture_output=True, text=True,
    )
    return f"{unit}.service" in r.stdout


def unit_active(unit: str) -> bool:
    r = subprocess.run(
        ["systemctl", "is-active", unit], capture_output=True, text=True
    )
    return r.stdout.strip() == "active"


def installed_stack_units() -> list[str]:
    return [u for u in STACK_UNITS if unit_installed(u)]


# ---------------------------------------------------------------- control

def control(action: str, unit: str) -> tuple[bool, str]:
    """Run one verb against one unit, password-free when the rule is installed.

    Verbs the rule does not cover (e.g. enable) always go through the helper.
    """
    if action in DIRECT_VERBS and rule_installed():
        r = subprocess.run(
            ["systemctl", action, f"{unit}.service"],
            capture_output=True, text=True,
        )
        if r.returncode == 0:
            return True, f"{unit}: {action} ok"
        return False, (r.stderr or r.stdout).strip() or f"systemctl {action} {unit} failed"

    try:
        ok, out, err = privileged.run(["service", "--action", action, "--unit", unit])
    except privileged.PrivilegeError as exc:
        return False, str(exc)
    return ok, out if ok else (err or f"systemctl {action} {unit} failed")


def start_stack() -> tuple[bool, str]:
    """Start every installed stack unit that is not already running."""
    started, problems = [], []
    for unit in installed_stack_units():
        if unit_active(unit):
            continue
        ok, msg = control("start", unit)
        if ok:
            started.append(unit)
        else:
            problems.append(msg)
    if problems:
        return False, "; ".join(started + problems)
    if not started:
        return True, "All stack services already running"
    return True, "Started: " + ", ".join(started)


def stop_stack() -> tuple[bool, str]:
    """Stop every installed stack unit that is running."""
    stopped, problems = [], []
    for unit in installed_stack_units():
        if not unit_active(unit):
            continue
        ok, msg = control("stop", unit)
        if ok:
            stopped.append(unit)
        else:
            problems.append(msg)
    if problems:
        return False, "; ".join(stopped + problems)
    if not stopped:
        return True, "No stack services were running"
    return True, "Stopped: " + ", ".join(stopped)


# ---------------------------------------------------------------- preferences

def get_auto_start() -> bool:
    return bool(settings.load().get(_AUTO_START_KEY, True))


def set_auto_start(value: bool) -> None:
    settings.save({_AUTO_START_KEY: bool(value)})


def get_auto_stop() -> bool:
    return bool(settings.load().get(_AUTO_STOP_KEY, True))


def set_auto_stop(value: bool) -> None:
    settings.save({_AUTO_STOP_KEY: bool(value)})
