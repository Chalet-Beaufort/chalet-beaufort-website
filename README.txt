Chalet Beaufort website (GitHub Pages)
index.html                         the website
images/                            the photos
availability.json                  booked dates, refreshed automatically every 6 hours
scripts/update-availability.js     reads your Booking.com calendar link
.github/workflows/availability.yml schedules the refresh
CNAME                              your domain, stayat-chaletbeaufort.com

In GitHub, add a repository secret called BOOKING_ICAL_URL containing your
Booking.com calendar (iCal) link. Never put the link in any file here.
