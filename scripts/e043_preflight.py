#!/usr/bin/env python3
"""Record the read-only live provider inventory that ``e043_launch.price`` consumes.

Writes the ``*-private.json`` files of one preflight directory: billing link,
existing instance/disk/region/bucket state, accepted cache archive generations,
all retained object versions and soft-deleted objects, and live DKK SKU prices
from the Cloud Billing Catalog. The signed-in Billing UI credit read
(``browser-private.json``) is deliberately not produced here: it must come from
the owner's console page. No provider resource is changed. Outputs are private
(financial/account metadata) and belong under ignored ``artifacts/``.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))

from e021_portable_cloud import Cloud, CPU, CPU_ZONE, PROJECT
from e038_launch import DISKS, SKUS
from e039_cached import archive_record

BUCKET_NAME = 'dl-binner-archive-167650584170'


def save(path, value):
    """Write one new JSON record; refuse to overwrite earlier evidence."""
    with path.open('x') as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write('\n')


def authenticated(cloud, url):
    """Read one provider URL with a short-lived token billed to the project's own quota."""
    token = subprocess.check_output([str(cloud.sdk), 'auth', 'print-access-token'],
                                    env=cloud.env, text=True).strip()
    request = urllib.request.Request(url, headers={'Authorization': 'Bearer '+token,
                                                   'X-Goog-User-Project': PROJECT})
    with urllib.request.urlopen(request, timeout=90) as stream:
        return json.load(stream)


def catalog(cloud):
    """Return the five ordinary Compute SKUs used by the priced E2 schedule, in DKK."""
    base = 'https://cloudbilling.googleapis.com/v1/services/6F81-5844-456A/skus'
    query, keep = dict(currencyCode='DKK', pageSize=2000), {}
    while True:
        value = authenticated(cloud, base+'?'+urllib.parse.urlencode(query))
        keep.update({s['skuId']: s for s in value['skus'] if s['skuId'] in SKUS.values()})
        if len(keep) == len(SKUS) or not value.get('nextPageToken'):
            break
        query['pageToken'] = value['nextPageToken']
    if set(keep) != set(SKUS.values()):
        raise ValueError('Live applicable Compute Engine SKUs missing')
    return dict(checked_epoch=time.time(), skus=sorted(keep.values(), key=lambda s: s['skuId']))


def inventory(cloud, soft):
    """List every retained generation (or soft-deleted object) with size and class."""
    url = f'https://storage.googleapis.com/storage/v1/b/{BUCKET_NAME}/o'
    params = {'softDeleted' if soft else 'versions': 'true',
              'fields': 'nextPageToken,items(name,generation,size,storageClass)'}
    items = []
    while True:
        value = authenticated(cloud, url+'?'+urllib.parse.urlencode(params))
        items.extend(value.get('items', []))
        if not value.get('nextPageToken'):
            return items
        params['pageToken'] = value['nextPageToken']


def main(out):
    """Collect every read-only record into a new directory and print a short summary."""
    out.mkdir(parents=True)
    cloud = Cloud(out/'control')
    save(out/'live-billing-link-private.json',
         cloud.call(['billing', 'projects', 'describe', PROJECT]))
    save(out/'live-instances-private.json', cloud.state(CPU, CPU_ZONE))
    save(out/'region-private.json', cloud.call(['compute', 'regions', 'describe', 'us-central1']))
    save(out/'disks-private.json', {name: cloud.call(['compute', 'disks', 'describe', name], CPU_ZONE)
                                    for name in DISKS})
    save(out/'bucket-private.json', cloud.call(['storage', 'buckets', 'describe', 'gs://'+BUCKET_NAME]))
    caches = {}
    for kind in ('bootstrap', 'baseline'):
        record = archive_record(kind)
        caches[kind] = cloud.call(['storage', 'objects', 'describe',
                                   record['uri']+'#'+str(record['generation'])])
    save(out/'caches-private.json', caches)
    save(out/'versions-private.json', inventory(cloud, soft=False))
    save(out/'soft-private.json', inventory(cloud, soft=True))
    save(out/'catalog-private.json', catalog(cloud))
    print('E043 preflight recorded', out, 'browser-private.json still required', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path)
    main(cli.parse_args().out)
