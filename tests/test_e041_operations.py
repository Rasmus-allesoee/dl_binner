"""Exercise the prospective credit clock, native config, and remote release schema."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from e041_launch import configuration, host_code, release_code, estimate, SKUS
from e041_phase import REVIEW_END, TAIL_END, STOP, validate


class E041Operations(unittest.TestCase):
    """Run the actual launch validators without a VM or real billing reads."""

    def setUp(self):
        self.now = REVIEW_END-3*24*3600
        self.browser = dict(status='Available', account='Paid', scope='Certain usage; see Free Trial terms',
                            net_DKK=0, checked_epoch=self.now-1, expiry='2027-01-12',
                            remaining_DKK=1200, usage_delay_possible=True, fresh_signed_in_read_only=True)
        self.catalog = dict(checked_epoch=self.now-1, skus=[
            dict(skuId=sku, pricingInfo=[dict(currencyConversionRate=6.7, pricingExpression=dict(
                tieredRates=[dict(unitPrice=dict(units='0', nanos=value))]))])
            for sku, value in zip(SKUS.values(), (146_400_000, 19_600_000, 33_500_000, 670_000_000, 268_000_000))])
        self.bucket = dict(location='US-CENTRAL1', default_storage_class='STANDARD',
                           public_access_prevention='enforced',
                           soft_delete_policy=dict(retentionDurationSeconds='604800'))

    def money(self):
        """Price a bounded synthetic version inventory into the exact native schema."""
        obj = dict(size='89000000000', storageClass='STANDARD')
        return estimate(self.browser, self.catalog, self.bucket, [obj], [], self.now)

    def test_actual_config_and_held_release_renderer(self):
        commit = '1'*40
        c = configuration(commit, 'seeded-20261122T153000Z-'+commit[:7], self.now-1, self.money())
        self.assertEqual(c['provider_deadline_epoch'], self.now-1+STOP)
        self.assertEqual(c['financial']['retention'], [REVIEW_END, TAIL_END])
        self.assertEqual(validate(c, self.now, mounted=False).name, c['root'].rsplit('/', 1)[1])
        c.update(device=545, source_device=210, used=500*1024**3)
        validate(c, self.now)
        compile(host_code(c), 'native host', 'exec')
        release = release_code(c, {'status':'RUNNING'})
        self.assertIn('from e041_phase import BOOT,validate,release_proof', release)
        compile(release, 'native held release', 'exec')
        with self.assertRaisesRegex(ValueError, 'device|storage'):
            validate(dict(c, source_device=c['device']), self.now)

    def test_missing_credit_coverage_and_outside_retention_refused(self):
        self.browser['remaining_DKK'] = 5
        with self.assertRaisesRegex(ValueError, 'credit-only'):
            self.money()
        self.browser['remaining_DKK'] = 1200
        self.now = REVIEW_END-60
        with self.assertRaisesRegex(ValueError, 'retention'):
            self.money()


if __name__ == '__main__':
    unittest.main()
