from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
def deadline_for(received:date)->date:
    return received+timedelta(days=56)
def days_remaining(received:date,today:date)->int:
    return (deadline_for(received)-today).days
def local_today():
    return datetime.now(ZoneInfo("America/Toronto")).date()
