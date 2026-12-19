// Reads your Booking.com and Airbnb calendar (iCal) links and writes availability.json.
// The links come from the secrets BOOKING_ICAL_URL and AIRBNB_ICAL_URL, never from this file.
const fs = require("fs");

function ymd(s) { return s.slice(0, 4) + "-" + s.slice(4, 6) + "-" + s.slice(6, 8); }
function addDay(iso) { const d = new Date(iso + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + 1); return d.toISOString().slice(0, 10); }

function parseIcs(text) {
  const unfolded = text.replace(/\r?\n[ \t]/g, "");
  const booked = [];
  const re = /BEGIN:VEVENT([\s\S]*?)END:VEVENT/g;
  let m;
  while ((m = re.exec(unfolded))) {
    const block = m[1];
    if (/^STATUS:CANCELLED/m.test(block)) continue;
    const s = block.match(/^DTSTART[^:\r\n]*:(\d{8})/m);
    if (!s) continue;
    const e = block.match(/^DTEND[^:\r\n]*:(\d{8})/m);
    const start = ymd(s[1]);
    const end = e ? ymd(e[1]) : addDay(start);
    if (end > start) booked.push([start, end]);
  }
  return booked;
}

module.exports = { parseIcs };

if (require.main === module) {
  (async () => {
    const feeds = [
      ["Booking.com", process.env.BOOKING_ICAL_URL],
      ["Airbnb", process.env.AIRBNB_ICAL_URL],
    ].filter(([, url]) => url);
    if (!feeds.length) { console.error("No calendar link is set"); process.exit(1); }
    let booked = [];
    for (const [name, url] of feeds) {
      const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; ChaletBeaufortAvailability/1.0)" } });
      // If any calendar can't be read, stop, so the site never shows half the picture.
      if (!res.ok) { console.error(name + " calendar returned " + res.status); process.exit(1); }
      const ranges = parseIcs(await res.text());
      console.log(name + ": " + ranges.length + " booked or blocked ranges");
      booked = booked.concat(ranges);
    }
    booked.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : 0));
    fs.writeFileSync("availability.json", JSON.stringify({ booked, updated: new Date().toISOString() }) + "\n");
    console.log("Wrote " + booked.length + " ranges in total");
  })().catch((e) => { console.error(e); process.exit(1); });
}
