include { DB_TESTED_REGIONS } from '../../../modules/local/db_tested_regions/main'
include { PEAK_ANNOTATION_CONTEXT } from '../../../modules/local/peak_annotation_context/main'
include { PEAK_ANNOTATOR } from '../../../modules/local/peak_annotator/main'


workflow DB_REGION_EVIDENCE {
    take:
    contrast_results
    contrast_manifests
    references

    main:
    contrast_sources = contrast_results.map { meta, results -> tuple(meta.id, meta, results) }
        .join(contrast_manifests.map { meta, manifest -> tuple(meta.id, manifest) }, failOnMismatch: true)
    model_sources = contrast_sources
        .map { _id, meta, results, manifest -> tuple(meta.model_id, meta, results, manifest) }
        .groupTuple()
        .map { model_id, metas, results, manifests ->
            def order = (0..<metas.size()).toList().sort { left, right -> metas[left].id <=> metas[right].id }
            def context = metas[order[0]].subMap(['model_id', 'analysis_id', 'dataset', 'target', 'genome_id', 'peak_type', 'replicates'])
            def meta = context + [id: "${model_id}.tested_regions",
                                  contrast_artifact_ids: order.collect { index -> "${metas[index].id}.differential_binding" }]
            tuple(meta, order.collect { index -> results[index] }, order.collect { index -> manifests[index] })
        }
    DB_TESTED_REGIONS(model_sources, file("${moduleDir}/../../../modules/local/db_tested_regions/resources/usr/bin/build_db_tested_regions.py", checkIfExists: true))

    // Use the frozen DB annotation policy independently of consensus annotation.
    def annotation_spec = [provider: 'python_interval_v1', mode: 'overlap_priority',
                           overlap_mode: 'any', promoter_upstream: 2000, promoter_downstream: 500,
                           max_tss_distance: null, feature_priority: ['promoter', 'exon', 'intron', 'downstream', 'gene'],
                           gene_assignment: 'first', strand_aware: false, intergenic_policy: 'retain']
    def encoded_spec = groovy.json.JsonOutput.toJson(annotation_spec).bytes.encodeBase64().toString()
    annotation_sources = DB_TESTED_REGIONS.out.artifacts
        .map { meta, bed, manifest -> tuple(meta.genome_id, meta, bed, manifest) }
        .combine(references, by: 0)
        .map { _genome, meta, bed, manifest, reference, annotation, reference_manifest ->
            def annotation_meta = meta + [id: "${meta.id}.annotation", source_id: meta.id]
            tuple(annotation_meta, bed, manifest, reference, reference_manifest, annotation, encoded_spec)
        }
    PEAK_ANNOTATION_CONTEXT(annotation_sources, file("${moduleDir}/../../../modules/local/peak_annotation_context/resources/usr/bin/validate_peak_annotation_context.py", checkIfExists: true))
    annotation_inputs = annotation_sources
        .map { meta, bed, _manifest, _reference, _ref_manifest, annotation, _spec -> tuple(meta.id, meta, bed, annotation) }
        .join(PEAK_ANNOTATION_CONTEXT.out.artifacts.map { meta, request -> tuple(meta.id, request) }, failOnMismatch: true)
        .map { _id, meta, bed, annotation, request -> tuple(meta, bed, annotation, request) }
    PEAK_ANNOTATOR(annotation_inputs, file("${moduleDir}/../../../modules/local/peak_annotator/resources/usr/bin/run_peak_annotator.py", checkIfExists: true))

    region_records = DB_TESTED_REGIONS.out.artifacts
        .map { meta, bed, _manifest -> tuple(meta.id, meta, bed) }
        .join(PEAK_ANNOTATOR.out.artifacts.map { meta, directory -> tuple(meta.source_id, meta, directory) }, failOnMismatch: true)
        .flatMap { _id, meta, bed, annotation_meta, directory ->
            def common = [assay: 'chipseq', entity_level: 'peak', mark_or_factor: meta.target,
                          marks_or_factors: [meta.target], peak_type: meta.peak_type]
            def associations = file("${directory}/peak_gene_associations.tsv", checkIfExists: true)
            [
                tuple(common + [
                    artifact_id: meta.id, artifact_type: 'peak_set', format: 'bed',
                    role: 'differential_binding_region_catalog',
                    producer_manifest_id: meta.id, producer_process: 'DB_TESTED_REGIONS',
                    source_artifact_ids: meta.contrast_artifact_ids,
                    location: [kind: 'producer_relative', path: bed.name, producer_manifest_id: meta.id],
                    metadata: [analysis_id: meta.analysis_id, model_id: meta.model_id],
                ], bed),
                tuple(common + [
                    artifact_id: annotation_meta.id, artifact_type: 'peak_gene_annotation', format: 'tsv',
                    role: 'differential_binding_peak_gene_associations',
                    producer_manifest_id: annotation_meta.id, producer_process: 'PEAK_ANNOTATOR',
                    source_artifact_ids: [meta.id],
                    location: [kind: 'producer_relative', path: associations.name, producer_manifest_id: annotation_meta.id],
                    source: [type: 'helixforge', name: 'python_interval_v1', version: '1.0.0'],
                    parameters: annotation_spec,
                    metadata: [analysis_id: meta.analysis_id, model_id: meta.model_id, region_catalog_id: meta.id],
                ], associations),
            ]
        }
    contrast_records = contrast_results.map { meta, results ->
        tuple([
            artifact_id: "${meta.id}.differential_binding", artifact_type: 'differential_binding', assay: 'chipseq',
            format: 'tsv', entity_level: 'peak', contrast_id: meta.contrast_id,
            mark_or_factor: meta.target, marks_or_factors: [meta.target], peak_type: meta.peak_type,
            role: 'contrast_results', producer_manifest_id: meta.id, producer_process: 'DESEQ2_DB_CONTRAST',
            location: [kind: 'producer_relative', path: results.name, producer_manifest_id: meta.id],
            source: [type: 'helixforge', name: 'DESeq2', version: null],
            metadata: [analysis_id: meta.analysis_id, model_id: meta.model_id, region_catalog_id: "${meta.model_id}.tested_regions"],
        ], results)
    }

    emit:
    records = region_records.mix(contrast_records)
    manifests = DB_TESTED_REGIONS.out.artifacts.map { _meta, _bed, manifest -> manifest }
        .mix(PEAK_ANNOTATOR.out.manifest.map { _meta, manifest -> manifest })
}
