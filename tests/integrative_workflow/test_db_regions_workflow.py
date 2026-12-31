from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "bin")]

from integration.evidence.io import read_tsv, sha256, write_tsv  # noqa: E402
from integration_contract import reference_from_bundle  # noqa: E402
from tests.integrative_workflow.prepare_fixture import build_fixture  # noqa: E402
from tests.integrative_workflow.test_multimark_workflow import NEXTFLOW  # noqa: E402
from validate_integration_manifest import jsonschema_errors  # noqa: E402


TESTED = {
    "H3K27ac": [("chr1", "100", "120", "db.ac.gene"), ("chr1", "10000", "10010", "db.ac.intergenic")],
    "H3K27me3": [("chr1", "5000", "5030", "db.me3.gene")],
}
COMPARISONS = (("cercariae", "adult"), ("adult", "cercariae"))


def write_json(path, document):
    path.write_text(json.dumps(document), encoding="utf-8")


def db_fixture(root):
    rna_manifest, _ = build_fixture(root / "rna_fixture")
    fasta, gtf = root / "reference.fa", root / "annotation.gtf"
    fasta.write_text(">chr1\n" + "A" * 15000 + "\n", encoding="utf-8")
    gtf.write_text(
        'chr1\tfixture\tgene\t101\t700\t.\t+\t.\tgene_id "geneA";\n'
        'chr1\tfixture\texon\t101\t120\t.\t+\t.\tgene_id "geneA"; transcript_id "tA";\n'
        'chr1\tfixture\tgene\t5001\t5700\t.\t+\t.\tgene_id "geneB";\n'
        'chr1\tfixture\texon\t5001\t5030\t.\t+\t.\tgene_id "geneB"; transcript_id "tB";\n',
        encoding="utf-8",
    )
    bundle = {"schema_version": "1.0", "type": "reference_bundle", "id": "fixture.reference",
              "genome_id": "fixture_ref", "build": "fixture_v1", "organism": "Schistosoma mansoni",
              "artifacts": {role: {"path": file.name, "sha256": sha256(file)}
                            for role, file in (("reference", fasta), ("annotation", gtf))}}
    write_json(root / "reference.json", bundle)
    rna = json.loads(rna_manifest.read_text(encoding="utf-8"))
    rna["reference"] = reference_from_bundle(bundle)
    write_json(rna_manifest, rna)

    contrasts = [{"id": f"{left}_vs_{right}", "factor": "condition", "numerator": left, "denominator": right}
                 for left, right in COMPARISONS]
    write_json(root / "db_spec.json", {"design": {"formula": "~ condition"}, "contrasts": contrasts})
    sources, samples = [], []
    for mark, peaks in TESTED.items():
        analysis = f"fixture.{mark}"
        model = f"{analysis}.deseq2"
        mark_samples = []
        for condition in COMPARISONS[0]:
            for replicate in (1, 2):
                sample = f"{mark}.{condition}.{replicate}"
                mark_samples.append({"record_id": sample, "sample_id": sample, "condition": condition,
                                     "dataset": "fixture", "target": mark, "is_control": "false",
                                     "biological_replicate": replicate, "technical_replicate": 1})
        samples.extend(mark_samples)
        for index, contrast in enumerate(contrasts):
            identifier = f"{analysis}.{contrast['id']}"
            output = root / identifier
            output.mkdir()
            results = output / "differential_binding_results.tsv"
            rows = [
                {"peak_id": peak, "chrom": chrom, "start": start, "end": end,
                 "contrast": contrast["id"], "log2FoldChange": -2 if index else 2,
                 "pvalue": "" if "intergenic" in peak else "0.08", "padj": ""}
                for chrom, start, end, peak in (reversed(peaks) if index else peaks)
            ]
            write_tsv(results, list(rows[0]), rows)
            manifest = output / "contrast_manifest.json"
            write_json(manifest, {"id": identifier, "type": "differential_binding_contrast", "status": "complete",
                                  "artifacts": {"results": {"path": results.name, "sha256": sha256(results)}}})
            meta = {"id": identifier, "analysis_id": analysis, "model_id": model, "contrast_id": contrast["id"],
                    "target": mark, "peak_type": "narrow", "dataset": "fixture", "genome_id": "fixture_ref",
                    "replicates": [{key: item[key] for key in ("record_id", "sample_id")} for item in mark_samples]}
            sources.append({"meta": meta, "results": results.relative_to(root).as_posix(),
                            "manifest": manifest.relative_to(root).as_posix()})
    write_tsv(root / "chip_metadata.tsv", list(samples[0]), samples)
    bed, associations = root / "ordinary.bed", root / "ordinary.tsv"
    bed.write_text("chr1\t150\t160\tordinary.peak\n", encoding="utf-8")
    write_tsv(associations, ["peak_id", "gene_id", "category"], [
        {"peak_id": "ordinary.peak", "gene_id": "geneA", "category": "promoter"},
    ])
    common = {"assay": "chipseq", "entity_level": "peak", "condition": "adult", "mark_or_factor": "H3K27ac"}
    ordinary = [
        {"path": file.name, "descriptor": dict(common, artifact_id=f"fixture.ordinary.{kind}", artifact_type=kind,
                                               format=fmt, location={"kind": "producer_relative", "path": file.name})}
        for file, kind, fmt in ((bed, "consensus_peaks", "bed"), (associations, "peak_gene_annotation", "tsv"))
    ]
    write_json(root / "db_fixture.json", {"contrasts": sources, "ordinary": ordinary})
    return rna_manifest


