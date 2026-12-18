from django.test import TestCase
from django.urls import reverse

from main.models import CyberCrime


PUBLIC_PAGES = [
    'home', 'cyber_crimes', 'report_crime', 'reporting_guide', 'risk_calculator',
    'training_vertices', 'citizen_safety', 'phishing_simulation', 'email_breach_check',
    'email_breach_checker', 'phone_exposure_check', 'aadhaar_risk_check',
    'password_strength_scan', 'url_security_scan', 'message_analyzer', 'dark_web',
    'privacy', 'admin_login',
]


class PublicPageTests(TestCase):
    def test_public_pages_render(self):
        for name in PUBLIC_PAGES:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_brand_is_cyberresq(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'CyberResQ')
        self.assertContains(response, reverse('training_vertices'))

    def test_admin_pages_require_login(self):
        for name in ['admin_dashboard', 'admin_crimes', 'admin_chatbot', 'customize_bot']:
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 302)

    def test_unknown_page_uses_custom_404(self):
        with self.settings(DEBUG=False):
            response = self.client.get('/this-page-does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'Signal lost', status_code=404)

    def test_crime_detail_and_click_counter(self):
        crime = CyberCrime.objects.create(
            type='Test Scam', description='desc', category='phishing', severity='high',
            prevention_tip_1='Never share OTPs',
        )
        response = self.client.get(reverse('crime_detail', args=[crime.id]))
        self.assertContains(response, 'Test Scam')
        self.assertContains(response, 'Never share OTPs')

        response = self.client.post(
            reverse('increment_clicks'), {'crime_id': str(crime.id)}, content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        crime.refresh_from_db()
        self.assertEqual(crime.learn_more_clicks, 1)
