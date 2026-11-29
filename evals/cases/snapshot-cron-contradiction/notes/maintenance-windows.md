# Maintenance windows

The restic backup at 03:00 and the repository check on Sundays at 05:00 are
the heavy jobs of the night. rsnapshot runs are kept away from them.

rsnapshot's hourly run was restricted on 2026-09-11:
`/etc/cron.d/rsnapshot-hourly` is now `0 7-19 * * *`, so no snapshot starts
between 20:00 and 07:00.
