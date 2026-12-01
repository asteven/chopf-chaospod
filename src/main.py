# Composition root: importing the controllers registers them (and the
# resources they manage) with chopf. These imports are used for their
# side effects only - without them the operator would start with no
# controllers and `chopf manifests` would produce empty output.
# (Protected from F401 autofixes via per-file-ignores in pyproject.toml.)
from controller import (
    chaospod,
)
