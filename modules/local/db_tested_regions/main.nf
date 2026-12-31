process DB_TESTED_REGIONS {
    tag "${meta.id}"
    label 'native_module'
    label 'db_low'

    cpus 1
    memory 2.GB
    time 30.m
    cache 'deep'
    errorStrategy 'terminate'
    maxRetries 0

    container params.db_adapter_container
    conda "${moduleDir}/environment.yml"

    input:
    tuple val(meta), path(results, stageAs: 'results/??/*'), path(manifests, stageAs: 'contrasts/??/*')
    path(program)

    output:
    tuple val(meta), path('differential_binding_regions.bed'), path("${meta.id}.manifest.json"), emit: artifacts

    script:
    def result_files = results instanceof List ? results : [results]
    def source_manifests = manifests instanceof List ? manifests : [manifests]
    def contrast_args = (0..<result_files.size()).collect { index ->
        "--contrast '${result_files[index]}' '${source_manifests[index]}'"
    }.join(' ')
    def metadata = groovy.json.JsonOutput.toJson(meta).bytes.encodeBase64().toString()
    """
    python3 '${program}' --meta-base64 '${metadata}' ${contrast_args} \
        --bed differential_binding_regions.bed --manifest '${meta.id}.manifest.json'
    """
}
