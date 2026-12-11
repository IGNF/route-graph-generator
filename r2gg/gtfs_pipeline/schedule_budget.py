"""Keep cleaned GTFS feeds within Valhalla's per-tile transit schedule limit.

``valhalla_convert_transit`` stores one entry per distinct ``(days, dow, end_day)``
schedule in each 0.25 degree transit tile and aborts above 4095 entries. Exact
calendar exceptions give nearly every service a distinct 60-day mask, so dense
tiles (Paris) can overflow. This pass reproduces Valhalla's computation
(``servicedays.cc`` and ``ProcessStopPairs`` in Valhalla 3.7) and, only for
tiles above the budget, replaces the exceptions of the services contributing
the most unique schedules with a weekly calendar.
"""

import csv
import logging
import math
import os
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from .utils.file_utils import read_if_exists

logger = logging.getLogger(__name__)

VALHALLA_MAX_TRANSIT_SCHEDULES = 4095
# Margin for the date shift between cleaning and valhalla_convert_transit.
DEFAULT_SCHEDULE_BUDGET = 3500
SCHEDULE_WINDOW_DAYS = 60
TRANSIT_TILE_SIZE = 0.25
_SECONDS_PER_DAY = 86400
_MASK_60 = (1 << SCHEDULE_WINDOW_DAYS) - 1
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
# Valhalla day-of-week bits: Sunday=1, Monday=2, ..., Saturday=64.
_DOW_BITS = {day: 1 << ((index + 1) % 7) for index, day in enumerate(_WEEKDAYS)}


def valhalla_build_date():
    """Valhalla dates transit tiles with the current America/New_York day."""
    return datetime.now(ZoneInfo("America/New_York")).date()


def _parse_date(value):
    return datetime.strptime(value, "%Y%m%d").date()


