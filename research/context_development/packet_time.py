"""Expose recorded time to the existing exact-packet student in two inactive inputs."""

import calendar
import re
from datetime import UTC, date, datetime

import numpy as np

# Base features contain the incumbent, the proposal, and their difference.
# A dependency-closed proposal always has zero broken replies. Its difference
# is also zero for a dependency-closed incumbent. Leave the incumbent slot alone.
TIME_SLOTS = (37, 57)
MONTHS = {name.casefold(): i for i, name in enumerate(calendar.month_name) if name}
MONTH_PATTERN = "|".join(MONTHS)
DAY = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
YEAR = r"(?:[ ,]+(?P<year>\d{4}))?"
DATE_PATTERNS = (
    re.compile(r"\b(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})\b"),
    re.compile(rf"\b(?P<month>{MONTH_PATTERN})\s+{DAY}{YEAR}\b", re.I),
    re.compile(rf"\b{DAY}\s+(?P<month>{MONTH_PATTERN}){YEAR}\b", re.I),
)


def mentioned_dates(text):
    values = set()
    for pattern in DATE_PATTERNS:
        for match in pattern.finditer(text):
            month_text = match["month"].casefold()
            month = int(month_text) if month_text.isdigit() else MONTHS[month_text]
            day = int(match["day"])
            year = int(match["year"]) if match["year"] else None
            try:
                date(year if year is not None else 2000, month, day)
            except ValueError:
                continue
            values.add((year, month, day))
    return values


def recorded_time(timestamp):
    if not timestamp:
        return None
    try:
        return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        pass
    try:
        return datetime.strptime(timestamp, "%I:%M %p on %d %B, %Y")
    except ValueError:
        return None


class PacketTime:
    def __init__(self, frame):
        requested = mentioned_dates(frame.question.text)
        times = [recorded_time(message.timestamp) for message in frame.history]
        present = [i for i, value in enumerate(times) if value is not None]
        self.date_match = np.asarray(
            [
                value is not None
                and (
                    (value.year, value.month, value.day) in requested
                    or (None, value.month, value.day) in requested
                )
                for value in times
            ],
            dtype="f",
        )
        self.order = np.zeros(len(times), dtype="f")
        if present:
            # Compare known timestamps on a common clock and use append order
            # only as a tie-breaker. Unknown dates carry no relative timestamp.
            ordered = sorted(
                present,
                key=lambda i: (
                    times[i].astimezone(UTC) if times[i].tzinfo else times[i].replace(tzinfo=UTC),
                    i,
                ),
            )
        else:
            ordered = list(range(len(times)))
        if len(ordered) > 1:
            self.order[ordered] = np.linspace(-1.0, 1.0, len(ordered), dtype="f")

    def add(self, matrix, packets):
        if np.any(matrix[:, TIME_SLOTS] != 0):
            raise ValueError("Temporal packet inputs require dependency-closed live contexts")
        for row, packet in zip(matrix, packets, strict=True):
            if packet:
                chosen = sorted(packet)
                row[TIME_SLOTS[0]] = self.date_match[chosen].max()
                row[TIME_SLOTS[1]] = self.order[chosen].mean()
        return matrix


def initialize_temporal_weights(network):
    """Keep the existing function at initialization for legal packet choices."""
    if network.first.shape != (104, 24) or np.any(network.mean[list(TIME_SLOTS)] != 0):
        raise ValueError("Expected a preserved packet checkpoint with inactive, centered slots")
    network.first[list(TIME_SLOTS)] = 0
    network.scale[list(TIME_SLOTS)] = 1
