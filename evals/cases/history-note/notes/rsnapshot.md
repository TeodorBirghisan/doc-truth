# rsnapshot

rsnapshot keeps 6 hourly and 7 daily snapshots of `/srv` on the backup disk.
The daily one runs at 18:15.

## History

- Until 2026-09-11 the hourly run happened every hour, `0 * * * *`.
- 2026-09-11: restricted to `0 7-19 * * *` by editing
  `/etc/cron.d/rsnapshot-hourly`.
- 2026-09-18: found back at `0 * * * *`. Each package upgrade puts back its
  own copy of the cron file, so editing the file could never stick.
- 2026-09-30: fixed with `dpkg-divert`, so upgrades leave the file alone.
  The cron file has been `0 7-19 * * *` since.
