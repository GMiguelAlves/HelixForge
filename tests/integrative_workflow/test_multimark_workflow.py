from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from integration.evidence.io import read_tsv  # noqa: E402
from tests.integrative_workflow.prepare_fixture import build_fixture  # noqa: E402

LOCAL_LAUNCHER = ROOT / "nextflow"
NEXTFLOW = str(LOCAL_LAUNCHER) if LOCAL_LAUNCHER.is_file() else shutil.which("nextflow")


class MultimarkWorkflowTest(unittest.TestCase):
    @unittest.skipUnless(NEXTFLOW, "Nextflow launcher is required for the workflow regression")
    def test_public_integrative_preserves_same_name_chromatin_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rna_manifest, chip_manifest = build_fixture(root / "fixture", same_name_consensus=True)
            outdir = root / "results"
            context = ROOT / "tests" / "interpretation" / "fixture" / "prioritization_context.tsv"
            run = subprocess.run(
                [
                    NEXTFLOW, "run", str(ROOT), "-ansi-log", "false", "-profile", "test",
                    "--workflow", "integrative", "--outdir", str(outdir),
                    "--rna_manifest", str(rna_manifest), "--chip_manifest", str(chip_manifest),
                    "--integrative_prioritization_context", str(context),
                    "--integrative_functional_annotation", str(root / "fixture" / "functional_annotation.tsv"),
                ],
                cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                encoding="utf-8", timeout=300, check=False,
            )
            self.assertEqual(run.returncode, 0, run.stdout)

            manifest = json.loads(chip_manifest.read_text(encoding="utf-8"))
            catalogs = [item for item in manifest["artifacts"] if item["artifact_type"] == "consensus_peaks"]
            paths = [chip_manifest.parent / item["location"]["path"] for item in catalogs]
            self.assertGreater(len(paths), 1)
            self.assertEqual(len(paths), len(set(paths)))
            self.assertEqual({"consolidated_peaks.bed"}, {path.name for path in paths})

            expected = Counter()
            for item, path in zip(catalogs, paths):
                for line in path.read_text(encoding="utf-8").splitlines():
                    chrom, start, end, peak = line.split("\t")
                    expected[item["artifact_id"], item["mark_or_factor"], peak, f"{chrom}:{start}-{end}"] += 1

            outputs = outdir / "integration"
            _, integrated = read_tsv(outputs / "master/integrated_evidence/master_evidence_long.tsv")
            observed = Counter(
                (row["source_artifact_id"], row["source_mark"], row["peak_id"], row["position"])
                for row in integrated
                if row["evidence_type"] == "consensus"
            )
            self.assertEqual(expected, observed)
            terminal = json.loads((outputs / "integrative_run_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual("complete", terminal["status"])
            self.assertGreater((outputs / "100-report/integrative_report/integrative_report.html").stat().st_size, 0)
