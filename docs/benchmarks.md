# Small-bus benchmark

From a source checkout run `python -m scripts.benchmark`. The script uses a disposable directory, two local sessions and 50 sequential samples per operation. Sends append 256-byte bodies. Reads run against the resulting 50-message inbox. Timings cover the Python API and filesystem work, excluding interpreter startup, Claude and MCP transport.

| Operation | Median, ms | 95th percentile, ms |
|---|---:|---:|
| Send | 1.849 | 2.063 |
| Read inbox | 1.032 | 1.112 |
| Local summary | 1.121 | 1.231 |
| Dashboard snapshot | 0.398 | 0.416 |

One Windows run on Python 3.12.16. Disk speed, antivirus, contention and history length affect the result. These figures do not predict throughput under load. The journal currently scans retained history on reads.
