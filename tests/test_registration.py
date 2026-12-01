"""Import-time registration: loading the composition root registers the
ChaosPod CRD and the RBAC declarations — the same side effects
`chopf manifests src/main.py` relies on to generate config/.
"""

import chopf

# The registry is what `chopf manifests` serializes into
# config/rbac/role.yaml. There is no public accessor yet; the builder
# internals are the seam.
from chopf.builder import _rbac

import main  # noqa: F401  (composition root, imported for side effects)


def test_chaospod_crd_is_registered():
    crds = chopf.custom_resource_registry.all_crds()

    (crd,) = [c for c in crds if c.spec.names.kind == 'ChaosPod']
    assert crd.spec.group == 'examples.chopf'
    assert crd.spec.versions[0].subresources == {'status': {}}


def test_rbac_covers_what_the_reconcile_loop_does():
    (role,) = _rbac.roles()
    rules = {
        (tuple(rule.resources or ()), tuple(rule.verbs or ())) for rule in role.rules
    }

    # Automatic for every watched resource:
    assert (('chaospods',), ('get', 'list', 'watch')) in rules
    assert (('pods',), ('get', 'list', 'watch')) in rules
    # Declared in controller/chaospod.py:
    assert (('pods',), ('create', 'delete')) in rules
    assert (('chaospods',), ('update',)) in rules
    assert (('chaospods/status',), ('update',)) in rules
