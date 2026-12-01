"""Downloads Russian production calendars from xmlcalendar.ru and bumps the package version when any calendar changes."""
import datetime
import pathlib
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree

ROOT = pathlib.Path(__file__).resolve().parents[2]
CALENDARS_DIR = ROOT / "Mindbox.WorkingCalendar" / "Calendars"
PROJECT_FILE = ROOT / "Mindbox.WorkingCalendar" / "Mindbox.WorkingCalendar.csproj"
SOURCE_URL = "https://xmlcalendar.ru/data/ru/{year}/calendar.xml"


def download(year):
    """Returns the calendar for the year, or None when the site has not published it yet."""
    request = urllib.request.Request(SOURCE_URL.format(year=year), headers={"User-Agent": "working-calendar-updater"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            content = response.read().decode("utf-8-sig")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    calendar = ElementTree.fromstring(content.encode("utf-8"))
    if calendar.get("year") != str(year) or calendar.find("days") is None:
        raise ValueError(f"Unexpected calendar content for {year}")
    return content


def normalize(content):
    """Drops differences that do not change the calendar: line endings, declaration case, trailing whitespace."""
    lines = content.replace("\r\n", "\n").lower().strip().split("\n")
    return "\n".join(line.rstrip() for line in lines)


def bump_patch_version():
    project = PROJECT_FILE.read_text(encoding="utf-8")
    match = re.search(r"<PackageVersion>(\d+)\.(\d+)\.(\d+)</PackageVersion>", project)
    if match is None:
        raise ValueError("PackageVersion not found")
    major, minor, patch = match.groups()
    version = f"{major}.{minor}.{int(patch) + 1}"
    PROJECT_FILE.write_text(project.replace(match.group(0), f"<PackageVersion>{version}</PackageVersion>"), encoding="utf-8")
    return version


def main():
    current_year = datetime.date.today().year
    changed = []
    for year in (current_year, current_year + 1):
        content = download(year)
        if content is None:
            continue
        target = CALENDARS_DIR / f"{year}.xml"
        if target.exists() and normalize(target.read_text(encoding="utf-8-sig")) == normalize(content):
            continue
        target.write_text(content.rstrip() + "\n", encoding="utf-8")
        changed.append(year)

    if changed:
        version = bump_patch_version()
        print(f"Updated calendars {changed}, package version {version}")
    else:
        print("Calendars are up to date")


if __name__ == "__main__":
    sys.exit(main())
