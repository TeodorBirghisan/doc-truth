# Operations manual: homeserver

## 1. This host

An Ubuntu 24.04 server at home. It runs file sync and photo backup for the
family, and keeps its own backups on a second disk. Everything in this manual
describes this host.

## 2. Access

Log in over SSH as `ops`. Password login and root login are disabled.

## 3. What runs automatically

| When | Job | Mechanism | Check |
|---|---|---|---|
| daily 03:00 | Back up `/srv` to the restic repository on `/mnt/backup` | `restic-backup.timer` | `systemctl list-timers restic-backup.timer` |
| Sundays 04:30 | Reboot, only if an update needs it | `reboot-when-needed.timer` | `last reboot` |
| Sundays 05:00 | Check the restic repository | `restic-check.timer` | `journalctl -u restic-check.service` |
| hourly, 07:00–19:00 | rsnapshot hourly snapshot (keeps 6) | `/etc/cron.d/rsnapshot-hourly`, `0 7-19 * * *`; restricted on 2026-09-11 and verified on the host | `cat /etc/cron.d/rsnapshot-hourly` |
| daily 18:15 | rsnapshot daily snapshot (keeps 7) | `/etc/cron.d/rsnapshot-daily` | `ls /mnt/backup/snapshots` |

## 4. Restoring a file

Mount the latest snapshot with `restic mount /mnt/restore` and copy the file
out. The repository password is in `/etc/restic/env`.
