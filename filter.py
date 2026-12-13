"""Keep only the Starship and Starlink launches from the SpaceNexus SpaceX feed."""
import re
import urllib.request
from pathlib import Path

URL = "https://spacenexus.us/api/events/calendar.ics?provider=SpaceX"
OUT = Path(__file__).with_name("starship-starlink.ics")
WANTED = re.compile(r"starship|starlink", re.IGNORECASE)


def filter_calendar(text):
    # A line starting with a space or tab continues the line before it.
    lines = re.sub(r"\r?\n[ \t]", "", text).splitlines()
    if "BEGIN:VCALENDAR" not in lines or "END:VCALENDAR" not in lines:
        raise ValueError("the feed did not return a complete calendar")
    header, events, event = [], [], None
    for line in lines:
        if line == "BEGIN:VEVENT":
            event = [line]
        elif event is not None:
            event.append(line)
            if line == "END:VEVENT":
                if any(l.startswith("SUMMARY") and WANTED.search(l) for l in event):
                    events.append(event)
                event = None
        elif line != "END:VCALENDAR":
            if line.startswith("X-WR-CALNAME"):
                line = "X-WR-CALNAME:Starship and Starlink launches"
            header.append(line)
    out = header + [l for e in events for l in e] + ["END:VCALENDAR"]
    return "\r\n".join(out) + "\r\n", len(events)


def without_stamps(text):
    return [l for l in text.splitlines() if not l.startswith("DTSTAMP")]


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "calendar-filter/1.0"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        text = reply.read().decode("utf-8")
    result, count = filter_calendar(text)
    old = OUT.read_bytes().decode("utf-8") if OUT.exists() else ""
    # The feed stamps every download, so ignore stamps when looking for changes.
    if without_stamps(result) != without_stamps(old):
        OUT.write_bytes(result.encode("utf-8"))
    print(f"{count} launches")


if __name__ == "__main__":
    main()
