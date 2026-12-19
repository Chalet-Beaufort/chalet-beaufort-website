// Reads the Booking.com calendar (iCal) link and writes availability.json.
// The link comes from the secret BOOKING_ICAL_URL, never from this file.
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
  booked.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  return booked;
}

module.exports = { parseIcs };

if (require.main === module) {
  (async () => {
    const url = process.env.BOOKING_ICAL_URL;
    if (!url) { console.error("BOOKING_ICAL_URL is not set"); process.exit(1); }
    const res = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0 (compatible; ChaletBeaufortAvailability/1.0)" } });
    if (!res.ok) { console.error("Calendar feed returned " + res.status); process.exit(1); }
    const booked = parseIcs(await res.text());
    fs.writeFileSync("availability.json", JSON.stringify({ booked, updated: new Date().toISOString() }) + "\n");
    console.log("Wrote " + booked.length + " booked ranges");
  })().catch((e) => { console.error(e); process.exit(1); });
}
