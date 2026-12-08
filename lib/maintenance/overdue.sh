#!/bin/bash
# Prints a line when the daily maintenance job hasn't run when it should have.
# It reads only rex-job's last-run marker, so it still speaks when launchd,
# rex-job, Python or Rex is what broke. rex-job forces a run once the last one
# is OVERDUE_DAYS (2) old; a day past that, the chain is broken or the Mac was off.

plist=~/Library/LaunchAgents/dev.seanfloyd.maintenance.plist
marker=~/.local/state/rex-job/maintenance/last-run
log=~/Library/Logs/maintenance.log

[[ -f $plist ]] || exit 0
last=$(cat "$marker" 2>/dev/null)
if [[ -z $last ]]; then
  echo "maintenance has never finished a run; see $log"
elif [[ $last < $(date -v-2d +%F) ]]; then
  echo "maintenance last ran $last; see $log"
fi
