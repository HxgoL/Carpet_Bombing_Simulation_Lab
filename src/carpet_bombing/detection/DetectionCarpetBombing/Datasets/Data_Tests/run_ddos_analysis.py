"""Backward-compatible script entry point; all behavior lives in ``cli``."""

from carpet_bombing.detection.DetectionCarpetBombing.Datasets.Data_Tests.cli.cli_runner import (
    main,
)


if __name__ == "__main__":
    raise SystemExit(main())