class DBRegionsWorkflowTest(unittest.TestCase):
    def nextflow(self, root, *arguments):
        result = subprocess.run([NEXTFLOW, *map(str, arguments)], cwd=root, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, encoding="utf-8", timeout=300, check=False)
        self.assertEqual(0, result.returncode, result.stdout)

    @unittest.skipUnless(NEXTFLOW, "Nextflow launcher is required for the DB workflow regression")
    def test_two_marks_from_native_chip_manifest_to_integrative(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rna_manifest = db_fixture(root)
            self.nextflow(root, "run", ROOT / "tests/integrative_workflow/db_regions.nf",
                          "-c", ROOT / "tests/integrative_workflow/nextflow.config", "-ansi-log", "false",
                          "--fixture_dir", root, "--outdir", root / "chip_run")
            chip_manifest = root / "chip_run/chipseq/chipseq_run_manifest.json"
            chip = json.loads(chip_manifest.read_text(encoding="utf-8"))
            self.assertEqual([], jsonschema_errors(chip, ROOT / "schemas/integration"))
            self.verify_chip_manifest(chip_manifest, chip)

            integrated = root / "integrated"
            self.nextflow(root, "run", ROOT, "-ansi-log", "false", "-profile", "test", "--workflow", "integrative",
                          "--rna_manifest", rna_manifest, "--chip_manifest", chip_manifest, "--outdir", integrated)
            self.verify_integration(integrated / "integration")
            print("Verified two native DB region catalogs, four contrasts and six integrated DB rows")

    def verify_chip_manifest(self, manifest_path, manifest):
        by_id = {item["artifact_id"]: item for item in manifest["artifacts"]}
        catalog = [item for item in by_id.values() if item["role"] == "differential_binding_region_catalog"]
        self.assertEqual(2, len(catalog))
        expected_rows = {
            mark: {tuple(peak) for peak in peaks}
            for mark, peaks in TESTED.items()
        }
        for artifact in catalog:
            path = manifest_path.parent / artifact["location"]["path"]
            self.assertEqual(artifact["checksum"]["value"], sha256(path))
            self.assertEqual(expected_rows[artifact["mark_or_factor"]],
                             {tuple(line.split("\t")) for line in path.read_text(encoding="utf-8").splitlines()})
            results_ids = artifact["provenance"]["source_artifact_ids"]
            self.assertEqual(2, len(results_ids))
            self.assertEqual({f"{left}_vs_{right}" for left, right in COMPARISONS},
                             {by_id[identifier]["contrast_id"] for identifier in results_ids})
            for identifier in results_ids:
                result = by_id[identifier]
                result_path = manifest_path.parent / result["location"]["path"]
                self.assertEqual(result["checksum"]["value"], sha256(result_path))
                self.assertEqual(result["metadata"]["region_catalog_id"], artifact["artifact_id"])
                self.assertEqual(result["mark_or_factor"], artifact["mark_or_factor"])
                self.assertEqual(expected_rows[artifact["mark_or_factor"]], {
                    (row["chrom"], row["start"], row["end"], row["peak_id"]) for row in read_tsv(result_path)[1]
                })
        annotations = [item for item in by_id.values() if item["role"] == "differential_binding_peak_gene_associations"]
        self.assertEqual({item["artifact_id"] for item in catalog},
                         {item["metadata"]["region_catalog_id"] for item in annotations})
        for artifact in annotations:
            path = manifest_path.parent / artifact["location"]["path"]
            self.assertEqual(artifact["checksum"]["value"], sha256(path))
            self.assertEqual([artifact["metadata"]["region_catalog_id"]], artifact["provenance"]["source_artifact_ids"])

    def verify_integration(self, integration):
        _, rows = read_tsv(integration / "master/integrated_evidence/master_evidence_long.tsv")
        expected = Counter(
            (mark, f"{left}_vs_{right}", peak, f"{chrom}:{start}-{end}",
             "region" if "intergenic" in peak else "gene")
            for mark, peaks in TESTED.items()
            for chrom, start, end, peak in peaks
            for left, right in COMPARISONS
        )
        observed = Counter(
            (row["source_mark"], row["source_contrast_id"], row["peak_id"], row["position"], row["entity_type"])
            for row in rows if row["evidence_type"] == "differential_binding"
        )
        self.assertEqual(expected, observed)
        for row in rows:
            if row["evidence_type"] == "differential_binding" and row["entity_type"] == "gene":
                expected_gene = "geneA" if row["source_mark"] == "H3K27ac" else "geneB"
                self.assertEqual(expected_gene, row["canonical_entity_id"], row)
        self.assertEqual(["ordinary.peak"], [row["peak_id"] for row in rows if row["evidence_type"] == "peak_gene"])
        terminal = json.loads((integration / "integrative_run_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual("complete", terminal["status"])
        self.assertGreater((integration / "100-report/integrative_report/integrative_report.html").stat().st_size, 0)
