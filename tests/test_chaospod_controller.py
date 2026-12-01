"""Tests for the ChaosPod controller.

The reconcile function is called directly with a fake client — no
cluster, no manager. The client fake implements just the methods the
reconcile loop uses (get/create/update/delete) and records the calls.
"""

import datetime

import chopf
import pytest
from lightkube.models.core_v1 import Container, PodSpec, PodTemplateSpec
from lightkube.models.meta_v1 import ObjectMeta

# NB: the *resource* (lightkube.resources), not the *model*
# (lightkube.models) — the controller's client calls use the resource
# class; they are different classes and must not be mixed up.
from lightkube.resources.core_v1 import Pod

from api.v1alpha1.chaospod import ChaosPod, ChaosPodSpec, ChaosPodStatus
from controller.chaospod import ignore_updates, reconcile


class FakeClient:
    """A chopf.Client stand-in: serves objects from memory and records
    writes."""

    def __init__(self, objects=()):
        self.objects = {
            (type(obj), obj.metadata.namespace, obj.metadata.name): obj
            for obj in objects
        }
        self.created = []
        self.updated = []
        self.deleted = []

    async def get(self, request=None, *, resource=None, name=None, namespace=None):
        if isinstance(request, chopf.Request):
            resource, name, namespace = (
                request.resource,
                request.name,
                request.namespace,
            )
        elif request is not None:
            # A resource class passed positionally.
            resource = request
        try:
            return self.objects[(resource, namespace, name)]
        except KeyError:
            raise chopf.ObjectNotFound(
                Pod(metadata=ObjectMeta(name=name, namespace=namespace))
            )

    async def create(self, resource):
        resource.metadata.creationTimestamp = datetime.datetime.now(datetime.UTC)
        self.objects[
            (type(resource), resource.metadata.namespace, resource.metadata.name)
        ] = resource
        self.created.append(resource)
        return resource

    async def update(self, resource):
        self.updated.append(resource)
        return resource

    async def delete(self, resource, *, name=None, namespace=None):
        self.deleted.append((resource, namespace, name))


def make_chaospod(name='chaos-pod', namespace='default', **status):
    return ChaosPod(
        # Objects returned by the API server always carry these.
        apiVersion='examples.chopf/v1alpha1',
        kind='ChaosPod',
        metadata=ObjectMeta(name=name, namespace=namespace, uid='test-uid'),
        spec=ChaosPodSpec(
            lifetime=20,
            template=PodTemplateSpec(
                metadata=ObjectMeta(name='not-used'),
                spec=PodSpec(
                    containers=[Container(name='hello-app', image='hello-app:1.0')]
                ),
            ),
        ),
        status=ChaosPodStatus(**status),
    )


def make_pod(name='chaos-pod', namespace='default'):
    return Pod(
        metadata=ObjectMeta(name=name, namespace=namespace),
        spec=PodSpec(containers=[Container(name='hello-app', image='hello-app:1.0')]),
    )


def request_for(chaos_pod):
    return chopf.Request(
        ChaosPod, name=chaos_pod.metadata.name, namespace=chaos_pod.metadata.namespace
    )


async def test_creates_the_child_pod_and_updates_status():
    chaos_pod = make_chaospod()
    client = FakeClient([chaos_pod])

    await reconcile(client, request_for(chaos_pod))

    # The child pod was created, owned by the ChaosPod.
    (pod,) = client.created
    assert pod.metadata.name == 'chaos-pod'
    assert pod.metadata.namespace == 'default'
    (owner,) = pod.metadata.ownerReferences
    assert owner.kind == 'ChaosPod'
    assert owner.uid == 'test-uid'
    # The status was updated with lastRun and nextStop.
    (updated,) = client.updated
    assert updated.status.lastRun == pod.metadata.creationTimestamp
    assert updated.status.nextStop is not None


async def test_requeues_until_next_stop():
    now = datetime.datetime.now(datetime.UTC)
    chaos_pod = make_chaospod(nextStop=now + datetime.timedelta(seconds=60))
    client = FakeClient([chaos_pod, make_pod()])

    with pytest.raises(chopf.Requeue) as exc_info:
        await reconcile(client, request_for(chaos_pod))

    # Delta until nextStop, plus the controller's 1s buffer.
    assert 60 < exc_info.value.after <= 62
    assert client.created == []
    assert client.deleted == []


async def test_deletes_the_pod_once_next_stop_passed():
    now = datetime.datetime.now(datetime.UTC)
    chaos_pod = make_chaospod(nextStop=now - datetime.timedelta(seconds=1))
    client = FakeClient([chaos_pod, make_pod()])

    await reconcile(client, request_for(chaos_pod))

    assert client.deleted == [(Pod, 'default', 'chaos-pod')]
    assert client.created == []


async def test_does_nothing_while_the_chaospod_is_being_deleted():
    chaos_pod = make_chaospod()
    chaos_pod.metadata.deletionTimestamp = datetime.datetime.now(datetime.UTC)
    client = FakeClient([chaos_pod])

    await reconcile(client, request_for(chaos_pod))

    assert client.created == []
    assert client.updated == []
    assert client.deleted == []


async def test_predicate_ignores_update_events():
    pod = make_pod()

    assert await ignore_updates(chopf.CreateEvent(obj=pod)) is True
    assert await ignore_updates(chopf.UpdateEvent(old=pod, new=pod)) is False
