import json
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from main.models import ChatbotConfig, CyberCrime


def post_json(client, name, payload):
    return client.post(reverse(name), json.dumps(payload), content_type='application/json')


class MessageAnalyzerTests(TestCase):
    def test_flags_obvious_phishing(self):
        response = post_json(self.client, 'analyze_message_api', {
            'message': 'URGENT: your SBI account is blocked. Click http://sbi-kyc.xyz to update KYC now',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['risk'], 'High')

    def test_requires_message(self):
        response = post_json(self.client, 'analyze_message_api', {'message': ''})
        self.assertEqual(response.status_code, 400)


class EmailBreachTests(TestCase):
    def test_rejects_invalid_email(self):
        response = post_json(self.client, 'api_email_breach_check', {'email': 'not-an-email'})
        self.assertEqual(response.status_code, 400)

    @mock.patch('requests.get')
    def test_email_is_sent_as_encoded_param(self, mock_get):
        mock_get.return_value = mock.Mock(status_code=404)
        post_json(self.client, 'api_email_breach_check', {'email': 'a+b@example.com'})
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs['params'], {'email': 'a+b@example.com'})


class ChatbotTests(TestCase):
    @override_settings(GEMINI_API_KEY='')
    def test_without_key_explains_setup(self):
        response = post_json(self.client, 'chatbot_api', {'message': 'what is phishing'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('not configured', response.json()['response'])

    @override_settings(GEMINI_API_KEY='env-key', GEMINI_DEFAULT_MODEL='gemini-2.5-flash')
    @mock.patch('main.views.gemini_generate', return_value='Phishing is...')
    def test_env_key_and_retired_model_fallback(self, mock_generate):
        ChatbotConfig.objects.create(gemini_api_key='', gemini_model='gemini-1.5-flash')
        response = post_json(self.client, 'chatbot_api', {'message': 'what is phishing'})
        self.assertEqual(response.json()['response'], 'Phishing is...')
        mock_generate.assert_called_once()
        api_key, model_id, _prompt = mock_generate.call_args.args
        self.assertEqual((api_key, model_id), ('env-key', 'gemini-2.5-flash'))

    @override_settings(GEMINI_API_KEY='env-key', GEMINI_DEFAULT_MODEL='gemini-new-flash')
    @mock.patch('main.views.gemini_generate')
    def test_unavailable_model_falls_back_to_next(self, mock_generate):
        ChatbotConfig.objects.create(gemini_api_key='', gemini_model='gemini-old')

        def fake(api_key, model_id, prompt):
            if model_id == 'gemini-old':
                raise Exception('404 This model models/gemini-old is no longer available')
            return 'Use the official app to check KYC.'
        mock_generate.side_effect = fake

        response = post_json(self.client, 'chatbot_api', {'message': 'fake KYC SMS?'})

        self.assertIn('official app', response.json()['response'])
        self.assertEqual([c.args[1] for c in mock_generate.call_args_list], ['gemini-old', 'gemini-new-flash'])

    @mock.patch('main.views.requests.post')
    def test_gemini_generate_parses_reply_and_sets_timeout(self, mock_post):
        from main.views import gemini_generate
        mock_post.return_value = mock.Mock(status_code=200, json=lambda: {
            'candidates': [{'content': {'parts': [{'text': 'Hello '}, {'text': 'there'}]}}],
        })
        self.assertEqual(gemini_generate('k', 'gemini-x', 'hi'), 'Hello there')
        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs['timeout'], 30)
        self.assertEqual(kwargs['headers']['x-goog-api-key'], 'k')


class SetupDataCommandTests(TestCase):
    def test_seeds_crimes_idempotently(self):
        call_command('setup_data', verbosity=0)
        count = CyberCrime.objects.count()
        self.assertGreaterEqual(count, 6)
        call_command('setup_data', verbosity=0)
        self.assertEqual(CyberCrime.objects.count(), count)
        crime = CyberCrime.objects.get(type='UPI Payment Fraud')
        self.assertEqual(crime.category, 'card_fraud')
        self.assertTrue(crime.prevention_tip_1)
        self.assertTrue(crime.reporting_step_1)

    @mock.patch.dict('os.environ', {'ADMIN_EMAIL': 'admin@example.com', 'ADMIN_PASSWORD': 'a-Strong-test-pass-123'})
    def test_creates_admin_from_env(self):
        from django.contrib.auth import get_user_model
        call_command('setup_data', verbosity=0)
        self.assertTrue(get_user_model().objects.filter(email='admin@example.com', is_superuser=True).exists())
