"""The v1alpha1 <-> v1 conversions served by the conversion webhook.

Tested as plain function calls — chopf's ConversionHandler is what
invokes them from the webhook endpoint (covered by chopf's own tests).
"""

from api.v1 import ChaosPod as ChaosPodV1
from api.v1alpha1 import ChaosPod as ChaosPodV1alpha1

import main  # noqa: F401  (composition root, imported for side effects)


def test_convert_to_storage_version():
    old = ChaosPodV1alpha1.from_dict(
        {
            'apiVersion': 'examples.chopf/v1alpha1',
            'kind': 'ChaosPod',
            'metadata': {'name': 'chaos-pod', 'namespace': 'default'},
            'spec': {'lifetime': 42, 'template': {'spec': {'containers': []}}},
        }
    )

    new = old.convert_to()

    assert isinstance(new, ChaosPodV1)
    assert new.spec.lifetimeSeconds == 42
    assert new.metadata.name == 'chaos-pod'


def test_convert_from_storage_version():
    hub = ChaosPodV1.from_dict(
        {
            'apiVersion': 'examples.chopf/v1',
            'kind': 'ChaosPod',
            'metadata': {'name': 'chaos-pod', 'namespace': 'default'},
            'spec': {'lifetimeSeconds': 42, 'template': {'spec': {'containers': []}}},
        }
    )

    old = ChaosPodV1alpha1.convert_from(hub)

    assert isinstance(old, ChaosPodV1alpha1)
    assert old.spec.lifetime == 42
    assert old.metadata.name == 'chaos-pod'


def test_conversion_round_trips():
    old = ChaosPodV1alpha1.from_dict(
        {
            'apiVersion': 'examples.chopf/v1alpha1',
            'kind': 'ChaosPod',
            'metadata': {'name': 'chaos-pod', 'namespace': 'default'},
            'spec': {'lifetime': 42, 'template': {'spec': {'containers': []}}},
        }
    )

    assert ChaosPodV1alpha1.convert_from(old.convert_to()).spec == old.spec