def _service_days(start, end, tile_date, dow):
    window_end = tile_date + timedelta(days=SCHEDULE_WINDOW_DAYS - 1)
    if start > window_end or tile_date > end:
        return 0
    start = max(start, tile_date)
    end = min(end, window_end)
    weekday = tile_date.isoweekday() % 7
    rotated = ((dow >> weekday) | (dow << (7 - weekday))) & 0x7F if weekday else dow
    total = (end - tile_date).days
    bits = 0
    for week in range(total // 7 + 1):
        bits |= rotated << (week * 7)
    bits &= (1 << (total + 1)) - 1
    return bits & ~((1 << (start - tile_date).days) - 1)


def _schedule_keys(service, tile_date, max_shift):
    """Distinct Valhalla schedules of a service, including past-midnight shifts."""
    dow, start, end, added, removed = service
    days = _service_days(start, end, tile_date, dow)
    end_day = min((end - tile_date).days, SCHEDULE_WINDOW_DAYS)
    window_end = min(end, tile_date + timedelta(days=SCHEDULE_WINDOW_DAYS - 1))
    for day in removed:
        if tile_date <= day <= window_end:
            days &= ~(1 << (day - tile_date).days)
    for day in added:
        if tile_date <= day <= window_end:
            days |= 1 << (day - tile_date).days
    if not days and not dow:
        return []
    keys = [(days, dow, end_day)]
    for _ in range(max_shift):
        days = (days << 1) & _MASK_60
        dow = ((dow << 1) & 0x7F) | (1 if dow & 64 else 0)
        keys.append((days, dow, end_day))
    return keys


def _weekly_approximation(service, tile_date):
    """Weekly union of the service days left in Valhalla's window, or None."""
    dow, start, end, added, removed = service
    window_end = tile_date + timedelta(days=SCHEDULE_WINDOW_DAYS - 1)
    active = []
    day = max(start, tile_date)
    while day <= min(end, window_end):
        if dow & (1 << (day.isoweekday() % 7)) and day not in removed:
            active.append(day)
        day += timedelta(days=1)
    active.extend(day for day in added if tile_date <= day <= window_end)
    if not active:
        return None
    last = max([day for day in added if day >= tile_date] + active)
    if dow:
        last = max(last, end)
    weekly = 0
    for day in active:
        weekly |= 1 << (day.isoweekday() % 7)
    return weekly, min(active), last, frozenset(), frozenset()


def _tile(lat, lon):
    rows = ((lat + 90) // TRANSIT_TILE_SIZE).astype("int64")
    cols = ((lon + 180) // TRANSIT_TILE_SIZE).astype("int64")
    return rows * math.ceil(360 / TRANSIT_TILE_SIZE) + cols


def _read_services(feed_dir):
    calendar = read_if_exists(feed_dir / "calendar.txt")
    services = {}
    for row in calendar.itertuples(index=False):
        dow = sum(bit for day, bit in _DOW_BITS.items() if getattr(row, day) == "1")
        services[row.service_id] = [dow, _parse_date(row.start_date), _parse_date(row.end_date), set(), set()]
    path = feed_dir / "calendar_dates.txt"
    exceptions = set()
    if path.is_file():
        with open(path, newline="", encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                service = services.get(row["service_id"].strip())
                if service is not None:
                    added = row["exception_type"].strip() == "1"
                    service[3 if added else 4].add(_parse_date(row["date"].strip()))
                    exceptions.add(row["service_id"].strip())
    return {sid: (s[0], s[1], s[2], frozenset(s[3]), frozenset(s[4])) for sid, s in services.items()}, exceptions


def _service_tiles(feed_dir):
    """Map service_id to {tile: past-midnight day shifts}, as Valhalla assigns stop pairs."""
    stops = pd.read_csv(feed_dir / "stops.txt", dtype=str, usecols=["stop_id", "stop_lat", "stop_lon"], keep_default_na=False)
    stops = stops[(stops.stop_lat.str.strip() != "") & (stops.stop_lon.str.strip() != "")]
    stop_tiles = pd.Series(
        _tile(stops.stop_lat.astype(float).to_numpy(), stops.stop_lon.astype(float).to_numpy()),
        index=stops.stop_id.str.strip(),
    )
    stop_tiles = stop_tiles[~stop_tiles.index.duplicated()]
    trips = pd.read_csv(feed_dir / "trips.txt", dtype=str, usecols=["trip_id", "service_id"], keep_default_na=False)
    trip_services = pd.Series(trips.service_id.str.strip().to_numpy(), index=trips.trip_id.str.strip())
    trip_services = trip_services[~trip_services.index.duplicated()]
    del stops, trips

    columns = {"trip_id", "stop_id", "departure_time", "stop_sequence"}
    stop_times = pd.read_csv(
        feed_dir / "stop_times.txt", dtype=str, keep_default_na=False, usecols=lambda column: column in columns
    )
    if "stop_sequence" in stop_times:
        stop_times["stop_sequence"] = pd.to_numeric(stop_times.stop_sequence, errors="coerce")
        stop_times.sort_values(["trip_id", "stop_sequence"], kind="stable", inplace=True)
    else:
        stop_times.sort_values("trip_id", kind="stable", inplace=True)
    hours = pd.to_numeric(
        stop_times.get("departure_time", pd.Series("", index=stop_times.index)).str.split(":").str[0],
        errors="coerce",
    )
    pairs = pd.DataFrame({
        "service": stop_times.trip_id.map(trip_services).to_numpy(),
        "origin": stop_times.stop_id.map(stop_tiles).to_numpy(),
        "destination": stop_times.stop_id.shift(-1).map(stop_tiles).to_numpy(),
        "shift": (hours.fillna(0) // 24).astype("int64").to_numpy(),
    })
    pairs = pairs[(stop_times.trip_id.to_numpy() == stop_times.trip_id.shift(-1).to_numpy()) & pairs.service.notna()]
    del stop_times
    memberships = pd.concat([
        pairs[["service", "origin", "shift"]].rename(columns={"origin": "tile"}),
        pairs[["service", "destination", "shift"]].rename(columns={"destination": "tile"}),
    ]).dropna(subset=["tile"])
    shifts = memberships.groupby(["service", "tile"])["shift"].max()
    result = defaultdict(dict)
    for (service, tile), shift in shifts.items():
        result[service][int(tile)] = int(shift)
    return result


class _TileSchedules:
    def __init__(self, tile_date):
        self.tile_date = tile_date
        self.counts = defaultdict(Counter)
        self.tile_services = defaultdict(set)
        self.services = {}
        self.tiles = {}
        self.keys = {}

    def add(self, service_key, service, tiles):
        self.services[service_key] = service
        self.tiles[service_key] = tiles
        self._set_keys(service_key, service)
        for tile in tiles:
            self.tile_services[tile].add(service_key)

    def _set_keys(self, service_key, service, sign=1):
        tiles = self.tiles[service_key]
        keys = _schedule_keys(service, self.tile_date, max(tiles.values()))
        self.keys[service_key] = keys
        for tile, shift in tiles.items():
            counter = self.counts[tile]
            for key in keys[: shift + 1]:
                counter[key] += sign
                if not counter[key]:
                    del counter[key]

    def replace(self, service_key, service):
        tiles = self.tiles[service_key]
        for tile, shift in tiles.items():
            counter = self.counts[tile]
            for key in self.keys[service_key][: shift + 1]:
                counter[key] -= 1
                if not counter[key]:
                    del counter[key]
        self.services[service_key] = service
        self._set_keys(service_key, service)

    def unique_keys(self, service_key, tile):
        counter = self.counts[tile]
        shift = self.tiles[service_key][tile]
        return sum(counter[key] == 1 for key in self.keys[service_key][: shift + 1])


def _rewrite_calendars(feed_dir, approximations):
    calendar = read_if_exists(feed_dir / "calendar.txt")
    for service_id, (dow, start, end, _, _) in approximations.items():
        mask = calendar.service_id == service_id
        for day, bit in _DOW_BITS.items():
            calendar.loc[mask, day] = "1" if dow & bit else "0"
        calendar.loc[mask, "start_date"] = start.strftime("%Y%m%d")
        calendar.loc[mask, "end_date"] = end.strftime("%Y%m%d")
    calendar.to_csv(feed_dir / "calendar.txt", index=False)

    path = feed_dir / "calendar_dates.txt"
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        fieldnames = reader.fieldnames
        rows = [row for row in reader if row["service_id"].strip() not in approximations]
    with open(path, "w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def enforce_schedule_budget(clean_dir, build_date=None, budget=DEFAULT_SCHEDULE_BUDGET):
    """Approximate calendar exceptions where a transit tile would exceed ``budget`` schedules.

    Returns ``{feed_name: number_of_approximated_services}``.
    """
    clean_dir = Path(clean_dir)
    tile_date = build_date or valhalla_build_date()
    schedules = _TileSchedules(tile_date)
    candidates = set()
    for feed_dir in sorted(path for path in clean_dir.iterdir() if path.is_dir()):
        if not (feed_dir / "calendar.txt").is_file():
            continue
        try:
            services, exceptions = _read_services(feed_dir)
            service_tiles = _service_tiles(feed_dir)
        except (KeyError, ValueError, OSError) as exc:
            logger.warning("Schedule budget: cannot analyse %s: %s", feed_dir.name, exc)
            continue
        for service_id, tiles in service_tiles.items():
            if service_id in services and tiles:
                service_key = (feed_dir.name, service_id)
                schedules.add(service_key, services[service_id], tiles)
                if service_id in exceptions:
                    candidates.add(service_key)

    approximations = defaultdict(dict)
    while True:
        over = sorted((tile for tile, keys in schedules.counts.items() if len(keys) > budget),
                      key=lambda tile: -len(schedules.counts[tile]))
        progress = False
        for tile in over:
            ordered = sorted(
                schedules.tile_services[tile] & candidates,
                key=lambda key: (-schedules.unique_keys(key, tile), key),
            )
            for service_key in ordered:
                if len(schedules.counts[tile]) <= budget:
                    break
                candidates.discard(service_key)
                approximation = _weekly_approximation(schedules.services[service_key], tile_date)
                if approximation is None:
                    continue
                schedules.replace(service_key, approximation)
                approximations[service_key[0]][service_key[1]] = approximation
                progress = True
        if not over or not progress:
            break

    for tile in over:
        logger.warning(
            "Transit tile %s still has %s schedules (Valhalla limit %s)",
            tile, len(schedules.counts[tile]), VALHALLA_MAX_TRANSIT_SCHEDULES,
        )
    for feed_name, feed_approximations in approximations.items():
        _rewrite_calendars(clean_dir / feed_name, feed_approximations)
        logger.info(
            "Schedule budget: %s calendar exception sets replaced by weekly calendars in %s",
            len(feed_approximations), feed_name,
        )
    return {feed_name: len(feed_approximations) for feed_name, feed_approximations in approximations.items()}
