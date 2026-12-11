"""Derive source-grounded calendar signals for retrieval."""

import calendar
import re
from calendar import monthrange
from datetime import date, datetime, timedelta

MONTHS = {
    name.casefold(): i
    for i, names in enumerate(zip(calendar.month_name, calendar.month_abbr, strict=True))
    if i
    for name in names
}
MONTH = "|".join(sorted(MONTHS, key=len, reverse=True))
QUERY_DATE = re.compile(
    rf"\b(?:(?P<week>first|last)\s+week\s+of\s+)?"
    rf"(?P<month>{MONTH})\.?\s+(?:(?P<day>\d{{1,2}})(?:st|nd|rd|th)?,?\s+)?"
    r"(?P<year>20\d\d)\b",
    re.IGNORECASE,
)
RELATIVE = re.compile(
    r"\b(yesterday|last week|(?P<days>\d{1,2}) days? ago)\b", re.IGNORECASE
)


def question_interval(text):
    match = QUERY_DATE.search(text)
    if match is None:
        return None
    year = int(match["year"])
    month = MONTHS[match["month"].casefold()]
    last = monthrange(year, month)[1]
    if match["day"] is not None:
        day = int(match["day"])
        if day < 1 or day > last:
            return None
        instant = date(year, month, day)
        return instant, instant
    first = 1
    if match["week"] and match["week"].casefold() == "last":
        first = last - 6
    elif match["week"]:
        last = 7
    return date(year, month, first), date(year, month, last)


def utterance_date(metadata):
    try:
        return datetime.fromisoformat(metadata).date()
    except ValueError:
        pass
    for pattern in ("%I:%M %p on %d %B, %Y", "%b %d, %Y, %H:%M:%S", "%Y/%m/%d (%a) %H:%M"):
        try:
            return datetime.strptime(metadata, pattern).date()
        except ValueError:
            continue
    return None


def event_dates(text, instant):
    interval = question_interval(text)
    if interval is not None:
        yield *interval, 1.0
    if instant is None:
        return
    yield instant, instant, 0.40
    for match in RELATIVE.finditer(text):
        if match["days"]:
            day = instant - timedelta(days=int(match["days"]))
            yield day, day, 0.90
        elif match[0].casefold() == "yesterday":
            day = instant - timedelta(days=1)
            yield day, day, 0.90
        else:
            yield instant - timedelta(days=7), instant - timedelta(days=1), 0.75


def agreement(interval, evidence):
    if interval is None:
        return 0.0
    left, right = interval
    return max(
        (
            weight / (1 + max(0, (a - right).days, (left - b).days))
            for a, b, weight in evidence
        ),
        default=0.0,
    )
