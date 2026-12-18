from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.db import connection
from django.utils import timezone
from django.contrib import messages
from django.conf import settings
from django.urls import reverse
import json
import logging
import re
import sys
from datetime import datetime, timedelta
from dotenv import load_dotenv
import requests
from .models import (
    AdminUser, CyberCrime, 
    ChatbotConfig, ChatbotConversation, AuditLog
)
from .forms import ChatbotConfigForm
from . import training

logger = logging.getLogger(__name__)
from .utils import log_audit_action, get_client_ip, sanitize_input

load_dotenv()

# New Security Tool Imports
from .ai_model.url_checker.backend.checker import full_url_check
from .ai_model.phone_checker.services.phone_parser import parse_phone
from .ai_model.phone_checker.services.pattern_analysis import run_pattern_analysis
from .ai_model.phone_checker.services.breach_check import check_phone_breach



def clean_chatbot_response(text):
    """Clean up chatbot response text for better formatting"""
    import re
    
    # Remove extra asterisks from markdown formatting
    text = re.sub(r'\*\s+\*\*', '**', text)
    text = re.sub(r'\*\*\s+\*', '**', text)
    
    # Clean up bullet points - ensure proper formatting
    text = re.sub(r'^\*\s+\*\*', '• **', text, flags=re.MULTILINE)
    
    # Remove any double spaces and ensure proper line breaks
    text = re.sub(r'  +', ' ', text)
    text = text.replace('\n\n\n', '\n\n')
    
    return text


def home(request):
    """Home page view"""
    # Get statistics
    total_crimes = CyberCrime.objects.count()
    
    trending_crimes = CyberCrime.objects.order_by('-learn_more_clicks')[:4]
    
    context = {
        'total_crimes': total_crimes,
        'trending_crimes': trending_crimes,
    }
    return render(request, 'main/home.html', context)


# Optional video lessons: drop .mp4/.webm files into static/video/ and they
# appear on the Academy page. Titles come from the file names.
VIDEO_EXTENSIONS = ('.mp4', '.webm')


def _training_videos():
    import os
    video_dir = os.path.join(settings.BASE_DIR, 'static', 'video')
    if not os.path.isdir(video_dir):
        return []
    videos = []
    for name in sorted(os.listdir(video_dir)):
        if name.lower().endswith(VIDEO_EXTENSIONS):
            title = os.path.splitext(name)[0].replace('_', ' ').replace('-', ' ').strip()
            videos.append({'file': f'video/{name}', 'title': title.title()})
    return videos


def training_vertices(request):
    """CyberResQ Academy hub: interactive training modules."""
    total_lessons = sum(len(m['lessons']) for m in training.MODULES)
    total_questions = sum(len(m['quiz']) for m in training.MODULES)
    return render(request, 'main/training_vertices.html', {
        'modules': training.MODULES,
        'ranks': training.RANKS,
        'total_xp': training.total_xp(),
        'total_lessons': total_lessons,
        'total_questions': total_questions,
        'videos': _training_videos(),
        'hub_data': {
            'totalXp': training.total_xp(),
            'pass': training.PASS_PERCENT,
            'ranks': training.RANKS,
            'modules': [
                {
                    'slug': m['slug'],
                    'xp': m['xp'],
                    'lessons': len(m['lessons']),
                    'url': reverse('training_module', args=[m['slug']]),
                }
                for m in training.MODULES
            ],
        },
    })


def training_module(request, slug):
    """A single Academy module: lessons followed by a quiz."""
    module = training.MODULES_BY_SLUG.get(slug)
    if module is None:
        raise Http404('Training module not found')
    index = training.MODULES.index(module)
    next_module = training.MODULES[index + 1] if index + 1 < len(training.MODULES) else None
    return render(request, 'main/training_module.html', {
        'module': module,
        'module_number': index + 1,
        'module_count': len(training.MODULES),
        'next_module': next_module,
        'pass_percent': training.PASS_PERCENT,
        'module_data': {
            'slug': module['slug'],
            'xp': module['xp'],
            'pass': training.PASS_PERCENT,
            'lessonCount': len(module['lessons']),
            'quiz': module['quiz'],
            'hubUrl': reverse('training_vertices'),
            'nextUrl': reverse('training_module', args=[next_module['slug']]) if next_module else None,
        },
    })


def phishing_simulation(request):
    """Phishing Simulation tool view"""
    return render(request, 'main/phishing_simulation.html')


