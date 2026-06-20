from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            Profile.objects.get_or_create(user=user)
        return user





class NewGameForm(forms.Form):
    difficulty = forms.ChoiceField(
        choices=[
            ('easy', 'Easy'),
            ('medium', 'Medium'),
            ('hard', 'Hard'),
            ('expert', 'Expert'),
        ],
        widget=forms.Select(attrs={'class': 'difficulty-select'})
    )


class CustomPuzzleForm(forms.Form):
    title = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter puzzle title',
            'class': 'form-control',
        })
    )
    difficulty = forms.ChoiceField(
        choices=[
            ('easy', 'Easy'),
            ('medium', 'Medium'),
            ('hard', 'Hard'),
            ('expert', 'Expert'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    grid = forms.CharField(
        widget=forms.Textarea(attrs={
            'placeholder': 'Enter 81 characters for the grid, using 0 or . for blanks',
            'rows': 4,
            'class': 'form-control',
        }),
        help_text='Use 81 characters for the full grid, with 0 or . for empty cells.'
    )