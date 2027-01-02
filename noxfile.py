from __future__ import annotations

import os
import pathlib
import shutil

import nox

# Control factors for finding pieces of the module
MODULE_NAME = "trackbear_api"
LINT_PATH = "./src"
TESTS_PATH = "./tests"

_file_python_version = pathlib.Path(".python-version").read_text()
_uv_python_version = os.getenv("UV_PYTHON", "")
# Favor the UV_PYTHON environment variable as this should override the .python-version
PYTHON_VERSION = _uv_python_version or _file_python_version

_project_config = nox.project.load_toml("pyproject.toml")
PYTHON_VERSION_MATRIX = nox.project.python_versions(_project_config)

# What we allowed to clean (delete)
CLEANABLE_TARGETS = [
    "./dist",
    "./build",
    "./.nox",
    "./.coverage",
    "./.coverage.*",
    "./coverage.json",
    "./htmlcov",
    "./**/.pytest_cache",
    "./**/__pycache__",
    "./**/*.pyc",
    "./**/*.pyo",
]

# Define the default sessions run when `nox` is called on the CLI
nox.options.default_venv_backend = "uv"
nox.options.sessions = ["lock", "format", "lint", "test"]

# All linters and formatters are run with `uv run --active`
LINTERS: list[tuple[str, ...]] = [
    ("pyrefly", "check"),
]
FORMATTERS: list[tuple[str, ...]] = [
    (
        "isort",
        "--force-single-line-imports",
        "--profile",
        "black",
        "--add-import",
        "from __future__ import annotations",
        LINT_PATH,
        TESTS_PATH,
    ),
    ("black", LINT_PATH, TESTS_PATH),
]

# Default args for all 'uv sync' and 'uv run' calls
UV_ARGS = [
    "--frozen",
    "--quiet",
    "--active",
]


@nox.session(name="dev", python=False)
def create_dev_environment(session: nox.Session) -> None:
    """Create a development environment."""
    session.run_install("uv", "sync")


@nox.session(name="test-setup", python=PYTHON_VERSION)
def run_setup_for_tests(session: nox.Session) -> None:
    """Setup steps for tests."""
    session.run_install("uv", "sync", *UV_ARGS)
    session.run("uv", "run", *UV_ARGS, "coverage", "erase")


@nox.session(
    name="test-matrix",
    python=PYTHON_VERSION_MATRIX,
    requires=["test-setup"],
)
def run_tests_against_version_matrix(session: nox.Session) -> None:
    """Run pytest against a matrix of python versions. Extra arguements passed to pytest."""
    session.run_install("uv", "sync", *UV_ARGS)

    session.run(
        "uv",
        "run",
        *UV_ARGS,
        "coverage",
        "run",
        "--parallel-mode",
        "--module",
        "pytest",
        *session.posargs,
    )


@nox.session(name="test", python=PYTHON_VERSION, requires=["test-matrix"])
def run_tests_with_coverage(session: nox.Session) -> None:
    """Run pytest in isolated environments, display coverage. Extra arguements passed to pytest."""
    session.run("uv", "run", *UV_ARGS, "coverage", "report", "--show-missing")
    session.run("uv", "run", *UV_ARGS, "coverage", "json")


@nox.session(name="lint", python=PYTHON_VERSION)
def run_linters(session: nox.Session) -> None:
    """Run code linters, and type checking against all files."""
    session.run_install("uv", "sync", "--group", "lint", *UV_ARGS)

    for linter_args in LINTERS:
        session.run("uv", "run", *UV_ARGS, *linter_args)


@nox.session(name="format", python=PYTHON_VERSION)
def run_formatters(session: nox.Session) -> None:
    """Run code formatters against all files."""
    session.run_install("uv", "sync", "--group", "format", *UV_ARGS)

    for formatter_args in FORMATTERS:
        session.run("uv", "run", *UV_ARGS, *formatter_args)


@nox.session(name="build", python=False)
def build_artifacts(session: nox.Session) -> None:
    """Build a sdist and wheel."""
    session.run("uv", "build")


@nox.session(name="lock", python=False)
def validate_lock_file(session: nox.Session) -> None:
    """Ensure the uv.lock file exists and is aligned with dependencies."""
    session.run("uv", "lock")


@nox.session(name="clean", python=False)
def clean_project_files(session: nox.Session) -> None:
    """Clean cache, .pyc, .pyo, and build artifact files from project."""
    count = 0
    for searchpath in CLEANABLE_TARGETS:
        for filepath in pathlib.Path(".").glob(searchpath):
            if filepath.is_dir():
                shutil.rmtree(filepath)
            else:
                filepath.unlink()
            count += 1

    session.log(f"{count} files cleaned.")
