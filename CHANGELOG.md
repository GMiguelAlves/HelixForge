# Changelog

All notable HelixForge changes are recorded here. The project follows
[Semantic Versioning](https://semver.org/) for software releases; scientific
contract/model versions evolve independently as documented in
`docs/releases/versioning.md`.

## [Unreleased]

### Fixed

- Preserve artifact identity when Native Integrative stages files with the
  same name from different manifest locations.

### Added

- Publish fitted Differential Binding regions and matching gene associations in
  portable ChIP-seq manifests, with model and mark identity for Integrative.

## [1.2.6] - 2026-12-31

### Fixed

- Materialize nested ChIP-seq continuation plans before sharing them across
  Nextflow channels. Consensus and IDR continuations preserve producer identity
  and complete terminal artifact inventories under concurrent reads.
- Align software version metadata and release documentation. RNA-seq and
  ChIP-seq terminal smoke tests verify the version recorded in provenance.

### Documentation

- Add ChromstaR, PeakRanger and MACS2 to the roadmap as optional providers for
  published ChIP-seq methods.

## [1.2.5] - 2026-10-20

### Added

- Add opt-in regional consensus from nf-core/chipseq 2.1.0 and HOMER annotation.
  The regional method keeps candidates called by at least one library by
  default and records library support separately.
- Flag tied nearest-TSS gene assignments while preserving the selected HOMER
  gene. Compatibility consensus and annotation methods remain available.

### Documentation

- Add an RNA-seq API overview and symmetric RNA/ChIP contract navigation.
- Clarify shared Alignment ownership and per-contract versioning; remove the
  obsolete aggregate ChIP suite-version label without changing schema IDs.

## [1.2.0] - 2026-10-17

### Added

- Explicit manifest-validated Bowtie2 index reuse, independent of the original
  task cache, with strict reference/version/parameter/shard integrity checks.
- Optional ChIP-seq trimming through shared SE/PE Trim Galore modules, full-stream
  read audits, pre/post FastQC and MultiQC, with explicit ChIP-specific policy.
- Optional Differential Binding in `full`, postprocessing after consensus/IDR,
  and accepted-artifact `post_consensus` continuation into annotation, tracks,
  reporting and terminal manifests without repeating upstream producers.

### Fixed

- Preserve declared technical-library identities during Import sample-table
  construction and reject incomplete or conflicting technical-unit metadata.
- Publish complete Bowtie2 index bundles, normalize index metadata paths before
  JSON serialization and include helper source in task hashing/container scope.
- Pin the certified joint Bowtie2/SAMtools image with `procps` for task metrics.
- Preserve optional-component `not_requested` states and report-only isolation.
- Validate documentation links when the checkout is below a `work` ancestor;
  reject empty checks instead of reporting success without inspecting links.

### Documentation and validation

- Refresh public guides, architecture, output paths, runtime support and release
  navigation; keep only the two latest release links in the main README.
- Document identical scientific-task cache reuse, expected terminal-provenance
  refresh and selective FASTQ/reference/contrast/QC/module-script invalidation.
- Retain all frozen benchmark decisions and scientific model versions. The
  reduced functional validation does not extend biological or Apptainer claims.

## [1.1.0] - 2026-10-09

### Added

- Added the native Salmon single-end RNA-seq path across metadata, QC,
  trimming, technical-run merge, quantification, Import, DESeq2, reporting and
  terminal manifests, with an end-to-end release stub smoke.
- Validated the full reduced synthetic single-end path on Slurm, including
  technical-run aggregation and identical-run cache reuse. Biological
  single-end datasets remain a separate validation gate.

### Changed

- Redesigned the RNA-seq Gene Report around a compact scientific overview,
  searchable gene status, progressive disclosure and reusable full-resolution
  figures, while preserving its scientific calculations and exported tables.
- Removed duplicate per-group rendering of the same gene and suppressed
  invariant or placeholder metadata from plots where it conveyed no
  information.

### Fixed

- Aligned the single-end trimming and merge modules with the common native
  module contract, removed duplicated stub branches, and reject mixed library
  layouts within one dataset.
- Replaced direct Nextflow JAR invocation in validation harnesses with the
  official launcher, restoring task-cache persistence and complete-workflow
  `-resume` under the certified Nextflow 25.10.7/Java 21 runtime.
- Prevented absolute staged-file paths and redundant provider labels from
  leaking into RNA-seq Gene Report differential-expression summaries.

## [1.0.2] - 2026-09-17

### Added

- Added RNA-seq Report API re-entry from retained Import and Differential
  Expression artifacts without requiring FASTQs or the original workdir.

## [1.0.1] - 2026-09-15

### Fixed

- Added an explicit, manifest-validated prebuilt Salmon-index path so
  production workflows can guarantee index reuse without relying on
  `-resume` or rebuilding an existing reference.

## [1.0.0] - 2026-09-14

### Added

- Frozen RNA-seq benchmark combining Polyester controlled truth and the full
  GSE52778 biological dataset.
- Frozen ChIP-seq benchmark covering synthetic and real narrow- and broad-peak
  regimes.
- Frozen Integrative benchmark covering synthetic truth, portable manifest
  re-entry, negative contracts, and real RNA/ChIP integration.
- Stable terminal manifests, portable re-entry artifacts, provenance, and HTML
  reporting across the three workflows.

### Changed

- Promoted the validated release candidate to the stable `v1.0.0` software
  release without changing scientific contracts, defaults, thresholds, or
  algorithms.
- Consolidated the overall benchmark decision as `PASS_WITH_LIMITATIONS`.

### Known limitations

- Salmon can show small numerical nondeterminism under some threading
  conditions while preserving the validated scientific conclusions.
- Synthetic broad-domain fragmentation, the non-evaluable RN3 null, and real
  broad replicate asymmetry remain documented ChIP-seq limitations.
- Integrative IB4 remains outside its expected range and IB5 is not evaluable
  under the current directional Fisher contract.
- Top-level `-resume` persistence is environment-dependent in the tested HPC
  setup; Apptainer/Singularity and Conda remain experimental profiles.
- STAR and RNA-seq single-end execution are not certified production paths.

## [1.0.0-rc.1] - 2026-08-24

### Added

- Native RNA-seq production workflow: local metadata/reference validation, QC,
  Salmon quantification, provider-neutral import, DESeq2 and gene reporting.
- Native ChIP-seq production workflow: QC, Bowtie2, BAM processing, MACS3,
  FRiP/peak QC, consensus or optional IDR, differential binding, annotation,
  tracks and reporting.
- Native Integrative workflow with terminal-manifest validation, evidence
  providers, harmonization, molecular linkage, deterministic Candidate Score,
  functional interpretation, visualization and reporting.
- Versioned terminal manifests and portable integration artifacts for all
  assays.
- Pinned container providers, provenance, checksums, schemas, stub, contract,
  functional and regression tests.
- User-first installation, Quick Start, workflow, output and scientific
  documentation.
- Apache License 2.0 project licensing with explicit third-party software and
  container licensing boundaries.

### Changed

- Salmon is the official RNA-seq production path; STAR is explicit and
  experimental.
- Matrix batch correction is excluded from inference. Estimable batch effects
  are represented in the DESeq2 design.
- Data acquisition is outside the scientific workflows.
- Native `full` modes replace retired legacy coordinators.
- Nextflow 25.10.7 with Java 21 is the certified v1 runtime baseline.

### Removed

- Executable RNA-seq, ChIP-seq and Integrative legacy coordinators and runtime
  fallbacks from the active tree. Immutable legacy tags preserve the final
  historical implementations.

### Known limitations

- STAR, Apptainer/Singularity, Conda and externally authored integration
  manifests are experimental surfaces.
- Large-scale technical and scientific benchmarking remains planned for the
  v1 validation cycle.
- Batch Effect Assessment and pathway enrichment are roadmap items.

[Unreleased]: https://github.com/GMiguelAlves/HelixForge/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/GMiguelAlves/HelixForge/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/GMiguelAlves/HelixForge/releases/tag/v1.0.0
[1.0.0-rc.1]: https://github.com/GMiguelAlves/HelixForge/releases/tag/v1.0.0-rc.1
