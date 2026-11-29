# apt and unattended-upgrades

## Docker updates are automatic too

Until 2026-08-19, unattended-upgrades only installed from `noble-security`.
Since 2026-08-19 it also installs from Docker's repository, so Docker
updates arrive automatically every morning at 06:15. Kernel updates still
wait for the Sunday reboot.

## Checking what was installed

`less /var/log/unattended-upgrades/unattended-upgrades.log` lists every
package each run installed.
