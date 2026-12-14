from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
UTC = timezone.utc
DEFAULT_SLOT_MINUTES = 60
DEFAULT_BOOKING_HORIZON_DAYS = 14
MIN_LEAD_MINUTES = 30


def now_ist() -> datetime:
    return datetime.now(IST)


def now_utc_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def parse_ist_date(value: str) -> date:
    return datetime.strptime(value, "%d/%m/%Y").date()


def format_ist_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def parse_hhmm(value: str) -> time:
    return datetime.strptime(value, "%H:%M").time()


def format_hhmm(value: time) -> str:
    return value.strftime("%H:%M")


def combine_ist(day: date, when: time) -> datetime:
    return datetime(
        day.year, day.month, day.day, when.hour, when.minute, tzinfo=IST
    )


def ist_to_utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=IST)
    return value.astimezone(UTC).replace(tzinfo=None)


def utc_naive_to_ist(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC).astimezone(IST)


def minutes_between(start: time, end: time) -> int:
    start_dt = datetime.combine(date.today(), start)
    end_dt = datetime.combine(date.today(), end)
    return int((end_dt - start_dt).total_seconds() // 60)


def weekday_monday0(day: date) -> int:
    return day.weekday()


def max_bookable_date(horizon_days: int, today: date | None = None) -> date:
    base = today or now_ist().date()
    return base + timedelta(days=horizon_days)


def earliest_bookable_utc() -> datetime:
    return now_utc_naive() + timedelta(minutes=MIN_LEAD_MINUTES)
