from django.test import TestCase
from django.urls import reverse

from main import training


class AcademyContentTests(TestCase):
    def test_slugs_are_unique(self):
        slugs = [m['slug'] for m in training.MODULES]
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_every_module_is_complete(self):
        for module in training.MODULES:
            with self.subTest(module=module['slug']):
                self.assertGreaterEqual(len(module['lessons']), 3)
                self.assertGreaterEqual(len(module['quiz']), 5)
                self.assertTrue(module['red_flags'])
                for q in module['quiz']:
                    self.assertEqual(len(q['options']), 4)
                    self.assertIn(q['answer'], range(4))
                    self.assertTrue(q['explain'])

    def test_top_rank_needs_every_module(self):
        self.assertEqual(training.RANKS[-1]['min_xp'], training.total_xp())
        self.assertEqual(training.RANKS[0]['min_xp'], 0)


class AcademyViewTests(TestCase):
    def test_hub_lists_all_modules(self):
        response = self.client.get(reverse('training_vertices'))
        self.assertEqual(response.status_code, 200)
        for module in training.MODULES:
            self.assertContains(response, reverse('training_module', args=[module['slug']]))
        self.assertNotContains(response, 'Coming Soon')

    def test_module_page_embeds_quiz_data(self):
        module = training.MODULES[0]
        response = self.client.get(reverse('training_module', args=[module['slug']]))
        self.assertEqual(response.status_code, 200)
        data = response.context['module_data']
        self.assertEqual(data['slug'], module['slug'])
        self.assertEqual(len(data['quiz']), len(module['quiz']))
        self.assertEqual(data['nextUrl'], reverse('training_module', args=[training.MODULES[1]['slug']]))
        self.assertContains(response, 'id="acModuleData"')

    def test_last_module_has_no_next(self):
        response = self.client.get(reverse('training_module', args=[training.MODULES[-1]['slug']]))
        self.assertIsNone(response.context['module_data']['nextUrl'])

    def test_unknown_module_404s(self):
        response = self.client.get(reverse('training_module', args=['not-a-module']))
        self.assertEqual(response.status_code, 404)
