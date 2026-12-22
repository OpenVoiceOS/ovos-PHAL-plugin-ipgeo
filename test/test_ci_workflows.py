# Copyright 2024, OpenVoiceOS
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from pathlib import Path
import re

import pytest


WORKFLOWS = [
    "build-tests.yml",
    "coverage.yml",
    "license_check.yml",
    "lint.yml",
    "opm-check.yml",
    "ovoscope.yml",
    "pip_audit.yml",
    "repo-health.yml",
]


@pytest.mark.xfail(strict=True, reason="OpenVoiceOS/ovos-PHAL-plugin-ipgeo#49")
@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_check_workflow_runs_on_dev_push(workflow):
    text = (Path(".github/workflows") / workflow).read_text()
    assert re.search(r"(?m)^  push:\n    branches: \[dev\]$", text)
