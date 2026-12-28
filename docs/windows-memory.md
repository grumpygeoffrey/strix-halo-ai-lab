# Why a 128 GiB machine can refuse a model

On this EVO-X2, 128 GiB installed minus about 64.35 GiB reserved left about **63.65 GiB visible to Windows**. The dedicated GPU allocation accounted for 64 GiB. Shared graphics memory draws on system memory; do not add it again. A graphics budget is not a promise that a model will load.

## Read three counters before retrying

1. In Task Manager → Performance → Memory, note **Available** and **Committed** (used / limit). Subtract used from limit to estimate remaining commit. Commit is a promise of backing storage, not a count of pages currently on disk.
2. In GPU, record dedicated and shared usage separately. Sample during load and first request, not just at idle. [Our loading comparison](lazy-loading.md) shows why the peak matters.
3. Check disk free space, competing workers and sustained paging. If available RAM collapses, a larger page file is not more physical bandwidth. Reduce simultaneous loads, context or batch before relaxing safety checks.

## What happened here

Our Ultra launcher held a job at 60,353 MiB of commit headroom because policy required more than 69,632 MiB. That was a preventive refusal, **not** a failed allocation. After a controlled change from automatic paging to a 40 GiB initial / 64 GiB maximum file and a reboot, we verified the active allocation and completed the [Ultra test](nemochonk.md). The launch policy includes reserve; neither it nor this page-file size is a universal minimum.

Start with system management unless measurements justify a change. Save the original configuration and recovery access first. Check crash-dump requirements, schedule downtime, confirm effective settings after restart and test the desktop, services and a real inference. Startup issues were investigated separately; this is not evidence that a page file broke the desktop. An access violation alone is not evidence of memory exhaustion.

[Microsoft: page files and commit limits](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file) · [Local inventory probe](toolkit.md)
