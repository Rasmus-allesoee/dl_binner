"""Apply the original E043 pilot rule to the single completed fit."""

import argparse
import json
from pathlib import Path

from metadata import binding, write_json


def decision(assessments):
    """Return the frozen decision and paired effects using the identical test populations."""
    test = {head: folds['test'] for head,folds in assessments.items()}
    if set(test) != {'learned','linear','analytic'}:
        raise ValueError('All three frozen pilot arms are required')
    fields = ('episodes','bins','families','genomes','verified_close_rival','withheld_home',
              'retrieval_miss','null_actual','paired_purity_crossings','pass_bins')
    matched = {field: test['learned'][field] for field in fields}
    if any(any(arm[k] != v for k,v in matched.items()) for arm in test.values()):
        raise ValueError('Scorers used unequal test populations')
    if (matched['episodes'],matched['bins'],matched['families'],matched['genomes']) != (72,216,2,6):
        raise ValueError('Held-out test inventory differs from the admitted panel')
    if matched['null_actual'] != matched['withheld_home'] + matched['retrieval_miss']:
        raise ValueError('Null accounting disagrees')

    effects = {}
    for control in ('analytic','linear'):
        learned, baseline = test['learned'], test[control]
        metrics = ('log_loss','pass_brier')
        overall = {k:learned[k]-baseline[k] for k in metrics}
        families = {}
        if set(learned['by_family']) != set(baseline['by_family']):
            raise ValueError('Family comparison does not match')
        for family, a in learned['by_family'].items():
            b = baseline['by_family'][family]
            if (a['queries'],a['bins']) != (b['queries'],b['bins']):
                raise ValueError('Family denominators do not match')
            families[family] = dict(queries=a['queries'],bins=a['bins'],delta={k:a[k]-b[k] for k in metrics})
        effects[control] = dict(overall=overall,by_family=families)
    dl = effects['analytic']['overall']['log_loss']
    db = effects['analytic']['overall']['pass_brier']
    checks = dict(retrieved_conspecific=matched['verified_close_rival'] > 0,
                  withheld_home=matched['withheld_home'] > 0,
                  purity_crossings=matched['paired_purity_crossings'] > 0,
                  improves_one=(dl < 0 or db < 0),
                  log_loss_worsening_at_most_002=dl <= .02,
                  brier_worsening_at_most_002=db <= .02)
    return dict(advances=all(checks.values()),checks=checks,test=matched,learned_minus_control=effects)


def run(root, output):
    """Seal the readback, pilot decision and evidence bindings without refitting."""
    attempt = root/'fit-pilot-1'
    if (attempt/'exit').read_text().strip() != '0':
        raise ValueError('External fit did not exit successfully')
    panel = root/'admitted-panel.json'
    model = attempt/'checkpoint.json'
    info = json.loads(model.read_text())
    provenance = info['provenance']
    if provenance['kind'] != 'screened-external' or provenance['panel_sha256'] != binding(panel)['sha256']:
        raise ValueError('The checkpoint does not bind the admitted isolate panel')
    assessments = provenance['assessments']
    resources = json.loads((attempt/'process.resource').read_text())
    result = decision(assessments)
    write_json(output,dict(status='ADVANCE' if result['advances'] else 'DO_NOT_ADVANCE',
                           **result,assessments=assessments,episode_design=json.loads((attempt/'episodes.json').read_text()),
                           calibration_parameters=dict(learned_temperature=info['temperature'],
                                                       learned_quality_offset=info['quality_offset']),
                           artifact_root=str(root),resources=resources,
                           files={str(p.relative_to(root)):binding(p) for p in (
                               panel,root/'admission-screen.json',root/'fit-runtime.json',model,
                               attempt/'exit',attempt/'source-before-fit.json',attempt/'episodes.json',
                               attempt/'episode-preflight.exit',attempt/'episode-preflight.stderr',
                               attempt/'process.resource',attempt/'fit.stdout',attempt/'fit.stderr')}))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    run(args.root,args.output)
