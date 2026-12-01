import datetime
from dataclasses import field
from typing import Annotated

from chopf import crd
from lightkube.models.core_v1 import PodTemplateSpec
from lightkube.models.meta_v1 import ObjectMeta

from . import __group__, __version__
from ..v1 import ChaosPod as ChaosPodV1
from ..v1 import ChaosPodSpec as ChaosPodSpecV1
from ..v1 import ChaosPodStatus as ChaosPodStatusV1


@crd.model
class ChaosPodSpec:
    """ChaosPodSpec defines the desired state of ChaosPod."""

    template: PodTemplateSpec
    lifetime: Annotated[int, 'pod lifetime in seconds'] = 20


@crd.subresource
class ChaosPodStatus:
    """ChaosPodStatus defines the observed state of ChaosPod.
    It should always be reconstructable from the state of the cluster
    and/or outside world.
    """

    lastRun: datetime.datetime = None
    nextStop: datetime.datetime = None


# v1alpha1 is a spoke: v1 is the storage version. The conversions
# below are served by the operator's conversion webhook — the API
# server calls it whenever an object moves between the two versions.
@crd.resource(
    group=__group__,
    version=__version__,
    scope='Namespaced',
    served=True,
    storage=False,
)
@crd.printcolumn('next stop', '.status.nextStop', format='date')
@crd.printcolumn('last run', '.status.lastRun', format='date')
class ChaosPod:
    """ChaosPod is the Schema for the randomjobs API."""

    metadata: ObjectMeta
    spec: ChaosPodSpec
    status: ChaosPodStatus = field(default_factory=ChaosPodStatus)

    def convert_to(self):
        """Return the storage version (v1) of this object."""
        return ChaosPodV1(
            metadata=self.metadata,
            spec=ChaosPodSpecV1(
                template=self.spec.template,
                lifetimeSeconds=self.spec.lifetime,
            ),
            status=ChaosPodStatusV1(
                lastRun=self.status.lastRun,
                nextStop=self.status.nextStop,
            ),
        )

    @classmethod
    def convert_from(cls, hub):
        """Return the v1alpha1 version of the given storage (v1) object."""
        return cls(
            metadata=hub.metadata,
            spec=ChaosPodSpec(
                template=hub.spec.template,
                lifetime=hub.spec.lifetimeSeconds,
            ),
            status=ChaosPodStatus(
                lastRun=hub.status.lastRun,
                nextStop=hub.status.nextStop,
            ),
        )
