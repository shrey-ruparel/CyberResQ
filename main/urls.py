from django.urls import path
from django.shortcuts import redirect
from . import views

urlpatterns = [
    path('darkweb/', views.dark_web, name='dark_web'),
    path('privacy/', views.privacy, name='privacy'),
    path('', views.home, name='home'),
    path('cyber-crimes/', views.cyber_crimes, name='cyber_crimes'),
    path('crime/<uuid:crime_id>/', views.crime_detail, name='crime_detail'),
    path('report/', views.report_crime, name='report_crime'),
    path('reporting-guide/', views.reporting_guide, name='reporting_guide'),
    path('risk-calculator/', views.risk_calculator, name='risk_calculator'),
    path('training-vertices/', views.training_vertices, name='training_vertices'),
    path('training-vertices/<slug:slug>/', views.training_module, name='training_module'),

    path('citizen-safety/', views.citizen_safety, name='citizen_safety'),
    path('phishing-simulation/', views.phishing_simulation, name='phishing_simulation'),
    path('email-breach-check/', views.email_breach_check, name='email_breach_check'),
    path('email-breach-checker/', views.email_breach_checker, name='email_breach_checker'),
    path('phone-exposure-check/', views.phone_exposure_check, name='phone_exposure_check'),
    path('aadhaar-risk-check/', views.aadhaar_risk_check, name='aadhaar_risk_check'),
    path('password-strength-scan/', views.password_strength_scan, name='password_strength_scan'),
    path('url-security-scan/', views.url_security_scan, name='url_security_scan'),
    path('message-analyzer/', views.message_analyzer, name='message_analyzer'),
    
    path('admin-access/', views.admin_login, name='admin_login'),
    path('admin/logout/', views.admin_logout, name='admin_logout'),
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/crimes/', views.admin_crimes, name='admin_crimes'),
    path('admin/chatbot/', views.admin_chatbot, name='admin_chatbot'),
    path('admin/customize-bot/', views.customize_bot, name='customize_bot'),
    
    path('api/chatbot/', views.chatbot_api, name='chatbot_api'),
    path('api/analyze-message/', views.analyze_message_api, name='analyze_message_api'),
    path('api/increment-clicks/', views.increment_clicks, name='increment_clicks'),
    path('api/email-breach-check/', views.api_email_breach_check, name='api_email_breach_check'),
    path('api/email-breach-checker/', lambda r: redirect('email_breach_checker'), name='api_email_breach_checker_redirect'),
    path('admin/crimes/<uuid:crime_id>/data/', views.crime_data_api, name='crime_data_api'),
    path('api/analyze-url/', views.api_analyze_url, name='api_analyze_url'),
    path('api/analyze-phone/', views.api_analyze_phone, name='api_analyze_phone'),

]