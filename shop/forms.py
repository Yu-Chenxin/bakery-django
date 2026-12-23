from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import ContactMessage, Order, Review


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ('full_name', 'phone', 'note')
        widgets = {
            'note': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Pickup time, allergies, message on the cake...',
            }),
        }

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        digits = sum(ch.isdigit() for ch in phone)
        if digits < 7:
            raise forms.ValidationError('Please enter a valid phone number.')
        return phone


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[(i, f'{i} star' + ('s' if i > 1 else '')) for i in range(1, 6)],
        coerce=int,
        initial=5,
    )

    class Meta:
        model = Review
        fields = ('rating', 'comment')
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'How was it?'}),
        }


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ('name', 'email', 'subject', 'message')
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Tell us what you need...'}),
        }
