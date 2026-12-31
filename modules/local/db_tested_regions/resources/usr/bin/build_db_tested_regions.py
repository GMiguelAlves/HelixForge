#!/usr/bin/env python3
"""Project the fitted Differential Binding region inventory without refitting."""

import argparse
import base64
import csv
import hashlib
import json
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_regions(results):
    with results.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if not {"peak_id", "chrom", "start", "end"} <= set(reader.fieldnames or []):
            raise ValueError(f"{results}: missing tested-region columns")
        regions = {}
        for row in reader:
            peak_id, chrom = row["peak_id"], row["chrom"]
            start, end = int(row["start"]), int(row["end"])
            if not peak_id or not chrom or start < 0 or end <= start:
                raise ValueError(f"{results}: invalid region {peak_id!r}")
            if peak_id in regions:
                raise ValueError(f"{results}: duplicate peak_id {peak_id!r}")
            regions[peak_id] = (chrom, start, end)
        if not regions:
            raise ValueError(f"{results}: no fitted regions")
        return regions


def build_catalog(meta, contrasts, bed, manifest_path):
    regions, sources, seen = None, [], set()
    for results, source_path in contrasts:
        source = json.loads(source_path.read_text(encoding="utf-8"))
        identifier, status = source["id"], source.get("status")
        if identifier in seen or source.get("type") != "differential_binding_contrast":
            raise ValueError(f"Invalid or duplicate contrast manifest: {identifier}")
        seen.add(identifier)
        result_sha = sha256(results)
        if status != "stub":
            expected_sha = source.get("artifacts", {}).get("results", {}).get("sha256")
            if status != "complete" or expected_sha != result_sha:
                raise ValueError(f"Contrast {identifier}: missing or mismatched result checksum")
        current = read_regions(results)
        if regions is not None and current != regions:
            raise ValueError(f"{meta['model_id']}: contrasts disagree on fitted region identities or coordinates")
        if regions is None:
            regions = current
        sources.append({"id": identifier, "manifest_sha256": sha256(source_path), "result_sha256": result_sha, "status": status})

    if regions is None:
        raise ValueError("At least one contrast is required")

    ordered = sorted(regions.items(), key=lambda record: (*record[1], record[0]))
    with bed.open("w", encoding="utf-8", newline="\n") as stream:
        for peak_id, (chrom, start, end) in ordered:
            stream.write(f"{chrom}\t{start}\t{end}\t{peak_id}\n")
    manifest = {
        "schema_version": "1.0",
        "type": "differential_binding_region_catalog",
        "id": meta["id"],
        "analysis_id": meta["analysis_id"],
        "model_id": meta["model_id"],
        "target": meta["target"],
        "genome_id": meta["genome_id"],
        "dataset": meta["dataset"],
        "peak_type": meta["peak_type"],
        "replicates": meta["replicates"],
        "source_contrasts": sources,
        "artifacts": {"regions": {"path": bed.name, "sha256": sha256(bed), "rows": len(regions)}},
        "status": "stub" if all(source["status"] == "stub" for source in sources) else "complete",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--meta-base64", required=True)
    parser.add_argument("--contrast", nargs=2, action="append", required=True, type=Path)
    parser.add_argument("--bed", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    meta = json.loads(base64.b64decode(args.meta_base64))
    build_catalog(meta, args.contrast, args.bed, args.manifest)


if __name__ == "__main__":
    main()
