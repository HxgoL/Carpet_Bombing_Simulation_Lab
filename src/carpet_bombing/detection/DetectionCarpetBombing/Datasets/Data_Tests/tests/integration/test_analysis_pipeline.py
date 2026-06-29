"""Minimal end-to-end test from temporary ZIP to all output artifacts."""

from dataclasses import replace
import json
from pathlib import Path

import pandas as pd

from ...application.analysis_pipeline import AnalysisPipeline
from ...configuration.analysis_settings import AnalysisSettings


def test_pipeline_writes_twelve_backward_compatible_outputs(
    tmp_path: Path, archive_factory, flow_frame: pd.DataFrame
) -> None:
    """The application runs without the real archive and writes valid artifacts."""
    archive_path = archive_factory({"data/a.csv": flow_frame})
    output_dir = tmp_path / "outputs"
    settings = replace(
        AnalysisSettings(),
        archive_path=archive_path,
        output_dir=output_dir,
        chunk_size=2,
        inspection_rows=3,
        scan_all_labels=True,
    )
    analysis = AnalysisPipeline(settings).run()
    assert len(analysis.output_paths) == 12
    assert all(path.is_file() for path in analysis.output_paths)
    statistics = json.loads(
        (output_dir / settings.outputs.statistics).read_text(encoding="utf-8")
    )
    assert statistics["sampling"]["actual_size"] == 6
    assert "## 20. Conclusion argumentee" in (
        output_dir / settings.outputs.report
    ).read_text(encoding="utf-8")
