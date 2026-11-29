# DevOps notes

- Infrastructure code lives in `~/projects/infra` and is applied from
  the workstation with salt-ssh.
- Secrets are encrypted with git-crypt. The key is at
  `~/.config/git-crypt/infra.key`, mode 0600.
- restic reads its repository password from `/etc/restic/env`.
- Paths left out of the backup are listed in `/etc/restic/excludes.txt`.
