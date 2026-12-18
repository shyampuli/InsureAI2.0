"""Render the InsureAI dashboard for the current pytest session."""

from __future__ import annotations

from datetime import datetime
from html import escape
from importlib.util import find_spec
from io import StringIO
import json
from os.path import relpath
from pathlib import Path
import platform
from urllib.parse import quote

import pytest

HAS_PYTEST_HTML = find_spec("pytest_html") is not None
STYLESHEET = Path(__file__).with_name("pytest_report.css")
REPORT_TITLE = "InsureAI · Test execution report"
OUTCOMES = (
    ("passed", "Passed", "#366458"),
    ("failed", "Failed", "#a54649"),
    ("error", "Errors", "#78588e"),
    ("skipped", "Skipped", "#747981"),
    ("xfailed", "Expected failures", "#9a6f38"),
    ("xpassed", "Unexpected passes", "#386f9b"),
)


def _counts(session):
    reporter = session.config.pluginmanager.getplugin("terminalreporter")
    stats = reporter.stats if reporter else {}
    counts = {}
    seen = set()
    # A teardown error can follow a passed or failed call for the same test.
    for key in ("error", "failed", "xpassed", "xfailed", "skipped", "passed"):
        node_ids = {report.nodeid for report in stats.get(key, ())}
        counts[key] = len(node_ids - seen)
        seen.update(node_ids)
    return counts


def _coverage_summary(session):
    plugin = session.config.pluginmanager.getplugin("_cov")
    controller = getattr(plugin, "cov_controller", None)
    if controller is None or not controller.cov.get_data().measured_files():
        return None

    from coverage.exceptions import CoverageException
    from coverage.jsonreport import JsonReporter

    output = StringIO()
    try:
        JsonReporter(controller.cov).report(None, output)
    except CoverageException:
        return None
    return json.loads(output.getvalue())


def _coverage_link(session, report_path):
    reports = session.config.getoption("cov_report", default={})
    if "html" not in reports:
        return ""

    plugin = session.config.pluginmanager.getplugin("_cov")
    controller = getattr(plugin, "cov_controller", None)
    if controller is None:
        return ""

    index = (Path(reports["html"] or controller.cov.config.html_dir) / "index.html").resolve()
    if not index.is_file():
        return ""
    try:
        url = quote(Path(relpath(index, report_path.parent)).as_posix(), safe="/")
    except ValueError:
        url = index.as_uri()
    return f'<a href="{escape(url)}">Open coverage by code area</a>'


def _percentage(covered, total):
    return 100 * covered / total if total else 0


def _outcomes_html(counts):
    total = sum(counts.values())
    legend = []
    segments = []
    cumulative = 0
    for key, label, color in OUTCOMES:
        count = counts[key]
        if count or key in {"passed", "failed", "error", "skipped"}:
            legend.append(
                f'<div><dt><span class="report-dot" style="--outcome:{color}"></span>'
                f"{label}</dt><dd>{count:,}</dd></div>"
            )
        if count:
            start = _percentage(cumulative, total)
            cumulative += count
            end = _percentage(cumulative, total)
            segments.append(f"{color} {start:.6f}% {end:.6f}%")

    ring = f"conic-gradient({', '.join(segments)})" if segments else "var(--report-track)"
    return f"""
        <div class="report-outcomes">
          <div class="report-donut" style="--outcome-ring:{ring}" aria-hidden="true">
            <div><strong>{total:,}</strong><small>test outcomes</small></div>
          </div>
          <dl class="report-legend" aria-label="{total:,} test outcomes">{''.join(legend)}</dl>
        </div>
    """


def _coverage_html(coverage, link):
    if coverage is None:
        return '<p class="report-value report-unavailable">Unavailable</p><p>Coverage was unavailable for this run.</p>', ""

    totals = coverage["totals"]
    statement_rate = _percentage(totals["covered_lines"], totals["num_statements"])
    description = "Python statement coverage"
    combined = ""
    if "num_branches" in totals:
        branch_rate = _percentage(totals["covered_branches"], totals["num_branches"])
        description += f" · {branch_rate:.2f}% branch coverage"
        combined = f'<p class="report-combined">{totals["percent_covered"]:.2f}% combined backend coverage</p>'
    details_open = "" if link else " open"
    if not link:
        link = '<a href="#coverage-details">Open coverage by code area</a>'
    target_status = "Target met" if totals["percent_covered"] >= 90 else "Below target"

    rows = []
    for name, data in sorted(coverage["files"].items()):
        info = data["summary"]
        statements = info["num_statements"]
        rate = f'{_percentage(info["covered_lines"], statements):.2f}%' if statements else "—"
        rows.append(
            f'<tr><th scope="row">{escape(Path(name).as_posix())}</th><td>{rate}</td>'
            f'<td>{statements}</td><td>{info["missing_lines"]}</td></tr>'
        )
    card = f"""
        <p class="report-value">{statement_rate:.2f}%</p>
        <progress aria-label="Statement coverage" value="{statement_rate:.6f}" max="100"></progress>
        <p>{description}</p>{combined}<p class="report-link">{link}</p>
    """
    details = f"""
        <details class="report-details" id="coverage-details"{details_open}>
          <summary>Coverage by module</summary>
          <p class="report-meta">90% backend coverage target · {target_status}</p>
          <div class="report-table">
            <table aria-label="Backend statement coverage by module">
              <thead><tr><th>Module</th><th>Coverage</th><th>Statements</th><th>Missing</th></tr></thead>
              <tbody>{''.join(rows)}</tbody>
            </table>
          </div>
        </details>
    """
    return card, details


