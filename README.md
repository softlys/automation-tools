# Automation Tools

[![Project checks](https://github.com/softlys/automation-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/softlys/automation-tools/actions/workflows/ci.yml)

Five Python utilities for deployment, recovery, webhook testing, browser performance and release checks.

| Project | Purpose | History |
| --- | --- | --- |
| [vps-blueprint](./vps-blueprint/) | Generate Nginx routes for Ubuntu servers. | [Original commits](https://github.com/softlys/automation-tools/commits/1cd896573f40fe9bab8dcc6ced7f6df2f3f3884a) |
| [sqlite-restore-drill](./sqlite-restore-drill/) | Test backups and restores against a running SQLite database. | [Original commits](https://github.com/softlys/automation-tools/commits/19e607d904ce19a836e7bbd9cb4358707be9e6e3) |
| [telegram-update-audit](./telegram-update-audit/) | Replay duplicate Telegram deliveries and webhook failures locally. | [Original commits](https://github.com/softlys/automation-tools/commits/d96c11e06b3b9e213e7e5bee67fa4b01966193fe) |
| [har-waterfall](./har-waterfall/) | Compare browser network captures in an offline HTML report. | [Original commits](https://github.com/softlys/automation-tools/commits/02d0b3ae4696d02e6dfd2bc2160fb05b668d6026) |
| [release-preflight](./release-preflight/) | Inspect ZIP and JAR packages before release. | [Original commits](https://github.com/softlys/automation-tools/commits/75c884d878b9e19b9ab7fc1ad083d4c5231255eb) |

## Running a project

Open its folder and follow the local README. Run commands from that directory using a separate virtual environment for each project. The root workflow checks each project in an isolated job.
