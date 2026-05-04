from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import uuid


class AdminUser(AbstractUser):
    """Custom admin user model with enhanced security"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'admin_users'


class CyberCrime(models.Model):
    """Model for storing cyber crime information"""
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    CATEGORY_CHOICES = [
        ('csam', 'Child Pornography/ Child sexually abusive material (CSAM)'),
        ('cyber_bullying', 'Cyber Bullying'),
        ('cyber_stalking', 'Cyber stalking'),
        ('cyber_grooming', 'Cyber Grooming'),
        ('job_fraud', 'Online Job Fraud'),
        ('online_sextortion', 'Online Sextortion'),
        ('vishing', 'Vishing'),
        ('sexting', 'Sexting'),
        ('smshing', 'Smshing'),
        ('sim_swap', 'SIM Swap Scam'),
        ('card_fraud', 'Debit/Credit Card Fraud'),
        ('identity_theft', 'Impersonation and Identity Theft'),
        ('phishing', 'Phishing'),
        ('spamming', 'Spamming'),
        ('ransomware', 'Ransomware'),
        ('malware', 'Virus, Worms & Trojans'),
        ('data_breach', 'Data Breach'),
        ('dos_ddos', 'Denial Of Services /Distributed DoS'),
        ('website_defacement', 'Website Defacement'),
        ('cyber_squatting', 'Cyber-Squatting'),
        ('pharming', 'Pharming'),
        ('cryptojacking', 'Cryptojacking'),
        ('drug_trafficking', 'Online Drug Trafficking'),
        ('espionage', 'Espionage'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    type = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    
    # Detailed Information
    how_it_works = models.TextField(blank=True, null=True)
    impact = models.TextField(blank=True, null=True)
    solution = models.TextField(blank=True, null=True)
    
    # Image fields
    banner_image = models.ImageField(upload_to='crime_banners/', blank=True, null=True, help_text="Banner image for the crime post")
    
    # Additional Images - Individual fields
    image_1 = models.ImageField(upload_to='crime_images/', blank=True, null=True, help_text="Additional image 1 (infographic, etc.)")
    image_2 = models.ImageField(upload_to='crime_images/', blank=True, null=True, help_text="Additional image 2 (infographic, etc.)")
    image_3 = models.ImageField(upload_to='crime_images/', blank=True, null=True, help_text="Additional image 3 (infographic, etc.)")
    image_4 = models.ImageField(upload_to='crime_images/', blank=True, null=True, help_text="Additional image 4 (infographic, etc.)")
    image_5 = models.ImageField(upload_to='crime_images/', blank=True, null=True, help_text="Additional image 5 (infographic, etc.)")
    image_6 = models.ImageField(upload_to='crime_images/', blank=True, null=True, help_text="Additional image 6 (infographic, etc.)")
    
    # Prevention Tips - Individual fields
    prevention_tip_1 = models.CharField(max_length=500, blank=True, null=True)
    prevention_tip_2 = models.CharField(max_length=500, blank=True, null=True)
    prevention_tip_3 = models.CharField(max_length=500, blank=True, null=True)
    prevention_tip_4 = models.CharField(max_length=500, blank=True, null=True)
    prevention_tip_5 = models.CharField(max_length=500, blank=True, null=True)
    prevention_tip_6 = models.CharField(max_length=500, blank=True, null=True)
    
    # Reporting Steps - Individual fields
    reporting_step_1 = models.CharField(max_length=500, blank=True, null=True)
    reporting_step_2 = models.CharField(max_length=500, blank=True, null=True)
    reporting_step_3 = models.CharField(max_length=500, blank=True, null=True)
    reporting_step_4 = models.CharField(max_length=500, blank=True, null=True)
    reporting_step_5 = models.CharField(max_length=500, blank=True, null=True)
    reporting_step_6 = models.CharField(max_length=500, blank=True, null=True)
    
    learn_more_clicks = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cybercrime_data'
        ordering = ['-created_at']

    def __str__(self):
        return self.type
    
    def get_prevention_tips_count(self):
        """Count non-empty prevention tips"""
        count = 0
        if self.prevention_tip_1: count += 1
        if self.prevention_tip_2: count += 1
        if self.prevention_tip_3: count += 1
        if self.prevention_tip_4: count += 1
        if self.prevention_tip_5: count += 1
        if self.prevention_tip_6: count += 1
        return count
    
    def get_reporting_steps_count(self):
        """Count non-empty reporting steps"""
        count = 0
        if self.reporting_step_1: count += 1
        if self.reporting_step_2: count += 1
        if self.reporting_step_3: count += 1
        if self.reporting_step_4: count += 1
        if self.reporting_step_5: count += 1
        if self.reporting_step_6: count += 1
        return count
    
    def get_prevention_tips_list(self):
        """Get prevention tips as a list"""
        tips = []
        if self.prevention_tip_1: tips.append(self.prevention_tip_1)
        if self.prevention_tip_2: tips.append(self.prevention_tip_2)
        if self.prevention_tip_3: tips.append(self.prevention_tip_3)
        if self.prevention_tip_4: tips.append(self.prevention_tip_4)
        if self.prevention_tip_5: tips.append(self.prevention_tip_5)
        if self.prevention_tip_6: tips.append(self.prevention_tip_6)
        return tips
    
    def get_reporting_steps_list(self):
        """Get reporting steps as a list"""
        steps = []
        if self.reporting_step_1: steps.append(self.reporting_step_1)
        if self.reporting_step_2: steps.append(self.reporting_step_2)
        if self.reporting_step_3: steps.append(self.reporting_step_3)
        if self.reporting_step_4: steps.append(self.reporting_step_4)
        if self.reporting_step_5: steps.append(self.reporting_step_5)
        if self.reporting_step_6: steps.append(self.reporting_step_6)
        return steps
    
    def get_images_count(self):
        """Count non-empty additional images"""
        count = 0
        if self.image_1: count += 1
        if self.image_2: count += 1
        if self.image_3: count += 1
        if self.image_4: count += 1
        if self.image_5: count += 1
        if self.image_6: count += 1
        return count
    
    def get_images_list(self):
        """Get additional images as a list"""
        images = []
        if self.image_1: images.append(self.image_1)
        if self.image_2: images.append(self.image_2)
        if self.image_3: images.append(self.image_3)
        if self.image_4: images.append(self.image_4)
        if self.image_5: images.append(self.image_5)
        if self.image_6: images.append(self.image_6)
        return images


class ChatbotConfig(models.Model):
    """Model for storing chatbot configuration"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gemini_api_key = models.CharField(max_length=500, blank=True)
    gemini_model = models.CharField(max_length=100, default='gemini-pro')
    system_prompt = models.TextField(default="You are CyberSafe AI Assistant, an expert cybersecurity advisor. Provide helpful, accurate information about cyber threats, prevention tips, and reporting procedures. Always prioritize user safety and direct them to official channels when needed.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chatbot_config'

    def __str__(self):
        return f"Chatbot Config - {self.gemini_model}"


class ChatbotConversation(models.Model):
    """Model for tracking chatbot conversations"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_message = models.TextField()
    bot_response = models.TextField()
    response_time = models.FloatField(help_text="Response time in seconds")
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chatbot_conversations'
        ordering = ['-created_at']

    def __str__(self):
        return f"Conversation {self.id} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class AuditLog(models.Model):
    """Model for storing admin action audit logs"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin_user = models.ForeignKey(AdminUser, on_delete=models.CASCADE)
    action = models.CharField(max_length=100)
    resource_type = models.CharField(max_length=100)
    resource_id = models.CharField(max_length=100, blank=True)
    details = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.action} on {self.resource_type} by {self.admin_user.email}"