def _summary_html(session, report_path):
    counts = _counts(session)
    total = sum(counts.values())
    passed = counts["passed"]
    functional = sum(item.get_closest_marker("functional") is not None for item in session.items)
    non_functional = sum(item.get_closest_marker("non_functional") is not None for item in session.items)
    coverage = _coverage_summary(session)
    card, details = _coverage_html(coverage, _coverage_link(session, report_path))
    pass_rate = f"{_percentage(passed, total):.1f}%" if total else "—"
    executed_at = datetime.now().astimezone().strftime("%d %b %Y, %H:%M %Z")

    return f"""
    <section class="insureai-summary" aria-labelledby="report-heading">
      <header class="report-header">
        <h1 id="report-heading">Test execution report</h1>
        <p>InsureAI Insurance Assistant · Pytest</p>
      </header>
      <div class="report-metrics">
        <section class="report-card report-pass">
          <h2>Pass percentage</h2>
          <p class="report-value">{pass_rate}</p>
          <p>{passed:,} of {total:,} recorded test outcomes passed.</p>
        </section>
        <section class="report-card report-coverage">
          <h2>Backend code coverage</h2>{card}
        </section>
        <section class="report-card report-status">
          <h2>Test outcomes</h2>{_outcomes_html(counts)}
        </section>
      </div>
      <div class="report-classification">
        <h2>Test types</h2>
        <div class="report-types">
          <section class="report-card">
            <h3>Functional</h3><p class="report-type-value">{functional:,} cases</p>
            <p>Business rules, API behavior, and customer workflows.</p>
          </section>
          <section class="report-card">
            <h3>Non-functional</h3><p class="report-type-value">{non_functional:,} cases</p>
            <p>Security, reliability, and operational checks.</p>
          </section>
        </div>
      </div>
      <p class="report-meta">Python {platform.python_version()} · Pytest {pytest.__version__} · {escape(executed_at)}</p>
      {details}
    </section>
    """


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(items):
    unclassified = []
    multiply_classified = []
    for item in items:
        count = int(item.get_closest_marker("functional") is not None) + int(item.get_closest_marker("non_functional") is not None)
        if count == 0:
            unclassified.append(item.nodeid)
        elif count > 1:
            multiply_classified.append(item.nodeid)
    if unclassified or multiply_classified:
        problems = []
        if unclassified:
            problems.append("Unclassified tests: " + ", ".join(unclassified))
        if multiply_classified:
            problems.append("Tests with multiple classifications: " + ", ".join(multiply_classified))
        raise pytest.UsageError("Every InsureAI test must have exactly one classification. " + " | ".join(problems))


if HAS_PYTEST_HTML:
    def pytest_html_report_title(report):
        report.title = REPORT_TITLE

    def pytest_html_results_summary(prefix, session):
        report_path = Path(session.config.getoption("htmlpath")).resolve()
        css = STYLESHEET.read_text(encoding="utf-8")
        prefix.append(
            f"<style>{css}</style>{_summary_html(session, report_path)}"
            '<h2 class="report-results-title">Individual test results</h2>'
        )
else:
    def pytest_addoption(parser):
        group = parser.getgroup("insureai-html")
        group.addoption("--html", default=None, help="Write the InsureAI pytest HTML report to this path.")
        group.addoption("--self-contained-html", action="store_true", help="Generate a self-contained InsureAI HTML report.")

    @pytest.hookimpl(trylast=True)
    def pytest_sessionfinish(session):
        report_path = session.config.getoption("--html")
        if not report_path:
            return
        target = Path(report_path).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        css = STYLESHEET.read_text(encoding="utf-8")
        target.write_text(
            '<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{REPORT_TITLE}</title><style>{css}</style></head>'
            f'<body>{_summary_html(session, target)}</body></html>',
            encoding="utf-8",
        )
