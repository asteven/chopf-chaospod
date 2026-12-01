import datetime
from dataclasses import field
from typing import Annotated

from chopf import crd
from lightkube.models.core_v1 import PodTemplateSpec
from lightkube.models.meta_v1 import ObjectMeta

from . import __group__, __version__


@crd.model
class ChaosPodSpec:
    """ChaosPodSpec defines the desired state of ChaosPod."""

    template: PodTemplateSpec
    lifetimeSeconds: Annotated[int, 'pod lifetime in seconds'] = 20


@crd.subresource
class ChaosPodStatus:
    """ChaosPodStatus defines the observed state of ChaosPod.
    It should always be reconstructable from the state of the cluster
    and/or outside world.
    """

    lastRun: datetime.datetime = None
    nextStop: datetime.datetime = None


# v1 is the storage version — the hub. It declares no conversions; the
# spokes (v1alpha1) know how to convert themselves to and from it.
@crd.resource(
    group=__group__,
    version=__version__,
    scope='Namespaced',
    served=True,
    storage=True,
)
@crd.printcolumn('next stop', '.status.nextStop', format='date')
@crd.printcolumn('last run', '.status.lastRun', format='date')
class ChaosPod:
    """ChaosPod is the Schema for the randomjobs API."""

    metadata: ObjectMeta
    spec: ChaosPodSpec
    status: ChaosPodStatus = field(default_factory=ChaosPodStatus)