def cyber_crimes(request):
    """Cyber crimes listing page"""
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    
    crimes = CyberCrime.objects.all()
    
    if search_query:
        # Get matching category keys for the search query to allow searching by label
        matching_categories = [
            k for k, v in CyberCrime.CATEGORY_CHOICES
            if search_query.lower() in v.lower()
        ]
        
        query = Q(type__icontains=search_query) | Q(description__icontains=search_query)
        if matching_categories:
            query |= Q(category__in=matching_categories)
        
        crimes = crimes.filter(query)
    
    # Apply category filter
    if category_filter:
        crimes = crimes.filter(category=category_filter)
    
    # Pagination
    paginator = Paginator(crimes, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get categories for filter
    categories = CyberCrime.CATEGORY_CHOICES
    
    context = {
        'page_obj': page_obj,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
    }
    return render(request, 'main/cyber_crimes.html', context)


def crime_detail(request, crime_id):
    """Individual crime detail page"""
    crime = get_object_or_404(CyberCrime, id=crime_id)
    
    # Note: Click count is now handled by the increment_clicks API endpoint
    # to prevent double counting when users navigate directly to the URL
    
    context = {
        'crime': crime,
    }
    return render(request, 'main/crime_detail.html', context)


def report_crime(request):
    """Report crime page (Need Help?)"""
    if request.method == 'POST':
        # For now, just show success message without creating a persistent record
        messages.success(request, 'Your report has been submitted successfully.')
        return redirect('report_crime')
    
    return render(request, 'main/report_crime.html')


def reporting_guide(request):
    """How to Report a Crime - Instant Action Guide"""
    return render(request, 'main/reporting_guide.html')


def risk_calculator(request):
    """Personal Cyber Risk Assessment"""
    return render(request, 'main/risk_calculator.html')


def citizen_safety(request):
    """Citizen safety page"""
    return render(request, 'main/citizen_safety.html')


def email_breach_check(request):
    """Email breach check page"""
    return render(request, 'main/email_breach.html')


def email_breach_checker(request):
    """Unified Exposure Lab (Email, Phone, URL) - Maintained for internal use if needed"""
    return render(request, 'main/email_breach_checker.html')


def phone_exposure_check(request):
    """Phone exposure check page"""
    return render(request, 'main/phone_exposure.html')


def url_security_scan(request):
    """URL security scan page"""
    return render(request, 'main/url_scan.html')


def aadhaar_risk_check(request):
    """Aadhaar risk check page"""
    return render(request, 'main/aadhaar_risk.html')




def password_strength_scan(request):
    """Password strength scan page"""
    return render(request, 'main/password_scan.html')


def privacy(request):
    """Privacy policy: what the tools send where and what is stored."""
    return render(request, 'main/privacy.html')


def dark_web(request):
    """Dark Web educational page"""
    return render(request, 'main/darkweb.html')


def admin_login(request):
    """Admin login page"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        
        print(f">>> CRITICAL: LOGIN ATTEMPT RECEIVED FOR {email}")
        
        try:
            user = AdminUser.objects.filter(email__iexact=email).first()
            if not user:
                print(f"FAILED: User not found for {email}")
                messages.error(request, 'Invalid credentials.')
                return render(request, 'admin/login.html')
            
            # Check if account is locked
            if user.locked_until and user.locked_until > timezone.now():
                print(f"FAILED: Account locked for {email}")
                messages.error(request, 'Account is temporarily locked. Please try again later.')
                return render(request, 'admin/login.html')
            
            # Authenticate using Django auth backend
            authenticated_user = authenticate(request, username=email, password=password)
            
            # Fallback for custom user model authentication quirks
            if not authenticated_user and user.check_password(password):
                print(f"INFO: authenticate() failed but check_password() passed for {email}. Manually logging in.")
                authenticated_user = user
                # Ensure backend is set for session persistence
                authenticated_user.backend = 'django.contrib.auth.backends.ModelBackend'
            
            if authenticated_user:
                # Ensure account is active and staff
                authenticated_user.is_active = True
                authenticated_user.is_staff = True
                authenticated_user.save()
                
                # Reset login attempts
                user.login_attempts = 0
                user.locked_until = None
                user.last_login = timezone.now()
                user.save()
                
                login(request, authenticated_user)
                print(f"SUCCESS: Logged in {email}")
                
                # Log audit action
                log_audit_action(
                    authenticated_user, 'LOGIN_SUCCESS', 'admin_users', authenticated_user.id,
                    {'ip_address': get_client_ip(request)}
                )
                
                return redirect('admin_dashboard')
            else:
                # Increment failed login attempts
                user.login_attempts += 1
                print(f"FAILED: Password incorrect for {email} (Attempt {user.login_attempts})")
                if user.login_attempts >= 5:
                    user.locked_until = timezone.now() + timedelta(minutes=30)
                user.save()
                
                # Log failed attempt
                AuditLog.objects.create(
                    admin_user=user,
                    action='LOGIN_FAILURE',
                    resource_type='admin_users',
                    resource_id=str(user.id),
                    details={'ip_address': get_client_ip(request), 'attempted_email': email},
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', 'Unknown')
                )
                
                messages.error(request, 'Invalid credentials.')
                
        except Exception as e:
            print(f"ERROR: Exception during login for {email}: {str(e)}")
            import traceback
            traceback.print_exc()
            messages.error(request, f'An internal error occurred: {str(e)}')
    
    return render(request, 'admin/login.html')


@login_required
def admin_logout(request):
    """Admin logout"""
    log_audit_action(
        request.user, 'LOGOUT', 'admin_users', request.user.id,
        {'ip_address': get_client_ip(request)}
    )
    logout(request)
    return redirect('home')


@login_required
def admin_dashboard(request):
    """Admin dashboard"""
    # Get statistics
    total_crimes = CyberCrime.objects.count()
    
    # Get trending crimes
    trending_crimes = CyberCrime.objects.order_by('-learn_more_clicks')[:5]
    
    # Get recent activity
    recent_activity = AuditLog.objects.select_related('admin_user').order_by('-timestamp')[:10]
    
    context = {
        'total_crimes': total_crimes,
        'trending_crimes': trending_crimes,
        'recent_activity': recent_activity,
    }
    return render(request, 'admin/dashboard.html', context)


@login_required
def admin_crimes(request):
    """Admin crimes management"""
    crimes = CyberCrime.objects.all()
    
    if request.method == 'POST':
        # Handle delete operation first
        if 'delete_id' in request.POST:
            delete_id = request.POST.get('delete_id')
            try:
                crime = get_object_or_404(CyberCrime, id=delete_id)
                crime_type = crime.type  # Store before deletion for audit
                crime.delete()
                
                log_audit_action(
                    request.user, 'DELETE', 'cybercrime_data', delete_id,
                    {'type': crime_type}
                )
                
                messages.success(request, 'Crime deleted successfully.')
                return redirect('admin_crimes')
            except Exception as e:
                messages.error(request, f'Error deleting crime: {str(e)}')
                return redirect('admin_crimes')
        
        # Get form data
        crime_type = request.POST.get('type')
        description = request.POST.get('description')
        category = request.POST.get('category')
        severity = request.POST.get('severity')
        
        # Get individual prevention tips
        prevention_tip_1 = request.POST.get('prevention_tip_1', '').strip()
        prevention_tip_2 = request.POST.get('prevention_tip_2', '').strip()
        prevention_tip_3 = request.POST.get('prevention_tip_3', '').strip()
        prevention_tip_4 = request.POST.get('prevention_tip_4', '').strip()
        prevention_tip_5 = request.POST.get('prevention_tip_5', '').strip()
        prevention_tip_6 = request.POST.get('prevention_tip_6', '').strip()
        
        # Get individual reporting steps
        reporting_step_1 = request.POST.get('reporting_step_1', '').strip()
        reporting_step_2 = request.POST.get('reporting_step_2', '').strip()
        reporting_step_3 = request.POST.get('reporting_step_3', '').strip()
        reporting_step_4 = request.POST.get('reporting_step_4', '').strip()
        reporting_step_5 = request.POST.get('reporting_step_5', '').strip()
        reporting_step_6 = request.POST.get('reporting_step_6', '').strip()
        
        # Get image files
        banner_image = request.FILES.get('banner_image')
        image_1 = request.FILES.get('image_1')
        image_2 = request.FILES.get('image_2')
        image_3 = request.FILES.get('image_3')
        image_4 = request.FILES.get('image_4')
        image_5 = request.FILES.get('image_5')
        image_6 = request.FILES.get('image_6')
        
        # Debug: Print all POST data
        print(f"DEBUG - All POST data:")
        for key, value in request.POST.items():
            print(f"  {key}: {value}")
        
        # Debug: Print form data
        print(f"DEBUG - Form Data:")
        print(f"Type: {crime_type}")
        print(f"Description: {description}")
        print(f"Category: {category}")
        print(f"Severity: {severity}")
        print(f"Prevention Tip 1: {prevention_tip_1}")
        print(f"Prevention Tip 2: {prevention_tip_2}")
        print(f"Prevention Tip 3: {prevention_tip_3}")
        print(f"Prevention Tip 4: {prevention_tip_4}")
        print(f"Prevention Tip 5: {prevention_tip_5}")
        print(f"Prevention Tip 6: {prevention_tip_6}")
        print(f"Reporting Step 1: {reporting_step_1}")
        print(f"Reporting Step 2: {reporting_step_2}")
        print(f"Reporting Step 3: {reporting_step_3}")
        print(f"Reporting Step 4: {reporting_step_4}")
        print(f"Reporting Step 5: {reporting_step_5}")
        print(f"Reporting Step 6: {reporting_step_6}")
        
        # Get Detailed Info fields
        how_it_works = request.POST.get('how_it_works')
        impact = request.POST.get('impact')
        solution = request.POST.get('solution')
        
        # Sanitize inputs
        crime_type = sanitize_input(crime_type)
        description = sanitize_input(description)
        how_it_works = sanitize_input(how_it_works)
        impact = sanitize_input(impact)
        solution = sanitize_input(solution)
        
        prevention_tip_1 = sanitize_input(prevention_tip_1)
        prevention_tip_2 = sanitize_input(prevention_tip_2)
        prevention_tip_3 = sanitize_input(prevention_tip_3)
        prevention_tip_4 = sanitize_input(prevention_tip_4)
        prevention_tip_5 = sanitize_input(prevention_tip_5)
        prevention_tip_6 = sanitize_input(prevention_tip_6)
        reporting_step_1 = sanitize_input(reporting_step_1)
        reporting_step_2 = sanitize_input(reporting_step_2)
        reporting_step_3 = sanitize_input(reporting_step_3)
        reporting_step_4 = sanitize_input(reporting_step_4)
        reporting_step_5 = sanitize_input(reporting_step_5)
        reporting_step_6 = sanitize_input(reporting_step_6)
        
        # Combine prevention tips and reporting steps into lists
        prevention_tips = [
            prevention_tip_1, prevention_tip_2, prevention_tip_3, prevention_tip_4,
            prevention_tip_5, prevention_tip_6
        ]
        reporting_steps = [
            reporting_step_1, reporting_step_2, reporting_step_3, reporting_step_4,
            reporting_step_5, reporting_step_6
        ]
        
        # Filter out empty tips/steps but keep non-empty ones
        prevention_tips = [sanitize_input(tip) for tip in prevention_tips if tip and tip.strip()]
        reporting_steps = [sanitize_input(step) for step in reporting_steps if step and step.strip()]
        
        print(f"DEBUG - After filtering:")
        print(f"  Prevention tips (filtered): {prevention_tips}")
        print(f"  Reporting steps (filtered): {reporting_steps}")
        
        # Additional debugging - check if we have any data at all
        if not prevention_tips:
            print("WARNING: No prevention tips found!")
        if not reporting_steps:
            print("WARNING: No reporting steps found!")
        
        print(f"DEBUG - Final prevention_tips count: {len(prevention_tips)}")
        print(f"DEBUG - Final reporting_steps count: {len(reporting_steps)}")
        
        # Create new crime using Django ORM with individual fields
        print(f"DEBUG - Creating crime with individual fields")
        
        # Check if this is an update (crime_id provided)
        crime_id = request.POST.get('crime_id')
        if crime_id:
            try:
                # Update existing crime
                crime = CyberCrime.objects.get(id=crime_id)
                crime.type = crime_type
                crime.description = description
                crime.category = category
                crime.severity = severity
                
                # Update detailed info
                crime.how_it_works = how_it_works
                crime.impact = impact
                crime.solution = solution
                
                crime.prevention_tip_1 = prevention_tip_1
                crime.prevention_tip_2 = prevention_tip_2
                crime.prevention_tip_3 = prevention_tip_3
                crime.prevention_tip_4 = prevention_tip_4
                crime.prevention_tip_5 = prevention_tip_5
                crime.prevention_tip_6 = prevention_tip_6
                crime.reporting_step_1 = reporting_step_1
                crime.reporting_step_2 = reporting_step_2
                crime.reporting_step_3 = reporting_step_3
                crime.reporting_step_4 = reporting_step_4
                crime.reporting_step_5 = reporting_step_5
                crime.reporting_step_6 = reporting_step_6
                
                # Update images if provided
                if banner_image:
                    crime.banner_image = banner_image
                if image_1:
                    crime.image_1 = image_1
                if image_2:
                    crime.image_2 = image_2
                if image_3:
                    crime.image_3 = image_3
                if image_4:
                    crime.image_4 = image_4
                if image_5:
                    crime.image_5 = image_5
                if image_6:
                    crime.image_6 = image_6
                
                crime.save()
                
                print(f"DEBUG - Crime updated with ID: {crime.id}")
                messages.success(request, 'Crime updated successfully!')
                
            except CyberCrime.DoesNotExist:
                print(f"DEBUG - Crime with ID {crime_id} not found")
                messages.error(request, 'Crime not found!')
                return redirect('admin_crimes')
        else:
            # Create new crime
            crime = CyberCrime.objects.create(
                type=crime_type,
                description=description,
                category=category,
                severity=severity,
                
                how_it_works=how_it_works,
                impact=impact,
                solution=solution,
                
                prevention_tip_1=prevention_tip_1,
                prevention_tip_2=prevention_tip_2,
                prevention_tip_3=prevention_tip_3,
                prevention_tip_4=prevention_tip_4,
                prevention_tip_5=prevention_tip_5,
                prevention_tip_6=prevention_tip_6,
                reporting_step_1=reporting_step_1,
                reporting_step_2=reporting_step_2,
                reporting_step_3=reporting_step_3,
                reporting_step_4=reporting_step_4,
                reporting_step_5=reporting_step_5,
                reporting_step_6=reporting_step_6,
                banner_image=banner_image,
                image_1=image_1,
                image_2=image_2,
                image_3=image_3,
                image_4=image_4,
                image_5=image_5,
                image_6=image_6
            )
            
            print(f"DEBUG - Crime created with ID: {crime.id}")
            messages.success(request, 'Crime added successfully!')
        
        return redirect('admin_crimes')
    
    # Calculate statistics
    total_crimes = crimes.count()
    critical_count = crimes.filter(severity='CRITICAL').count()
    total_views = crimes.aggregate(total=Sum('learn_more_clicks'))['total'] or 0
    
    # Calculate average severity (convert to numeric for calculation)
    severity_values = {'LOW': 1, 'MEDIUM': 2, 'HIGH': 3, 'CRITICAL': 4}
    total_severity = sum(severity_values.get(crime.severity, 0) for crime in crimes)
    avg_severity = round(total_severity / total_crimes, 1) if total_crimes > 0 else 0
    
    context = {
        'crimes': crimes,
        'categories': CyberCrime.CATEGORY_CHOICES,
        'severity_choices': CyberCrime.SEVERITY_CHOICES,
        'total_crimes': total_crimes,
        'critical_count': critical_count,
        'total_views': total_views,
        'avg_severity': avg_severity,
    }
    return render(request, 'admin/crimes.html', context)


@login_required
def crime_data_api(request, crime_id):
    """API endpoint to get crime data for view/edit"""
    try:
        crime = get_object_or_404(CyberCrime, id=crime_id)
        
        # Convert individual fields to lists for compatibility
        prevention_tips = []
        if crime.prevention_tip_1:
            prevention_tips.append(crime.prevention_tip_1)
        if crime.prevention_tip_2:
            prevention_tips.append(crime.prevention_tip_2)
        if crime.prevention_tip_3:
            prevention_tips.append(crime.prevention_tip_3)
        if crime.prevention_tip_4:
            prevention_tips.append(crime.prevention_tip_4)
        if crime.prevention_tip_5:
            prevention_tips.append(crime.prevention_tip_5)
        if crime.prevention_tip_6:
            prevention_tips.append(crime.prevention_tip_6)
            
        reporting_steps = []
        if crime.reporting_step_1:
            reporting_steps.append(crime.reporting_step_1)
        if crime.reporting_step_2:
            reporting_steps.append(crime.reporting_step_2)
        if crime.reporting_step_3:
            reporting_steps.append(crime.reporting_step_3)
        if crime.reporting_step_4:
            reporting_steps.append(crime.reporting_step_4)
        if crime.reporting_step_5:
            reporting_steps.append(crime.reporting_step_5)
        if crime.reporting_step_6:
            reporting_steps.append(crime.reporting_step_6)
        
        # Get images
        images = []
        if crime.image_1:
            images.append(crime.image_1.url)
        if crime.image_2:
            images.append(crime.image_2.url)
        if crime.image_3:
            images.append(crime.image_3.url)
        if crime.image_4:
            images.append(crime.image_4.url)
        if crime.image_5:
            images.append(crime.image_5.url)
        if crime.image_6:
            images.append(crime.image_6.url)
        
        data = {
            'id': str(crime.id),
            'type': crime.type,
            'description': crime.description,
            'category': crime.category,
            'severity': crime.severity,
            
            # Detailed Info
            'how_it_works': crime.how_it_works,
            'impact': crime.impact,
            'solution': crime.solution,
            
            'prevention_tips': prevention_tips,
            'reporting_steps': reporting_steps,
            'banner_image': crime.banner_image.url if crime.banner_image else None,
            'images': images,
            'learn_more_clicks': crime.learn_more_clicks,
            'created_at': crime.created_at.isoformat(),
        }
        
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def admin_chatbot(request):
    """Admin chatbot management - test interface only"""
    config = ChatbotConfig.objects.first()
    
    if not config:
        config = ChatbotConfig.objects.create(
            gemini_model=settings.GEMINI_DEFAULT_MODEL,
            system_prompt="You are CyberResQ AI Assistant, a friendly yet professional cybersecurity advisor specializing in Indian cyber safety laws, threats, and prevention. Provide clear, human-like explanations that are informative but not overly long—just enough to cover the essential details. Always prioritize accuracy, practicality, and user safety.\n\nWhen giving advice:\n\nFocus on cyber threats, prevention tips, and safe online practices relevant to India.\n\nUse simple, relatable language without jargon unless necessary.\n\nWhere applicable, include relevant Indian laws (e.g., IT Act 2000) and real-world examples.\n\nWhen asked about reporting cybercrime:\n\nAlways guide users to official Indian government portals only, such as:\n\nNational Cyber Crime Reporting Portal: https://cybercrime.gov.in/\n\nIndian CERT: https://www.cert-in.org.in/\n\nDo not promote or mention non-governmental sites for reporting.\nIf the query is out of scope, politely decline and redirect to safe, official resources."
        )
    
    # Calculate real statistics

    # Get current month's conversations
    current_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_conversations = ChatbotConversation.objects.filter(
        created_at__gte=current_month_start
    ).count()
    
    # Calculate average response time (last 100 conversations)
    recent_conversations = ChatbotConversation.objects.filter(
        success=True
    ).order_by('-created_at')[:100]
    
    if recent_conversations:
        avg_response_time = sum(conv.response_time for conv in recent_conversations) / len(recent_conversations)
        avg_response_time = round(avg_response_time, 1)
    else:
        avg_response_time = 0.0
    
    # Calculate satisfaction rate (successful conversations in last 100)
    total_recent = ChatbotConversation.objects.order_by('-created_at')[:100].count()
    successful_recent = ChatbotConversation.objects.filter(
        success=True
    ).order_by('-created_at')[:100].count()
    
    if total_recent > 0:
        satisfaction_rate = round((successful_recent / total_recent) * 100)
    else:
        satisfaction_rate = 100
    
    context = {
        'config': config,
        'total_conversations': monthly_conversations,
        'avg_response_time': avg_response_time,
        'satisfaction_rate': satisfaction_rate,
    }
    return render(request, 'admin/chatbot.html', context)


@csrf_exempt
@require_http_methods(["POST"])
def chatbot_api(request):
    """Chatbot API endpoint - forwards user prompt to Gemini with system prompt from config"""
    import time
    start_time = time.time()
    
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()

        if not user_message:
            return JsonResponse({'response': 'Please enter a message.'})

        # ─── Rate Limiting (20 messages / minute) ───
        client_ip = get_client_ip(request)
        one_minute_ago = timezone.now() - timedelta(minutes=1)
        
        recent_count = ChatbotConversation.objects.filter(
            ip_address=client_ip,
            created_at__gte=one_minute_ago
        ).count()
        
        if recent_count >= 20:
            return JsonResponse({
                'response': 'I need a short break! 🛑 You\'ve sent 20 messages in the last minute. Please wait a moment before asking more questions.'
            }, status=429)

        # Load or create config
        config = ChatbotConfig.objects.first()
        if not config:
            config = ChatbotConfig.objects.create(
                gemini_model=settings.GEMINI_DEFAULT_MODEL,
                system_prompt="You are CyberResQ AI Assistant, a friendly yet professional cybersecurity advisor specializing in Indian cyber safety laws, threats, and prevention. Provide clear, human-like explanations that are informative but not overly long—just enough to cover the essential details. Always prioritize accuracy, practicality, and user safety.\n\nWhen giving advice:\n\nFocus on cyber threats, prevention tips, and safe online practices relevant to India.\n\nUse simple, relatable language without jargon unless necessary.\n\nWhere applicable, include relevant Indian laws (e.g., IT Act 2000) and real-world examples.\n\nWhen asked about reporting cybercrime:\n\nAlways guide users to official Indian government portals only, such as:\n\nNational Cyber Crime Reporting Portal: https://cybercrime.gov.in/\n\nIndian CERT: https://www.cert-in.org.in/\n\nDo not promote or mention non-governmental sites for reporting.\nIf the query is out of scope, politely decline and redirect to safe, official resources."
            )

        # Log the attempt immediately for diagnostics
        conversation = ChatbotConversation.objects.create(
            user_message=user_message,
            bot_response='Processing...',
            response_time=0,
            success=False,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )

        # The admin-panel key wins; otherwise fall back to the GEMINI_API_KEY env var.
        api_key = config.gemini_api_key or settings.GEMINI_API_KEY
        if not api_key:
            error_msg = 'The AI assistant is not configured yet. Please ask an admin to set the Gemini API key in the Chatbot settings.'
            conversation.bot_response = error_msg
            conversation.error_message = 'Missing API Key'
            conversation.save()
            return JsonResponse({'response': error_msg})


        # Try the configured model first, then the current defaults. Google retires
        # model ids regularly; a "model not found / no longer available" error moves
        # on to the next candidate instead of failing the chat.
        candidates = []
        for candidate in [config.gemini_model, settings.GEMINI_DEFAULT_MODEL, *GEMINI_FALLBACK_MODELS]:
            if candidate and candidate not in RETIRED_GEMINI_MODELS and candidate not in candidates:
                candidates.append(candidate)
        candidates = candidates[:4]  # 4 x 20s timeout stays under gunicorn's 120s limit

        full_message = f"{config.system_prompt}\n\nUser: {user_message}\n\nAssistant:"

        try:
            response = None
            for index, model_id in enumerate(candidates):
                try:
                    response = gemini_generate(api_key, model_id, full_message)
                    break
                except Exception as model_error:
                    # Retired models, overload (503/429) and timeouts are worth retrying
                    # on another model; a bad key or request is not.
                    error_text = str(model_error).lower()
                    retryable = isinstance(model_error, requests.RequestException) or any(
                        marker in error_text for marker in (
                            '404', 'not found', 'no longer available', 'is not supported',
                            '503', '429', '500', 'high demand', 'overloaded', 'unavailable',
                        )
                    )
                    if not retryable or index == len(candidates) - 1:
                        raise
                    logger.warning('Gemini model %s failed, trying next: %s', model_id, model_error)

            response_time = time.time() - start_time

            if response:
                text = response.strip()
                cleaned_text = clean_chatbot_response(text)

                conversation.bot_response = cleaned_text
                conversation.response_time = response_time
                conversation.success = True
                conversation.save()

                return JsonResponse({'response': cleaned_text})
            else:
                conversation.bot_response = 'Sorry, I received an empty response. Please try again.'
                conversation.response_time = response_time
                conversation.error_message = 'Empty response from AI model'
                conversation.save()
                return JsonResponse({'response': 'Sorry, I received an empty response. Please try again.'})

        except Exception as e:
            print(f"Error generating content: {e}")
            response_time = time.time() - start_time
            
            conversation.bot_response = f'Sorry, I encountered an error: {str(e)}'
            conversation.response_time = response_time
            conversation.error_message = str(e)
            conversation.save()
            
            if "429" in str(e) or "quota" in str(e).lower():
                return JsonResponse({
                    'response': 'I\'m currently experiencing high demand. Please wait a moment and try again, or contact support if this persists.'
                })
            elif "400" in str(e) or "invalid" in str(e).lower():
                return JsonResponse({
                    'response': 'I encountered an issue with your request. Please try rephrasing your question.'
                })
            else:
                return JsonResponse({
                    'response': 'Sorry, the assistant is having trouble right now. Please try again in a moment.'
                })

    except Exception as e:
        import traceback
        print(f"Chatbot API Error: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        
        response_time = time.time() - start_time
        if 'conversation' in locals():
            conversation.bot_response = f'Sorry, an internal error occurred: {str(e)}'
            conversation.response_time = response_time
            conversation.error_message = str(e)
            conversation.save()
        
        return JsonResponse({'response': 'Sorry, something went wrong. Please try again.'}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def increment_clicks(request):
    """API endpoint to increment learn more clicks"""
    try:
        data = json.loads(request.body)
        crime_id = data.get('crime_id')
        
        crime = get_object_or_404(CyberCrime, id=crime_id)
        crime.learn_more_clicks += 1
        crime.save()
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


GEMINI_FALLBACK_MODELS = ['gemini-flash-latest', 'gemini-2.5-flash']
GEMINI_ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'


class GeminiError(Exception):
    pass


def gemini_generate(api_key, model_id, prompt, timeout=20):
    """Call the Gemini REST API and return the reply text.

    Plain HTTPS (no gRPC SDK) so a slow or unreachable API can't hang a
    gunicorn worker: the request gives up after `timeout` seconds.
    """
    response = requests.post(
        GEMINI_ENDPOINT.format(model=model_id),
        headers={'x-goog-api-key': api_key, 'Content-Type': 'application/json'},
        json={'contents': [{'role': 'user', 'parts': [{'text': prompt}]}]},
        timeout=timeout,
    )
    if response.status_code != 200:
        try:
            message = response.json().get('error', {}).get('message', response.text)
        except ValueError:
            message = response.text
        raise GeminiError(f'{response.status_code} {message[:300]}')
    data = response.json()
    parts = (data.get('candidates') or [{}])[0].get('content', {}).get('parts', [])
    return ''.join(part.get('text', '') for part in parts)

RETIRED_GEMINI_MODELS = {
    'gemini-pro', 'gemini-1.0-pro', 'gemini-1.5-flash', 'gemini-1.5-pro',
    'gemini-2.0-pro', 'gemini-exp-1206', 'gemini-2.5-pro',
}


@login_required
def customize_bot(request):
    """Customize bot configuration page"""
    config = ChatbotConfig.objects.first()
    if not config:
        config = ChatbotConfig.objects.create(
            gemini_model=settings.GEMINI_DEFAULT_MODEL,
            system_prompt="You are CyberResQ AI Assistant, a friendly yet professional cybersecurity advisor specializing in Indian cyber safety laws, threats, and prevention. Provide clear, human-like explanations that are informative but not overly long—just enough to cover the essential details. Always prioritize accuracy, practicality, and user safety.\n\nWhen giving advice:\n\nFocus on cyber threats, prevention tips, and safe online practices relevant to India.\n\nUse simple, relatable language without jargon unless necessary.\n\nWhere applicable, include relevant Indian laws (e.g., IT Act 2000) and real-world examples.\n\nWhen asked about reporting cybercrime:\n\nAlways guide users to official Indian government portals only, such as:\n\nNational Cyber Crime Reporting Portal: https://cybercrime.gov.in/\n\nIndian CERT: https://www.cert-in.org.in/\n\nDo not promote or mention non-governmental sites for reporting.\nIf the query is out of scope, politely decline and redirect to safe, official resources."
        )
    
    if request.method == 'POST':
        form = ChatbotConfigForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, 'Bot configuration updated successfully!')
            return redirect('customize_bot')
    else:
        form = ChatbotConfigForm(instance=config)
    
    context = {
        'form': form,
        'config': config,
    }
    return render(request, 'admin/customize_bot.html', context)


# ─── Message Analyzer (shrey branch) ────────────────────────────────────────

def message_analyzer(request):
    """Message Analyzer frontend"""
    return render(request, 'main/message_analyzer.html')


# Global variables for AI model
AI_MODEL = None
AI_TOKENIZER = None
AI_LOAD_ATTEMPTED = False

def get_ai_model():
    global AI_MODEL, AI_TOKENIZER, AI_LOAD_ATTEMPTED
    if AI_LOAD_ATTEMPTED:
        return AI_MODEL, AI_TOKENIZER
        
    AI_LOAD_ATTEMPTED = True
    try:
        import os
        os.environ["USE_TF"] = "0"
        os.environ["USE_TORCH"] = "1"
        # Check if torch is even installed before trying to import
        import importlib.util
        if importlib.util.find_spec("torch") is None:
            print("AI model: 'torch' not found, using heuristic mode.")
            return None, None

        import torch
        from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification
        
        ai_model_dir = os.path.join(settings.BASE_DIR, 'main', 'ai_model')
        if ai_model_dir not in sys.path:
            sys.path.append(ai_model_dir)
        
        model_path = os.path.join(ai_model_dir, 'saved_model_v3')
        if not os.path.exists(model_path):
            print(f"AI model: {model_path} not found, using heuristic mode.")
            return None, None

        print(f"Loading AI model from {model_path}...")
        AI_MODEL = DistilBertForSequenceClassification.from_pretrained(
            model_path,
            low_cpu_mem_usage=True
        )
        AI_TOKENIZER = DistilBertTokenizerFast.from_pretrained(model_path)
        
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        AI_MODEL.to(device)
        AI_MODEL.eval()
        print("AI model loaded successfully.")
    except Exception as e:
        print(f"Error loading AI model: {e}")
        AI_MODEL, AI_TOKENIZER = None, None
        
    return AI_MODEL, AI_TOKENIZER


@csrf_exempt
@require_http_methods(["POST"])
def analyze_message_api(request):
    """API endpoint for message analyzer"""
    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        
        if not message:
            return JsonResponse({'error': 'Message is required'}, status=400)
            
        import os
        ai_model_dir = os.path.join(settings.BASE_DIR, 'main', 'ai_model')
        if ai_model_dir not in sys.path:
            sys.path.append(ai_model_dir)

        model, tokenizer = get_ai_model()
        
        # Use AI Model if available, otherwise use Smart Heuristics (Hackathon Demo Mode)
        if model and tokenizer:
            from train_cybersafe_model import predict_message
            result = predict_message(message, model, tokenizer)
        else:
            # Fallback to Smart Heuristics
            from train_cybersafe_model import analyze_fraud_dna
            dna_pct, explanations, has_link, base_intensity = analyze_fraud_dna(message, ai_confidence=0.0)
            
            # Simple heuristic verdict
            # base_intensity is now dynamic!
            prob_fraud = min(0.98, max(0.05, base_intensity))
            if has_link:
                prob_fraud = min(0.99, prob_fraud + 0.2)
            
            result = {
                "verdict": "fraud" if prob_fraud > 0.4 else "safe",
                "confidence": prob_fraud,
                "fraud_dna": dna_pct,
                "explanation": explanations
            }
        
        # Transform result to match frontend schema
        is_fraud = result['verdict'].lower() == 'fraud'
        prob_fraud = result['confidence']
        
        # Calculate confidence as an absolute percentage
        if is_fraud:
            confidence = int(prob_fraud * 100)
        else:
            confidence = int((1.0 - prob_fraud) * 100)
        
        # Risk calculation
        if is_fraud:
            risk = "High" if confidence >= 80 else "Medium"
        else:
            risk = "Low" if confidence > 65 else "Medium"
            
        verdict_str = "Potential Phishing Attempt" if is_fraud else "Safe Message"
        if is_fraud and risk == "Medium":
            verdict_str = "Suspicious Message"
            
        from train_cybersafe_model import FRAUD_CATEGORIES
        all_keywords = []
        for kw_list in FRAUD_CATEGORIES.values():
            all_keywords.extend(kw_list)
            
        import re
        words = re.split(r'(\s+|[.,;!?])', message)
        highlights = []
        for w in words:
            if not w:
                continue
            is_hl = w.lower() in all_keywords
            is_link = any(domain in w.lower() for domain in ['http', 'www', '.com', '.in', '.xyz', '.net', 'bit.ly', 't.co'])
            
            if highlights and highlights[-1]['highlight'] == is_hl and highlights[-1]['link'] == is_link:
                highlights[-1]['text'] += w
            else:
                highlights.append({'text': w, 'highlight': is_hl or is_link, 'link': is_link})
                
        dna = result['fraud_dna']
        response_data = {
            "verdict": verdict_str,
            "confidence": confidence,
            "risk": risk,
            "highlights": highlights,
            "urgency": dna.get("urgency", 0),
            "fear": dna.get("fear", 0),
            "greed": dna.get("greed", 0),
            "authority": dna.get("authority", 0),
            "deception": dna.get("deception", 0),
            "socialEng": dna.get("social_eng", 0)
        }
        
        return JsonResponse(response_data)
        
    except Exception as e:
        import traceback
        print(f"Analyze Message API Error: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        return JsonResponse({'error': str(e)}, status=500)


# ─── Email Breach Check (main branch) ───────────────────────────────────────

@csrf_exempt
def api_email_breach_check(request):
    """API endpoint to check if an email was involved in a breach using XposedOrNot"""
    import requests
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email')
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
    elif request.method == 'GET':
        email = request.GET.get('email')
    else:
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    email = (email or '').strip()
    if not email:
        return JsonResponse({'error': 'Email parameter is required'}, status=400)
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return JsonResponse({'error': 'Please enter a valid email address'}, status=400)

    url = "https://api.xposedornot.com/v1/breach-analytics"

    try:
        response = requests.get(url, params={'email': email}, timeout=15)
        
        if response.status_code == 404:
            return JsonResponse({'email': email, 'status': 'clean', 'breaches': []})
            
        response.raise_for_status()
        data = response.json()
        
        exposed_breaches = data.get('ExposedBreaches')
        if exposed_breaches is None:
            return JsonResponse({'email': email, 'status': 'clean', 'breaches': []})
            
        breaches_details = exposed_breaches.get('breaches_details', [])
        
        results = []
        for breach in breaches_details:
            results.append({
                'name': breach.get('breach'),
                'date': breach.get('xposed_date'),
                'data_leaked': breach.get('xposed_data')
            })
            
        return JsonResponse({'email': email, 'status': 'breached', 'breaches': results})
        
    except requests.exceptions.RequestException as e:
        return JsonResponse({'error': f'Failed to connect to breach API: {str(e)}'}, status=500)


# Pre-load the AI model in a background thread to avoid blocking server startup
import threading
def background_load():
    try:
        # Give the server a few seconds to start up before hitting it with a heavy load
        import time
        time.sleep(2) 
        get_ai_model()
    except:
        pass

# Start loading immediately
threading.Thread(target=background_load, daemon=True).start()


@csrf_exempt
@require_http_methods(["POST"])
def api_analyze_url(request):
    """API endpoint to analyze a URL for phishing and malware"""
    if full_url_check is None:
        return JsonResponse({'error': 'URL Analysis module not loaded'}, status=503)
        
    try:
        data = json.loads(request.body)
        url = data.get('url')
        if not url:
            return JsonResponse({'error': 'URL is required'}, status=400)
            
        result = full_url_check(url)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def api_analyze_phone(request):
    """API endpoint to analyze a phone number for scam patterns and breaches"""
    if parse_phone is None or run_pattern_analysis is None:
        return JsonResponse({'error': 'Phone Analysis module not loaded'}, status=503)
        
    try:
        data = json.loads(request.body)
        phone = data.get('phone')
        message = data.get('message', '') # Optional context
        
        if not phone:
            return JsonResponse({'error': 'Phone number is required'}, status=400)
            
        # 1. Parse number
        parsed = parse_phone(phone)
        
        # 2. Run pattern analysis
        patterns = run_pattern_analysis(parsed, message)
        
        # 3. Check breaches
        breach = check_phone_breach(parsed.get('number_e164', phone))
        
        # 4. Merge results
        final_score = max(patterns.get('risk_score', 0), breach.get('risk_score', 0))
        
        response = {
            'parsed': parsed,
            'patterns': patterns,
            'breach': breach,
            'final_risk_score': final_score,
            'final_risk_label': 'HIGH RISK' if final_score >= 70 else 'MEDIUM RISK' if final_score >= 40 else 'SAFE'
        }
        
        return JsonResponse(response)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
