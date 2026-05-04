from django import forms
from .models import ChatbotConfig, CyberCrime

MODEL_CHOICES = [
    ('gemini-1.5-flash', 'Gemini 1.5 Flash'),
    ('gemini-1.5-pro', 'Gemini 1.5 Pro'),
    ('gemini-2.0-flash', 'Gemini 2.0 Flash'),
    ('gemini-2.0-pro', 'Gemini 2.0 Pro'),
    ('gemini-2.0-flash-lite', 'Gemini 2.0 Flash-Lite'),
    ('gemini-2.5-flash', 'Gemini 2.5 Flash'),
    ('gemini-2.5-pro', 'Gemini 2.5 Pro'),
    ('gemini-exp-1206', 'Gemini Experimental 1206'),
]


class ChatbotConfigForm(forms.ModelForm):
    """Form for ChatbotConfig model"""
    
    class Meta:
        model = ChatbotConfig
        fields = ['gemini_api_key', 'gemini_model', 'system_prompt']
        widgets = {
            'gemini_api_key': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'password',
                'placeholder': 'Enter your Gemini API key'
            }),
            'gemini_model': forms.Select(attrs={
                'class': 'form-control'
            }, choices=MODEL_CHOICES),
            'system_prompt': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Enter the system prompt for the AI assistant'
            })
        }


class CyberCrimeForm(forms.ModelForm):
    """Form for CyberCrime model with image fields"""
    
    class Meta:
        model = CyberCrime
        fields = [
            'type', 'description', 'category', 'severity',
            'banner_image', 'image_1', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6',
            'prevention_tip_1', 'prevention_tip_2', 'prevention_tip_3', 'prevention_tip_4', 'prevention_tip_5', 'prevention_tip_6',
            'reporting_step_1', 'reporting_step_2', 'reporting_step_3', 'reporting_step_4', 'reporting_step_5', 'reporting_step_6'
        ]
        widgets = {
            'type': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter crime type'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter crime description'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select'
            }),
            'severity': forms.Select(attrs={
                'class': 'form-select'
            }),
            'banner_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'image_1': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'image_2': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'image_3': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'image_4': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'image_5': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'image_6': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }
        
        # Add prevention tips and reporting steps widgets
        for i in range(1, 7):
            widgets[f'prevention_tip_{i}'] = forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': f'Enter prevention tip {i}'
            })
            widgets[f'reporting_step_{i}'] = forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': f'Enter reporting step {i}'
            }) 