include { DB_REGION_EVIDENCE } from '../../subworkflows/local/chipseq/db_region_evidence'
include { RUN_MANIFEST } from '../../modules/local/run_manifest/main'

params.fixture_dir = null

workflow {
    def root = file(params.fixture_dir, checkIfExists: true)
    def fixture = new groovy.json.JsonSlurper().parse(file("${root}/db_fixture.json").toFile())
    def reference = file("${root}/reference.fa", checkIfExists: true)
    def annotation = file("${root}/annotation.gtf", checkIfExists: true)
    def reference_manifest = file("${root}/reference.json", checkIfExists: true)
    def contrast_spec = file("${root}/db_spec.json", checkIfExists: true)
    def metadata = file("${root}/chip_metadata.tsv", checkIfExists: true)
    def schema = file("${projectDir}/../../schemas/integration", checkIfExists: true)

    contrast_results = channel.fromList(fixture.contrasts.collect { item ->
        tuple(item.meta, file("${root}/${item.results}", checkIfExists: true))
    })
    contrast_manifests = channel.fromList(fixture.contrasts.collect { item ->
        tuple(item.meta, file("${root}/${item.manifest}", checkIfExists: true))
    })
    DB_REGION_EVIDENCE(contrast_results, contrast_manifests, channel.value(tuple('fixture_ref', reference, annotation, reference_manifest)))

    ordinary_records = channel.fromList(fixture.ordinary.collect { item ->
        tuple(item.descriptor, file("${root}/${item.path}", checkIfExists: true))
    })
    records = ordinary_records.mix(DB_REGION_EVIDENCE.out.records).toList().map { items ->
        def ordered = items.sort { left, right -> left[0].artifact_id <=> right[0].artifact_id }
        tuple('terminal', ordered.collect { item -> item[1] },
              groovy.json.JsonOutput.toJson(ordered.collect { item -> item[0] }).bytes.encodeBase64().toString())
    }
    manifests = DB_REGION_EVIDENCE.out.manifests.mix(contrast_manifests.map { _meta, manifest -> manifest })
        .toList().map { files -> tuple('terminal', files) }
    terminal = records.join(manifests).map { _key, artifacts, descriptors, sources ->
        def run = [id: 'fixture.chipseq.db_regions', workflow: 'chipseq', run_id: 'fixture.chipseq.db_regions',
                   run_name: 'fixture.chipseq.db_regions', helixforge_version: 'test', git_commit: 'fixture',
                   nextflow_version: workflow.nextflow.version.toString(), profile: 'test',
                   source: [type: 'helixforge', name: 'HelixForge', version: 'test']]
        tuple([id: run.id, assay: 'chipseq'], metadata, reference_manifest, schema,
              sources, artifacts, contrast_spec, groovy.json.JsonOutput.toJson(run).bytes.encodeBase64().toString(), descriptors)
    }
    RUN_MANIFEST(terminal)
}
