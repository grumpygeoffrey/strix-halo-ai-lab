# Inkling FP8: look at shared memory too

On this Radeon 8060S the median ready dedicated reading was 19.50 GiB with either cache format. After the 122,839-token prompt the Windows shared counter read **11,661.734 MiB for FP16 vs 7,352.734 MiB for FP8**. Relative to their own ready readings those increases were about 8.42 vs 4.21 GiB. System-wide counters are not process allocations. This was one depth pass per format, not a measured saving of dedicated VRAM.

At that depth the first visible token arrived in 167.690 s vs 163.661 s. Both formats returned the three codes at all six depths, but only FP16 passed three full responses; FP8 passed one. The repeated short speed tests did not indicate a throughput benefit. These are reasons to test the actual workload before switching, not proof of a precision penalty.

[Depth data](../results/kv-retrieval.csv) · [Memory samples](../results/kv-memory.csv) · [Protocol and repeated results](kv-cache-comparison.md)
