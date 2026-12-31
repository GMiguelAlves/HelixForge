# HelixForge v1.2.6

This patch fixes concurrent ChIP-seq continuation after consensus or IDR.
Nextflow materializes nested plan data before sharing it across channels.
Continuation preserves producer identities and complete terminal artifact
inventories. The [reduced regression](../../tests/native_chipseq_composition/README.md)
exercises both input types.

The Nextflow manifest, citation and installation instructions identify the same
software release. The release smoke tests check the software version recorded
in RNA-seq and ChIP-seq terminal manifests.

The certified runtime is Nextflow 25.10.7 through the official launcher with
Java 21. The v1 scientific baselines retain their `PASS_WITH_LIMITATIONS`
classification. The [ChIP-seq provider roadmap](../roadmap.md#chip-seq-providers-for-published-workflows)
records optional methods planned for future releases.

See [stage composition](../guides/chipseq-stage-composition.md) and the
[previous release notes](release-notes-v1.2.5.md).
