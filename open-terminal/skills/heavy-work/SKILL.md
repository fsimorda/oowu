---
name: heavy-work
description: The container's CPU, RAM, process and disk limits and how to run heavy or long work within them. Use before builds, test suites, parallel or background jobs, large downloads, browser automation with Chromium, or anything that may need a lot of CPU, memory or time.
---

# Heavy work within the budget

## Limits (enforced by Docker)
- CPU is throttled at 2 cores. `nproc` shows the host's CPUs, not your budget.
- RAM: 4 GB without swap, for everything in the container. Above it the OOM killer stops processes.
- Processes + threads: 1024. Above it new ones fail with "Resource temporarily unavailable".
- Disk: `/home/user` is one 100 GB filesystem. `/tmp` (1 GB) and `/var/tmp` (256 MB) are RAM disks that count toward the 4 GB, so keep large files out of them.
- Stay well below all of these.

## Before heavy work
```sh
free -m; uptime; df -h ~ /tmp
cat /sys/fs/cgroup/memory.current /sys/fs/cgroup/memory.max
```

## How to run it
- At most 2 parallel jobs: `make -j2`, `xargs -P2`, `--jobs 2`.
- Prefix anything non-trivial with `nice -n 10 timeout <seconds>`. Cap Node with `NODE_OPTIONS=--max-old-space-size=2048`.
- Long jobs: `nohup <cmd> > ~/tmp/<name>.log 2>&1 &`, then poll with `tail -n 20 ~/tmp/<name>.log`. Kill what you started when finished, and leave no stray processes.
- Chromium: headless only (`chromium --headless=new --disable-gpu ...`), one instance, closed when done.

## Do not
- Compile large projects (browsers, LLVM, kernels), train or run local ML models, encode video, run several browsers, stress or fuzz.
- Download more than ~500 MB without asking.

If a task will probably exceed the budget, say so and propose a lighter approach.
