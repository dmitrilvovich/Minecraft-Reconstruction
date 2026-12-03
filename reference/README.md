# Frozen Phase A oracle

[python/](python/) contains the original A0/A1/A2 implementations, protocol, fixtures and recorded results. [SHA256.json](SHA256.json) locks every imported file. The [development tests](../tests/oracle/) use these independent implementations to check the general C++ inference machinery; the [production house engine](../docs/architecture.md) uses its own calibrated image objective and does not link or invoke the oracle.

Provenance: `phase_a_experiment.zip`, SHA-256 `3884bf7d7440b543c5091818119322c4ff199dfd9d0e8497faf22a976d8e63cf`.
